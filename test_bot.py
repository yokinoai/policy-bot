
import requests
import json
from datetime import datetime

# 这是你刚才提供的 Webhook 地址
webhook_url = "https://open.feishu.cn/open-apis/bot/v2/hook/32a17687-8a64-4692-923e-72e29262e2d8"

def send_feishu_msg(text):
    headers = {
        "Content-Type": "application/json"
    }
    # 构造飞书需要的消息格式
    data = {
        "msg_type": "text",
        "content": {
            "text": text
        }
    }
    
    try:
        # 发送 POST 请求
        response = requests.post(webhook_url, headers=headers, data=json.dumps(data))
        
        # 打印发送结果
        print(f"发送状态码: {response.status_code}")
        print(f"飞书返回信息: {response.text}")
        
    except Exception as e:
        print(f"发送出错: {e}")

if __name__ == "__main__":
    # ⚠️ 重要：这里的“通知”两个字必须和你飞书机器人设置的【安全关键词】完全一致！
    # 如果你设置的是别的词，请修改下面这句话。
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = f"通知：你好！这是来自 Python 的第一条测试消息，当前时间：{now_str}"
    
    print("开始发送测试消息...")
    send_feishu_msg(msg)