#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账系统启动脚本 - 简化版
避免定时任务相关问题
"""

import os
import sys

def check_dependencies():
    """检查依赖是否安装"""
    try:
        import flask
        import pandas
        import openpyxl
        import requests
        import cryptography
        import schedule
        print("✅ 所有依赖已安装")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        return False

def create_directories():
    """创建必要的目录"""
    directories = ['uploads', 'static', 'templates', 'reconciliation_output']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    print("✅ 目录结构已创建")

def main():
    """主函数"""
    print("🚀 启动对账系统...")
    print("=" * 50)
    
    # 检查依赖
    if not check_dependencies():
        return
    
    # 创建目录
    create_directories()
    
    # 启动Flask应用
    print("🌐 启动Web服务器...")
    print("访问地址: http://localhost:5000")
    print("按 Ctrl+C 停止服务器")
    print("=" * 50)
    
    try:
        # 导入并启动应用
        from app import app, init_database, init_default_alipay_data
        
        # 初始化数据库和默认数据
        init_database()
        init_default_alipay_data()
        
        # 启动应用（不启动定时任务）
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

