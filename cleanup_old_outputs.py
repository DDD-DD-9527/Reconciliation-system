#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清理旧的输出目录
"""

import os
import shutil
import glob

def cleanup_old_outputs():
    """清理旧的输出目录"""
    print("🧹 清理旧的输出目录...")
    
    # 查找所有以 reconciliation_output_ 开头的目录
    old_dirs = glob.glob("reconciliation_output_*")
    
    for dir_path in old_dirs:
        try:
            if os.path.isdir(dir_path):
                shutil.rmtree(dir_path)
                print(f"✅ 已删除: {dir_path}")
        except Exception as e:
            print(f"⚠️ 无法删除 {dir_path}: {e}")
    
    # 也清理旧的 reconciliation_output 目录（如果存在且没有被占用）
    if os.path.exists("reconciliation_output"):
        try:
            shutil.rmtree("reconciliation_output")
            print("✅ 已删除: reconciliation_output")
        except Exception as e:
            print(f"⚠️ 无法删除 reconciliation_output: {e}")
    
    print("🎉 清理完成！")

if __name__ == "__main__":
    cleanup_old_outputs()




