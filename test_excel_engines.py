#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Excel引擎是否正确安装和配置
"""

import sys
import importlib

def test_imports():
    """测试必要的库是否能正确导入"""
    print("\n" + "="*60)
    print("🔍 检查Python环境和依赖库")
    print("="*60)
    
    # Python版本
    print(f"\n✅ Python版本: {sys.version}")
    print(f"✅ Python路径: {sys.executable}")
    
    # 测试pandas
    print("\n" + "-"*60)
    print("📦 检查pandas")
    print("-"*60)
    try:
        import pandas as pd
        print(f"✅ pandas版本: {pd.__version__}")
        print(f"✅ pandas位置: {pd.__file__}")
    except ImportError as e:
        print(f"❌ pandas未安装: {e}")
        return False
    
    # 测试openpyxl
    print("\n" + "-"*60)
    print("📦 检查openpyxl (.xlsx文件支持)")
    print("-"*60)
    try:
        import openpyxl
        print(f"✅ openpyxl版本: {openpyxl.__version__}")
        print(f"✅ openpyxl位置: {openpyxl.__file__}")
    except ImportError as e:
        print(f"❌ openpyxl未安装: {e}")
        print("   请运行: pip install openpyxl")
    
    # 测试xlrd
    print("\n" + "-"*60)
    print("📦 检查xlrd (.xls文件支持)")
    print("-"*60)
    try:
        import xlrd
        print(f"✅ xlrd版本: {xlrd.__version__}")
        print(f"✅ xlrd位置: {xlrd.__file__}")
        
        # 检查xlrd版本
        version_parts = xlrd.__version__.split('.')
        major_version = int(version_parts[0])
        if major_version >= 2:
            print(f"⚠️  注意: xlrd {xlrd.__version__} 只支持.xls文件，不支持.xlsx文件")
            print("   这是正常的，我们使用openpyxl处理.xlsx文件")
    except ImportError as e:
        print(f"❌ xlrd未安装: {e}")
        print("   请运行: pip install xlrd")
    
    # 测试pandas能否使用这些引擎
    print("\n" + "-"*60)
    print("🧪 测试pandas引擎支持")
    print("-"*60)
    
    # 测试openpyxl引擎
    try:
        pd.ExcelFile("dummy.xlsx", engine='openpyxl')
    except FileNotFoundError:
        print("✅ openpyxl引擎可用 (文件不存在是正常的)")
    except ImportError as e:
        print(f"❌ pandas无法使用openpyxl引擎: {e}")
    except Exception:
        print("✅ openpyxl引擎可用")
    
    # 测试xlrd引擎
    try:
        pd.ExcelFile("dummy.xls", engine='xlrd')
    except FileNotFoundError:
        print("✅ xlrd引擎可用 (文件不存在是正常的)")
    except ImportError as e:
        print(f"❌ pandas无法使用xlrd引擎: {e}")
    except Exception:
        print("✅ xlrd引擎可用")
    
    print("\n" + "="*60)
    print("✅ 环境检查完成")
    print("="*60)
    
    return True

def test_installed_packages():
    """列出所有已安装的相关包"""
    print("\n" + "="*60)
    print("📋 相关已安装包列表")
    print("="*60)
    
    try:
        import pkg_resources
        
        relevant_packages = [
            'pandas', 'openpyxl', 'xlrd', 'Flask', 
            'requests', 'cryptography', 'schedule'
        ]
        
        installed = {pkg.key: pkg.version for pkg in pkg_resources.working_set}
        
        for package in relevant_packages:
            if package.lower() in installed:
                print(f"  ✅ {package:15s} {installed[package.lower()]}")
            else:
                print(f"  ❌ {package:15s} 未安装")
    except Exception as e:
        print(f"无法列出包: {e}")

if __name__ == "__main__":
    print("\n🚀 开始检查Excel引擎环境...")
    
    test_imports()
    test_installed_packages()
    
    print("\n" + "="*60)
    print("💡 建议")
    print("="*60)
    print("""
如果发现缺少库，请运行：
    pip install -r requirements.txt

或者单独安装：
    pip install openpyxl xlrd

确保使用的是正确的Python环境（与Flask运行的环境相同）
    """)

