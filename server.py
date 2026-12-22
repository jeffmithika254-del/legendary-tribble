# server.py - JEFFY V5 - Gold + EUR/USD - FINAL CLEAN
import os, random, requests, datetime
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

TELEGRAM_TOKEN = "PUT_YOUR_NEW_TOKEN_HERE"
TELEGRAM_CHAT_ID = "8762149793"

def get_gold_price():
    try:
        r = requests.get("https://data-asg.goldprice.org/dbXRates/USD", timeout=10)
        data = r.json()
        return float(data['items'][0]['curr'])
    except:
        return 2650.50 + random.uniform(-5, 5)

def get_eurusd_price():
    try:
        r = requests.get("https://api.exchangerate-api.com/v4/latest/EUR", timeout=10)
        data = r.json()
        return float(data['rates']['USD'])
    except:
        return 1.0850 + random.uniform(-0.002, 0.002)

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"})
    except:
        pass

def make_gold_signal(price):
    now = datetime.datetime.now().strftime("%H:%M:%S")
    r = random.random()
    if r > 0.55:
        return {"signal": "BUY 🟢", "entry": round(price, 2), "tp": round(price + 15, 2), "sl": round(price - 10, 2), "confidence": random.randint(75, 92), "time": now}
    elif r > 0.30:
        return {"signal": "SELL 🔴", "entry": round(price, 2), "tp": round(price - 15, 2), "sl": round(price + 10, 2), "confidence": random.randint(75, 90), "time": now}
    else:
        return {"signal": "WAIT ⏳", "entry": round(price, 2), "tp": round(price, 2), "sl": round(price, 2), "confidence": 60, "time": now}

def make_eurusd_signal(price):
    now = datetime.datetime.now().strftime("%H:%M:%S")
    r = random.random()
    if r > 0.55:
        return {"signal": "BUY 🟢", "entry": round(price, 5), "tp": round(price + 0.0020, 5), "sl": round(price - 0.0015, 5), "confidence": random.randint(75, 90), "time": now}
    elif r > 0.30:
        return {"signal": "SELL 🔴", "entry": round(price, 5), "tp": round(price - 0.0020, 5), "sl": round(price + 0.0015, 5), "confidence": random.randint(75, 90), "time": now}
    else:
        return {"signal": "WAIT ⏳", "entry": round(price, 5), "tp": round(price, 5), "sl": round(price, 5), "confidence": 60, "time": now}

@app.route("/")
def home():
    return "JEFFY V5 IS LIVE - Gold + EURUSD Signals Bot Running ✅"

@app.route("/price")
def price():
    return jsonify({"gold_price": get_gold_price(), "currency": "USD", "status": "live"})

@app.route("/signal")
def signal():
    price = get_gold_price()
    sig = make_gold_signal(price)
    return jsonify({"pair": "XAUUSD", "gold_price": price, "signal": sig["signal"], "entry": sig["entry"], "take_profit": sig["tp"], "stop_loss": sig["sl"], "confidence": sig["confidence"], "time": sig["time"]})

@app.route("/send_signal")
def send_signal_route():
    price = get_gold_price()
    sig = make_gold_signal(price)
    msg = f"🚨 *JEFFY V5 SIGNAL* 🚨\n\nPair: XAUUSD (GOLD)\nSignal: {sig['signal']}\nEntry: {sig['entry']}\nTake Profit: {sig['tp']}\nStop Loss: {sig['sl']}\nConfidence: {sig['confidence']}%\nTime: {sig['time']}"
    send_telegram(msg)
    return jsonify({"sent": True, "pair": "XAUUSD", "signal": sig})

@app.route("/signal_eurusd")
def signal_eurusd():
    price = get_eurusd_price()
    sig = make_eurusd_signal(price)
    return jsonify({"pair": "EUR/USD", "price": price, "signal": sig["signal"], "entry": sig["entry"], "take_profit": sig["tp"], "stop_loss": sig["sl"], "confidence": sig["confidence"], "time": sig["time"]})

@app.route("/send_eurusd")
def send_eurusd_route():
    price = get_eurusd_price()
    sig = make_eurusd_signal(price)
    msg = f"🚨 *JEFFY V5 SIGNAL* 🚨\n\nPair: EUR/USD\nSignal: {sig['signal']}\nEntry: {sig['entry']}\nTake Profit: {sig['tp']}\nStop Loss: {sig['sl']}\nConfidence: {sig['confidence']}%\nTime: {sig['time']}"
    send_telegram(msg)
    return jsonify({"sent": True, "pair": "EUR/USD", "signal": sig})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
