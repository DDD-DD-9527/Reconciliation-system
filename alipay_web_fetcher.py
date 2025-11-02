#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
支付宝API集成模块 - 用于Flask应用
基于test_alipay.py的正确实现
"""

import requests
import json
import time
import hashlib
import base64
import uuid
import os
import zipfile
from datetime import datetime, timedelta, timezone
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
import sqlite3
import pandas as pd

# 配置参数（从test_alipay.py获取）
APP_ID = "2021006100653683"
PRIVATE_KEY = """MIIEvAIBADANBgkqhkiG9w0BAQEFAASCBKYwggSiAgEAAoIBAQCA1FVNEhq+viLL/lrmbrKEcaScQJIJp+sM784B6Av6nDWvhkqIoSfUE3ECZZyKssH01040cysf9Ms6VZLfo0h4Md12KScwFUKtL9OwkarbOl6cDpu5LbgaqylxO7/D/O2f+1f2GQpfGdy+fdsS6hppnX1BHveWQqAOrvm3hEb+GbZk/htD8NeFpsQGuzh40coF6IpTxnwZjkbl0m23T05A/g1CZvEIkZNLdYsXQGRjdvbdN9xwR1/Ac0/NWdMYGfXsdOl2y1JYX2Bzo+6ROV7sAeEvlzURckpWrFF70rfgW6HmehikSzj3csA5+HJhIFH93Y7UYCM6u55JwkcZZa43AgMBAAECggEAG7qYKaCN9SRDpRi4RATrk6pKPf9/72gfJYewFaT2fxiETaVgAYx+YB1XI6bvTMMxEBwPjyaCz7wGyiWFGXGxtX02J6qv7p+E3HYA4G5aEhm8J2bVicQXblYM83xiyDJ2iwq0Yhn9q36LjszUDHwq9zSYsx2RONxaSw7KXP+xsBtWahWjSaXGJ/+WPLoxM/mHuMLeN7uGuCH1YVX66nGdHhIQEJ55wBcgK6aQvjaj/qPkCqVWoWzQmvGdYZmZYJdfphnL1t2hVYUrhDgLElBOPhikjgrPS4LgT1OzNSEyf3aSetbOLPuX8wC044WUmd6AYf1w9MktmThs5B7IRLcdAQKBgQC++6NBNPEl3rNfkswt4TASb5DZhKlRO0C0VUhz63jOXAqE5BTaFlDTP717iD4eh1nJDZlmZLHt23EjixUyUkc+X3D8VDwSWDEg4mW9Tn2OAKWbyRg/gFYUnHCl2tfY70igv9kE7IE7K5PFBMdQpMqnI7rdqmRP/4RvLuB1GboIwQKBgQCsr/Nq97ah508up9SCg2a0ULcGKvLyQHkZ2tmIiwnwmd5VQBywzCAmrbKJWx2sTUn042AnKKrb/nLLnX/91XQNE0ASJUFRSxZ0iQL4H5LTvkOT3HixJFN+K/yKeZc+UTRcs55Dhj+TU9zOMiJt7qh0lGm1FHUVysSqijWx2Vo89wKBgHTe9ruLk1qyWqBM7AfTeyB9B24lAZxFH0Z7vfe6DFZz+rfx/1SqPVHY+rJi4Gi8OVSQruP7EOtW03iFvzXpJdHkg/bV8WDkeUP/Z3UeWDUS7kVUHTOW7JZ2WXUVY+tMGuzMGhkqRbcY5re1Qed2wNDhS5QklnhiDAAh9peSY8bBAoGAW+ZDV5C+e8j6ZazhNhexx5IQ5NJkejF/gRfrnnPH9WgdXycAXcIz9gGIOvrnfrOfARkkKZLF4s+1zdBitfYrjW3KMh3rddTM/XWQw/UhkVf25LB29maLnGDSQ+tTZtGWWSMpvWurV79Qidc6ZWCV+3ykCL77VH6VTODClIRENp8CgYANvtchl/sUMvai6izvPEpRHbePVsA5vK2JsrcL7N3DRK71gFp0XedDz4RATqIEA+S5h4NqpFQY+4m94cXauKLyED4HHYRVuqQMBYXQCbWyL4aH4cNk0WSdE7cGL7L6eG2k8RdSObTivwVyffapEp4MedpkPWdQQ2bKfOuZxvG85w=="""
GATEWAY_URL = "https://openapi.alipay.com/gateway.do"

def load_private_key_from_string(private_key_str):
    """从字符串加载私钥用于签名"""
    try:
        if not private_key_str.startswith("-----BEGIN"):
            private_key_str = f"-----BEGIN RSA PRIVATE KEY-----\n{private_key_str}\n-----END RSA PRIVATE KEY-----"
        
        private_key = serialization.load_pem_private_key(
            private_key_str.encode("utf-8"),
            password=None,
            backend=default_backend()
        )
        return private_key
    except Exception as e:
        print(f"❌ 加载私钥失败: {str(e)}")
        # 尝试PKCS#8格式
        try:
            if not private_key_str.startswith("-----BEGIN"):
                private_key_str = f"-----BEGIN PRIVATE KEY-----\n{private_key_str}\n-----END PRIVATE KEY-----"
            
            private_key = serialization.load_pem_private_key(
                private_key_str.encode("utf-8"),
                password=None,
                backend=default_backend()
            )
            return private_key
        except Exception as e2:
            print(f"❌ PKCS#8格式也失败: {str(e2)}")
            return None

def create_alipay_sign(private_key, params):
    """生成支付宝签名"""
    sorted_params = sorted([(k, v) for k, v in params.items() if k != 'sign' and v])
    sign_parts = []
    for k, v in sorted_params:
        sign_parts.append(f"{k}={v}")
    sign_str = "&".join(sign_parts)
    
    signature = private_key.sign(
        sign_str.encode("utf-8"),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode("utf-8")

def load_auth_token():
    """加载授权令牌"""
    try:
        if os.path.exists('alipay_auth_token.json'):
            with open('alipay_auth_token.json', 'r', encoding='utf-8') as f:
                auth_info = json.load(f)
                return auth_info.get('app_auth_token')
        return None
    except Exception as e:
        print(f"⚠️ 加载授权令牌失败: {str(e)}")
        return None

def get_alipay_bill(bill_date, private_key):
    """拉取支付宝单天交易账单"""
    try:
        auth_token = load_auth_token()
        
        params = {
            "app_id": APP_ID,
            "method": "alipay.data.dataservice.bill.downloadurl.query",
            "charset": "utf-8",
            "sign_type": "RSA2",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "version": "1.0",
            "biz_content": json.dumps({
                "bill_type": "signcustomer",
                "bill_date": bill_date
            })
        }
        
        if auth_token:
            params["app_auth_token"] = auth_token
        
        sign = create_alipay_sign(private_key, params)
        params["sign"] = sign
        
        charset = params.pop('charset', 'utf-8')
        url_with_charset = f"{GATEWAY_URL}?charset={charset}"
        
        response = requests.post(url_with_charset, data=params, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if "alipay_data_dataservice_bill_downloadurl_query_response" in result:
                response_data = result["alipay_data_dataservice_bill_downloadurl_query_response"]
                if response_data.get("code") == "10000":
                    download_url = response_data.get("bill_download_url")
                    if download_url:
                        return download_url
                    else:
                        return None, "未获取到下载地址"
                else:
                    return None, f"接口返回错误: {response_data.get('msg', '未知错误')}"
            else:
                return None, f"响应格式异常: {result}"
        else:
            return None, f"请求失败: {response.text}"
            
    except Exception as e:
        return None, f"请求异常: {str(e)}"

def download_and_parse_bill(download_url, target_date_str=None):
    """下载并解析账单
    
    Args:
        download_url: 账单下载URL
        target_date_str: 目标日期（格式：YYYY-MM-DD），用于筛选对应日期的数据
    """
    try:
        print(f"  🌐 正在下载文件: {download_url[:50]}...")
        response = requests.get(download_url, timeout=60)
        print(f"  ✅ 下载完成，文件大小: {len(response.content)} 字节")
        
        # 检查是否是ZIP文件（大多数情况下都是ZIP）
        is_zip = (download_url.endswith('.zip') or 
                  'application/zip' in response.headers.get('content-type', '') or
                  response.content[:2] == b'PK')  # ZIP文件签名
        
        if is_zip:
            print(f"  📦 检测到ZIP文件，正在解压...")
            # 处理ZIP文件
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
                tmp_file.write(response.content)
                tmp_path = tmp_file.name
            
            transactions = []
            try:
                with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                    file_list = zip_ref.namelist()
                    print(f"  📂 ZIP包含 {len(file_list)} 个文件: {file_list}")
                    
                    for file_name in file_list:
                        print(f"    📄 处理文件: {file_name}")
                        
                        # 跳过汇总文件（通常文件名包含"汇总"或"总计"）
                        if '汇总' in file_name or '总计' in file_name or '(汇总)' in file_name:
                            print(f"    ⏭️  跳过汇总文件: {file_name}")
                            continue
                        
                        content = zip_ref.read(file_name)
                        
                        # 尝试解码（优先UTF-8，失败则GBK）
                        try:
                            decoded_content = content.decode('utf-8')
                        except UnicodeDecodeError:
                            try:
                                decoded_content = content.decode('gbk')
                            except:
                                decoded_content = content.decode('gbk', errors='ignore')
                                print(f"    ⚠️  使用GBK解码（可能有字符丢失）")
                        
                        # 解析CSV内容，传入目标日期用于筛选
                        file_transactions = parse_csv_content(decoded_content, target_date_str)
                        print(f"    ✅ 从 {file_name} 解析出 {len(file_transactions)} 条交易")
                        transactions.extend(file_transactions)
                
                os.remove(tmp_path)
                print(f"  ✅ ZIP解压完成，共解析 {len(transactions)} 条交易记录")
                return True, transactions
            except zipfile.BadZipFile:
                os.remove(tmp_path)
                return False, "文件不是有效的ZIP格式"
            except Exception as e:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                raise e
        else:
            print(f"  📄 检测到CSV文件，直接解析...")
            # 直接处理CSV内容
            try:
                content = response.text
            except:
                content = response.content.decode('gbk')
            
            transactions = parse_csv_content(content, target_date_str)
            print(f"  ✅ CSV解析完成，共 {len(transactions)} 条交易记录")
            return True, transactions
            
    except Exception as e:
        return False, f"下载失败: {str(e)}"

def parse_csv_content(content, target_date_str=None):
    """解析CSV内容为交易列表
    
    Args:
        content: CSV文件内容
        target_date_str: 目标日期（格式：YYYY-MM-DD），用于筛选对应日期的数据
    """
    transactions = []
    lines = content.strip().split('\n')
    
    if len(lines) < 2:
        return transactions
    
    # 查找表头行（包含关键字段的行）
    header_line_idx = -1
    header_line = None
    
    for i, line in enumerate(lines):
        line_clean = line.strip()
        if line_clean.startswith('\ufeff'):
            line_clean = line_clean[1:]
        
        # 检查是否包含表头关键词
        if '业务流水号' in line_clean or '账务流水号' in line_clean or '商户订单号' in line_clean:
            header_line_idx = i
            header_line = line_clean
            break
    
    if header_line_idx == -1:
        print(f"  ⚠️  警告: 未找到表头行，尝试使用第一行")
        header_line_idx = 0
        header_line = lines[0].strip()
        if header_line.startswith('\ufeff'):
            header_line = header_line[1:]
    
    # 解析表头
    headers = [h.strip().strip('"') for h in header_line.split(',')]
    
    # 检查是否是汇总文件（只有一个字段且包含"汇总"或"查询"）
    if len(headers) == 1 and ('汇总' in headers[0] or '查询' in headers[0] or headers[0].startswith('#')):
        print(f"  ⏭️  跳过汇总文件（表头: {headers[0]}），只处理明细文件")
        return []
    
    print(f"  📋 找到表头: {len(headers)} 个字段")
    print(f"  📋 表头字段: {headers[:5]}...")  # 只打印前5个字段
    
    # 解析数据行（从表头下一行开始）
    for line in lines[header_line_idx + 1:]:
        line = line.strip()
        if not line:
            continue
        
        # 跳过可能是分隔线或元数据的行
        if (line.startswith('---') or line.startswith('===') or 
            '汇总' in line or line.startswith('#') or 
            '支付宝账务汇总' in line or '总计' in line):
            continue
        
        # 解析数据
        # 使用引号安全的CSV解析
        values = []
        current_value = ''
        in_quotes = False
        
        for char in line:
            if char == '"':
                in_quotes = not in_quotes
            elif char == ',' and not in_quotes:
                values.append(current_value.strip())
                current_value = ''
            else:
                current_value += char
        
        # 添加最后一个值
        if current_value or line.endswith(','):
            values.append(current_value.strip())
        
        # 确保值的数量与表头匹配
        if len(values) >= len(headers):
            transaction = dict(zip(headers, values[:len(headers)]))
            
            # 如果有目标日期，检查发生时间是否匹配
            # 注意：如果记录没有发生时间字段（如汇总文件），则不进行筛选，直接保留
            should_include = True
            if target_date_str:
                occur_time = transaction.get('发生时间', '') or transaction.get('记账时间', '')
                if occur_time and str(occur_time).strip():
                    # 提取日期部分（格式可能是 '2025-10-22 15:46:09' 或 '2025-10-22'）
                    occur_date = str(occur_time).split(' ')[0] if ' ' in str(occur_time) else str(occur_time)
                    # 转换日期格式（可能是 2025/10/22 或其他格式）
                    try:
                        if '/' in occur_date:
                            from datetime import datetime as dt
                            parsed_date = dt.strptime(occur_date, '%Y/%m/%d')
                            occur_date = parsed_date.strftime('%Y-%m-%d')
                        elif len(occur_date) == 8 and occur_date.isdigit():  # YYYYMMDD格式
                            occur_date = f"{occur_date[:4]}-{occur_date[4:6]}-{occur_date[6:8]}"
                    except:
                        pass  # 如果转换失败，使用原始值
                    
                    # 如果日期不匹配，跳过这条记录
                    if occur_date != target_date_str:
                        should_include = False
            
            if should_include:
                transactions.append(transaction)
    
    return transactions

def save_to_database(transactions, date_str, database_path='reconciliation.db'):
    """保存交易数据到数据库"""
    conn = None
    try:
        # 添加超时和检查锁定
        conn = sqlite3.connect(database_path, timeout=10.0)
        cursor = conn.cursor()
        
        # 清空当天的数据
        cursor.execute("DELETE FROM alipay_bills WHERE payment_date = ?", (date_str,))
        
        # 插入新数据
        saved_count = 0
        skipped_count = 0
        no_amount_count = 0
        
        print(f"  📝 准备保存 {len(transactions)} 条交易记录...")
        
        # 打印第一条记录的所有字段，用于调试
        if transactions and len(transactions) > 0:
            print(f"  🔍 调试信息 - 第一条记录的字段: {list(transactions[0].keys())[:8]}...")
            print(f"  🔍 调试信息 - 第一条记录示例: {dict(list(transactions[0].items())[:5])}")
        
        for idx, transaction in enumerate(transactions):
            # 提取字段（尝试多种可能的字段名）
            transaction_id = (transaction.get('业务流水号', '') or 
                            transaction.get('账务流水号', '') or 
                            transaction.get('交易流水号', ''))
            merchant_order_id = (transaction.get('商户订单号', '') or 
                                transaction.get('订单号', ''))
            amount_str = (transaction.get('收入金额（+元）', '') or 
                         transaction.get('收入金额', '') or
                         transaction.get('金额', '') or
                         transaction.get('收入金额(+元)', ''))
            remark = transaction.get('备注', '') or transaction.get('备注信息', '')
            
            # 处理金额（去除可能的引号和其他字符）
            amount = 0
            try:
                amount_str_clean = str(amount_str).strip().strip('"').strip("'").strip()
                if amount_str_clean and amount_str_clean != '' and amount_str_clean != '0':
                    # 尝试直接转换
                    amount = float(amount_str_clean)
                else:
                    skipped_count += 1
                    if idx < 3:  # 只打印前3条记录作为示例
                        print(f"    ⚠️  记录 {idx+1}: 金额为空或为0 (原始值: '{amount_str}')，跳过")
                    continue
            except (ValueError, TypeError) as e:
                skipped_count += 1
                if idx < 3:  # 只打印前3条记录作为示例
                    print(f"    ⚠️  记录 {idx+1}: 金额解析失败 '{amount_str}' -> {str(e)}")
                continue
            
            # 只保存收入金额大于0的记录
            if amount > 0:
                # 直接将原始字段存储到数据库列
                # 获取表的列名
                cursor.execute("PRAGMA table_info(alipay_bills)")
                table_columns = [col[1] for col in cursor.fetchall()]
                
                # 构建插入记录，只包含表中存在的字段
                insert_record = {}
                for key, value in transaction.items():
                    if key in table_columns:
                        if value is None:
                            insert_record[key] = ''
                        elif isinstance(value, (int, float)):
                            insert_record[key] = value
                        else:
                            insert_record[key] = str(value)
                
                # 添加系统字段
                insert_record['payment_date'] = date_str
                insert_record['payment_source'] = '支付宝'
                insert_record['match_status'] = '未匹配'
                # 添加fetch_time（北京时间）
                beijing_tz = timezone(timedelta(hours=8))
                insert_record['fetch_time'] = datetime.now(beijing_tz).strftime('%Y-%m-%d %H:%M:%S')
                
                # 处理列名，如果包含特殊字符需要用引号括起来
                quoted_columns = []
                for col in insert_record.keys():
                    if ' ' in col or '(' in col or '（' in col or '&' in col or '-' in col:
                        quoted_columns.append(f'"{col}"')
                    else:
                        quoted_columns.append(col)
                
                columns = ', '.join(quoted_columns)
                placeholders = ', '.join(['?' for _ in insert_record])
                query = f"INSERT INTO alipay_bills ({columns}) VALUES ({placeholders})"
                cursor.execute(query, list(insert_record.values()))
                saved_count += 1
        
        conn.commit()
        
        if skipped_count > 0:
            print(f"  ⚠️  跳过 {skipped_count} 条无效金额记录")
        
        return True, f"成功保存 {saved_count} 条记录"
        
    except sqlite3.OperationalError as e:
        if 'locked' in str(e).lower():
            # 数据库被锁定，等待后重试
            print(f"  ⚠️  数据库被锁定，等待0.5秒后重试...")
            import time
            time.sleep(0.5)
            # 关闭当前连接
            if conn:
                try:
                    conn.close()
                except:
                    pass
            # 递归重试一次
            return save_to_database(transactions, date_str, database_path)
        else:
            error_msg = f"保存失败: {str(e)}"
            print(f"  ❌ {error_msg}")
            return False, error_msg
    except Exception as e:
        error_msg = f"保存失败: {str(e)}"
        print(f"  ❌ {error_msg}")
        return False, error_msg
    finally:
        # 确保连接关闭
        if conn:
            try:
                conn.close()
            except:
                pass

def fetch_alipay_data_for_web(start_date=None, end_date=None):
    """为Web应用提供的支付宝数据拉取接口"""
    if start_date is None:
        # 默认拉取昨天的数据
        start_date = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if end_date is None:
        end_date = start_date
    
    # 加载私钥
    print("🔑 正在加载私钥...")
    private_key = load_private_key_from_string(PRIVATE_KEY)
    if not private_key:
        print("❌ 私钥加载失败")
        return False, "私钥加载失败，请检查私钥配置"
    print("✅ 私钥加载成功")
    
    # 计算总天数
    total_days = (end_date - start_date).days + 1
    print(f"📊 准备拉取 {total_days} 天的数据")
    
    success_count = 0
    total_count = 0
    all_messages = []
    
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        total_count += 1
        
        print(f"\n[{total_count}/{total_days}] 🔄 正在处理 {date_str}...")
        
        # 获取账单下载链接
        print(f"  📡 请求支付宝API获取账单...")
        result = get_alipay_bill(date_str, private_key)
        
        if isinstance(result, tuple):
            # 返回的是错误信息
            error_msg = f"❌ {date_str}: {result[1]}"
            print(f"  {error_msg}")
            all_messages.append(error_msg)
        elif result:
            # 下载并解析账单
            print(f"  ⬇️ 正在下载账单文件...")
            success, transactions_data = download_and_parse_bill(result, target_date_str=date_str)
            if success:
                print(f"  📦 账单解析成功，共 {len(transactions_data)} 条交易")
                # 保存到数据库
                print(f"  💾 正在保存到数据库...")
                success, message = save_to_database(transactions_data, date_str)
                if success:
                    success_count += 1
                    success_msg = f"✅ {date_str}: {message}"
                    print(f"  {success_msg}")
                    all_messages.append(success_msg)
                else:
                    error_msg = f"❌ {date_str}: {message}"
                    print(f"  {error_msg}")
                    all_messages.append(error_msg)
            else:
                error_msg = f"❌ {date_str}: 解析失败 - {transactions_data}"
                print(f"  {error_msg}")
                all_messages.append(error_msg)
        else:
            error_msg = f"❌ {date_str}: 未获取到下载链接"
            print(f"  {error_msg}")
            all_messages.append(error_msg)
        
        current_date += timedelta(days=1)
        
        # 避免请求过于频繁
        if current_date <= end_date:
            print(f"  ⏳ 等待1秒后继续...")
            time.sleep(1)
    
    print(f"\n{'='*50}")
    print(f"📊 拉取完成统计:")
    print(f"  ✅ 成功: {success_count}/{total_count} 天")
    print(f"  ❌ 失败: {total_count - success_count}/{total_count} 天")
    print(f"{'='*50}\n")
    
    if success_count > 0:
        return True, f"成功拉取 {success_count}/{total_count} 天的数据\n" + "\n".join(all_messages)
    else:
        return False, "没有成功拉取任何数据\n" + "\n".join(all_messages)

if __name__ == "__main__":
    # 测试拉取
    success, message = fetch_alipay_data_for_web()
    print(f"结果: {success}")
    print(f"消息:\n{message}")
