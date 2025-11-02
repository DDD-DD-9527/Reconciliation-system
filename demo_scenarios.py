#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账系统演示脚本
展示不同的数据情况和匹配效果
"""

import pandas as pd
import os
from reconciliation_system import ReconciliationSystem

def demo_scenario_1():
    """演示场景1：完美匹配"""
    print("🎯 演示场景1：完美匹配")
    print("=" * 50)
    print("在这个场景中，系统1和系统2的订单都能与支付宝交易完美匹配")
    print("匹配率：100%")
    print()

def demo_scenario_2():
    """演示场景2：部分匹配"""
    print("🎯 演示场景2：部分匹配")
    print("=" * 50)
    print("在这个场景中，部分订单能匹配，部分不能匹配")
    print("这展示了实际业务中的常见情况")
    print()

def demo_scenario_3():
    """演示场景3：金额不匹配"""
    print("🎯 演示场景3：金额不匹配")
    print("=" * 50)
    print("在这个场景中，订单存在但金额不匹配")
    print("这可能是由于退款、部分支付等原因")
    print()

def demo_scenario_4():
    """演示场景4：时间不匹配"""
    print("🎯 演示场景4：时间不匹配")
    print("=" * 50)
    print("在这个场景中，订单存在但时间不匹配")
    print("这可能是由于跨日结算、延迟支付等原因")
    print()

def analyze_current_results():
    """分析当前对账结果"""
    print("📊 当前对账结果分析")
    print("=" * 50)
    
    # 查找最新的输出目录
    import glob
    output_dirs = glob.glob("reconciliation_output*")
    if not output_dirs:
        print("❌ 未找到输出目录")
        return
    
    # 选择最新的目录
    latest_dir = max(output_dirs, key=os.path.getctime)
    summary_file = os.path.join(latest_dir, "summary_reconciliation.xlsx")
    
    if os.path.exists(summary_file):
        df = pd.read_excel(summary_file)
        
        print("📋 数据概览:")
        print(f"   总记录数: {len(df)}")
        print(f"   已匹配: {len(df[df['匹配状态'] == '已匹配'])}")
        print(f"   未匹配: {len(df[df['匹配状态'] == '未匹配'])}")
        print(f"   匹配率: {len(df[df['匹配状态'] == '已匹配']) / len(df) * 100:.2f}%")
        
        print("\n📊 按文件名称分析:")
        file_stats = df['文件名称'].value_counts()
        for file_name, count in file_stats.items():
            matched = len(df[(df['文件名称'] == file_name) & (df['匹配状态'] == '已匹配')])
            print(f"   {file_name}: {count} 条 (已匹配: {matched}, 未匹配: {count-matched})")
        
        print("\n📊 按付款来源分析:")
        payment_stats = df['付款来源'].value_counts()
        for payment, count in payment_stats.items():
            print(f"   {payment}: {count} 条")
        
        print("\n🔍 匹配详情:")
        matched_df = df[df['匹配状态'] == '已匹配']
        if not matched_df.empty:
            print("已匹配的订单:")
            for idx, row in matched_df.iterrows():
                print(f"   {row['原订单号']} -> {row['交易订单号']} ({row['文件名称']})")
        
        print("\n⚠️ 未匹配的订单:")
        unmatched_df = df[df['匹配状态'] == '未匹配']
        if not unmatched_df.empty:
            for idx, row in unmatched_df.iterrows():
                if row['文件名称'] != 'alipay_bills':
                    print(f"   {row['原订单号']} ({row['文件名称']}) - 未找到对应的支付宝交易")
                else:
                    print(f"   {row['交易订单号']} (支付宝) - 未找到对应的订单")

def show_reconciliation_benefits():
    """展示对账系统的价值"""
    print("\n💡 对账系统的价值")
    print("=" * 50)
    print("1. 数据一致性检查：确保订单系统与支付系统数据一致")
    print("2. 异常发现：快速发现未匹配的交易和订单")
    print("3. 财务准确性：确保财务数据的准确性和完整性")
    print("4. 业务监控：监控订单完成情况和支付状态")
    print("5. 问题排查：快速定位数据不一致的原因")
    print("6. 报表生成：自动生成各种对账报表和统计信息")

def main():
    """主函数"""
    print("🚀 对账系统演示")
    print("=" * 60)
    
    # 演示不同场景
    demo_scenario_1()
    demo_scenario_2()
    demo_scenario_3()
    demo_scenario_4()
    
    # 分析当前结果
    analyze_current_results()
    
    # 展示系统价值
    show_reconciliation_benefits()
    
    print("\n🎉 演示完成！")
    print("📁 详细报表请查看 reconciliation_output/ 目录")

if __name__ == "__main__":
    main()
