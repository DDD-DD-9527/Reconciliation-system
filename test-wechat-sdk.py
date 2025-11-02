#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信支付账单拉取工具 - 使用官方APIv3签名规范
基于微信支付官方文档实现，不依赖第三方SDK
"""

import requests
import json
import time
import hashlib
import hmac
import base64
import uuid
import os
from datetime import datetime, timedelta
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

# 配置参数
MERCHANT_ID = "1729393307"  # 商户号
APPID = "wx3d05ec7ead6a3292"  # 小程序AppID
API_V3_KEY = "qwertyuiopasdfghjklzxcvbnm123456"  # APIv3密钥（32位字符串）
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"  # 证书序列号
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 私钥文件路径
TARGET_MONTH = "2025-10"  # 要拉取的月份
SAVE_DIR = "./wechat_bills"  # 保存目录

# 创建保存目录
os.makedirs(SAVE_DIR, exist_ok=True)

def load_private_key(key_path):
    """加载商户私钥"""
    try:
        if not os.path.exists(key_path):
            print(f"❌ 私钥文件不存在: {key_path}")
            return None
            
        with open(key_path, "rb") as f:
            key_data = f.read()
        
        # 尝试加载PKCS#8格式私钥
        private_key = serialization.load_pem_private_key(
            key_data,
            password=None,
            backend=default_backend()
        )
        print("✅ 成功加载商户私钥")
        return private_key
        
    except Exception as e:
        print(f"❌ 加载私钥失败: {str(e)}")
        return None

def create_signature(private_key, method, url, timestamp, nonce_str, body=""):
    """生成APIv3签名"""
    # 构造签名串：请求方法\n请求路径\n时间戳\n随机字符串\n请求体\n
    # 注意：body为空时也要加最后的换行符\n
    sign_str = f"{method}\n{url}\n{timestamp}\n{nonce_str}\n{body}\n"
    
    print(f"🔍 待签名字符串:")
    print(f"   {repr(sign_str)}")
    print(f"🔍 待签名字符串(显示):")
    print(f"   {sign_str}")
    
    # 验证签名串格式
    expected_parts = sign_str.split('\n')
    if len(expected_parts) != 6 or expected_parts[5] != '':
        print(f"⚠️ 警告：签名串格式可能不正确（应该有5个\n，最后要有空行）")
        print(f"   分割后部分数: {len(expected_parts)}")
        print(f"   各部分: {expected_parts}")
    
    # 使用RSA-SHA256进行签名
    signature = private_key.sign(
        sign_str.encode('utf-8'),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    
    # Base64编码
    signature_b64 = base64.b64encode(signature).decode('utf-8')
    print(f"🔑 生成的签名: {signature_b64}")
    
    return signature_b64

def get_authorization_header(private_key, method, url, timestamp, nonce_str, body=""):
    """生成Authorization头"""
    signature = create_signature(private_key, method, url, timestamp, nonce_str, body)
    
    auth_header = (
        f'WECHATPAY2-SHA256-RSA2048 '
        f'mchid="{MERCHANT_ID}",'
        f'nonce_str="{nonce_str}",'
        f'signature="{signature}",'
        f'timestamp="{timestamp}",'
        f'serial_no="{CERT_SERIAL_NO}"'
    )
    
    print(f"📋 Authorization头:")
    print(f"   {auth_header}")
    
    return auth_header

def get_single_day_bill(bill_date, private_key):
    """拉取单天的交易账单"""
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    url_path = f"/v3/bill/tradebill?bill_date={bill_date}&bill_type=ALL"
    
    try:
        print(f"\n{'='*60}")
        print(f"📅 处理日期: {bill_date}")
        print(f"⏰ 时间戳: {timestamp}")
        print(f"🎲 随机数: {nonce_str}")
        print(f"🔗 URL路径: {url_path}")
        
        # 生成Authorization头
        auth_header = get_authorization_header(
            private_key,
            "GET", 
            url_path, 
            timestamp, 
            nonce_str
        )
        

        # 发送请求
        full_url = f"https://api.mch.weixin.qq.com{url_path}"
        print(f"🌐 完整请求URL: {full_url}")
        
        response = requests.get(
            url=full_url,
            headers={
                "Authorization": auth_header,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            timeout=30
        )
        
        print(f"📊 响应状态码: {response.status_code}")
        print(f"📄 响应内容: {response.text}")
        
        # 尝试解析错误详情
        if response.status_code != 200:
            try:
                error_data = response.json()
                print(f"🔍 错误码: {error_data.get('code', '未知')}")
                print(f"🔍 错误信息: {error_data.get('message', '未知')}")
                
                # 如果是NO_STATEMENT_EXIST，给出建议
                if error_data.get('code') == 'NO_STATEMENT_EXIST':
                    print("💡 提示：该日期可能没有交易记录，或者账单尚未生成（通常当日账单次日才可下载）")
            except:
                pass
        
        if response.status_code == 200:
            result = response.json()
            if "download_url" in result:
                print(f"✅ 成功获取下载地址!")
                return result["download_url"]
            else:
                print(f"⚠️ 未获取到下载地址: {result}")
        else:
            print(f"❌ 接口调用失败")
            
    except Exception as e:
        print(f"❌ 请求异常: {str(e)}")
    
    return None

def download_bill(download_url, save_path):
    """下载账单文件"""
    try:
        print(f"📥 开始下载账单...")
        response = requests.get(download_url, timeout=60)
        
        if response.status_code == 200:
            with open(save_path, "wb") as f:
                f.write(response.content)
            print(f"✅ 账单已保存: {save_path}")
            return True
        else:
            print(f"❌ 下载失败，状态码: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 下载异常: {str(e)}")
        return False

def get_monthly_bills():
    """拉取整个月份的账单"""
    # 解析目标月份
    year, month = map(int, TARGET_MONTH.split("-"))
    
    # 计算月份的第一天和最后一天
    first_day = datetime(year, month, 1)
    if month == 12:
        next_month = 1
        next_year = year + 1
    else:
        next_month = month + 1
        next_year = year
    last_day = datetime(next_year, next_month, 1) - timedelta(days=1)
    
    print(f"📅 目标月份: {TARGET_MONTH}")
    print(f"📅 开始日期: {first_day.strftime('%Y-%m-%d')}")
    print(f"📅 结束日期: {last_day.strftime('%Y-%m-%d')}")
    print(f"🔑 使用APIv3密钥: {API_V3_KEY}")
    print(f"🔑 证书序列号: {CERT_SERIAL_NO}")
    
    # 加载私钥
    private_key = load_private_key(PRIVATE_KEY_PATH)
    if not private_key:
        print("❌ 无法加载私钥，程序退出")
        return
    
    # 按天循环拉取
    current_day = first_day
    success_count = 0
    
    while current_day <= last_day:
        bill_date = current_day.strftime("%Y-%m-%d")
        print(f"\n🚀 开始拉取 {bill_date} 的账单...")
        
        # 获取账单下载地址
        download_url = get_single_day_bill(bill_date, private_key)
        
        # 下载账单
        if download_url:
            save_path = os.path.join(SAVE_DIR, f"wechat_bill_{bill_date}.gz")
            if download_bill(download_url, save_path):
                success_count += 1
        
        # 避免请求过于频繁
        time.sleep(2)
        
        # 下一天
        current_day += timedelta(days=1)
    
    print(f"\n🎯 账单拉取完成！成功下载 {success_count} 个文件")

if __name__ == "__main__":
    print("🚀 微信支付账单拉取工具 - 官方APIv3签名版本")
    print("=" * 60)
    print(f"开始拉取 {TARGET_MONTH} 月份的微信支付账单...")
    get_monthly_bills()
    print("\n🎯 所有日期的账单拉取任务已完成")
