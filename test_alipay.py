import requests
import json
import time
import hashlib
import base64
import uuid
import os
import zipfile
from datetime import datetime, timedelta
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend

# 配置参数（支付宝信息）
APP_ID = "2021006100653683"  # 支付宝APPID
PRIVATE_KEY = """MIIEvAIBADANBgkqhkiG9w0BAQEFAASCBKYwggSiAgEAAoIBAQCA1FVNEhq+viLL/lrmbrKEcaScQJIJp+sM784B6Av6nDWvhkqIoSfUE3ECZZyKssH01040cysf9Ms6VZLfo0h4Md12KScwFUKtL9OwkarbOl6cDpu5LbgaqylxO7/D/O2f+1f2GQpfGdy+fdsS6hppnX1BHveWQqAOrvm3hEb+GbZk/htD8NeFpsQGuzh40coF6IpTxnwZjkbl0m23T05A/g1CZvEIkZNLdYsXQGRjdvbdN9xwR1/Ac0/NWdMYGfXsdOl2y1JYX2Bzo+6ROV7sAeEvlzURckpWrFF70rfgW6HmehikSzj3csA5+HJhIFH93Y7UYCM6u55JwkcZZa43AgMBAAECggEAG7qYKaCN9SRDpRi4RATrk6pKPf9/72gfJYewFaT2fxiETaVgAYx+YB1XI6bvTMMxEBwPjyaCz7wGyiWFGXGxtX02J6qv7p+E3HYA4G5aEhm8J2bVicQXblYM83xiyDJ2iwq0Yhn9q36LjszUDHwq9zSYsx2RONxaSw7KXP+xsBtWahWjSaXGJ/+WPLoxM/mHuMLeN7uGuCH1YVX66nGdHhIQEJ55wBcgK6aQvjaj/qPkCqVWoWzQmvGdYZmZYJdfphnL1t2hVYUrhDgLElBOPhikjgrPS4LgT1OzNSEyf3aSetbOLPuX8wC044WUmd6AYf1w9MktmThs5B7IRLcdAQKBgQC++6NBNPEl3rNfkswt4TASb5DZhKlRO0C0VUhz63jOXAqE5BTaFlDTP717iD4eh1nJDZlmZLHt23EjixUyUkc+X3D8VDwSWDEg4mW9Tn2OAKWbyRg/gFYUnHCl2tfY70igv9kE7IE7K5PFBMdQpMqnI7rdqmRP/4RvLuB1GboIwQKBgQCsr/Nq97ah508up9SCg2a0ULcGKvLyQHkZ2tmIiwnwmd5VQBywzCAmrbKJWx2sTUn042AnKKrb/nLLnX/91XQNE0ASJUFRSxZ0iQL4H5LTvkOT3HixJFN+K/yKeZc+UTRcs55Dhj+TU9zOMiJt7qh0lGm1FHUVysSqijWx2Vo89wKBgHTe9ruLk1qyWqBM7AfTeyB9B24lAZxFH0Z7vfe6DFZz+rfx/1SqPVHY+rJi4Gi8OVSQruP7EOtW03iFvzXpJdHkg/bV8WDkeUP/Z3UeWDUS7kVUHTOW7JZ2WXUVY+tMGuzMGhkqRbcY5re1Qed2wNDhS5QklnhiDAAh9peSY8bBAoGAW+ZDV5C+e8j6ZazhNhexx5IQ5NJkejF/gRfrnnPH9WgdXycAXcIz9gGIOvrnfrOfARkkKZLF4s+1zdBitfYrjW3KMh3rddTM/XWQw/UhkVf25LB29maLnGDSQ+tTZtGWWSMpvWurV79Qidc6ZWCV+3ykCL77VH6VTODClIRENp8CgYANvtchl/sUMvai6izvPEpRHbePVsA5vK2JsrcL7N3DRK71gFp0XedDz4RATqIEA+S5h4NqpFQY+4m94cXauKLyED4HHYRVuqQMBYXQCbWyL4aH4cNk0WSdE7cGL7L6eG2k8RdSObTivwVyffapEp4MedpkPWdQQ2bKfOuZxvG85w=="""  # 你的应用私钥
ALIPAY_PUBLIC_KEY = """MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAsTfpt3m2TsWCdqUnTXkZn1Mkxpl/6t3o6YXXJcluuwMzZReHpQRObQy7ZAp/I5weB306uyn1khW1gFmyM3tQTBDHLMMgGpw13Vp4vnwFAf/dDMTwNrgEA/7R+PirWxl0BSjYhhhJJvinUY5I9EMZynS7J1+Xs49NkOZ66H/rZgjoHwFo8+n03lvZ9Eo4OOM1rKE+j8V0VoKohQ+qHnI4NlP75+wfdl05t8wyZRCq508UheHEgkER4gg5dGeMw+a3lQqzuOEykAlamsP5Y/NfWQBef0arSADZgGOhZtomj3YcL8smEYtEfWpmbr8WkiUEAK5Cb6kBeQK92U5x6cUfOwIDAQAB"""  # 支付宝公钥
GATEWAY_URL = "https://openapi.alipay.com/gateway.do"  # 支付宝网关地址
TARGET_MONTH = "2025-10"  # 要拉取的月份（格式YYYY-MM）
SAVE_DIR = "./alipay_bills"  # 账单保存目录

