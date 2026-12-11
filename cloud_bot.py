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
    return {
        "status": "Mark-LVIII Cloud Online",
        "telegram_configured": bool(BOT_TOKEN),
        "allowed_id_set": bool(ALLOWED_ID),
    }

def telegram_loop():
    if not BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN is missing!", flush=True)
        return
    base = f"https://api.telegram.org/bot{BOT_TOKEN}"
    requests.get(f"{base}/deleteWebhook", timeout=15)
    print("Telegram bot polling started...", flush=True)
    offset = 0
    while True:
        try:
            res = requests.get(
                f"{base}/getUpdates",
                params={"timeout": 30, "offset": offset},
                timeout=35,
            ).json()
            if not res.get("ok"):
                print(f"Telegram API error: {res}", flush=True)
                time.sleep(5)
                continue
            for item in res.get("result", []):
                offset = item["update_id"] + 1
                msg = item.get("message", {})
                chat_id = str(msg.get("chat", {}).get("id", ""))
                text = msg.get("text", "")
                if not text:
                    continue
                if ALLOWED_ID and chat_id != ALLOWED_ID:
                    print(f"Blocked unauthorized chat_id: {chat_id}", flush=True)
                    continue
                reply = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=text,
                ).text
                requests.post(
                    f"{base}/sendMessage",
                    json={"chat_id": chat_id, "text": reply[:4000]},
                )
        except Exception as e:
            print(f"Telegram loop error: {e}", flush=True)
            time.sleep(3)

threading.Thread(target=telegram_loop, daemon=True).start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
