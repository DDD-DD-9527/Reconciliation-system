#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
微信支付API - curl命令生成器
自动生成带签名的curl命令，可直接在命令行执行
"""

import base64
import time
import uuid
import sys
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

# ==================== 配置参数 ====================
MERCHANT_ID = "1729393307"
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"
PRIVATE_KEY_PATH = "./apiclient_key.pem"


def load_private_key(key_path):
    """加载商户私钥"""
    try:
        with open(key_path, "rb") as f:
            key_data = f.read()
        
        private_key = serialization.load_pem_private_key(
            key_data, password=None, backend=default_backend()
        )
        return private_key
    except Exception as e:
        print(f"❌ 加载私钥失败: {str(e)}")
        sys.exit(1)


def create_signature(private_key, method, url_path, timestamp, nonce_str, body=""):
    """生成APIv3签名"""
    sign_str = f"{method}\n{url_path}\n{timestamp}\n{nonce_str}\n{body}\n"
    
    signature = private_key.sign(
        sign_str.encode('utf-8'),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    
    return base64.b64encode(signature).decode('utf-8')


def generate_authorization(private_key, method, url_path, timestamp, nonce_str, body=""):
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
    
    return auth_header, signature


def extract_url_path(full_url):
    """从完整URL中提取路径部分（包含query参数）"""
    parsed = urlparse(full_url)
    path = parsed.path
    if parsed.query:
        path += f"?{parsed.query}"
    return path


def generate_fundflow_bill_curl(bill_date, private_key):
    """生成申请资金账单的curl命令"""
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    url_path = f"/v3/bill/fundflowbill?bill_date={bill_date}&account_type=BASIC&tar_type=GZIP"
    full_url = f"https://api.mch.weixin.qq.com{url_path}"
    
    auth_header, signature = generate_authorization(
        private_key, "GET", url_path, timestamp, nonce_str
    )
    
    # 生成curl命令
    curl_cmd = f'''curl -X GET "{full_url}" \\
  -H "Authorization: {auth_header}" \\
  -H "Accept: application/json" \\
  -H "User-Agent: Mozilla/5.0"'''
    
    return {
        'url': full_url,
        'url_path': url_path,
        'timestamp': timestamp,
        'nonce_str': nonce_str,
        'signature': signature,
        'auth_header': auth_header,
        'curl_command': curl_cmd
    }


def generate_tradebill_curl(bill_date, private_key):
    """生成申请交易账单的curl命令"""
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    url_path = f"/v3/bill/tradebill?bill_date={bill_date}&bill_type=ALL"
    full_url = f"https://api.mch.weixin.qq.com{url_path}"
    
    auth_header, signature = generate_authorization(
        private_key, "GET", url_path, timestamp, nonce_str
    )
    
    # 生成curl命令
    curl_cmd = f'''curl -X GET "{full_url}" \\
  -H "Authorization: {auth_header}" \\
  -H "Accept: application/json" \\
  -H "User-Agent: Mozilla/5.0"'''
    
    return {
        'url': full_url,
        'url_path': url_path,
        'timestamp': timestamp,
        'nonce_str': nonce_str,
        'signature': signature,
        'auth_header': auth_header,
        'curl_command': curl_cmd
    }


def generate_download_bill_curl(download_url, private_key):
    """
    生成下载账单的curl命令
    ⚠️ 重要：下载账单也需要签名！
    """
    timestamp = str(int(time.time()))
    nonce_str = str(uuid.uuid4()).replace("-", "")
    
    # 从download_url中提取路径
    url_path = extract_url_path(download_url)
    
    auth_header, signature = generate_authorization(
        private_key, "GET", url_path, timestamp, nonce_str
    )
    
    # 生成curl命令
    curl_cmd = f'''curl -X GET "{download_url}" \\
  -H "Authorization: {auth_header}" \\
  -H "Accept: application/json" \\
  -o "wechat_bill.gz"'''
    
    return {
        'url': download_url,
        'url_path': url_path,
        'timestamp': timestamp,
        'nonce_str': nonce_str,
        'signature': signature,
        'auth_header': auth_header,
        'curl_command': curl_cmd
    }


def print_curl_info(title, info):
    """打印curl命令信息"""
    print(f"\n{'='*100}")
    print(f"📋 {title}")
    print(f"{'='*100}")
    print(f"🔗 完整URL: {info['url']}")
    print(f"🔗 URL路径: {info['url_path']}")
    print(f"⏰ 时间戳: {info['timestamp']}")
    print(f"🎲 随机数: {info['nonce_str']}")
    print(f"🔑 签名（前50字符）: {info['signature'][:50]}...")
    print(f"\n{'─'*100}")
    print(f"📝 Authorization头:")
    print(f"{'─'*100}")
    print(info['auth_header'])
    print(f"\n{'─'*100}")
    print(f"💻 完整curl命令:")
    print(f"{'─'*100}")
    print(info['curl_command'])
    print(f"{'='*100}\n")


def main():
    """主函数"""
    print("🚀 微信支付API - curl命令生成器")
    print("="*100)
    
    # 获取日期
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    print(f"\n📅 可选日期:")
    print(f"  1. 昨天 ({yesterday})")
    print(f"  2. 自定义日期")
    
    choice = input("\n请选择 (1/2) [默认1]: ").strip() or "1"
    
    if choice == "2":
        bill_date = input("请输入日期 (YYYY-MM-DD): ").strip()
    else:
        bill_date = yesterday
    
    print(f"\n✅ 目标日期: {bill_date}")
    print(f"🔑 商户号: {MERCHANT_ID}")
    print(f"🔑 证书序列号: {CERT_SERIAL_NO}")
    
    # 加载私钥
    print(f"\n📂 加载私钥: {PRIVATE_KEY_PATH}")
    private_key = load_private_key(PRIVATE_KEY_PATH)
    print("✅ 私钥加载成功")
    
    # 生成资金账单curl命令
    print("\n" + "="*100)
    print("🎯 生成 API 1/3: 申请资金账单 (fundflowbill)")
    print("="*100)
    fundflow_info = generate_fundflow_bill_curl(bill_date, private_key)
    print_curl_info("申请资金账单 curl命令", fundflow_info)
    
    # 生成交易账单curl命令
    print("\n" + "="*100)
    print("🎯 生成 API 2/3: 申请交易账单 (tradebill)")
    print("="*100)
    tradebill_info = generate_tradebill_curl(bill_date, private_key)
    print_curl_info("申请交易账单 curl命令", tradebill_info)
    
    # 生成下载账单curl命令（使用示例URL）
    print("\n" + "="*100)
    print("🎯 生成 API 3/3: 下载账单 (需要先执行上面的命令获取download_url)")
    print("="*100)
    print("💡 提示：请先执行上面的申请账单命令，获取download_url后，将URL替换到下面")
    print("⚠️  注意：下载账单也需要签名！有效期5分钟！")
    
    # 使用示例URL生成下载命令
    example_download_url = "https://api.mch.weixin.qq.com/v3/billdownload/file?token=YOUR_TOKEN_HERE&tartype=gzip"
    download_info = generate_download_bill_curl(example_download_url, private_key)
    print_curl_info("下载账单 curl命令（示例）", download_info)
    
    # 询问是否要生成实际的下载命令
    print("\n" + "="*100)
    has_download_url = input("📥 是否已获取到download_url？(y/n) [n]: ").strip().lower()
    if has_download_url == 'y':
        download_url = input("请粘贴完整的download_url: ").strip()
        if download_url:
            print("\n⏰ 正在生成下载命令...")
            actual_download_info = generate_download_bill_curl(download_url, private_key)
            print_curl_info("下载账单 curl命令（实际）", actual_download_info)
    
    # 生成脚本文件
    print("\n" + "="*100)
    print("💾 生成可执行的shell脚本")
    print("="*100)
    
    script_content = f'''#!/bin/bash
# 微信支付账单拉取脚本
# 生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
# 账单日期: {bill_date}

echo "🚀 开始执行微信支付账单拉取"
echo "==============================================="

# 步骤1: 申请资金账单
echo ""
echo "📊 步骤1: 申请资金账单..."
{fundflow_info['curl_command']}

echo ""
echo "==============================================="
echo "✅ 请检查上面的响应，复制download_url"
echo "⚠️  下载链接有效期5分钟，请及时下载"
echo "==============================================="

# 步骤2: 下载账单（需要手动替换download_url）
# echo ""
# echo "📥 步骤2: 下载账单..."
# echo "⚠️  请将下面命令中的YOUR_TOKEN_HERE替换为实际的token"
# {download_info['curl_command']}

echo ""
echo "✨ 脚本执行完成"
'''
    
    script_filename = f"fetch_wechat_bill_{bill_date}.sh"
    with open(script_filename, "w", encoding="utf-8") as f:
        f.write(script_content)
    
    print(f"✅ 已生成shell脚本: {script_filename}")
    print(f"💻 执行方式: bash {script_filename}")
    
    print("\n" + "="*100)
    print("🎉 所有curl命令已生成完成！")
    print("="*100)
    print("\n💡 使用说明:")
    print("  1. 直接复制上面的curl命令到终端执行")
    print("  2. 或者执行生成的shell脚本")
    print("  3. 获取到download_url后，5分钟内下载账单")
    print("  4. 下载账单时也需要重新生成签名（不能直接访问download_url）")
    print("\n⚠️  重要提醒:")
    print("  - 签名有时效性，建议生成后立即使用")
    print("  - download_url有效期5分钟")
    print("  - 下载账单必须带Authorization头（需要签名）")
    print("="*100)


if __name__ == "__main__":
    main()

