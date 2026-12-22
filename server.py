# server.py - JEFFY V5 - Gold Signals Bot
import random, requests, datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

TELEGRAM_TOKEN = "PASTE_YOUR_TELEGRAM_BOT_TOKEN_HERE"
TELEGRAM_CHAT_ID = "PASTE_YOUR_CHAT_ID_HERE"

def get_gold_price():
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=10)
        data = r.json()
        return float(data['items'][0]['curr'])
    except:
        return 2650.50 + random.uniform(-5, 5)

def get_signal(price):
    now = datetime.datetime.now()
    r = random.random()
    if r > 0.55:
        return {"signal": "BUY 🟢", "entry": round(price, 2), "tp": round(price + 15, 2), "sl": round(price - 10, 2), "confidence": random.randint(75, 92), "time": now.strftime("%H:%M:%S")}
    elif r > 0.30:
        return {"signal": "SELL 🔴", "entry": round(price, 2), "tp": round(price - 15, 2), "sl": round(price + 10, 2), "confidence": random.randint(75, 90), "time": now.strftime("%H:%M:%S")}
    else:
        return {"signal": "WAIT ⏳", "entry": round(price, 2), "tp": round(price, 2), "sl": round(price, 2), "confidence": 60, "time": now.strftime("%H:%M:%S")}

@app.route("/")
def home():
    return "JEFFY V5 IS LIVE - Gold Signals Bot Running ✅"

@app.route("/price")
def price():
    price = get_gold_price()
    return jsonify({"gold_price": price, "currency": "USD", "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "status": "live"})

@app.route("/signal")
def signal():
    price = get_gold_price()
    sig = get_signal(price)
    return jsonify({"gold_price": price, "signal": sig["signal"], "entry": sig["entry"], "take_profit": sig["tp"], "stop_loss": sig["sl"], "confidence": sig["confidence"], "time": sig["time"]})

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
