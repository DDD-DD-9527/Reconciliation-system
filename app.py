#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对账系统 - Flask Web应用
基于现有对账逻辑，提供Web界面进行文件上传和对账处理
"""

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
import os
import sqlite3
import pandas as pd
from datetime import datetime, timedelta, timezone
import json
import uuid
from werkzeug.utils import secure_filename
import tempfile
import shutil
import threading
import schedule

# 北京时间时区（UTC+8）
BEIJING_TZ = timezone(timedelta(hours=8))

def get_beijing_time():
    """获取北京时间（UTC+8）"""
    return datetime.now(BEIJING_TZ)

def get_beijing_time_str(format_str='%Y-%m-%d %H:%M:%S'):
    """获取北京时间的字符串格式"""
    return get_beijing_time().strftime(format_str)

# 导入对账逻辑和数据拉取模块
from reconciliation_logic import perform_reconciliation, export_to_excel, get_reconciliation_summary
from alipay_web_fetcher import fetch_alipay_data_for_web
from wechat_bill_fetcher import fetch_wechat_data_for_web

app = Flask(__name__)
app.secret_key = 'reconciliation_system_secret_key_2025'

# 配置
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
DATABASE = 'reconciliation.db'

# 创建必要的目录
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('static', exist_ok=True)
os.makedirs('templates', exist_ok=True)

def init_database():
    """初始化SQLite数据库"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # 创建系统1数据表（使用原始Excel字段作为列）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system1_data (
            "ID" INTEGER PRIMARY KEY AUTOINCREMENT,
            "日期" TEXT,
            "销售单号" TEXT,
            "销售状态" TEXT,
            "文件名称" TEXT,
            "建议销售价" REAL,
            "实际销售价" REAL,
            "备注" TEXT,
            "吊牌" TEXT,
            "工艺" TEXT,
            "领标&吊粒（外发）" TEXT,
            "现货" TEXT,
            "合计成本" REAL,
            "利润率" REAL,
            "店铺" TEXT,
            "客服" TEXT,
            "设计师" TEXT,
            "淘宝单号" TEXT,
            upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            file_name TEXT,
            payment_date TEXT,
            payment_source TEXT,
            match_status TEXT DEFAULT '未匹配'
        )
    ''')
    
    # 动态添加原始字段列（如果不存在）
    system1_columns = ['日期', '销售单号', '销售状态', '文件名称', '建议销售价', '实际销售价', 
                       '备注', '吊牌', '工艺', '领标&吊粒（外发）', '现货', '合计成本', '利润率', 
                       '店铺', '客服', '设计师', '淘宝单号']
    for col in system1_columns:
        try:
            cursor.execute(f'ALTER TABLE system1_data ADD COLUMN "{col}" TEXT')
        except sqlite3.OperationalError:
            pass  # 列已存在
    
    # 创建系统2数据表（使用原始Excel字段作为列）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system2_data (
            "ID" INTEGER PRIMARY KEY AUTOINCREMENT,
            "订单号" TEXT,
            "下单日期" TEXT,
            "昵称与客户" TEXT,
            "订单主号" TEXT,
            "文件名" TEXT,
            "订单状态" TEXT,
            "厂家成本" REAL,
            "销售利润" REAL,
            "金额" REAL,
            "支付状态" TEXT,
            "包装费" REAL,
            "备注" TEXT,
            "交货日期" TEXT,
            "来源与下单" TEXT,
            "设计员" TEXT,
            "送货" TEXT,
            "业务与营销" TEXT,
            "后工艺" TEXT,
            "代发货至" TEXT,
            "外协与供应商" TEXT,
            "已打印" TEXT,
            "店铺名称" TEXT,
            "印刷方式" TEXT,
            "印面颜色" TEXT,
            upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            file_name TEXT,
            payment_date TEXT,
            payment_source TEXT,
            match_status TEXT DEFAULT '未匹配'
        )
    ''')
    
    # 动态添加原始字段列（如果不存在）
    system2_columns = ['订单号', '下单日期', '昵称与客户', '订单主号', '文件名', '订单状态', 
                       '厂家成本', '销售利润', '金额', '支付状态', '包装费', '备注', '交货日期', 
                       '来源与下单', '设计员', '送货', '业务与营销', '后工艺', '代发货至', 
                       '外协与供应商', '已打印', '店铺名称', '印刷方式', '印面颜色']
    for col in system2_columns:
        try:
            cursor.execute(f'ALTER TABLE system2_data ADD COLUMN "{col}" TEXT')
        except sqlite3.OperationalError:
            pass  # 列已存在
    
    # 创建微信账单表（使用原始Excel字段作为列）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wechat_bills (
            "ID" INTEGER PRIMARY KEY AUTOINCREMENT,
            "记账时间" TEXT,
            "微信支付业务单号" TEXT,
            "资金流水单号" TEXT,
            "业务名称" TEXT,
            "业务类型" TEXT,
            "收支类型" TEXT,
            "收支金额(元)" REAL,
            "账户结余(元)" REAL,
            "资金变更提交申请人" TEXT,
            "备注" TEXT,
            "业务凭证号" TEXT,
            upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            file_name TEXT,
            payment_source TEXT DEFAULT '微信',
            payment_date TEXT,
            match_status TEXT DEFAULT '未匹配'
        )
    ''')
    
    # 动态添加原始字段列（如果不存在）
    wechat_columns = ['记账时间', '微信支付业务单号', '资金流水单号', '业务名称', '业务类型', 
                      '收支类型', '收支金额(元)', '账户结余(元)', '资金变更提交申请人', '备注', '业务凭证号']
    for col in wechat_columns:
        try:
            cursor.execute(f'ALTER TABLE wechat_bills ADD COLUMN "{col}" TEXT')
        except sqlite3.OperationalError:
            pass  # 列已存在
    
    # 创建支付宝账单表（使用原始字段作为列）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alipay_bills (
            "ID" INTEGER PRIMARY KEY AUTOINCREMENT,
            "账务流水号" TEXT,
            "业务流水号" TEXT,
            "商户订单号" TEXT,
            "商品名称" TEXT,
            "发生时间" TEXT,
            "对方账号" TEXT,
            "收入金额（+元）" REAL,
            "支出金额（-元）" REAL,
            "账户余额（元）" REAL,
            "交易渠道" TEXT,
            "业务类型" TEXT,
            fetch_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            payment_source TEXT DEFAULT '支付宝',
            payment_date TEXT,
            match_status TEXT DEFAULT '未匹配'
        )
    ''')
    
    # 动态添加原始字段列（如果不存在）
    alipay_columns = ['账务流水号', '业务流水号', '商户订单号', '商品名称', '发生时间', '对方账号', 
                      '收入金额（+元）', '支出金额（-元）', '账户余额（元）', '交易渠道', '业务类型']
    for col in alipay_columns:
        try:
            cursor.execute(f'ALTER TABLE alipay_bills ADD COLUMN "{col}" TEXT')
        except sqlite3.OperationalError:
            pass  # 列已存在
    
    # 创建数据更新记录表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS data_updates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_type TEXT,
            last_update_time TIMESTAMP,
            update_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'success'
        )
    ''')
    
    # 创建对账结果统计表（存储对账统计信息）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reconciliation_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT
        )
    ''')

    # 确保对账结果表包含最新所需的列（向后兼容旧表结构）
    reconciliation_basic_columns = {
        'result_file': 'TEXT',
        'total_records': 'INTEGER',
        'matched_records': 'INTEGER',
        'unmatched_records': 'INTEGER',
        'match_rate': 'REAL',
        'process_time': 'TIMESTAMP'
    }
    for col_name, col_type in reconciliation_basic_columns.items():
        try:
            cursor.execute(f'ALTER TABLE reconciliation_results ADD COLUMN {col_name} {col_type}')
        except sqlite3.OperationalError:
            pass

    # 可选字段（旧版本可能用到）
    reconciliation_extra_columns = ['原订单下单日期', '原订单号', '店铺名称', '文件名称', '客服',
                                    '成本', '利润', '交易订单号（主键）', '付款日期',
                                    '付款来源(微信，支付宝)', '匹配状态(已匹配，未匹配)']
    for col in reconciliation_extra_columns:
        try:
            cursor.execute(f'ALTER TABLE reconciliation_results ADD COLUMN "{col}" TEXT')
        except sqlite3.OperationalError:
            pass  # 列已存在
    
    conn.commit()
    conn.close()

