#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账系统主程序
运行完整的对账流程
"""

import os
import sys
from create_mock_data import create_system1_data, create_system2_data
from reconciliation_system import ReconciliationSystem

def main():
    """主函数"""
    # 检查依赖
    try:
        import pandas as pd
        import openpyxl
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install pandas openpyxl")
        return
    
    # 1. 创建模拟数据（如果不存在）
    if not os.path.exists('mock_data/system1_orders.xlsx'):
        create_system1_data()
        create_system2_data()
    
    # 2. 检查支付宝账单数据
    if not os.path.exists('alipay_bills'):
        print("❌ 未找到支付宝账单目录")
        print("请确保 alipay_bills/ 目录存在并包含账单文件")
        return
    
    # 3. 运行对账系统
    reconciliation = ReconciliationSystem()
    result_df = reconciliation.run_reconciliation()

if __name__ == "__main__":
    main()
