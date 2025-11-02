#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账系统
"""

import pandas as pd
import os
from datetime import datetime
from simple_alipay_parser import parse_alipay_bills

class ReconciliationSystem:
    """对账系统"""
    
    def __init__(self):
        import time
        # 时间戳
        timestamp = int(time.time())
        self.output_dir = f"reconciliation_output_{timestamp}"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def load_system1_data(self, file_path="mock_data/system1_orders.xlsx"):
        """加载系统1数据"""
        print("📊 加载系统1数据...")
        try:
            df = pd.read_excel(file_path)
            print(f"✅ 系统1数据加载完成: {len(df)} 条记录")
            return df
        except Exception as e:
            print(f"❌ 系统1数据加载失败: {str(e)}")
            return pd.DataFrame()
    
    def load_system2_data(self, file_path="mock_data/system2_orders.xlsx"):
        """加载系统2数据"""
        print("📊 加载系统2数据...")
        try:
            df = pd.read_excel(file_path)
            print(f"✅ 系统2数据加载完成: {len(df)} 条记录")
            return df
        except Exception as e:
            print(f"❌ 系统2数据加载失败: {str(e)}")
            return pd.DataFrame()
    
    def process_system1_data(self, df):
        """处理系统1数据，转换为统一格式"""
        print("🔄 处理系统1数据...")
        
        if df.empty:
            return pd.DataFrame()
        
        # 计算利润
        df['利润'] = (df['实际销售价'] - df['建议销售价']).round(2)
        
        # 转换为统一格式（使用淘宝单号）
        result_df = pd.DataFrame({
            '原订单下单日期': df['日期'],
            '原订单号': df['销售单号'],
            '店铺名称': df['店铺'],
            '文件名称': 'system1_orders',
            '设计师': df['设计师'],
            '客服': df['客服'],
            '成本': df['建议销售价'],
            '利润': df['利润'],
            '交易订单号': df['淘宝单号'] if '淘宝单号' in df.columns else df.get('交易单号', ''),
            '付款日期': '',  # 待匹配后填充
            '付款来源': '',  # 待匹配后填充
            '匹配状态': '未匹配'  # 初始状态
        })
        
        print(f"✅ 系统1数据处理完成: {len(result_df)} 条记录")
        return result_df
    
    def process_system2_data(self, df):
        """处理系统2数据，转换为统一格式"""
        print("🔄 处理系统2数据...")
        
        if df.empty:
            return pd.DataFrame()
        
        # 转换为统一格式
        result_df = pd.DataFrame({
            '原订单下单日期': df['下单日期'],
            '原订单号': df['订单主号'],
            '店铺名称': df['店铺名称'],
            '文件名称': 'system2_orders',
            '设计师': df['设计员'],
            '客服': '',  # 系统2没有客服字段
            '成本': df['厂家成本'],
            '利润': df['销售利润'],
            '交易订单号': '',  # 系统2没有交易单号，需要匹配
            '付款日期': '',  # 待匹配后填充
            '付款来源': '',  # 待匹配后填充
            '匹配状态': '未匹配'  # 初始状态
        })
        
        print(f"✅ 系统2数据处理完成: {len(result_df)} 条记录")
        return result_df
    
    def process_alipay_data(self, df):
        """处理支付宝数据，转换为统一格式"""
        print("🔄 处理支付宝数据...")
        
        if df.empty:
            return pd.DataFrame()
        
        # 转换为统一格式
        result_df = pd.DataFrame({
            '原订单下单日期': '',  # 支付宝没有订单日期
            '原订单号': '',  # 支付宝没有订单号
            '店铺名称': '',  # 支付宝没有店铺信息
            '文件名称': 'alipay_bills',  # 支付宝账单文件
            '设计师': '',  # 支付宝没有设计师信息
            '客服': '',  # 支付宝没有客服信息
            '成本': 0,  # 支付宝没有成本信息
            '利润': 0,  # 支付宝没有利润信息
            '交易订单号': df['业务流水号'],
            '付款日期': pd.to_datetime(df['发生时间']).dt.strftime('%Y-%m-%d'),
            '付款来源': '支付宝',
            '匹配状态': '未匹配',  # 初始状态
            '收入金额': df['收入金额（+元）'],
            '商户订单号': df['商户订单号']
        })
        
        print(f"✅ 支付宝数据处理完成: {len(result_df)} 条记录")
        return result_df
    
    def match_data(self, system1_df, system2_df, alipay_df):
        """执行数据匹配（确保系统1和系统2互斥）"""
        print("🔍 开始数据匹配...")
        
        # 创建匹配结果列表
        all_matched_data = []
        used_alipay_ids = set()  # 记录已使用的支付宝交易ID
        
        # 1. 匹配系统1数据与支付宝数据
        print("\n📋 匹配系统1与支付宝数据...")
        for idx, row in system1_df.iterrows():
            matched = False
            
            # 通过交易订单号匹配
            if row['交易订单号']:
                alipay_match = alipay_df[alipay_df['商户订单号'] == row['交易订单号']]
                if not alipay_match.empty:
                    # 找到匹配的支付宝记录
                    alipay_row = alipay_match.iloc[0]
                    alipay_id = alipay_row['交易订单号']
                    
                    # 检查是否已被使用
                    if alipay_id not in used_alipay_ids:
                        row['付款日期'] = alipay_row['付款日期']
                        row['付款来源'] = alipay_row['付款来源']
                        row['匹配状态'] = '已匹配'
                        used_alipay_ids.add(alipay_id)
                        matched = True
                        print(f"✅ 匹配成功: {row['原订单号']} -> {alipay_id}")
                    else:
                        print(f"⚠️ 支付宝交易 {alipay_id} 已被系统1使用，跳过系统1重复匹配")
            
            all_matched_data.append(row)
        
        # 2. 匹配系统2数据与支付宝数据（排除已被系统1使用的）
        print("\n📋 匹配系统2与支付宝数据...")
        for idx, row in system2_df.iterrows():
            matched = False
            
            # 系统2没有交易单号，尝试通过金额匹配
            if not matched and row['成本'] > 0:
                # 通过金额匹配（允许小误差），排除已使用的支付宝交易
                amount = row['成本'] + row['利润']
                available_alipay = alipay_df[~alipay_df['交易订单号'].isin(used_alipay_ids)]
                
                alipay_match = available_alipay[
                    (available_alipay['收入金额'] >= amount - 0.01) & 
                    (available_alipay['收入金额'] <= amount + 0.01)
                ]
                
                if not alipay_match.empty:
                    # 选择最接近的金额
                    alipay_match = alipay_match.iloc[0]
                    alipay_id = alipay_match['交易订单号']
                    row['交易订单号'] = alipay_id
                    row['付款日期'] = alipay_match['付款日期']
                    row['付款来源'] = alipay_match['付款来源']
                    row['匹配状态'] = '已匹配'
                    used_alipay_ids.add(alipay_id)
                    matched = True
                    print(f"✅ 匹配成功: {row['原订单号']} -> {alipay_id} (金额: {amount})")
            
            all_matched_data.append(row)
        
        # 3. 添加未匹配的支付宝数据
        print("\n📋 添加未匹配的支付宝数据...")
        for idx, row in alipay_df.iterrows():
            alipay_id = row['交易订单号']
            if alipay_id not in used_alipay_ids:
                # 创建未匹配的支付宝记录
                unmatched_row = pd.Series({
                    '原订单下单日期': '',
                    '原订单号': '',
                    '店铺名称': '',
                    '文件名称': 'alipay_bills',
                    '设计师': '',
                    '客服': '',
                    '成本': 0,
                    '利润': 0,
                    '交易订单号': alipay_id,
                    '付款日期': row['付款日期'],
                    '付款来源': row['付款来源'],
                    '匹配状态': '未匹配'
                })
                all_matched_data.append(unmatched_row)
                print(f"⚠️ 未匹配的支付宝交易: {alipay_id} (金额: {row['收入金额']})")
        
        # 转换为DataFrame
        result_df = pd.DataFrame(all_matched_data)
        
        # 统计匹配结果
        matched_count = len(result_df[result_df['匹配状态'] == '已匹配'])
        unmatched_count = len(result_df[result_df['匹配状态'] == '未匹配'])
        
        print(f"\n🎯 匹配完成:")
        print(f"   已匹配: {matched_count} 条")
        print(f"   未匹配: {unmatched_count} 条")
        print(f"   总计: {len(result_df)} 条")
        
        # 验证互斥性
        system1_matched = len(result_df[(result_df['文件名称'] == 'system1_orders') & (result_df['匹配状态'] == '已匹配')])
        system2_matched = len(result_df[(result_df['文件名称'] == 'system2_orders') & (result_df['匹配状态'] == '已匹配')])
        print(f"   系统1已匹配: {system1_matched} 条")
        print(f"   系统2已匹配: {system2_matched} 条")
        
        return result_df
    
    def generate_reports(self, matched_df):
        """生成对账报表"""
        print("📊 生成对账报表...")
        
        # 1. 生成系统1对账报表
        system1_data = matched_df[matched_df['文件名称'] == 'system1_orders']
        if not system1_data.empty:
            system1_file = os.path.join(self.output_dir, 'system1_reconciliation.xlsx')
            system1_data.to_excel(system1_file, index=False)
            print(f"✅ 系统1对账报表已生成: {system1_file}")
        
        # 2. 生成系统2对账报表
        system2_data = matched_df[matched_df['文件名称'] == 'system2_orders']
        if not system2_data.empty:
            system2_file = os.path.join(self.output_dir, 'system2_reconciliation.xlsx')
            system2_data.to_excel(system2_file, index=False)
            print(f"✅ 系统2对账报表已生成: {system2_file}")
        
        # 3. 生成支付宝对账报表
        alipay_data = matched_df[matched_df['文件名称'] == 'alipay_bills']
        if not alipay_data.empty:
            alipay_file = os.path.join(self.output_dir, 'alipay_reconciliation.xlsx')
            alipay_data.to_excel(alipay_file, index=False)
            print(f"✅ 支付宝对账报表已生成: {alipay_file}")
        
        # 4. 生成汇总报表（确保字段顺序符合需求）
        summary_file = os.path.join(self.output_dir, 'summary_reconciliation.xlsx')
        
        # 定义字段顺序（根据需求文档）
        column_order = [
            '原订单下单日期',
            '原订单号',
            '店铺名称',
            '文件名称',
            '设计师',
            '客服',
            '成本',
            '利润',
            '交易订单号',
            '付款日期',
            '付款来源',
            '匹配状态'
        ]
        
        # 只保留存在的列，并按顺序排列
        available_columns = [col for col in column_order if col in matched_df.columns]
        # 添加其他未在列表中的列
        other_columns = [col for col in matched_df.columns if col not in available_columns]
        final_columns = available_columns + other_columns
        
        # 重新排列列并保存
        summary_df = matched_df[final_columns]
        summary_df.to_excel(summary_file, index=False)
        print(f"✅ 汇总对账报表已生成: {summary_file}")
        
        # 5. 生成统计报表
        self.generate_statistics_report(matched_df)
        
        return matched_df
    
    def generate_statistics_report(self, matched_df):
        """生成统计报表"""
        print("📈 生成统计报表...")
        
        stats = {
            '总记录数': len(matched_df),
            '已匹配记录数': len(matched_df[matched_df['匹配状态'] == '已匹配']),
            '未匹配记录数': len(matched_df[matched_df['匹配状态'] == '未匹配']),
            '匹配率': f"{len(matched_df[matched_df['匹配状态'] == '已匹配']) / len(matched_df) * 100:.2f}%"
        }
        
        # 按文件名称统计
        file_stats = matched_df['文件名称'].value_counts().to_dict()
        
        # 按匹配状态统计
        status_stats = matched_df['匹配状态'].value_counts().to_dict()
        
        # 按付款来源统计
        payment_stats = matched_df['付款来源'].value_counts().to_dict()
        
        # 创建统计报表
        stats_data = {
            '统计项目': list(stats.keys()),
            '数值': list(stats.values())
        }
        
        stats_df = pd.DataFrame(stats_data)
        
        # 保存统计报表
        stats_file = os.path.join(self.output_dir, 'statistics_report.xlsx')
        with pd.ExcelWriter(stats_file, engine='openpyxl') as writer:
            stats_df.to_excel(writer, sheet_name='总体统计', index=False)
            
            # 文件名称统计
            file_df = pd.DataFrame(list(file_stats.items()), columns=['文件名称', '记录数'])
            file_df.to_excel(writer, sheet_name='文件名称统计', index=False)
            
            # 匹配状态统计
            status_df = pd.DataFrame(list(status_stats.items()), columns=['匹配状态', '记录数'])
            status_df.to_excel(writer, sheet_name='匹配状态统计', index=False)
            
            # 付款来源统计
            payment_df = pd.DataFrame(list(payment_stats.items()), columns=['付款来源', '记录数'])
            payment_df.to_excel(writer, sheet_name='付款来源统计', index=False)
        
        print(f"✅ 统计报表已生成: {stats_file}")
        
        # 打印统计信息
        print("\n📊 统计信息:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        print(f"\n📋 文件名称分布:")
        for file_name, count in file_stats.items():
            print(f"   {file_name}: {count} 条")
        
        print(f"\n📋 匹配状态分布:")
        for status, count in status_stats.items():
            print(f"   {status}: {count} 条")
    
    def run_reconciliation(self):
        """运行完整的对账流程"""
        print("拉取支付宝数据")
        print("解析中")
        print("对账中")
        
        # 1. 加载数据
        system1_df = self.load_system1_data()
        system2_df = self.load_system2_data()
        alipay_df = parse_alipay_bills()
        
        if system1_df.empty and system2_df.empty:
            print("❌ 没有可处理的数据")
            return
        
        # 2. 处理数据
        processed_system1 = self.process_system1_data(system1_df)
        processed_system2 = self.process_system2_data(system2_df)
        processed_alipay = self.process_alipay_data(alipay_df)
        
        # 3. 执行匹配
        matched_df = self.match_data(processed_system1, processed_system2, processed_alipay)
        
        # 4. 生成报表
        self.generate_reports(matched_df)
        
        print(f"输出结果：{self.output_dir} 目录下")
        
        return matched_df

def main():
    """主函数"""
    reconciliation = ReconciliationSystem()
    result_df = reconciliation.run_reconciliation()
    
    if not result_df.empty:
        print("\n📋 对账结果预览:")
        print(result_df[['原订单号', '交易订单号（主键）', '匹配状态', '付款来源', '数据来源']].to_string(index=False))

if __name__ == "__main__":
    main()