def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def parse_system1_excel(file_path):
    """解析系统1 Excel文件，保留所有原始字段"""
    try:
        df = pd.read_excel(file_path)
        
        # 验证必要的列是否存在（使用淘宝单号而不是交易单号）
        required_columns = ['日期', '销售单号', '店铺', '设计师', '客服', '建议销售价', '实际销售价', '淘宝单号']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return None, f"缺少必要的列: {', '.join(missing_columns)}"
        
        # 直接将原始字段存储到字典中
        processed_data = []
        for _, row in df.iterrows():
            record = {}
            # 将所有字段直接存储，保留原始字段名
            for col in df.columns:
                value = row[col]
                # 处理NaN值
                if pd.isna(value):
                    record[col] = ''
                elif isinstance(value, (int, float)):
                    record[col] = value
                else:
                    record[col] = str(value)
            
            # 添加系统字段
            record['payment_date'] = ''
            record['payment_source'] = ''
            record['match_status'] = '未匹配'
            
            processed_data.append(record)
        
        return processed_data, None
        
    except Exception as e:
        return None, f"解析文件失败: {str(e)}"

def parse_system2_excel(file_path):
    """解析系统2 Excel文件，保留所有原始字段"""
    print(f"  🔍 正在读取Excel文件: {file_path}")
    try:
        # 根据文件扩展名选择合适的引擎
        df = None
        file_ext = file_path.lower().split('.')[-1]
        print(f"  📄 文件格式: .{file_ext}")
        
        if file_ext == 'xls':
            # .xls文件使用xlrd引擎
            try:
                df = pd.read_excel(file_path, engine='xlrd')
                print(f"  ℹ️  使用xlrd引擎读取.xls文件")
            except ImportError:
                return None, "无法读取.xls文件，xlrd库未安装。请运行: pip install xlrd"
            except Exception as e:
                error_msg = str(e)
                
                # 检查是否是格式问题（文件不是真正的.xls格式）
                if "Expected BOF" in error_msg or "Unsupported format" in error_msg or "corrupt file" in error_msg:
                    print(f"  ⚠️  文件不是真正的.xls格式，尝试其他方式读取...")
                    
                    # 尝试1：作为CSV读取（可能是CSV文件被重命名）
                    csv_success = False
                    
                    # 尝试不同的编码和分隔符组合
                    encodings = ['utf-16', 'gbk', 'utf-8']
                    separators = ['\t', ',', ';', '|']  # 制表符、逗号、分号、竖线
                    
                    for encoding in encodings:
                        if csv_success:
                            break
                        for sep in separators:
                            try:
                                print(f"     尝试1: 作为CSV文件读取 (编码:{encoding}, 分隔符:{repr(sep)})...")
                                df = pd.read_csv(file_path, encoding=encoding, sep=sep)
                                # 验证是否正确分割了列（应该有多列）
                                if len(df.columns) > 1:
                                    print(f"     ✅ CSV读取成功！(编码:{encoding}, 分隔符:{repr(sep)}, {len(df.columns)}列)")
                                    csv_success = True
                                    break
                            except:
                                continue
                    
                    if not csv_success:
                        # 尝试2：使用openpyxl（可能是新格式被误命名）
                        try:
                            print(f"     尝试2: 使用openpyxl引擎读取...")
                            df = pd.read_excel(file_path, engine='openpyxl')
                            print(f"     ✅ openpyxl读取成功！")
                        except:
                            return None, (f"❌ 无法读取文件，文件格式不正确\n"
                                         f"文件扩展名是.xls，但内容不是Excel 97-2003格式\n"
                                         f"建议：\n"
                                         f"1. 在Excel中打开文件\n"
                                         f"2. 另存为 → 选择 'Excel工作簿(.xlsx)'\n"
                                         f"3. 保存后重新导入\n"
                                         f"原始错误: {error_msg}")
                elif "xlrd" in error_msg.lower():
                    return None, f"xlrd引擎错误: {error_msg}"
                else:
                    return None, f"读取.xls文件失败: {error_msg}"
        elif file_ext in ['xlsx', 'xlsm']:
            # .xlsx文件使用openpyxl引擎
            try:
                df = pd.read_excel(file_path, engine='openpyxl')
                print(f"  ℹ️  使用openpyxl引擎读取.xlsx文件")
            except ImportError:
                return None, "无法读取.xlsx文件，openpyxl库未安装。请运行: pip install openpyxl"
            except Exception as e:
                error_msg = str(e)
                if "openpyxl" in error_msg.lower():
                    return None, f"openpyxl引擎错误: {error_msg}"
                else:
                    return None, f"读取.xlsx文件失败: {error_msg}"
        else:
            # 其他格式尝试自动识别
            try:
                df = pd.read_excel(file_path)
                print(f"  ℹ️  自动识别文件格式")
            except Exception as e:
                return None, f"不支持的文件格式(.{file_ext})，请使用.xls或.xlsx文件。错误: {str(e)}"
        
        if df is None or len(df.columns) == 0:
            return None, "无法读取Excel文件或文件为空"
        
        # 检查第一列是否是"全选"等废弃字段，如果是则删除整列
        if len(df.columns) > 0:
            first_col_name = df.columns[0]
            # 检查第一列名称是否包含"全选"、"选择"等关键词，或者是Unnamed（无名列）
            should_remove = False
            
            if isinstance(first_col_name, str):
                first_col_stripped = first_col_name.strip()
                
                # 特殊检查：如果第一列名包含多个常见表头词（说明CSV分割错误），不删除
                table_keywords = ['订单', '日期', '客户', '金额', '状态', '备注', '设计', '店铺']
                keyword_count = sum(1 for kw in table_keywords if kw in first_col_stripped)
                
                if keyword_count >= 3:  # 包含3个以上常见表头词，说明CSV分割错误
                    print(f"  ⚠️  警告：第一列包含多个表头名称，可能是CSV分隔符错误")
                    print(f"       第一列内容: {first_col_stripped[:100]}...")
                    print(f"       建议：在Excel中打开文件，另存为.xlsx格式后重新导入")
                    return None, "CSV文件分隔符不正确，所有列被合并为一列。请在Excel中打开文件，另存为.xlsx格式后重新导入。"
                
                # 检查是否是简单的废弃字段名
                if (first_col_stripped in ['全选', '选择', '√', '☑', '□', '', '勾选', 'checkbox'] or
                    (len(first_col_stripped) < 10 and ('全选' in first_col_stripped or '选择' in first_col_stripped))):
                    should_remove = True
            # 检查是否是Unnamed列（pandas自动生成的无名列）
            elif 'Unnamed' in str(first_col_name):
                should_remove = True
            
            if should_remove:
                print(f"  ℹ️  检测到第一列为废弃字段 '{first_col_name}'，已自动忽略该列")
                df = df.iloc[:, 1:]  # 删除第一列（竖着的整列）
        
        # 打印Excel中的所有列名，方便调试
        print(f"  📋 Excel文件包含 {len(df.columns)} 个列:")
        for i, col in enumerate(df.columns, 1):
            print(f"     {i}. '{col}'")
        
        # 验证必要的列是否存在（极度放宽，只要有数据即可）
        # 至少需要一个日期相关字段和一个订单号相关字段
        date_columns = [col for col in df.columns if '日期' in str(col)]
        order_columns = [col for col in df.columns if '订单' in str(col)]
        
        if not date_columns:
            available_cols = ', '.join([f"'{col}'" for col in df.columns])
            return None, (f"❌ 未找到日期相关的列（需要包含'日期'的列名）\n"
                         f"Excel中的列: {available_cols}\n"
                         f"提示: 请确保表格中有日期列（如'下单日期'）")
        
        if not order_columns:
            available_cols = ', '.join([f"'{col}'" for col in df.columns])
            return None, (f"❌ 未找到订单相关的列（需要包含'订单'的列名）\n"
                         f"Excel中的列: {available_cols}\n"
                         f"提示: 请确保表格中有订单列（如'订单号'或'订单主号'）")
        
        print(f"  ✅ 找到日期列: {date_columns}")
        print(f"  ✅ 找到订单列: {order_columns}")
        
        # 直接将原始字段存储到字典中
        processed_data = []
        for _, row in df.iterrows():
            record = {}
            # 将所有字段直接存储，保留原始字段名
            for col in df.columns:
                value = row[col]
                # 处理NaN值
                if pd.isna(value):
                    record[col] = ''
                elif isinstance(value, (int, float)):
                    record[col] = value
                else:
                    record[col] = str(value)
            
            # 添加系统字段
            record['payment_date'] = ''
            record['payment_source'] = ''
            record['match_status'] = '未匹配'
            
            processed_data.append(record)
        
        print(f"  ✅ 成功解析 {len(processed_data)} 行数据")
        return processed_data, None
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"  ❌ 解析文件异常:")
        print(f"     错误类型: {type(e).__name__}")
        print(f"     错误信息: {str(e)}")
        print(f"     详细堆栈:\n{error_detail}")
        return None, f"解析文件失败: {str(e)}"

