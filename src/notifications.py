import os
import requests
from dotenv import load_dotenv

load_dotenv()

def send_telegram_alert(source: str, url: str, confidence: str, reason: str, image_path: str = None):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram credentials not configured. Skipping alert.")
        return

    message = (
        f"🚨 *POTENTIAL CAT MATCH DETECTED!* 🚨\n\n"
        f"*Source:* {source}\n"
        f"*Confidence:* {confidence}\n"
        f"*URL:* {url}\n\n"
        f"*Reason:* {reason}"
    )

    if image_path and os.path.exists(image_path):
        url_api = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(image_path, 'rb') as f:
            files = {'photo': f}
            data = {'chat_id': chat_id, 'caption': message, 'parse_mode': 'Markdown'}
            res = requests.post(url_api, files=files, data=data)
    else:
        url_api = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {'chat_id': chat_id, 'text': message, 'parse_mode': 'Markdown'}
        res = requests.post(url_api, data=data)
    
    if not res.ok:
        print(f"Failed to send Telegram alert: {res.text}")
    else:
        print("Telegram notification sent successfully.")
