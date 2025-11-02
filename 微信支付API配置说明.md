# 微信支付API配置说明

## 📋 概述

本文档说明如何配置和使用微信支付APIv3来自动拉取账单数据。系统已实现从文件上传切换为API自动拉取模式。

## 🔧 必需配置（4项）

### 1. **MERCHANT_ID** (商户号)
- **说明**: 微信支付商户号，16位数字
- **示例**: `1729393307`
- **获取方式**: 微信支付商户平台 → 账户中心 → 商户信息

### 2. **CERT_SERIAL_NO** (证书序列号)
- **说明**: API证书序列号，用于签名验证
- **示例**: `490D865540D608F02C209843656978A9712ED836`
- **获取方式**: 
  - 方法1: 微信支付商户平台 → API安全 → API证书管理 → 查看证书序列号
  - 方法2: 使用OpenSSL命令查看证书
    ```bash
    openssl x509 -in apiclient_cert.pem -noout -serial
    ```

### 3. **PRIVATE_KEY_PATH** (私钥文件路径)
- **说明**: 商户API私钥文件的路径
- **示例**: `./apiclient_key.pem`
- **获取方式**:
  1. 微信支付商户平台 → API安全 → API证书管理
  2. 下载证书工具
  3. 运行证书工具，输入商户号和商户API密钥
  4. 生成包含私钥的证书文件包
- **注意**: 私钥文件格式为PEM，以 `-----BEGIN PRIVATE KEY-----` 开头

### 4. **API_V3_KEY** (APIv3密钥)
- **说明**: 用于解密回调数据（本系统暂未使用，但建议配置）
- **获取方式**: 微信支付商户平台 → API安全 → 设置APIv3密钥
- **格式**: 32个字符的字符串

## 📂 代码中的配置位置

### 主配置文件: `wechat_bill_fetcher.py`

```python
# ==================== 配置参数 ====================
MERCHANT_ID = "1729393307"  # 商户号
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"  # 证书序列号
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 私钥文件路径
DATABASE = 'reconciliation.db'
```

### 测试文件: `test_wechat_fundflow.py`

```python
# ==================== 配置参数 ====================
MERCHANT_ID = "1729393307"  # 商户号
CERT_SERIAL_NO = "490D865540D608F02C209843656978A9712ED836"  # 证书序列号
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 私钥文件路径
SAVE_DIR = "./wechat_bills"  # 保存目录
```

## 🔄 切换到另一个商户的步骤

### 1. 获取新商户的配置信息
从微信支付商户平台获取：
- 商户号
- API证书（包含证书序列号和私钥）

### 2. 下载并保存私钥文件
将 `apiclient_key.pem` 文件放到项目根目录，或修改 `PRIVATE_KEY_PATH` 指向新位置

### 3. 修改配置文件
编辑 `wechat_bill_fetcher.py`:
```python
MERCHANT_ID = "新的商户号"
CERT_SERIAL_NO = "新的证书序列号"
PRIVATE_KEY_PATH = "./apiclient_key.pem"  # 或新的路径
```

### 4. 测试连接
运行测试脚本验证配置：
```bash
python test_wechat_fundflow.py
```

## 🚀 功能说明

### 自动拉取模式
1. **手动拉取**: 前端点击"手动拉取微信数据"按钮
   - 拉取日期范围: 2025-10-15 至今天
   - 自动去重，避免重复数据

2. **定时拉取**: 每天中午12:00自动执行
   - 自动拉取前一天的数据
   - 后台线程运行，不影响系统其他功能