def clean_wechat_value(value):
    """清理微信Excel中的值，去除反引号前缀"""
    if pd.isna(value):
        return ''
    value_str = str(value).strip()
    # 去除开头的反引号
    if value_str.startswith('`'):
        value_str = value_str[1:]
    return value_str.strip()

def parse_wechat_bill(file_path):
    """解析微信账单文件，保留所有原始字段"""
    try:
        # 根据文件扩展名选择解析方式
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, encoding='utf-8')
        else:
            df = pd.read_excel(file_path)
        
        # 验证必要的列是否存在
        required_columns = ['资金流水单号', '记账时间', '收支金额(元)']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return None, f"缺少必要的列: {', '.join(missing_columns)}"
        
        processed_data = []
        for _, row in df.iterrows():
            # 清理并获取金额字段
            amount_str = clean_wechat_value(row.get('收支金额(元)', '0'))
            
            # 尝试转换为float，如果失败则跳过这条记录
            try:
                amount = float(amount_str) if amount_str else 0.0
            except (ValueError, TypeError):
                continue  # 如果金额无法转换，跳过这条记录
            
            # 只处理收入为正数的记录
            if amount > 0:
                # 直接将原始字段存储到字典中
                record = {}
                for col in df.columns:
                    value = row[col]
                    # 清理值（去除反引号）
                    cleaned_value = clean_wechat_value(value)
                    # 处理NaN值
                    if cleaned_value == '':
                        record[col] = ''
                    elif isinstance(value, (int, float)) and not pd.isna(value):
                        record[col] = value
                    else:
                        record[col] = cleaned_value
                
                # 添加系统字段
                record['payment_source'] = '微信'
                record['payment_date'] = ''  # 会在对账时填充
                record['match_status'] = '未匹配'
                
                processed_data.append(record)
        
        return processed_data, None
        
    except Exception as e:
        return None, f"解析微信账单失败: {str(e)}"

