#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置验证脚本
验证支付宝和微信的API配置是否正确
"""

import os
import sys

def verify_alipay_config():
    """验证支付宝配置"""
    print("\n" + "="*50)
    print("📋 验证支付宝API配置")
    print("="*50)
    
    try:
        from alipay_web_fetcher import APP_ID, PRIVATE_KEY, GATEWAY_URL
        
        # 检查APP_ID
        if not APP_ID or len(APP_ID) != 16:
            print("❌ APP_ID配置错误（应为16位数字）")
            return False
        print(f"✅ APP_ID: {APP_ID}")
        
        # 检查PRIVATE_KEY
        if not PRIVATE_KEY or len(PRIVATE_KEY) < 100:
            print("❌ PRIVATE_KEY配置错误（私钥太短）")
            return False
        print(f"✅ PRIVATE_KEY: {'*' * 20}...（已配置，共{len(PRIVATE_KEY)}字符）")
        
        # 检查GATEWAY_URL
        if not GATEWAY_URL or 'alipay.com' not in GATEWAY_URL:
            print("❌ GATEWAY_URL配置错误")
            return False
        print(f"✅ GATEWAY_URL: {GATEWAY_URL}")
        
        # 尝试加载私钥
        from alipay_web_fetcher import load_private_key_from_string
        private_key = load_private_key_from_string(PRIVATE_KEY)
        if private_key:
            print("✅ 私钥格式验证通过")
        else:
            print("❌ 私钥格式错误，无法加载")
            return False
        
        print("\n✅ 支付宝配置验证通过！")
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def verify_wechat_config():
    """验证微信配置"""
    print("\n" + "="*50)
    print("📋 验证微信支付API配置")
    print("="*50)
    
    try:
        from wechat_bill_fetcher import MERCHANT_ID, CERT_SERIAL_NO, PRIVATE_KEY_PATH
        
        # 检查MERCHANT_ID
        if not MERCHANT_ID or not MERCHANT_ID.isdigit():
            print("❌ MERCHANT_ID配置错误（应为数字）")
            return False
        print(f"✅ MERCHANT_ID: {MERCHANT_ID}")
        
        # 检查CERT_SERIAL_NO
        if not CERT_SERIAL_NO or len(CERT_SERIAL_NO) < 20:
            print("❌ CERT_SERIAL_NO配置错误")
            return False
        print(f"✅ CERT_SERIAL_NO: {CERT_SERIAL_NO}")
        
        # 检查私钥文件
        if not os.path.exists(PRIVATE_KEY_PATH):
            print(f"❌ 私钥文件不存在: {PRIVATE_KEY_PATH}")
            print(f"   请确保私钥文件位于: {os.path.abspath(PRIVATE_KEY_PATH)}")
            return False
        print(f"✅ PRIVATE_KEY_PATH: {PRIVATE_KEY_PATH}")
        
        # 尝试加载私钥
        from wechat_bill_fetcher import load_private_key
        private_key = load_private_key(PRIVATE_KEY_PATH)
        if private_key:
            print("✅ 私钥文件验证通过")
        else:
            print("❌ 私钥文件格式错误，无法加载")
            return False
        
        print("\n✅ 微信配置验证通过！")
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def verify_database():
    """验证数据库配置"""
    print("\n" + "="*50)
    print("📋 验证数据库配置")
    print("="*50)
    
    try:
        import sqlite3
        
        DATABASE = 'reconciliation.db'
        
        # 检查数据库文件
        if os.path.exists(DATABASE):
            print(f"✅ 数据库文件存在: {DATABASE}")
            
            # 连接数据库
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            
            # 检查必要的表
            tables = ['system1_data', 'system2_data', 'alipay_bills', 'wechat_bills', 'data_updates']
            
            for table in tables:
                cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
                if cursor.fetchone():
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    print(f"✅ 表 {table}: {count} 条记录")
                else:
                    print(f"⚠️  表 {table} 不存在（首次运行时会自动创建）")
            
            conn.close()
        else:
            print(f"⚠️  数据库文件不存在: {DATABASE}（首次运行时会自动创建）")
        
        print("\n✅ 数据库验证通过！")
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("🔧 对账系统配置验证工具")
    print("="*60)
    
    results = []
    
    # 验证支付宝配置
    results.append(("支付宝API", verify_alipay_config()))
    
    # 验证微信配置
    results.append(("微信支付API", verify_wechat_config()))
    
    # 验证数据库
    results.append(("数据库", verify_database()))
    
    # 总结
    print("\n" + "="*60)
    print("📊 验证结果汇总")
    print("="*60)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")
    
    # 判断整体结果
    all_passed = all(result for _, result in results)
    
    if all_passed:
        print("\n" + "="*60)
        print("🎉 所有配置验证通过！可以启动系统了。")
        print("="*60)
        print("\n启动命令:")
        print("  python app.py")
        print("\n访问地址:")
        print("  http://localhost:5000")
        return 0
    else:
        print("\n" + "="*60)
        print("⚠️  部分配置验证失败，请检查配置后重试。")
        print("="*60)
        print("\n配置文档:")
        print("  支付宝API配置说明.md")
        print("  微信支付API配置说明.md")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