# 创建保存目录  完成版
os.makedirs(SAVE_DIR, exist_ok=True)

def load_private_key_from_string(private_key_str):
    """从字符串加载私钥用于签名"""
    try:
        # 如果私钥没有PEM头，添加PKCS#1格式的头
        if not private_key_str.startswith("-----BEGIN"):
            private_key_str = f"-----BEGIN RSA PRIVATE KEY-----\n{private_key_str}\n-----END RSA PRIVATE KEY-----"
        
        private_key = serialization.load_pem_private_key(
            private_key_str.encode("utf-8"),
            password=None,
            backend=default_backend()
        )
        print("成功加载私钥")
        return private_key
    except Exception as e:
        print(f"加载私钥失败: {str(e)}")
        print("尝试其他格式...")
        
        # 尝试PKCS#8格式
        try:
            if not private_key_str.startswith("-----BEGIN"):
                private_key_str = f"-----BEGIN PRIVATE KEY-----\n{private_key_str}\n-----END PRIVATE KEY-----"
            
            private_key = serialization.load_pem_private_key(
                private_key_str.encode("utf-8"),
                password=None,
                backend=default_backend()
            )
            print("成功加载PKCS#8格式私钥")
            return private_key
        except Exception as e2:
            print(f"PKCS#8格式也失败: {str(e2)}")
            return None