### 数据处理流程
1. 调用 `/v3/bill/fundflowbill` API申请账单
2. 获取下载地址（download_url）
3. 下载GZIP压缩文件
4. 解压并解析CSV格式数据
5. 清理反引号(`)前缀
6. 去重后保存到数据库

### 数据字段
微信资金账单包含以下字段：
- 记账时间
- 微信支付业务单号
- 资金流水单号
- 业务名称
- 业务类型
- 收支类型
- 收支金额(元)
- 账户结余(元)
- 资金变更提交申请人
- 备注
- 业务凭证号

## ⚙️ 高级配置

### 修改默认起始日期
编辑 `app.py` 中的 `fetch_wechat_data` 函数:
```python
def fetch_wechat_data(start_date_str=None, end_date_str=None):
    if start_date_str is None:
        start_date_str = '2025-10-15'  # 修改这里
```

### 修改定时任务时间
编辑 `app.py` 中的 `start_scheduler` 函数:
```python
schedule.every().day.at("12:00").do(scheduled_wechat_fetch)  # 修改时间
```

### 修改账单类型
目前默认拉取 `fundflowbill`（资金账单），如需拉取交易账单，可参考 `test_wechat_fundflow.py` 中的 `get_trade_bill` 函数。

## 🔒 安全建议

### 1. 私钥文件保护
- ✅ **DO**: 将私钥文件添加到 `.gitignore`
- ✅ **DO**: 设置文件权限为只读（chmod 400）
- ❌ **DON'T**: 将私钥提交到Git仓库
- ❌ **DON'T**: 在日志中打印私钥内容

### 2. 配置文件管理
推荐使用环境变量或独立配置文件：

创建 `wechat_config.json`:
```json
{
    "merchant_id": "1729393307",
    "cert_serial_no": "490D865540D608F02C209843656978A9712ED836",
    "private_key_path": "./apiclient_key.pem"
}
```

修改代码读取配置:
```python
import json

with open('wechat_config.json', 'r') as f:
    config = json.load(f)
    MERCHANT_ID = config['merchant_id']
    CERT_SERIAL_NO = config['cert_serial_no']
    PRIVATE_KEY_PATH = config['private_key_path']
```

### 3. 生产环境建议
- 使用环境变量存储敏感信息
- 启用API调用频率限制
- 定期更换API证书
- 监控异常请求

## 📖 API文档参考

### 官方文档
- [微信支付APIv3接入指引](https://pay.weixin.qq.com/wiki/doc/apiv3/index.shtml)
- [申请资金账单API](https://pay.weixin.qq.com/wiki/doc/apiv3/apis/chapter3_1_19.shtml)
- [下载账单API](https://pay.weixin.qq.com/wiki/doc/apiv3/apis/chapter3_1_8.shtml)

### 本项目相关文档
- `微信文档V3.md`: API详细说明和签名规则
- `test_wechat_fundflow.py`: API调用示例代码

## ❓ 常见问题

### Q1: 提示"私钥加载失败"
**A**: 检查：
1. 私钥文件路径是否正确
2. 私钥文件格式是否为PEM
3. 私钥文件权限是否可读

### Q2: API返回401错误
**A**: 检查：
1. 商户号是否正确
2. 证书序列号是否正确
3. 私钥是否与证书匹配
4. 系统时间是否准确（签名与时间戳相关）

### Q3: 提示"账单文件不存在"
**A**: 
- 当日账单次日才生成，建议在次日上午10点后拉取
- 检查该日期是否有实际交易

### Q4: 下载失败，状态码401
**A**: 
- 下载URL也需要签名，系统已实现（V3接口规则）
- 确保download_url在5分钟内使用

### Q5: 如何支持多商户？
**A**: 可以创建配置数组或配置文件，动态切换：
```python
MERCHANTS = {
    'merchant1': {
        'merchant_id': '...',
        'cert_serial_no': '...',
        'private_key_path': '...'
    },
    'merchant2': {
        'merchant_id': '...',
        'cert_serial_no': '...',
        'private_key_path': '...'
    }
}
```

## 📝 总结

### 核心配置（必须）
1. ✅ MERCHANT_ID (商户号)
2. ✅ CERT_SERIAL_NO (证书序列号)
3. ✅ PRIVATE_KEY_PATH (私钥文件路径)

### 可选配置
- API_V3_KEY (用于回调解密)
- DATABASE (数据库路径)
- 拉取日期范围
- 定时任务时间

### 切换商户只需3步
1. 获取新商户的配置信息
2. 更新配置文件
3. 测试验证

---

**最后更新**: 2025-11-01
**版本**: 1.0
**维护者**: 对账系统开发团队

