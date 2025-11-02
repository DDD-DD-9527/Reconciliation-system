# Excel格式兼容说明

## ✅ 支持的格式

系统2导入现在支持以下Excel格式：

| 格式 | 扩展名 | 引擎 | 说明 |
|------|--------|------|------|
| Excel 97-2003 | `.xls` | xlrd | 旧版本格式 |
| Excel 2007+ | `.xlsx` | openpyxl | 新版本格式（推荐） |
| Excel 启用宏 | `.xlsm` | openpyxl | 带宏的Excel文件 |

---

## 🔧 依赖库安装

### 检查是否已安装

```bash
pip list | grep xlrd
pip list | grep openpyxl
```

### 安装命令

```bash
# 安装xlrd（读取.xls文件）
pip install xlrd

# 安装openpyxl（读取.xlsx文件）
pip install openpyxl

# 一次性安装两个
pip install xlrd openpyxl
```

---

## 🎯 智能引擎选择

系统会根据文件扩展名自动选择合适的引擎：

### .xls文件
```python
文件: orders.xls
引擎: xlrd
控制台: ℹ️  使用xlrd引擎读取.xls文件
```

### .xlsx文件
```python
文件: orders.xlsx
引擎: openpyxl
控制台: ℹ️  使用openpyxl引擎读取.xlsx文件
```

---

## ⚠️ 常见错误

### 错误1：File is not a zip file

**原因**：使用openpyxl读取.xls文件

**解决**：✅ 已自动修复，系统会根据扩展名选择正确引擎

### 错误2：xlrd.biffh.XLRDError

**原因**：xlrd库未安装或版本过旧

**解决**：
```bash
pip install xlrd
```

### 错误3：No module named 'openpyxl'

**原因**：openpyxl库未安装

**解决**：
```bash
pip install openpyxl
```

---

## 📝 使用建议

### 推荐格式
✅ 使用 `.xlsx` 格式（Excel 2007+）
- 文件更小
- 功能更强
- 兼容性更好

### 如何转换
如果有 `.xls` 文件，可以：
1. 在Excel中打开
2. "另存为" → 选择 `.xlsx` 格式
3. 保存

**或者**：直接上传 `.xls` 文件，系统会自动处理！

---

## 🧪 测试

### 测试.xls文件
1. 准备一个 `.xls` 格式的系统2文件
2. 访问 http://localhost:5000
3. 选择系统2文件并导入
4. 控制台应显示：`ℹ️  使用xlrd引擎读取.xls文件`

### 测试.xlsx文件
1. 准备一个 `.xlsx` 格式的系统2文件
2. 访问 http://localhost:5000
3. 选择系统2文件并导入
4. 控制台应显示：`ℹ️  使用openpyxl引擎读取.xlsx文件`

---

## 💡 技术细节

### 引擎对比

| 特性 | xlrd | openpyxl |
|------|------|----------|
| 支持格式 | .xls | .xlsx, .xlsm |
| 读取速度 | 快 | 中等 |
| 写入支持 | ❌ | ✅ |
| 公式计算 | ❌ | ✅ |
| 样式读取 | 有限 | 完整 |

### 代码逻辑

```python
# 1. 提取文件扩展名
file_ext = file_path.lower().split('.')[-1]

# 2. 根据扩展名选择引擎
if file_ext == 'xls':
    df = pd.read_excel(file_path, engine='xlrd')
elif file_ext in ['xlsx', 'xlsm']:
    df = pd.read_excel(file_path, engine='openpyxl')
```

---

**更新日期**: 2025-11-01  
**版本**: 2.4.1  
**状态**: ✅ 已支持

