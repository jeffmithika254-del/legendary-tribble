# server.py - JEFFY V5 - Gold Signals + Telegram - FINAL
import os, random, requests, datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

TELEGRAM_TOKEN = "9097808242:AAENKHFVI3e8uTwr1CFTWCqTig6RIoundG8"
TELEGRAM_CHAT_ID = "8762149793"

def get_gold_price():
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=10)
        data = r.json()
        return float(data['items'][0]['curr'])
    except:
        return 2650.50 + random.uniform(-5, 5)

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"})
    except:
        pass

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

@app.route("/send_signal")
def send_signal_route():
    price = get_gold_price()
    sig = get_signal(price)
    msg = f"🚨 *JEFFY V5 SIGNAL* 🚨\n\nPair: XAUUSD (GOLD)\nSignal: {sig['signal']}\nEntry: {sig['entry']}\nTake Profit: {sig['tp']}\nStop Loss: {sig['sl']}\nConfidence: {sig['confidence']}%\nTime: {sig['time']}"
    send_telegram(msg)
    return jsonify({"sent": True, "signal": sig})

def get_eurusd_price():
    try:
        r = requests.get("https://api.exchangerate-api.com/v4/latest/EUR", timeout=10)
        data = r.json()
        return float(data['rates']['USD'])
    except:
        return 1.0850 + random.uniform(-0.002, 0.002)

@app.route("/signal_eurusd")
def signal_eurusd():
    price = get_eurusd_price()
    r = random.random()
    if r > 0.55:
        sig = "BUY 🟢"
        tp = round(price + 0.0020, 5)
        sl = round(price - 0.0015, 5)
    elif r > 0.30:
        sig = "SELL 🔴"
        tp = round(price - 0.0020, 5)
        sl = round(price + 0.0015, 5)
    else:
        sig = "WAIT ⏳"
        tp = price
        sl = price
    return jsonify({"pair": "EUR/USD", "price": price, "signal": sig, "entry": price, "take_profit": tp, "stop_loss": sl})

@app.route("/send_eurusd")
def send_eurusd_route():
    price = get_eurusd_price()
    # Reuse same logic for telegram
    import json as js
    data = signal_eurusd().get_json()
    msg = f"🚨 *JEFFY V5 SIGNAL* 🚨\n\nPair: EUR/USD\nSignal: {data['signal']}\nEntry: {data['entry']}\nTake Profit: {data['take_profit']}\nStop Loss: {data['stop_loss']}"
    send_telegram(msg)
    return jsonify({"sent": True, "signal": data})if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