def save_to_database(table_name, data, file_name):
    """保存数据到数据库，自动过滤重复记录
    返回: (saved_count, filtered_count) - 保存的记录数和过滤的记录数
    """
    if not data:
        return 0, 0
    
    conn = sqlite3.connect(DATABASE, timeout=10.0)
    cursor = conn.cursor()
    
    saved_count = 0
    filtered_count = 0
    
    try:
        # 获取表的列名（只获取一次，提高效率）
        cursor.execute(f"PRAGMA table_info({table_name})")
        table_columns = {col[1] for col in cursor.fetchall()}
        
        # 定义系统字段（用于去重时排除）
        system_fields = {'ID', 'id', 'file_name', 'upload_time', 'fetch_time', 
                        'payment_date', 'payment_source', 'match_status'}
        
        # 定义各表的去重关键字段（如果为空列表，则使用所有原始字段）
        duplicate_check_fields = {
            'system1_data': [],  # 使用所有原始字段
            'system2_data': [],  # 使用所有原始字段
            'wechat_bills': ['记账时间', '微信支付业务单号', '资金流水单号', '业务名称', 
                           '业务类型', '收支类型', '收支金额(元)', '业务凭证号'],
            'alipay_bills': ['账务流水号', '业务流水号', '商户订单号', '商品名称', 
                           '发生时间', '对方账号', '收入金额（+元）', '支出金额（-元）', 
                           '账户余额（元）', '交易渠道', '业务类型']
        }
        
        # 获取当前表的去重字段列表
        check_fields = duplicate_check_fields.get(table_name, [])
        
        for record in data:
            # 为每条记录添加文件名
            record_copy = record.copy()
            record_copy['file_name'] = file_name
            
            # 动态添加缺失的列
            for field_name in record_copy.keys():
                if field_name not in table_columns and field_name not in ['ID']:
                    # 自动添加新列
                    try:
                        # 根据值的类型确定列类型
                        value = record_copy[field_name]
                        if isinstance(value, (int, float)):
                            col_type = 'REAL'
                        else:
                            col_type = 'TEXT'
                        
                        # 列名如果包含特殊字符，需要用引号
                        if ' ' in field_name or '(' in field_name or '（' in field_name or '&' in field_name or '-' in field_name:
                            cursor.execute(f'ALTER TABLE {table_name} ADD COLUMN "{field_name}" {col_type}')
                        else:
                            cursor.execute(f'ALTER TABLE {table_name} ADD COLUMN {field_name} {col_type}')
                        table_columns.add(field_name)
                        print(f"  ✅ 自动添加列: {field_name} ({col_type})")
                    except sqlite3.OperationalError as e:
                        if 'duplicate column' not in str(e).lower() and 'already exists' not in str(e).lower():
                            print(f"  ⚠️  添加列失败 {field_name}: {str(e)}")
            
            # 只保留表中存在的字段，并排除ID字段（让数据库自动生成）
            filtered_record = {k: v for k, v in record_copy.items() 
                              if k in table_columns and k not in ['ID', 'id']}
            
            if filtered_record:
                # 确定用于去重检查的字段
                if check_fields:
                    # 使用指定的关键字段
                    duplicate_check_dict = {k: v for k, v in filtered_record.items() 
                                           if k in check_fields and k not in system_fields}
                else:
                    # 使用所有原始字段（排除系统字段）
                    duplicate_check_dict = {k: v for k, v in filtered_record.items() 
                                           if k not in system_fields}
                
                # 检查是否已存在相同记录
                is_duplicate = False
                if duplicate_check_dict:
                    # 构建查询条件
                    conditions = []
                    check_values = []
                    for col, val in duplicate_check_dict.items():
                        if ' ' in col or '(' in col or '（' in col or '&' in col or '-' in col:
                            col_quoted = f'"{col}"'
                        else:
                            col_quoted = col
                        
                        if val is None:
                            conditions.append(f"{col_quoted} IS NULL")
                        else:
                            conditions.append(f"{col_quoted} = ?")
                            check_values.append(val)
                    
                    if conditions:
                        query_check = f"SELECT COUNT(*) FROM {table_name} WHERE {' AND '.join(conditions)}"
                        cursor.execute(query_check, check_values)
                        count = cursor.fetchone()[0]
                        if count > 0:
                            is_duplicate = True
                            filtered_count += 1
                
                # 如果不是重复记录，则插入
                if not is_duplicate:
                    # 添加upload_time（北京时间）
                    if 'upload_time' in table_columns and 'upload_time' not in filtered_record:
                        filtered_record['upload_time'] = get_beijing_time_str()
                    
                    # 处理列名，如果包含特殊字符需要用引号括起来
                    quoted_columns = []
                    values = []
                    for col in filtered_record.keys():
                        if ' ' in col or '(' in col or '（' in col or '&' in col or '-' in col:
                            quoted_columns.append(f'"{col}"')
                        else:
                            quoted_columns.append(col)
                        values.append(filtered_record[col])
                    
                    columns = ', '.join(quoted_columns)
                    placeholders = ', '.join(['?' for _ in filtered_record])
                    query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
                    cursor.execute(query, values)
                    saved_count += 1
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"保存数据失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise e
    finally:
        conn.close()
    
    return saved_count, filtered_count

def fetch_alipay_data(start_date_str=None, end_date_str=None):
    """拉取支付宝数据
    
    Args:
        start_date_str: 起始日期，格式 'YYYY-MM-DD'，默认为 '2025-10-13'
        end_date_str: 结束日期，格式 'YYYY-MM-DD'，默认为今天
    """
    try:
        from datetime import datetime
        
        # 手动拉取：从2025-10-13到今天
        if start_date_str is None:
            start_date_str = '2025-10-13'
        if end_date_str is None:
            end_date_str = datetime.now().strftime('%Y-%m-%d')
        
        # 解析日期字符串为datetime对象
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 使用新的Web版支付宝拉取模块，传入日期范围
        success, message = fetch_alipay_data_for_web(start_date=start_date, end_date=end_date)
        
        # 记录更新时间
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        if success:
            cursor.execute('''
                INSERT OR REPLACE INTO data_updates 
                (data_type, last_update_time, update_count, status)
                VALUES ('alipay', ?, 
                        COALESCE((SELECT update_count FROM data_updates WHERE data_type='alipay'), 0) + 1, 
                        'success')
            ''', (get_beijing_time_str(),))
        else:
            cursor.execute('''
                INSERT OR REPLACE INTO data_updates 
                (data_type, last_update_time, update_count, status)
                VALUES ('alipay', ?, 
                        COALESCE((SELECT update_count FROM data_updates WHERE data_type='alipay'), 0), 
                        'failed')
            ''', (get_beijing_time_str(),))
        
        conn.commit()
        conn.close()
        
        return success, message
            
    except Exception as e:
        return False, f"拉取支付宝数据失败: {str(e)}"

def fetch_wechat_data(start_date_str=None, end_date_str=None):
    """拉取微信数据
    
    Args:
        start_date_str: 起始日期，格式 'YYYY-MM-DD'，默认为 '2025-10-15'
        end_date_str: 结束日期，格式 'YYYY-MM-DD'，默认为今天
    """
    try:
        from datetime import datetime
        
        # 手动拉取：从2025-10-15到今天
        if start_date_str is None:
            start_date_str = '2025-10-15'
        if end_date_str is None:
            end_date_str = datetime.now().strftime('%Y-%m-%d')
        
        # 解析日期字符串为datetime对象
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 使用Web版微信拉取模块，传入日期范围
        success, message = fetch_wechat_data_for_web(start_date=start_date, end_date=end_date)
        
        # 记录更新时间
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        if success:
            cursor.execute('''
                INSERT OR REPLACE INTO data_updates 
                (data_type, last_update_time, update_count, status)
                VALUES ('wechat', ?, 
                        COALESCE((SELECT update_count FROM data_updates WHERE data_type='wechat'), 0) + 1, 
                        'success')
            ''', (get_beijing_time_str(),))
        else:
            cursor.execute('''
                INSERT OR REPLACE INTO data_updates 
                (data_type, last_update_time, update_count, status)
                VALUES ('wechat', ?, 
                        COALESCE((SELECT update_count FROM data_updates WHERE data_type='wechat'), 0), 
                        'failed')
            ''', (get_beijing_time_str(),))
        
        conn.commit()
        conn.close()
        
        return success, message
            
    except Exception as e:
        return False, f"拉取微信数据失败: {str(e)}"

