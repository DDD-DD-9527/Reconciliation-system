#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信支付账单API集成模块 - 用于Flask应用
基于test_wechat_fundflow.py的正确实现
"""

import requests
import json
import time
import base64
import uuid
import os
import gzip
import sqlite3
from datetime import datetime, timedelta
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
from urllib.parse import urlparse

# ==================== 配置参数 ====================
MERCHANT_ID = "1729393307"  # 商户号
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"  # 证书序列号
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 私钥文件路径
DATABASE = 'reconciliation.db'

# 定义北京时区
from datetime import timezone
BEIJING_TZ = timezone(timedelta(hours=8))

def get_beijing_time():
    """获取当前北京时间"""
    return datetime.now(BEIJING_TZ)

def get_beijing_time_str():
    """获取当前北京时间字符串"""
    return get_beijing_time().strftime('%Y-%m-%d %H:%M:%S')

# ==================== 工具函数 ====================

def load_private_key(key_path):
    """加载商户私钥"""
    try:
        if not os.path.exists(key_path):
            print(f"  ❌ 错误: 私钥文件不存在: {key_path}")
            return None
            
        with open(key_path, "rb") as f:
            key_data = f.read()
        
        private_key = serialization.load_pem_private_key(
            key_data,
            password=None,
            backend=default_backend()
        )
        return private_key
        
    except Exception as e:
        print(f"  ❌ 错误: 加载私钥失败: {str(e)}")
        return None


def create_signature(private_key, method, url_path, timestamp, nonce_str, body=""):
    """
    生成APIv3签名
    
    签名串格式（每行结尾都有\n，包括最后一行）：
    HTTP请求方法\n
    URL路径（包含Query参数）\n
    请求时间戳\n
    请求随机串\n
    请求报文主体\n
    """
    # 构造签名串
    sign_str = f"{method}\n{url_path}\n{timestamp}\n{nonce_str}\n{body}\n"
    
    # 使用RSA-SHA256进行签名
    signature = private_key.sign(
        sign_str.encode('utf-8'),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    
    # Base64编码
    signature_b64 = base64.b64encode(signature).decode('utf-8')
    
    return signature_b64


def get_authorization_header(private_key, method, url_path, timestamp, nonce_str, body=""):
    """生成Authorization头"""
    signature = create_signature(private_key, method, url_path, timestamp, nonce_str, body)
    
    auth_header = (
        f'WECHATPAY2-SHA256-RSA2048 '
        f'mchid="{MERCHANT_ID}",'
        f'nonce_str="{nonce_str}",'
        f'signature="{signature}",'
        f'timestamp="{timestamp}",'
        f'serial_no="{CERT_SERIAL_NO}"'
    )
    
    return auth_header


def download_bill_file(download_url, private_key):
    """
    下载账单文件（GZIP格式）
    重要：下载账单也需要按照V3接口规则生成签名！
    """
    try:
        print(f"  [下载] 开始下载账单...")
        
        # 从download_url中提取路径（包含query参数）
        parsed = urlparse(download_url)
        url_path = parsed.path
        if parsed.query:
            url_path += f"?{parsed.query}"
        
        # 生成新的时间戳和随机数
        timestamp = str(int(time.time()))
        nonce_str = str(uuid.uuid4()).replace("-", "")
        
        # 生成下载签名
        auth_header = get_authorization_header(
            private_key, "GET", url_path, timestamp, nonce_str
        )
        
        # 发送下载请求（带签名）
        response = requests.get(
            download_url,
            headers={
                "Authorization": auth_header,
                "Accept": "application/json"
            },
            timeout=60
        )
        
        if response.status_code == 200:
            file_size = len(response.content)
            print(f"  [下载] 成功: ({file_size} 字节)")
            return True, response.content
        else:
            print(f"  [下载] 失败，状态码: {response.status_code}")
            if response.text:
                print(f"  [下载] 响应: {response.text}")
            return False, None
            
    except Exception as e:
        print(f"  [下载] 异常: {str(e)}")
        return False, None


def get_fundflow_bill(bill_date, private_key, account_type="BASIC", tar_type="GZIP"):
    """
    申请资金账单
    API: GET /v3/bill/fundflowbill
    
    参数:
        bill_date: 账单日期，格式 YYYY-MM-DD
        account_type: 账户类型 BASIC/OPERATION/FEES
        tar_type: 压缩类型 GZIP 或不填
    """
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    
    # 构造URL路径
    url_path = f"/v3/bill/fundflowbill?bill_date={bill_date}&account_type={account_type}"
    if tar_type:
        url_path += f"&tar_type={tar_type}"
    
    print(f"  [资金账单] 申请账单: {bill_date}")
    
    try:
        # 生成Authorization头
        auth_header = get_authorization_header(
            private_key, "GET", url_path, timestamp, nonce_str
        )
        
        # 发送请求
        full_url = f"https://api.mch.weixin.qq.com{url_path}"
        
        response = requests.get(
            url=full_url,
            headers={
                "Authorization": auth_header,
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0"
            },
            timeout=30
        )
        
        # 解析响应
        if response.status_code == 200:
            result = response.json()
            if "download_url" in result:
                print(f"  [资金账单] 获取下载地址成功")
                return result["download_url"], result.get('hash_value', '')
            else:
                print(f"  [资金账单] 未获取到下载地址")
                return None, None
        else:
            try:
                error_data = response.json()
                error_msg = f"{error_data.get('code', '未知')} - {error_data.get('message', '未知')}"
                print(f"  [资金账单] 失败: {error_msg}")
                return None, error_msg
            except:
                print(f"  [资金账单] 失败: HTTP {response.status_code}")
                return None, f"HTTP {response.status_code}"
            
    except Exception as e:
        print(f"  [资金账单] 异常: {str(e)}")
        return None, str(e)


def clean_wechat_value(value):
    """清理微信账单中的反引号前缀"""
    if isinstance(value, str) and value.startswith('`'):
        return value[1:]
    return value


def parse_wechat_bill(content):
    """
    解析微信账单CSV内容
    微信账单格式特点：
    - 每个值前面都有反引号(`)
    - 最后几行是汇总信息
    """
    transactions = []
    lines = content.strip().split('\n')
    
    if len(lines) < 2:
        return transactions
    
    # 第一行是表头
    header_line = lines[0].strip()
    if header_line.startswith('\ufeff'):
        header_line = header_line[1:]
    
    headers = [clean_wechat_value(h.strip()) for h in header_line.split(',')]
    print(f"  [解析] 找到表头: {headers}")
    
    # 解析数据行（跳过最后的汇总行）
    for i, line in enumerate(lines[1:], start=2):
        line = line.strip()
        if not line:
            continue
        
        # 检查第一个字段是否是汇总标识（避免误判备注中包含这些词的数据行）
        first_field = line.split(',')[0] if ',' in line else line
        first_field_clean = clean_wechat_value(first_field.strip())
        
        # 检查是否是汇总行（第一个字段包含汇总关键词）
        if first_field_clean in ['资金流水总笔数', '总笔数', '收入笔数'] or \
           first_field_clean.startswith('资金流水') or \
           (not first_field_clean and '总笔数' in line):  # 空字段但行中有总笔数
            print(f"  [解析] 跳过汇总行: {line[:50]}...")
            break
        
        try:
            # 分割CSV行
            values = [clean_wechat_value(v.strip()) for v in line.split(',')]
            
            if len(values) != len(headers):
                print(f"  [警告] 第{i}行字段数量不匹配: 期望{len(headers)}个，实际{len(values)}个")
                continue
            
            # 构建记录字典
            record = {}
            for header, value in zip(headers, values):
                # 处理金额字段
                if '金额' in header and value:
                    try:
                        record[header] = float(value)
                    except ValueError:
                        record[header] = value
                else:
                    record[header] = value
            
            transactions.append(record)
            
        except Exception as e:
            print(f"  [警告] 解析第{i}行失败: {str(e)}")
            continue
    
    print(f"  [解析] 成功解析 {len(transactions)} 条交易记录")
    return transactions


def save_to_database(transactions, bill_date):
    """保存微信账单到数据库（带去重）"""
    if not transactions:
        return 0, 0
    
    saved_count = 0
    filtered_count = 0
    
    # 去重关键字段（微信支付业务单号是唯一标识）
    check_fields = ['微信支付业务单号', '资金流水单号']
    
    try:
        conn = sqlite3.connect(DATABASE, timeout=10.0)
        cursor = conn.cursor()
        
        # 获取当前表的所有列
        cursor.execute("PRAGMA table_info(wechat_bills)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        
        # 系统字段（不参与去重）
        system_fields = {'fetch_time', 'file_name'}
        
        for record in transactions:
            # 添加拉取时间和文件标识
            record_copy = record.copy()
            record_copy['fetch_time'] = get_beijing_time_str()
            record_copy['file_name'] = f'fundflow_{bill_date}'
            
            # 动态添加缺失的列
            for field_name in record_copy.keys():
                if field_name not in existing_columns and field_name not in ['ID', 'id']:
                    try:
                        value = record_copy[field_name]
                        if isinstance(value, (int, float)):
                            col_type = 'REAL'
                        else:
                            col_type = 'TEXT'
                        
                        # 列名如果包含特殊字符，需要用引号
                        if ' ' in field_name or '(' in field_name or '（' in field_name:
                            cursor.execute(f'ALTER TABLE wechat_bills ADD COLUMN "{field_name}" {col_type}')
                        else:
                            cursor.execute(f'ALTER TABLE wechat_bills ADD COLUMN {field_name} {col_type}')
                        existing_columns.add(field_name)
                        print(f"  ✅ 自动添加列: {field_name} ({col_type})")
                    except sqlite3.OperationalError as e:
                        if 'duplicate column' not in str(e).lower():
                            print(f"  ⚠️  添加列失败 {field_name}: {str(e)}")
            
            # 只保留表中存在的字段
            filtered_record = {k: v for k, v in record_copy.items() 
                              if k in existing_columns and k not in ['ID', 'id']}
            
            if filtered_record:
                # 去重检查（使用关键字段）
                duplicate_check_dict = {k: v for k, v in filtered_record.items() 
                                       if k in check_fields and k not in system_fields}
                
                is_duplicate = False
                if duplicate_check_dict:
                    conditions = []
                    check_values = []
                    for col, val in duplicate_check_dict.items():
                        if ' ' in col or '(' in col or '（' in col:
                            col_quoted = f'"{col}"'
                        else:
                            col_quoted = col
                        
                        if val is None:
                            conditions.append(f"{col_quoted} IS NULL")
                        else:
                            conditions.append(f"{col_quoted} = ?")
                            check_values.append(val)
                    
                    if conditions:
                        query_check = f"SELECT COUNT(*) FROM wechat_bills WHERE {' AND '.join(conditions)}"
                        cursor.execute(query_check, check_values)
                        count = cursor.fetchone()[0]
                        if count > 0:
                            is_duplicate = True
                            filtered_count += 1
                
                # 如果不是重复记录，则插入
                if not is_duplicate:
                    # 处理列名引号
                    quoted_columns = []
                    values = []
                    for col in filtered_record.keys():
                        if ' ' in col or '(' in col or '（' in col:
                            quoted_columns.append(f'"{col}"')
                        else:
                            quoted_columns.append(col)
                        values.append(filtered_record[col])
                    
                    columns = ', '.join(quoted_columns)
                    placeholders = ', '.join(['?' for _ in filtered_record])
                    query = f"INSERT INTO wechat_bills ({columns}) VALUES ({placeholders})"
                    
                    cursor.execute(query, values)
                    saved_count += 1
        
        conn.commit()
        print(f"  ✅ 数据库保存完成: 新增 {saved_count} 条，过滤重复 {filtered_count} 条")
        return saved_count, filtered_count
        
    except Exception as e:
        print(f"  ❌ 数据库保存失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return 0, 0
    finally:
        if conn:
            conn.close()


def fetch_wechat_bill_for_single_day(bill_date_str, private_key):
    """拉取单天微信账单"""
    try:
        print(f"\n📅 处理日期: {bill_date_str}")
        
        # 1. 申请账单
        download_url, hash_value = get_fundflow_bill(bill_date_str, private_key)
        
        if not download_url:
            return False, f"未获取到{bill_date_str}的下载地址"
        
        # 2. 下载账单文件
        success, content = download_bill_file(download_url, private_key)
        
        if not success or not content:
            return False, f"下载{bill_date_str}账单失败"
        
        # 3. 解压GZIP文件
        try:
            print(f"  [解压] 开始解压GZIP文件...")
            decompressed_content = gzip.decompress(content).decode('utf-8')
            print(f"  [解压] 解压成功，内容长度: {len(decompressed_content)} 字符")
        except Exception as e:
            print(f"  [解压] 解压失败: {str(e)}")
            # 尝试直接解析（可能不是GZIP格式）
            try:
                decompressed_content = content.decode('utf-8')
            except:
                decompressed_content = content.decode('gbk')
        
        # 4. 解析CSV内容
        transactions = parse_wechat_bill(decompressed_content)
        
        if not transactions:
            return False, f"{bill_date_str}无交易记录"
        
        # 5. 保存到数据库
        saved_count, filtered_count = save_to_database(transactions, bill_date_str)
        
        msg = f"{bill_date_str}: 成功{saved_count}条"
        if filtered_count > 0:
            msg += f"，过滤{filtered_count}条"
        
        return True, msg
        
    except Exception as e:
        return False, f"{bill_date_str}处理异常: {str(e)}"


def fetch_wechat_data_for_web(start_date=None, end_date=None):
    """
    Web版本的微信账单拉取接口（用于Flask）
    
    Args:
        start_date: 起始日期 (datetime对象)
        end_date: 结束日期 (datetime对象)
    
    Returns:
        (success: bool, message: str)
    """
    try:
        print("\n" + "="*60)
        print("🚀 开始拉取微信账单数据")
        print("="*60)
        
        # 加载私钥
        private_key = load_private_key(PRIVATE_KEY_PATH)
        if not private_key:
            return False, "❌ 私钥加载失败，请检查私钥配置"
        print("✅ 私钥加载成功")
        
        # 设置默认日期范围
        if start_date is None:
            start_date = datetime(2025, 10, 15)  # 默认从2025-10-15开始
        if end_date is None:
            end_date = datetime.now()
        
        print(f"📅 拉取日期范围: {start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}")
        
        # 生成日期列表
        date_list = []
        current_date = start_date
        while current_date <= end_date:
            date_list.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        print(f"📊 共需拉取 {len(date_list)} 天的数据")
        
        # 逐天拉取
        success_dates = []
        failed_dates = []
        no_data_dates = []
        total_saved = 0
        total_filtered = 0
        
        for i, date_str in enumerate(date_list, 1):
            print(f"\n进度: [{i}/{len(date_list)}]")
            
            try:
                success, msg = fetch_wechat_bill_for_single_day(date_str, private_key)
                
                if success:
                    success_dates.append(date_str)
                    # 提取保存数量
                    if '成功' in msg:
                        parts = msg.split('成功')
                        if len(parts) > 1:
                            try:
                                count_str = parts[1].split('条')[0]
                                total_saved += int(count_str)
                            except:
                                pass
                    if '过滤' in msg:
                        parts = msg.split('过滤')
                        if len(parts) > 1:
                            try:
                                count_str = parts[1].split('条')[0]
                                total_filtered += int(count_str)
                            except:
                                pass
                elif '无交易记录' in msg:
                    no_data_dates.append(date_str)
                else:
                    failed_dates.append(f"{date_str}({msg})")
                
            except Exception as e:
                failed_dates.append(f"{date_str}(异常:{str(e)})")
            
            # 避免请求过快（频率限制3QPS）
            if i < len(date_list):
                time.sleep(0.5)
        
        # 生成汇总消息
        summary_lines = []
        summary_lines.append("="*50)
        summary_lines.append("📊 微信账单拉取完成")
        summary_lines.append("="*50)
        summary_lines.append(f"✅ 成功: {len(success_dates)} 天")
        summary_lines.append(f"📝 新增记录: {total_saved} 条")
        if total_filtered > 0:
            summary_lines.append(f"🔄 过滤重复: {total_filtered} 条")
        if no_data_dates:
            summary_lines.append(f"ℹ️  无数据: {len(no_data_dates)} 天")
        if failed_dates:
            summary_lines.append(f"❌ 失败: {len(failed_dates)} 天")
            summary_lines.append(f"   失败明细: {', '.join(failed_dates[:5])}")  # 只显示前5个
        summary_lines.append("="*50)
        
        summary_message = '\n'.join(summary_lines)
        print("\n" + summary_message)
        
        # 判断整体是否成功
        overall_success = len(success_dates) > 0 or len(no_data_dates) == len(date_list)
        
        return overall_success, summary_message
        
    except Exception as e:
        error_msg = f"❌ 微信账单拉取异常\n\n错误: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        return False, error_msg


if __name__ == "__main__":
    # 测试代码
    print("微信账单拉取模块")
    test_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    success, message = fetch_wechat_data_for_web(
        start_date=datetime.strptime(test_date, "%Y-%m-%d"),
        end_date=datetime.strptime(test_date, "%Y-%m-%d")
    )
    print(f"\n测试结果: {'成功' if success else '失败'}")
    print(message)

