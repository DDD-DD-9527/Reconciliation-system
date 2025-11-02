#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账逻辑 - 精简版
直接按照需求文档实现，无过度设计
"""

import pandas as pd
import re
from datetime import datetime

def perform_reconciliation(system1_df, system2_df, wechat_df, alipay_df):
    """
    执行对账匹配
    
    参数:
        system1_df: 系统1数据 DataFrame
        system2_df: 系统2数据 DataFrame
        wechat_df: 微信数据 DataFrame
        alipay_df: 支付宝数据 DataFrame
    
    返回:
        result_df: 对账结果 DataFrame (13个字段)
    """
    
    results = []
    
    # ========== 处理系统1数据 ==========
    print(f"\n开始处理系统1数据: {len(system1_df)} 条记录")
    
    for idx, row in system1_df.iterrows():
        # 提取匹配字段
        taobao_no = str(row.get('淘宝单号', '')).strip()
        
        # 如果匹配字段为空，直接标记为未匹配
        if not taobao_no or taobao_no == 'nan':
            result = {
                '原订单下单日期': row.get('日期', ''),
                '原订单号': row.get('销售单号', ''),
                '店铺名称': row.get('店铺', ''),
                '文件名称': row.get('文件名称', ''),
                '设计师': row.get('设计师', ''),
                '客服': row.get('客服', ''),
                '成本': row.get('建议销售价', ''),
                '利润': calculate_profit_system1(row),
                '付款客户': '',
                '交易订单号': '',
                '付款日期': '',
                '付款来源': '',
                '匹配状态': '未匹配'
            }
            results.append(result)
            continue
        
        # 在微信数据中查找匹配
        matched = False
        payment_info = None
        
        if not wechat_df.empty:
            wechat_match = wechat_df[wechat_df['资金流水单号'].astype(str).str.strip() == taobao_no]
            if not wechat_match.empty:
                matched = True
                payment_row = wechat_match.iloc[0]
                payment_info = {
                    '交易订单号': payment_row.get('资金流水单号', ''),
                    '付款日期': payment_row.get('记账时间', ''),
                    '付款来源': '微信'
                }
        
        # 在支付宝数据中查找匹配
        if not matched and not alipay_df.empty:
            alipay_match = alipay_df[alipay_df['业务流水号'].astype(str).str.strip() == taobao_no]
            if not alipay_match.empty:
                matched = True
                payment_row = alipay_match.iloc[0]
                payment_info = {
                    '交易订单号': payment_row.get('业务流水号', ''),
                    '付款日期': payment_row.get('发生时间', ''),
                    '付款来源': '支付宝'
                }
        
        # 构建结果记录
        result = {
            '原订单下单日期': row.get('日期', ''),
            '原订单号': row.get('销售单号', ''),
            '店铺名称': row.get('店铺', ''),
            '文件名称': row.get('文件名称', ''),
            '设计师': row.get('设计师', ''),
            '客服': row.get('客服', ''),
            '成本': row.get('建议销售价', ''),
            '利润': calculate_profit_system1(row),
            '付款客户': '',  # 系统1无此字段
            '交易订单号': payment_info['交易订单号'] if matched else '',
            '付款日期': payment_info['付款日期'] if matched else '',
            '付款来源': payment_info['付款来源'] if matched else '',
            '匹配状态': '已匹配' if matched else '未匹配'
        }
        
        results.append(result)
    
    print(f"系统1处理完成，生成 {len(results)} 条记录")
    
    # ========== 处理系统2数据 ==========
    print(f"\n开始处理系统2数据: {len(system2_df)} 条记录")
    
    for idx, row in system2_df.iterrows():
        # 提取匹配字段
        beizhu = str(row.get('备注', '')).strip()
        match_key = extract_transaction_id(beizhu)
        
        # 如果匹配字段为空，直接标记为未匹配
        if not match_key:
            result = {
                '原订单下单日期': row.get('下单日期', ''),
                '原订单号': row.get('订单主号', ''),
                '店铺名称': row.get('店铺名称', ''),
                '文件名称': row.get('文件名', ''),
                '设计师': row.get('设计员', ''),
                '客服': '',  # 系统2无此字段
                '成本': row.get('厂家成本', ''),
                '利润': row.get('销售利润', ''),
                '付款客户': row.get('昵称与客户', ''),
                '交易订单号': '',
                '付款日期': '',
                '付款来源': '',
                '匹配状态': '未匹配'
            }
            results.append(result)
            continue
        
        # 在微信数据中查找匹配
        matched = False
        payment_info = None
        
        if not wechat_df.empty:
            wechat_match = wechat_df[wechat_df['资金流水单号'].astype(str).str.strip() == match_key]
            if not wechat_match.empty:
                matched = True
                payment_row = wechat_match.iloc[0]
                payment_info = {
                    '交易订单号': payment_row.get('资金流水单号', ''),
                    '付款日期': payment_row.get('记账时间', ''),
                    '付款来源': '微信'
                }
        
        # 在支付宝数据中查找匹配
        if not matched and not alipay_df.empty:
            alipay_match = alipay_df[alipay_df['业务流水号'].astype(str).str.strip() == match_key]
            if not alipay_match.empty:
                matched = True
                payment_row = alipay_match.iloc[0]
                payment_info = {
                    '交易订单号': payment_row.get('业务流水号', ''),
                    '付款日期': payment_row.get('发生时间', ''),
                    '付款来源': '支付宝'
                }
        
        # 构建结果记录
        result = {
            '原订单下单日期': row.get('下单日期', ''),
            '原订单号': row.get('订单主号', ''),
            '店铺名称': row.get('店铺名称', ''),
            '文件名称': row.get('文件名', ''),
            '设计师': row.get('设计员', ''),
            '客服': '',  # 系统2无此字段
            '成本': row.get('厂家成本', ''),
            '利润': row.get('销售利润', ''),
            '付款客户': row.get('昵称与客户', ''),
            '交易订单号': payment_info['交易订单号'] if matched else '',
            '付款日期': payment_info['付款日期'] if matched else '',
            '付款来源': payment_info['付款来源'] if matched else '',
            '匹配状态': '已匹配' if matched else '未匹配'
        }
        
        results.append(result)
    
    print(f"系统2处理完成，生成 {len(results)} 条记录")
    
    # 转换为DataFrame
    result_df = pd.DataFrame(results)
    
    # 统计信息
    total = len(result_df)
    matched = len(result_df[result_df['匹配状态'] == '已匹配'])
    unmatched = len(result_df[result_df['匹配状态'] == '未匹配'])
    match_rate = (matched / total * 100) if total > 0 else 0
    
    print(f"\n对账完成:")
    print(f"  总记录数: {total}")
    print(f"  已匹配: {matched} ({match_rate:.2f}%)")
    print(f"  未匹配: {unmatched}")
    
    return result_df


def calculate_profit_system1(row):
    """
    计算系统1的利润
    利润 = 实际销售价 - 建议销售价
    """
    try:
        actual = float(row.get('实际销售价', 0) or 0)
        suggest = float(row.get('建议销售价', 0) or 0)
        return actual - suggest
    except (ValueError, TypeError):
        return 0


def extract_transaction_id(value):
    """从备注文本中提取交易流水号"""
    if value is None:
        return ''

    text = str(value).strip()
    if not text or text.lower() == 'nan':
        return ''

    # 优先匹配“流水-xxxxxxxx”格式
    match = re.search(r'流水[-—:：\s]*([0-9]{5,})', text)
    if match:
        return match.group(1)

    # 退化为匹配连续数字
    digits = re.search(r'([0-9]{10,})', text)
    if digits:
        return digits.group(1)

    return text


def export_to_excel(result_df, output_path):
    """
    导出对账结果到Excel
    
    参数:
        result_df: 对账结果 DataFrame
        output_path: 输出文件路径
    """
    try:
        # 确保输出目录存在
        import os
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 导出Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 全部数据
            result_df.to_excel(writer, sheet_name='对账结果', index=False)
            
            # 已匹配数据
            matched_df = result_df[result_df['匹配状态'] == '已匹配']
            if not matched_df.empty:
                matched_df.to_excel(writer, sheet_name='已匹配', index=False)
            
            # 未匹配数据
            unmatched_df = result_df[result_df['匹配状态'] == '未匹配']
            if not unmatched_df.empty:
                unmatched_df.to_excel(writer, sheet_name='未匹配', index=False)
            
            # 统计信息
            total = len(result_df)
            matched = len(matched_df)
            unmatched = len(unmatched_df)
            match_rate = (matched / total * 100) if total > 0 else 0
            
            stats_df = pd.DataFrame({
                '统计项': ['总记录数', '已匹配', '未匹配', '匹配率'],
                '数值': [total, matched, unmatched, f'{match_rate:.2f}%']
            })
            stats_df.to_excel(writer, sheet_name='统计信息', index=False)
        
        print(f"\n对账结果已导出: {output_path}")
        return True
        
    except Exception as e:
        print(f"导出Excel失败: {str(e)}")
        return False


def get_reconciliation_summary(result_df):
    """
    获取对账结果统计摘要
    
    返回:
        dict: 统计信息字典
    """
    total = len(result_df)
    matched = len(result_df[result_df['匹配状态'] == '已匹配'])
    unmatched = len(result_df[result_df['匹配状态'] == '未匹配'])
    match_rate = (matched / total * 100) if total > 0 else 0
    
    return {
        'total_records': total,
        'matched_records': matched,
        'unmatched_records': unmatched,
        'match_rate': round(match_rate, 2)
    }