def create_alipay_sign(private_key, params):
    """生成支付宝签名"""
    # 排序参数，排除sign参数
    sorted_params = sorted([(k, v) for k, v in params.items() if k != 'sign' and v])
    
    # 构建待签名字符串，不进行URL编码
    sign_parts = []
    for k, v in sorted_params:
        sign_parts.append(f"{k}={v}")
    
    sign_str = "&".join(sign_parts)
    
    print(f"🔍 待签名字符串: {sign_str}")
    
    # 使用私钥签名 (支付宝使用RSA2，即RSA+SHA256)
    from cryptography.hazmat.primitives import hashes
    signature = private_key.sign(
        sign_str.encode("utf-8"),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    
    # Base64编码
    return base64.b64encode(signature).decode("utf-8")

def load_auth_token():
    """加载授权令牌"""
    try:
        if os.path.exists('alipay_auth_token.json'):
            with open('alipay_auth_token.json', 'r', encoding='utf-8') as f:
                auth_info = json.load(f)
                return auth_info.get('app_auth_token')
        return None
    except Exception as e:
        print(f"加载授权令牌失败: {str(e)}")
        return None

def get_alipay_bill(bill_date, private_key):
    """拉取支付宝单天交易账单"""
    try:
        # 加载授权令牌
        auth_token = load_auth_token()
        
        # 构建请求参数
        params = {
            "app_id": APP_ID,
            "method": "alipay.data.dataservice.bill.downloadurl.query",
            "charset": "utf-8",
            "sign_type": "RSA2",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "version": "1.0",
            "biz_content": json.dumps({
                "bill_type": "signcustomer",
                "bill_date": bill_date
            })
        }
        
        # 如果有授权令牌，添加到参数中
        if auth_token:
            params["app_auth_token"] = auth_token
            print(f"🔑 使用授权令牌: {auth_token[:20]}...")
        else:
            print("⚠️ 未找到授权令牌，使用自调用模式")
        
        # 生成签名
        sign = create_alipay_sign(private_key, params)
        params["sign"] = sign
        
        print(f"正在拉取 {bill_date} 的支付宝账单...")
        
        # 将charset参数移到URL查询字符串中
        charset = params.pop('charset', 'utf-8')
        url_with_charset = f"{GATEWAY_URL}?charset={charset}"
        
        print(f"🔗 请求URL: {url_with_charset}")
        print(f"📋 请求参数: {json.dumps(params, indent=2, ensure_ascii=False)}")
        
        # 发送请求
        response = requests.post(
            url_with_charset,
            data=params,
            timeout=30
        )
        
        print(f"日期 {bill_date} 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"响应内容: {result}")
            
            # 解析响应
            if "alipay_data_dataservice_bill_downloadurl_query_response" in result:
                response_data = result["alipay_data_dataservice_bill_downloadurl_query_response"]
                if response_data.get("code") == "10000":
                    download_url = response_data.get("bill_download_url")
                    if download_url:
                        return download_url
                    else:
                        print(f"日期 {bill_date} 未获取到下载地址")
                else:
                    print(f"日期 {bill_date} 接口返回错误: {response_data.get('msg', '未知错误')}")
            else:
                print(f"日期 {bill_date} 响应格式异常: {result}")
        else:
            print(f"日期 {bill_date} 请求失败: {response.text}")
            
    except Exception as e:
        print(f"日期 {bill_date} 请求异常: {str(e)}")
    
    return None

def download_bill(download_url, save_path):
    """下载账单文件并解压ZIP文件"""
    try:
        response = requests.get(download_url, timeout=60)
        
        # 先保存ZIP文件
        zip_path = save_path.replace('.csv', '.zip')
        with open(zip_path, "wb") as f:
            f.write(response.content)
        print(f"ZIP文件已保存: {zip_path}")
        
        # 解压ZIP文件
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                file_list = zip_ref.namelist()
                print(f"ZIP文件包含: {file_list}")
                
                # 解压所有文件
                for file_name in file_list:
                    # 读取文件内容（使用GBK编码）
                    content = zip_ref.read(file_name)
                    
                    # 尝试解码为UTF-8，如果失败则使用GBK
                    try:
                        decoded_content = content.decode('utf-8')
                    except UnicodeDecodeError:
                        decoded_content = content.decode('gbk')
                    
                    # 保存为CSV文件
                    csv_file_name = file_name.replace('交易明细', 'bill').replace('(', '').replace(')', '')
                    csv_path = os.path.join(os.path.dirname(save_path), f"alipay_{csv_file_name}")
                    
                    with open(csv_path, 'w', encoding='utf-8') as csv_file:
                        csv_file.write(decoded_content)
                    
                    print(f"CSV文件已保存: {csv_path}")
                
                # 删除ZIP文件
                os.remove(zip_path)
                print(f"临时ZIP文件已删除: {zip_path}")
                
        except zipfile.BadZipFile:
            print("文件不是有效的ZIP格式，直接保存为CSV")
            with open(save_path, "wb") as f:
                f.write(response.content)
            print(f"账单已保存: {save_path}")
        
        return True
    except Exception as e:
        print(f"下载失败: {str(e)}")
        return False

def get_monthly_bills():
    """拉取指定日期范围的账单"""
    # 查询10月10号到10月18号
    first_day = datetime(2025, 10, 9)
    last_day = datetime(2025, 10, 18)
    
    # 加载私钥
    private_key = load_private_key_from_string(PRIVATE_KEY)
    if not private_key:
        print("私钥加载失败，请检查私钥格式")
        return
    
    # 按天循环拉取
    current_day = first_day
    while current_day <= last_day:
        bill_date = current_day.strftime("%Y-%m-%d")  # 修改为 YYYY-MM-DD 格式
        print(f"\n开始拉取 {bill_date} 的账单...")
        
        # 获取账单下载地址
        download_url = get_alipay_bill(bill_date, private_key)
        
        # 下载账单
        if download_url:
            save_path = os.path.join(SAVE_DIR, f"alipay_bill_{bill_date.replace('-', '')}.csv")
            download_bill(download_url, save_path)
        
        # 避免请求过于频繁
        time.sleep(2)
        
        # 下一天
        current_day += timedelta(days=1)

def test_connection():
    """测试连接和配置"""
    print("=== 支付宝账单拉取工具 ===")
    print(f"APP ID: {APP_ID}")
    print(f"目标月份: {TARGET_MONTH}")
    print(f"保存目录: {SAVE_DIR}")
    print(f"网关地址: {GATEWAY_URL}")
    
    # 检查私钥
    private_key = load_private_key_from_string(PRIVATE_KEY)
    if private_key:
        print("✓ 私钥加载成功")
    else:
        print("✗ 私钥加载失败")
        return False
    
    return True

if __name__ == "__main__":
    print("开始测试支付宝账单拉取...")
    
    if test_connection():
        print(f"\n开始拉取 {TARGET_MONTH} 月份的支付宝账单...")
        get_monthly_bills()
        print("\n所有日期的账单拉取任务已完成")
    else:
        print("配置检查失败，请检查你的密钥和APPID设置")
