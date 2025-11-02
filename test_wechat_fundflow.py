#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信支付资金账单拉取测试工具
支持测试交易账单和资金账单两种API
"""

import requests
import json
import time
import base64
import uuid
import os
from datetime import datetime, timedelta
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

# ==================== 配置参数 ====================
MERCHANT_ID = "1729393307"  # 商户号
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"  # 证书序列号
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 私钥文件路径
SAVE_DIR = "./wechat_bills"  # 保存目录

# 创建保存目录
os.makedirs(SAVE_DIR, exist_ok=True)

# ==================== 工具函数 ====================

def load_private_key(key_path):
    """加载商户私钥"""
    try:
        if not os.path.exists(key_path):
            print(f"错误: 私钥文件不存在: {key_path}")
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
        print(f"错误: 加载私钥失败: {str(e)}")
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


def download_bill_file(download_url, save_path, private_key):
    """
    下载账单文件
    重要：下载账单也需要按照V3接口规则生成签名！
    """
    try:
        print(f"  [下载] 开始下载账单...")
        
        # 从download_url中提取路径（包含query参数）
        from urllib.parse import urlparse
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
            with open(save_path, "wb") as f:
                f.write(response.content)
            file_size = len(response.content)
            print(f"  [下载] 成功: {save_path} ({file_size} 字节)")
            return True
        else:
            print(f"  [下载] 失败，状态码: {response.status_code}")
            if response.text:
                print(f"  [下载] 响应: {response.text}")
            return False
            
    except Exception as e:
        print(f"  [下载] 异常: {str(e)}")
        return False


# ==================== API调用函数 ====================

def get_trade_bill(bill_date, private_key, bill_type="ALL"):
    """
    申请交易账单
    API: GET /v3/bill/tradebill
    
    参数:
        bill_date: 账单日期，格式 YYYY-MM-DD
        bill_type: 账单类型 ALL/SUCCESS/REFUND
    """
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    url_path = f"/v3/bill/tradebill?bill_date={bill_date}&bill_type={bill_type}"
    
    print(f"\n[交易账单] 申请账单: {bill_date}")
    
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
                print(f"  [交易账单] 获取下载地址成功")
                print(f"  [交易账单] 哈希值: {result.get('hash_value', 'N/A')}")
                return result
            else:
                print(f"  [交易账单] 未获取到下载地址")
                return None
        else:
            try:
                error_data = response.json()
                print(f"  [交易账单] 失败: {error_data.get('code', '未知')} - {error_data.get('message', '未知')}")
            except:
                print(f"  [交易账单] 失败: HTTP {response.status_code}")
            return None
            
    except Exception as e:
        print(f"  [交易账单] 异常: {str(e)}")
        return None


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
    
    print(f"\n[资金账单] 申请账单: {bill_date}")
    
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
                print(f"  [资金账单] 哈希值: {result.get('hash_value', 'N/A')}")
                return result
            else:
                print(f"  [资金账单] 未获取到下载地址")
                return None
        else:
            try:
                error_data = response.json()
                print(f"  [资金账单] 失败: {error_data.get('code', '未知')} - {error_data.get('message', '未知')}")
            except:
                print(f"  [资金账单] 失败: HTTP {response.status_code}")
            return None
            
    except Exception as e:
        print(f"  [资金账单] 异常: {str(e)}")
        return None


# ==================== 主测试函数 ====================

def test_both_apis(bill_date):
    """测试两种账单API"""
    print(f"\n微信支付账单下载工具")
    print(f"测试日期: {bill_date}")
    print(f"商户号: {MERCHANT_ID}")
    
    # 加载私钥
    private_key = load_private_key(PRIVATE_KEY_PATH)
    if not private_key:
        print("错误: 无法加载私钥")
        return
    print("私钥加载成功")
    
    # 测试1: 资金账单（推荐用于对账）
    print(f"\n========== 测试 1/2: 资金账单 ==========")
    fundflow_result = get_fundflow_bill(bill_date, private_key)
    
    if fundflow_result and "download_url" in fundflow_result:
        save_path = os.path.join(SAVE_DIR, f"fundflow_{bill_date}.gz")
        download_bill_file(fundflow_result["download_url"], save_path, private_key)
    
    # 间隔2秒避免频率限制
    time.sleep(2)
    
    # 测试2: 交易账单
    print(f"\n========== 测试 2/2: 交易账单 ==========")
    trade_result = get_trade_bill(bill_date, private_key)
    
    if trade_result and "download_url" in trade_result:
        save_path = os.path.join(SAVE_DIR, f"tradebill_{bill_date}.gz")
        download_bill_file(trade_result["download_url"], save_path, private_key)
    
    # 总结
    print(f"\n========== 测试完成 ==========")
    print(f"资金账单: {'成功' if fundflow_result else '失败'}")
    print(f"交易账单: {'成功' if trade_result else '失败'}")


if __name__ == "__main__":
    # 可以修改这里的日期进行测试
    # 建议测试昨天或更早的日期（当日账单次日才可下载）
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    print("请选择测试日期:")
    print(f"1. 昨天 ({yesterday})")
    print(f"2. 自定义日期")
    
    choice = input("\n请输入选择 (1/2) [默认1]: ").strip() or "1"
    
    if choice == "2":
        test_date = input("请输入日期 (格式: YYYY-MM-DD): ").strip()
    else:
        test_date = yesterday
    
    print(f"\n开始测试日期: {test_date}")
    input("按回车键开始...")
    
    test_both_apis(test_date)
    
    print(f"\n测试完成")