def init_default_alipay_data():
    """初始化默认的支付宝数据（2025-10-13开始）"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 检查是否已有数据
        cursor.execute("SELECT COUNT(*) FROM alipay_bills")
        count = cursor.fetchone()[0]
        
        if count == 0:
            print("初始化默认支付宝数据...")
            # 使用现有的解析器获取数据
            alipay_df = parse_alipay_bills()
            
            if not alipay_df.empty:
                for _, row in alipay_df.iterrows():
                    cursor.execute('''
                        INSERT INTO alipay_bills 
                        (transaction_id, merchant_order_id, payment_date, payment_source, amount, match_status)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        str(row['业务流水号']),
                        str(row['商户订单号']),
                        str(row['发生时间'])[:10],  # 只取日期部分
                        '支付宝',
                        float(row['收入金额（+元）']),
                        '未匹配'
                    ))
                
                # 记录初始化时间
                cursor.execute('''
                    INSERT INTO data_updates 
                    (data_type, last_update_time, update_count, status)
                    VALUES ('alipay', CURRENT_TIMESTAMP, 1, 'success')
                ''')
                
                conn.commit()
                print(f"✅ 已初始化 {len(alipay_df)} 条支付宝数据")
            else:
                print("⚠️ 没有可用的默认支付宝数据")
        
        conn.close()
    except Exception as e:
        print(f"❌ 初始化默认数据失败: {str(e)}")

def scheduled_alipay_fetch():
    """定时任务：拉取昨天的支付宝数据"""
    try:
        from datetime import datetime, timedelta
        print("🕐 执行定时任务：拉取支付宝数据")
        
        # 定时任务只拉取昨天的数据
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        success, message = fetch_alipay_data(start_date_str=yesterday, end_date_str=yesterday)
        
        if success:
            print(f"✅ 定时任务成功: {message}")
        else:
            print(f"❌ 定时任务失败: {message}")
    except Exception as e:
        print(f"❌ 定时任务异常: {str(e)}")

def scheduled_wechat_fetch():
    """定时任务：拉取昨天的微信数据"""
    try:
        from datetime import datetime, timedelta
        print("🕐 执行定时任务：拉取微信数据")
        
        # 定时任务只拉取昨天的数据
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        success, message = fetch_wechat_data(start_date_str=yesterday, end_date_str=yesterday)
        
        if success:
            print(f"✅ 定时任务成功: {message}")
        else:
            print(f"❌ 定时任务失败: {message}")
    except Exception as e:
        print(f"❌ 定时任务异常: {str(e)}")

def start_scheduler():
    """启动定时任务"""
    try:
        # 设置每天中午12点执行支付宝和微信拉取
        schedule.every().day.at("12:00").do(scheduled_alipay_fetch)
        schedule.every().day.at("12:00").do(scheduled_wechat_fetch)
        
        def run_scheduler():
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        
        # 在后台线程中运行定时任务
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        print("✅ 定时任务已启动：每天中午12:00自动拉取支付宝和微信数据")
    except Exception as e:
        print(f"❌ 启动定时任务失败: {str(e)}")

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """处理文件上传"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    file = request.files['file']
    file_type = request.form.get('file_type')
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'})
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)
        
        # 根据文件类型解析数据
        try:
            if file_type == 'system1':
                data, error = parse_system1_excel(file_path)
                if error:
                    return jsonify({'success': False, 'message': error})
                saved_count, filtered_count = save_to_database('system1_data', data, filename)
                if filtered_count > 0:
                    message = f"胡磊系统文件上传成功，共 {len(data)} 条记录，保存 {saved_count} 条，过滤重复 {filtered_count} 条"
                else:
                    message = f"胡磊系统文件上传成功，共保存 {saved_count} 条记录"
                
            elif file_type == 'system2':
                print(f"\n{'='*60}")
                print(f"📤 开始处理 PMS系统文件: {filename}")
                print(f"{'='*60}")
                data, error = parse_system2_excel(file_path)
                if error:
                    print(f"❌ 解析失败: {error}")
                    return jsonify({'success': False, 'message': error})
                print(f"✅ 解析成功，共 {len(data)} 条记录")
                saved_count, filtered_count = save_to_database('system2_data', data, filename)
                if filtered_count > 0:
                    message = f"PMS系统文件上传成功，共 {len(data)} 条记录，保存 {saved_count} 条，过滤重复 {filtered_count} 条"
                else:
                    message = f"PMS系统文件上传成功，共保存 {saved_count} 条记录"
                
            elif file_type == 'wechat':
                data, error = parse_wechat_bill(file_path)
                if error:
                    return jsonify({'success': False, 'message': error})
                saved_count, filtered_count = save_to_database('wechat_bills', data, filename)
                if filtered_count > 0:
                    message = f"微信账单上传成功，共 {len(data)} 条记录，保存 {saved_count} 条，过滤重复 {filtered_count} 条"
                else:
                    message = f"微信账单上传成功，共保存 {saved_count} 条记录"
                
            else:
                return jsonify({'success': False, 'message': '无效的文件类型'})
            
            # 删除临时文件
            os.remove(file_path)
            
            return jsonify({'success': True, 'message': message})
            
        except Exception as e:
            # 确保即使出错也删除临时文件
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass
            error_msg = str(e)
            # 对于数据库唯一约束错误，提供更友好的提示
            if 'UNIQUE constraint failed' in error_msg:
                if 'ID' in error_msg:
                    error_msg = '数据已存在或ID冲突。请确保Excel文件中的ID列不重复，或删除ID列让系统自动生成。'
                else:
                    error_msg = '数据已存在，可能存在重复记录。'
            return jsonify({'success': False, 'message': f'上传失败: {error_msg}'})
    
    return jsonify({'success': False, 'message': '不支持的文件格式'})

# 全局任务状态存储
fetch_tasks = {
    'alipay': {'status': 'idle', 'message': ''},
    'wechat': {'status': 'idle', 'message': ''}
}

def async_fetch_alipay():
    """异步拉取支付宝数据"""
    global fetch_tasks
    try:
        fetch_tasks['alipay']['status'] = 'running'
        fetch_tasks['alipay']['message'] = '正在拉取支付宝数据...'
        
        print("=" * 50)
        print("📞 [后台线程] 开始拉取支付宝数据")
        print("=" * 50)
        
        success, message = fetch_alipay_data()
        
        print(f"{'✅ 成功' if success else '❌ 失败'}")
        print(f"📝 消息: {message[:200]}...")
        print("=" * 50)
        
        fetch_tasks['alipay']['status'] = 'completed'
        fetch_tasks['alipay']['success'] = success
        fetch_tasks['alipay']['message'] = message
        
    except Exception as e:
        error_msg = f"拉取支付宝数据异常: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        traceback.print_exc()
        
        fetch_tasks['alipay']['status'] = 'error'
        fetch_tasks['alipay']['success'] = False
        fetch_tasks['alipay']['message'] = f"❌ 拉取失败\n\n错误信息: {error_msg}"

