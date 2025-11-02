# 支付宝API配置说明文档

## 📋 概述

本文档详细说明调用支付宝API（账单查询）所需的所有配置项，适用于切换到其他商户账号或新商户接入。

---

## 🔑 必需配置项

### 1. APP_ID（应用ID）
- **说明**：支付宝开放平台创建应用后分配的唯一标识
- **格式**：纯数字，通常16位
- **示例**：`2021006100653683`
- **获取方式**：
  1. 登录 [支付宝开放平台](https://open.alipay.com/)
  2. 进入"控制台" → "我的应用"
  3. 选择或创建应用，在应用详情页可看到 APPID

**代码中的位置**：
```python
# alipay_web_fetcher.py (第24行)
APP_ID = "2021006100653683"

# test_alipay.py (第15行)
APP_ID = "2021006100653683"
```

---

### 2. PRIVATE_KEY（应用私钥）
- **说明**：用于对请求参数进行签名，证明请求来自应用方
- **格式**：RSA私钥（PKCS#1 或 PKCS#8 格式）
- **长度**：通常为2048位
- **重要性**：⚠️ **绝对机密**，不可泄露给第三方

**示例格式**：
```
MIIEvAIBADANBgkqhkiG9w0BAQEFAASCBKYwggSiAgEAAoIBAQCA1FVN...
（完整私钥字符串，约1700字符）
```

**获取方式**：
1. 使用支付宝提供的密钥生成工具生成密钥对
2. 工具下载：[支付宝密钥生成工具](https://opendocs.alipay.com/common/02kipl)
3. 生成后得到：
   - **应用私钥（Private Key）**：保存在本地，用于签名 ← 本配置项
   - **应用公钥（Public Key）**：需要上传到支付宝开放平台

**代码中的位置**：
```python
# alipay_web_fetcher.py (第25行)
PRIVATE_KEY = """MIIEvAIBADANBgkqhkiG9w0..."""

# test_alipay.py (第16行)
PRIVATE_KEY = """MIIEvAIBADANBgkqhkiG9w0..."""
```

**密钥格式说明**：
代码支持两种格式：
- PKCS#1：以 `-----BEGIN RSA PRIVATE KEY-----` 开头
- PKCS#8：以 `-----BEGIN PRIVATE KEY-----` 开头

如果只有密钥字符串（无 `-----BEGIN` 头），代码会自动添加。

---

### 3. GATEWAY_URL（支付宝网关地址）
- **说明**：支付宝API的统一请求入口
- **格式**：固定URL
- **值**：`https://openapi.alipay.com/gateway.do`
- **特殊情况**：
  - 沙箱环境：`https://openapi-sandbox.dl.alipaydev.com/gateway.do`

**代码中的位置**：
```python
# alipay_web_fetcher.py (第26行)
GATEWAY_URL = "https://openapi.alipay.com/gateway.do"

# test_alipay.py (第18行)
GATEWAY_URL = "https://openapi.alipay.com/gateway.do"
```

---

## 🔓 可选配置项

### 4. app_auth_token（应用授权令牌）
- **说明**：第三方应用代替商家调用API时使用
- **使用场景**：ISV（第三方服务商）代商家调用
- **格式**：字符串，通常以日期开头
- **示例**：`202004BB9d3901a7d39d4350a49fb00000000001`
- **有效期**：通常为1年

**是否必需**：
- ✅ **自己的应用调用自己的账单**：不需要
- ❌ **第三方应用代商家调用**：需要

**获取方式**：
1. 商家授权第三方应用后，支付宝会回调通知
2. 从回调通知中提取 `app_auth_token`
3. 保存到文件 `alipay_auth_token.json`

**代码中的处理**：
```python
# alipay_web_fetcher.py (第72-82行)
def load_auth_token():
    """加载授权令牌"""
    try:
        if os.path.exists('alipay_auth_token.json'):
            with open('alipay_auth_token.json', 'r', encoding='utf-8') as f:
                auth_info = json.load(f)
                return auth_info.get('app_auth_token')
        return None
    except Exception as e:
        print(f"⚠️ 加载授权令牌失败: {str(e)}")
        return None
```

**文件格式**（`alipay_auth_token.json`）：
```json
{
  "app_auth_token": "202004BB9d3901a7d39d4350a49fb00000000001",
  "app_refresh_token": "202004BB81e2730b7ecc4295a551e00000000001",
  "expires_in": 31536000,
  "re_expires_in": 32140800,
  "auth_time": "2020-04-23 00:42:32"
}
```

---

### 5. ALIPAY_PUBLIC_KEY（支付宝公钥）
- **说明**：用于验证支付宝返回数据的签名（可选）
- **使用场景**：如果需要严格验证响应签名
- **格式**：RSA公钥字符串
- **当前代码**：未实现签名验证，暂不需要

**获取方式**：
1. 登录支付宝开放平台
2. 进入应用详情 → "开发信息" → "接口加签方式"
3. 查看"支付宝公钥"（注意不是应用公钥）

**代码中的位置**：
```python
# test_alipay.py (第17行)
ALIPAY_PUBLIC_KEY = """MIIBIjANBgkqhkiG9w0..."""
```

---

## 📁 配置文件结构

### 当前实现方式
配置直接写在代码中（硬编码）：
```
alipay_web_fetcher.py  ← 主要业务逻辑，配置在第24-26行
test_alipay.py         ← 测试脚本，配置在第15-18行
```

### 可选配置文件（未实现，但可扩展）
```
alipay_config.json     ← 主配置文件
alipay_auth_token.json ← 授权令牌（自动生成）
apiclient_key.pem      ← 应用私钥（PEM格式文件）
```

---

## 🔄 切换商户配置步骤

### 方法1：修改代码（当前方式）

1. **获取新商户的配置信息**：
   - APP_ID（新商户应用的APPID）
   - PRIVATE_KEY（新商户应用的私钥）

2. **修改配置文件**：
   ```python
   # 编辑 alipay_web_fetcher.py
   APP_ID = "新商户的APPID"
   PRIVATE_KEY = """新商户的私钥字符串"""
   ```

3. **删除旧的授权令牌**（如果存在）：
   ```bash
   rm alipay_auth_token.json
   ```

4. **重启应用**：
   ```bash
   python app.py
   ```

### 方法2：环境变量（推荐，需修改代码）

修改代码读取环境变量：
```python
import os

APP_ID = os.getenv('ALIPAY_APP_ID', '默认APPID')
PRIVATE_KEY = os.getenv('ALIPAY_PRIVATE_KEY', '默认私钥')
```

使用时设置环境变量：
```bash
export ALIPAY_APP_ID="2021006100653683"
export ALIPAY_PRIVATE_KEY="MIIEvAIBADA..."
python app.py
```

### 方法3：配置文件（推荐，需修改代码）

创建 `alipay_config.json`：
```json
{
  "app_id": "2021006100653683",
  "private_key": "MIIEvAIBADANBgkqhkiG9w0...",
  "gateway_url": "https://openapi.alipay.com/gateway.do",
  "use_auth_token": false
}
```

修改代码读取配置：
```python
import json

def load_config():
    with open('alipay_config.json', 'r', encoding='utf-8') as f:
        return json.load(f)

config = load_config()
APP_ID = config['app_id']
PRIVATE_KEY = config['private_key']
```

---

## 🛠️ 调用的API接口

当前代码使用的接口：

### alipay.data.dataservice.bill.downloadurl.query
- **功能**：查询账单下载地址
- **文档**：https://opendocs.alipay.com/open/028woa
- **权限要求**：需要开通"账单查询"产品功能
- **请求参数**：
  ```json
  {
    "bill_type": "signcustomer",  // 签约商户账单
    "bill_date": "2025-10-22"     // 账单日期
  }
  ```

---

## ✅ 配置检查清单

切换商户前，请确认：

- [ ] 已获取新商户的 APP_ID
- [ ] 已获取新商户的应用私钥（PRIVATE_KEY）
- [ ] 已在支付宝开放平台上传对应的应用公钥
- [ ] 已开通"账单查询"产品功能
- [ ] 如果是第三方代调用，已获取 app_auth_token
- [ ] 已删除旧商户的 alipay_auth_token.json（如有）
- [ ] 已测试新配置（运行 test_alipay.py）

---

## 🔐 安全建议

1. **私钥保护**：
   - ❌ 不要提交到 Git 仓库
   - ❌ 不要打印到日志
   - ✅ 使用环境变量或加密配置文件
   - ✅ 设置文件权限为只读（chmod 400）

2. **授权令牌**：
   - ✅ 定期刷新（使用 app_refresh_token）
   - ✅ 过期后重新授权
   - ✅ 记录授权时间，提前续期

3. **网络安全**：
   - ✅ 使用 HTTPS 调用 API
   - ✅ 验证服务器证书
   - ✅ 设置合理的超时时间

---

## 📞 常见问题

### Q1: 如何判断是否需要 app_auth_token？
**A**: 
- 自己的应用调用自己的账单：不需要
- 第三方应用（ISV）代商家调用：需要

当前代码逻辑：
```python
# 如果有授权令牌，添加到参数中
if auth_token:
    params["app_auth_token"] = auth_token
```

### Q2: 私钥格式不对怎么办？
**A**: 代码支持自动识别 PKCS#1 和 PKCS#8 格式，如果加载失败：
1. 检查私钥字符串是否完整
2. 尝试添加或删除 PEM 头尾
3. 使用支付宝工具重新生成

### Q3: 报错"权限不足"或"无权限使用该接口"
**A**: 
1. 检查应用是否签约了"账单查询"产品
2. 登录支付宝开放平台 → 应用详情 → 产品绑定
3. 添加"账单查询"并签约

### Q4: 如何测试配置是否正确？
**A**: 运行测试脚本：
```bash
python test_alipay.py
```
成功则输出：
```
成功加载私钥
正在拉取 2025-10-22 的支付宝账单...
响应状态码: 200
```

---

## 📚 相关文档

- [支付宝开放平台文档](https://opendocs.alipay.com/)
- [账单查询API文档](https://opendocs.alipay.com/open/028woa)
- [密钥生成工具](https://opendocs.alipay.com/common/02kipl)
- [第三方应用授权说明](https://opendocs.alipay.com/isv/10467)

---

## 📝 配置模板

```python
# ============= 支付宝API配置 =============
# 必需配置
APP_ID = "你的APPID"                    # 16位数字
PRIVATE_KEY = """你的应用私钥"""          # 完整私钥字符串
GATEWAY_URL = "https://openapi.alipay.com/gateway.do"

# 可选配置
# 如果是第三方应用代调用，需要将授权令牌保存到文件：
# alipay_auth_token.json
# ========================================
```

---

**文档版本**：v1.0  
**更新日期**：2025-11-01  
**适用代码**：alipay_web_fetcher.py, test_alipay.py

