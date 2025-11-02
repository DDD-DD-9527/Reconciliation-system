一、100% 必查：签名串构造是否完全符合规范（最核心原因）
APIv3 签名的核心是「签名串格式绝对正确」，任何字符错误（包括空格、换行、符号）都会导致签名无效。请对照脚本中的 create_signature 函数，逐一验证以下 3 点：
1. 签名串的固定格式（缺一不可）
签名串必须严格遵循：请求方法\n请求路径\n时间戳\n随机字符串\n请求体\n
每个部分用英文换行符 \n 分隔，不能用中文换行（\r\n）或空格；
结尾必须保留 1 个空的 \n（即使是 GET 请求、请求体为空，也要加最后的 \n）；
示例（正确的签名串结构，以你的账单接口为例）：
plaintext
GET
/v3/bill/tradebill?bill_date=2025-09-01&bill_type=ALL
1696200000
8a9f2b7d1c3e5f4g6h7i8j9k0l1m2n3o4
（这里是空行，即请求体为空，最后加\n）
2. 请求路径不能包含域名
仅保留「接口路径 + 参数」，绝对不能带 https://api.mch.weixin.qq.com 域名：
错误：https://api.mch.weixin.qq.com/v3/bill/tradebill?bill_date=2025-09-01
正确：/v3/bill/tradebill?bill_date=2025-09-01
（脚本中 url_path 变量必须是这种格式，检查你的代码是否误加了域名）
3. 请求体（body）处理（GET 请求需为空）
若为 GET 请求（如账单查询），body 必须为空字符串（""），不能传 None 或其他值；
若为 POST 请求，body 需是原始 JSON 字符串（不能是 Python 字典），且与请求时发送的 JSON 完全一致（包括空格、引号格式）。
二、快速验证：用官方工具确认签名是否正确
微信提供「APIv3 签名验证工具」，能直接判断你的签名是否有效，避免盲目改代码：
访问工具地址：微信支付 APIv3 签名验证
按工具提示输入以下信息（从你的脚本运行日志中复制，或手动构造）：
请求方法：GET
请求 URL：/v3/bill/tradebill?bill_date=2025-09-01&bill_type=ALL（仅路径 + 参数）
时间戳（timestamp）：脚本中生成的秒级时间戳（如 1696200000）
随机字符串（nonce_str）：脚本中生成的字符串（如 8a9f2b7d1c3e5f4g）
请求体（body）：""（空字符串）
签名结果（signature）：脚本中生成的 base64 编码签名
上传你的「商户公钥」：从 APIv3 证书压缩包中找到 apiclient_cert.pem，用文本编辑器打开，复制其中的公钥内容（包含 -----BEGIN CERTIFICATE----- 和 -----END CERTIFICATE-----），粘贴到工具中。
点击「验证」：若提示 “签名验证通过”，说明签名本身没问题；若提示 “签名验证失败”，工具会给出具体原因（如 “签名串格式错误”“时间戳过期”），按提示修改即可。
三、排查 Authorization 头的格式错误（细节杀手）
即使签名正确，Authorization 头的格式错误也会导致失败。请检查脚本中 auth_header 的构造是否完全符合以下模板：
正确格式（注意标点、引号、顺序）
python
运行
auth_header = (
    'WECHATPAY2-SHA256-RSA2048 mchid="1729393307",'  # 逗号后无空格
    'nonce_str="8a9f2b7d1c3e5f4g6h7i8j9k0l1m2n3o4",'  # 参数值用英文双引号
    'signature="abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",'
    'timestamp="1696200000",'
    'appid="wx3d05ec7ead6a3292"'  # 最后一个参数后无逗号
)
常见错误点（必须避免）
参数值未用英文双引号包裹（如 mchid=1729393307 错误）；
逗号后加了空格（如 mchid="123", nonce_str="456" 错误，应为 mchid="123",nonce_str="456"）；
参数顺序混乱（如 timestamp 放在 mchid 前面，必须按 mchid → nonce_str → signature → timestamp → appid 的顺序）；
最后一个参数后多了逗号（如 appid="wx3d05ec7ead6a3292", 错误）。
四、最后确认：私钥文件和时间戳有效性
私钥文件是否完整用文本编辑器打开 apiclient_key.pem，确认内容包含完整的头部和尾部：
plaintext
-----BEGIN PRIVATE KEY-----
（中间是私钥内容，每行64个字符，无多余空格）
-----END PRIVATE KEY-----
若缺少头部 / 尾部，或中间有多余空行 / 空格，私钥会加载失败（即使脚本提示 “加载成功”，也可能是部分加载，导致签名错误）；
绝对不能用 APIv2 的密钥（32 位字符串）替代，两者格式完全不同。
时间戳是否为秒级且同步
APIv3 要求时间戳是「当前时间的秒数」（如 1696200000），不能用毫秒（如 1696200000123）；
本地服务器时间与微信服务器时间差不能超过 5 分钟，否则会判定为 “时间戳过期”。可手动同步系统时间（Windows：右键任务栏时间 → 调整日期 / 时间 → 开启 “自动设置时间”）。


APIv3的密钥是qwertyuiopasdfghjklzxcvbnm123456
公钥ID： PUB_KEY_ID_0117293933072025101600192056000000

支付公钥是pub_key (1).pem