def async_fetch_wechat():
    """异步拉取微信数据"""
    global fetch_tasks
    try:
        fetch_tasks['wechat']['status'] = 'running'
        fetch_tasks['wechat']['message'] = '正在拉取微信数据...'
        
        print("=" * 50)
        print("📞 [后台线程] 开始拉取微信数据")
        print("=" * 50)
        
        success, message = fetch_wechat_data()
        
        print(f"{'✅ 成功' if success else '❌ 失败'}")
        print(f"📝 消息: {message[:200]}...")
        print("=" * 50)
        
        fetch_tasks['wechat']['status'] = 'completed'
        fetch_tasks['wechat']['success'] = success
        fetch_tasks['wechat']['message'] = message
        
    except Exception as e:
        error_msg = f"拉取微信数据异常: {str(e)}"
        print(f"❌ {error_msg}")
        import traceback
        traceback.print_exc()
        
        fetch_tasks['wechat']['status'] = 'error'
        fetch_tasks['wechat']['success'] = False
        fetch_tasks['wechat']['message'] = f"❌ 拉取失败\n\n错误信息: {error_msg}"

@app.route('/fetch_alipay', methods=['POST'])
def fetch_alipay():
    """拉取支付宝数据（异步）"""
    global fetch_tasks
    
    # 检查是否已有任务在运行
    if fetch_tasks['alipay']['status'] == 'running':
        return jsonify({
            'success': False,
            'message': '⚠️ 支付宝数据拉取任务正在进行中，请稍后再试'
        })
    
    # 启动后台线程
    thread = threading.Thread(target=async_fetch_alipay, daemon=True)
    thread.start()
    
    return jsonify({
        'success': True,
        'message': '✅ 支付宝数据拉取任务已启动\n\n任务在后台运行，不会阻塞其他操作。\n请稍后刷新页面查看结果。',
        'task_id': 'alipay'
    })

@app.route('/fetch_wechat', methods=['POST'])
def fetch_wechat():
    """拉取微信数据（异步）"""
    global fetch_tasks
    
    # 检查是否已有任务在运行
    if fetch_tasks['wechat']['status'] == 'running':
        return jsonify({
            'success': False,
            'message': '⚠️ 微信数据拉取任务正在进行中，请稍后再试'
        })
    
    # 启动后台线程
    thread = threading.Thread(target=async_fetch_wechat, daemon=True)
    thread.start()
    
    return jsonify({
        'success': True,
        'message': '✅ 微信数据拉取任务已启动\n\n任务在后台运行，不会阻塞其他操作。\n请稍后刷新页面查看结果。',
        'task_id': 'wechat'
    })

@app.route('/fetch_status/<task_id>', methods=['GET'])
def fetch_status(task_id):
    """查询拉取任务状态"""
    global fetch_tasks
    
    if task_id not in fetch_tasks:
        return jsonify({'error': '任务不存在'}), 404
    
    task = fetch_tasks[task_id]
    
    # 如果任务完成，返回结果并重置状态
    if task['status'] in ['completed', 'error']:
        result = {
            'status': task['status'],
            'success': task.get('success', False),
            'message': task.get('message', '')
        }
        # 重置状态为idle，允许下次拉取
        fetch_tasks[task_id] = {'status': 'idle', 'message': ''}
        return jsonify(result)
    
    # 任务仍在运行
    return jsonify({
        'status': task['status'],
        'message': task.get('message', '任务进行中...')
    })

def convert_db_to_excel_format(df, data_type):
    """将从数据库读取的数据转换为Excel原始格式"""
    if df.empty:
        return df
    
    if data_type == 'system1':
        # 将数据库字段转换为Excel字段
        result_df = pd.DataFrame({
            '日期': df['order_date'],
            '销售单号': df['order_number'],
            '店铺': df['shop_name'],
            '设计师': df['designer'],
            '客服': df['customer_service'],
            '建议销售价': df['cost'],
            '实际销售价': df['cost'] + df['profit'],  # 从成本和利润反推实际销售价
            '淘宝单号': df['transaction_id']
        })
        return result_df
    
    elif data_type == 'system2':
        # 将数据库字段转换为Excel字段
        result_df = pd.DataFrame({
            '下单日期': df['order_date'],
            '订单主号': df['order_number'],
            '店铺名称': df['shop_name'],
            '设计员': df['designer'],
            '厂家成本': df['cost'],
            '销售利润': df['profit'],
            '备注': df.get('remark', '')
        })
        return result_df
    
    return df

@app.route('/reconcile', methods=['POST'])
def reconcile():
    """执行对账 - 精简版实现"""
    try:
        print("\n" + "="*60)
        print("🔄 开始执行对账...")
        print("="*60)
        
        # 从数据库读取数据
        conn = sqlite3.connect(DATABASE)
        
        # 读取胡磊系统数据
        system1_df = pd.read_sql_query("SELECT * FROM system1_data", conn)
        print(f"📊 胡磊系统数据: {len(system1_df)} 条")
        
        # 读取 PMS系统数据
        system2_df = pd.read_sql_query("SELECT * FROM system2_data", conn)
        print(f"📊 PMS系统数据: {len(system2_df)} 条")
        
        # 读取微信数据
        wechat_df = pd.read_sql_query("SELECT * FROM wechat_bills", conn)
        print(f"💳 微信支付数据: {len(wechat_df)} 条")
        
        # 读取支付宝数据
        alipay_df = pd.read_sql_query("SELECT * FROM alipay_bills", conn)
        print(f"💳 支付宝数据: {len(alipay_df)} 条")
        
        conn.close()
        
        # 检查是否有可对账的数据
        if system1_df.empty and system2_df.empty:
            return jsonify({'success': False, 'message': '没有可对账的数据，请先导入胡磊系统或 PMS系统数据'})
        
        if wechat_df.empty and alipay_df.empty:
            return jsonify({'success': False, 'message': '没有支付数据，请先导入微信或支付宝数据'})
        
        # 执行对账
        result_df = perform_reconciliation(system1_df, system2_df, wechat_df, alipay_df)
        
        # 获取统计信息
        summary = get_reconciliation_summary(result_df)
        
        # 生成输出文件
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = os.path.join('reconciliation_results', f'result_{timestamp}')
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, '对账结果.xlsx')
        export_to_excel(result_df, output_file)
        output_file = os.path.abspath(output_file)
        
        # 保存对账结果统计到数据库
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO reconciliation_results 
            (result_file, total_records, matched_records, unmatched_records, match_rate, process_time)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            output_file,
            summary['total_records'],
            summary['matched_records'],
            summary['unmatched_records'],
            summary['match_rate'],
            get_beijing_time_str()
        ))
        
        conn.commit()
        result_id = cursor.lastrowid
        conn.close()
        
        print("\n" + "="*60)
        print("✅ 对账完成")
        print("="*60)
        
        return jsonify({
            'success': True,
            'message': f"对账完成！共 {summary['total_records']} 条记录，匹配 {summary['matched_records']} 条，匹配率 {summary['match_rate']}%",
            'data': {
                'total': summary['total_records'],
                'matched': summary['matched_records'],
                'unmatched': summary['unmatched_records'],
                'match_rate': summary['match_rate'],
                'download_id': result_id
            }
        })
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"\n❌ 对账失败:")
        print(error_detail)
        return jsonify({'success': False, 'message': f'对账失败: {str(e)}'})

@app.route('/download/<path:filename>')
def download_file(filename):
    """下载文件"""
    return send_file(filename, as_attachment=True)

