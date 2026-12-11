import os
import threading
import time
import requests
from fastapi import FastAPI
from google import genai
import uvicorn

app = FastAPI()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
ALLOWED_ID = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "").strip()

@app.get("/")
def home():
    return {"status": "Mark-LVIII Cloud Online"}

def telegram_loop():
    if not BOT_TOKEN:
        return
    offset = 0
    base = f"https://api.telegram.org/bot{BOT_TOKEN}"
    while True:
        try:
            res = requests.get(f"{base}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=35).json()
            for item in res.get("result", []):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                chat_id = str(msg.get("chat", {}).get("id", ""))
                text = msg.get("text", "")
                if not text or (ALLOWED_ID and chat_id != ALLOWED_ID):
                    continue
                reply = client.models.generate_content(model="gemini-2.5-flash", contents=text).text
                requests.post(f"{base}/sendMessage", json={"chat_id": chat_id, "text": reply[:4000]})
        except Exception:
            time.sleep(3)

threading.Thread(target=telegram_loop, daemon=True).start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