@app.route('/download_reconciliation/<int:result_id>')
def download_reconciliation(result_id):
    """下载指定ID的对账结果文件"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT result_file FROM reconciliation_results WHERE id = ?
        """, (result_id,))
        result = cursor.fetchone()
        conn.close()

        if not result or not result[0]:
            return jsonify({'success': False, 'message': '未找到对应的对账结果'}), 404

        file_path = result[0]
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        if not os.path.exists(file_path):
            return jsonify({'success': False, 'message': '对账结果文件不存在'}), 404

        return send_file(file_path,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                         as_attachment=True,
                         download_name=os.path.basename(file_path))
    except Exception as e:
        return jsonify({'success': False, 'message': f'下载失败: {str(e)}'}), 500

@app.route('/reconciliation_status')
def get_reconciliation_status():
    """获取最新对账结果信息"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 获取最新的对账结果
        cursor.execute("""
            SELECT result_file, total_records, matched_records, unmatched_records, match_rate, process_time
            FROM reconciliation_results 
            ORDER BY process_time DESC 
            LIMIT 1
        """)
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            result_path = result[0]
            result_file_url = result_path.replace('\\', '/') if result_path else ''
            return jsonify({
                'success': True,
                'has_result': True,
                'result_file': result_file_url,
                'total_records': result[1],
                'matched_records': result[2],
                'unmatched_records': result[3],
                'match_rate': round(result[4], 2),
                'process_time': result[5]
            })
        else:
            return jsonify({
                'success': True,
                'has_result': False
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/export_reconciliation')
def export_reconciliation():
    """导出最新对账结果为Excel"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 获取最新的对账结果文件路径
        cursor.execute("""
            SELECT result_file 
            FROM reconciliation_results 
            ORDER BY process_time DESC 
            LIMIT 1
        """)
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return jsonify({'success': False, 'message': '没有找到对账结果'}), 404
        
        file_path = result[0]
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)

        if not os.path.exists(file_path):
            return jsonify({'success': False, 'message': '对账结果文件不存在'}), 404

        return send_file(file_path,
                        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        as_attachment=True,
                        download_name=os.path.basename(file_path))
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'导出失败: {str(e)}'}), 500

def get_column_name_mapping(data_type):
    """获取字段名映射（英文字段名 -> 中文字段名）"""
    mappings = {
        'system1': {
            'id': 'ID',
            'upload_time': '上传时间',
            'file_name': '文件名',
            'order_date': '日期',
            'order_number': '销售单号',
            'shop_name': '店铺',
            'file_name_field': '文件名称',
            'designer': '设计师',
            'customer_service': '客服',
            'cost': '建议销售价（成本）',
            'profit': '利润',
            'transaction_id': '淘宝单号',
            'payment_date': '付款日期',
            'payment_source': '付款来源',
            'match_status': '匹配状态'
        },
        'system2': {
            'id': 'ID',
            'upload_time': '上传时间',
            'file_name': '文件名',
            'order_date': '下单日期',
            'order_number': '订单主号',
            'shop_name': '店铺名称',
            'file_name_field': '文件名称',
            'designer': '设计员',
            'customer_service': '客服',
            'cost': '厂家成本',
            'profit': '销售利润',
            'transaction_id': '交易订单号',
            'remark': '备注',
            'payment_date': '付款日期',
            'payment_source': '付款来源',
            'match_status': '匹配状态'
        },
        'alipay': {
            'id': 'ID',
            'fetch_time': '拉取时间',
            'transaction_id': '业务流水号',
            'merchant_order_id': '商户订单号',
            'payment_date': '发生时间',
            'payment_source': '付款来源',
            'amount': '收入金额（+元）',
            'remark': '备注',
            'match_status': '匹配状态'
        },
        'wechat': {
            'id': 'ID',
            'upload_time': '上传时间',
            'file_name': '文件名',
            'transaction_id': '资金流水单号',
            'payment_date': '记账时间',
            'payment_source': '付款来源',
            'amount': '收支金额(元)',
            'remark': '备注',
            'match_status': '匹配状态'
        }
    }
    return mappings.get(data_type, {})

def get_display_order(data_type):
    """获取字段显示顺序"""
    orders = {
        'system1': ['id', 'order_date', 'order_number', 'shop_name', 'designer', 'customer_service', 'cost', 'profit', 'transaction_id', 'payment_date', 'payment_source', 'match_status', 'file_name', 'upload_time'],
        'system2': ['id', 'order_date', 'order_number', 'shop_name', 'designer', 'cost', 'profit', 'remark', 'transaction_id', 'payment_date', 'payment_source', 'match_status', 'file_name', 'upload_time'],
        'alipay': ['id', 'transaction_id', 'merchant_order_id', 'payment_date', 'amount', 'payment_source', 'remark', 'match_status', 'fetch_time'],
        'wechat': ['id', 'transaction_id', 'payment_date', 'amount', 'payment_source', 'remark', 'match_status', 'file_name', 'upload_time']
    }
    return orders.get(data_type, [])

@app.route('/view/<data_type>')
def view_data(data_type):
    """查看数据页面"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 确定表名和显示名称
        table_map = {
            'system1': ('system1_data', '胡磊系统订单'),
            'system2': ('system2_data', 'PMS 系统订单'),
            'alipay': ('alipay_bills', '支付宝账单'),
            'wechat': ('wechat_bills', '微信账单')
        }
        
        if data_type not in table_map:
            return "无效的数据类型", 404
        
        table_name, data_type_name = table_map[data_type]
        
        # 获取字段名映射和显示顺序
        column_mapping = get_column_name_mapping(data_type)
        display_order = get_display_order(data_type)
        
        # 获取页码
        page = int(request.args.get('page', 1))
        per_page = 50
        
        # 获取总数
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        total_count = cursor.fetchone()[0]
        total_pages = (total_count + per_page - 1) // per_page if total_count > 0 else 1
        
        # 获取分页数据
        offset = (page - 1) * per_page
        
        # 配置字段顺序
        column_orders = {
            'system1': ['ID', '日期', '销售单号', '销售状态', '文件名称', '建议销售价', '实际销售价', '备注', '吊牌', '工艺', '领标&吊粒（外发）', '现货', '合计成本', '利润率', '店铺', '客服', '设计师', '淘宝单号'],
            'system2': ['ID', '订单号', '下单日期', '昵称与客户', '订单主号', '文件名', '订单状态', '厂家成本', '销售利润', '金额', '支付状态', '包装费', '备注', '交货日期', '来源与下单', '设计员', '送货', '业务与营销', '后工艺', '代发货至', '外协与供应商', '已打印', '店铺名称', '印刷方式', '印面颜色'],
            'alipay': ['ID', '账务流水号', '业务流水号', '商户订单号', '商品名称', '发生时间', '对方账号', '收入金额（+元）', '支出金额（-元）', '账户余额（元）', '交易渠道', '业务类型'],
            'wechat': ['ID', '记账时间', '微信支付业务单号', '资金流水单号', '业务名称', '业务类型', '收支类型', '收支金额(元)', '账户结余(元)', '资金变更提交申请人', '备注', '业务凭证号']
        }
        
        column_order = column_orders.get(data_type, [])
        
        # 获取所有列名
        cursor.execute(f"PRAGMA table_info({table_name})")
        table_columns_info = cursor.fetchall()
        all_db_columns = [col[1] for col in table_columns_info]
        
        # 构建SELECT查询，直接选择所有列
        select_cols = []
        for col in all_db_columns:
            # 列名如果包含特殊字符，需要用引号括起来
            if ' ' in col or '(' in col or '（' in col or '&' in col or '-' in col:
                select_cols.append(f'"{col}"')
            else:
                select_cols.append(col)
        
        select_query = f"SELECT {', '.join(select_cols)} FROM {table_name} ORDER BY \"ID\" DESC LIMIT ? OFFSET ?"
        cursor.execute(select_query, (per_page, offset))
        rows = cursor.fetchall()
        
        # 构建数据
        data = []
        for row in rows:
            row_dict = {}
            for i, col_name in enumerate(all_db_columns):
                value = row[i]
                
                # 处理时间字段（已经是北京时间格式的字符串，直接显示）
                if col_name == 'upload_time':
                    if value:
                        row_dict['上传时间'] = str(value)
                elif col_name == 'fetch_time':
                    if value:
                        row_dict['拉取时间'] = str(value)
                elif col_name == 'payment_date':
                    row_dict['付款日期'] = str(value) if value else ''
                elif col_name == 'payment_source':
                    row_dict['付款来源'] = str(value) if value else ''
                elif col_name == 'match_status':
                    row_dict['匹配状态'] = str(value) if value else ''
                elif col_name == 'file_name':
                    row_dict['文件名称（上传文件）'] = str(value) if value else ''
                elif col_name == 'ID' or col_name == 'id':
                    row_dict['ID'] = value
                else:
                    # 原始字段直接使用原始列名
                    if value is None:
                        row_dict[col_name] = ''
                    elif isinstance(value, (int, float)):
                        row_dict[col_name] = value
                    else:
                        row_dict[col_name] = str(value)
            data.append(row_dict)
        
        # 系统字段列表（不在表格预览中显示）
        system_fields = ['付款日期', '付款来源', '匹配状态', '文件名称（上传文件）', '上传时间', '拉取时间',
                        'payment_date', 'payment_source', 'match_status', 'file_name', 'upload_time', 'fetch_time']
        
        # 确定要显示的列（按照用户指定的顺序，只显示原始Excel字段，排除系统字段）
        columns_to_display = []
        if data:  # 如果有数据，使用第一条记录判断列是否存在
            sample_dict = data[0]
            for col in column_order:
                # 只添加原始Excel字段，排除系统字段
                if col in sample_dict and col not in system_fields:
                    columns_to_display.append(col)
            
            # 不添加系统字段到显示列表
            
            # 添加其他未在指定顺序中的列（原始字段），排除系统字段
            for col in sorted(sample_dict.keys()):
                if col not in columns_to_display and col not in system_fields:
                    columns_to_display.append(col)
        else:
            # 如果没有数据，只显示字段顺序中的列（不包含系统字段）
            columns_to_display = [col for col in column_order if col not in system_fields]
        
        columns = columns_to_display
        
        conn.close()
        
        return render_template('view_data.html',
                             data_type=data_type,
                             data_type_name=data_type_name,
                             data=data,
                             columns=columns,
                             total_count=total_count,
                             page=page,
                             total_pages=total_pages)
        
    except Exception as e:
        return f"查看数据失败: {str(e)}", 500

@app.route('/status')
def get_status():
    """获取数据状态"""
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 检查表是否存在，如果不存在则创建
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='system1_data'")
        if not cursor.fetchone():
            init_database()
        
        # 统计各表的数据量（使用独立try-except确保单个表查询失败不影响其他表）
        try:
            cursor.execute("SELECT COUNT(*) FROM system1_data")
            system1_count = cursor.fetchone()[0]
        except Exception as e:
            print(f"统计system1_data失败: {str(e)}")
            system1_count = 0
        
        try:
            cursor.execute("SELECT COUNT(*) FROM system2_data")
            system2_count = cursor.fetchone()[0]
        except Exception as e:
            print(f"统计system2_data失败: {str(e)}")
            system2_count = 0
        
        try:
            cursor.execute("SELECT COUNT(*) FROM alipay_bills")
            alipay_count = cursor.fetchone()[0]
        except Exception as e:
            print(f"统计alipay_bills失败: {str(e)}")
            alipay_count = 0
        
        try:
            cursor.execute("SELECT COUNT(*) FROM wechat_bills")
            wechat_count = cursor.fetchone()[0]
        except Exception as e:
            print(f"统计wechat_bills失败: {str(e)}")
            wechat_count = 0
        
        # 获取支付宝数据最后更新时间
        try:
            cursor.execute("SELECT last_update_time FROM data_updates WHERE data_type='alipay' ORDER BY last_update_time DESC LIMIT 1")
            alipay_update_result = cursor.fetchone()
            alipay_last_update = alipay_update_result[0] if alipay_update_result else None
        except Exception as e:
            print(f"获取支付宝更新时间失败: {str(e)}")
            alipay_last_update = None
        
        # 获取微信数据最后更新时间
        try:
            cursor.execute("SELECT last_update_time FROM data_updates WHERE data_type='wechat' ORDER BY last_update_time DESC LIMIT 1")
            wechat_update_result = cursor.fetchone()
            wechat_last_update = wechat_update_result[0] if wechat_update_result else None
        except Exception as e:
            print(f"获取微信更新时间失败: {str(e)}")
            wechat_last_update = None
        
        # 获取最新对账结果信息（如果表存在这些列）
        recon_result = None
        try:
            cursor.execute("""
                SELECT id, result_file, total_records, matched_records, unmatched_records, match_rate, process_time
                FROM reconciliation_results 
                ORDER BY process_time DESC 
                LIMIT 1
            """)
            recon_result = cursor.fetchone()
        except sqlite3.OperationalError:
            # 如果表结构不匹配，忽略错误
            recon_result = None
        
        conn.close()
        
        response_data = {
            'system1_count': system1_count,
            'system2_count': system2_count,
            'alipay_count': alipay_count,
            'wechat_count': wechat_count,
            'alipay_last_update': alipay_last_update,
            'wechat_last_update': wechat_last_update
        }
        
        if recon_result:
            response_data['reconciliation'] = {
                'download_id': recon_result[0],
                'result_file': recon_result[1],
                'total_records': recon_result[2],
                'matched_records': recon_result[3],
                'unmatched_records': recon_result[4],
                'match_rate': round(recon_result[5], 2),
                'process_time': recon_result[6]
            }
        
        return jsonify(response_data)
    except Exception as e:
        return jsonify({
            'system1_count': 0,
            'system2_count': 0,
            'alipay_count': 0,
            'wechat_count': 0,
            'error': str(e)
        })

if __name__ == '__main__':
    init_database()
    init_default_alipay_data()
    
    # 可选：启动定时任务（注释掉以避免问题）
    # start_scheduler()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
