# server.py - JEFFY V5 - FINAL - NO WAIT - KENYA TIME - AUTO - Line 1
import os, requests, datetime, threading, time
from zoneinfo import ZoneInfo
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

TELEGRAM_TOKEN = "9097808242:AAENKHFVI3e8uTwr1CFTWCqTig6RIoundG8"
TELEGRAM_CHAT_ID = "8762149793"
TWELVE_KEY = "f91c60b28d9f4a2bbec27f41b7c62a37"
KENYA = ZoneInfo("Africa/Nairobi")

def kenya_time():
    return datetime.datetime.now(KENYA).strftime("%H:%M:%S")

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message})
    except:
        pass

def get_candles(symbol):
    try:
        url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval=1h&outputsize=100&apikey={TWELVE_KEY}"
        r = requests.get(url, timeout=15)
        data = r.json()
        if "values" not in data:
            return None
        candles = list(reversed(data["values"]))
        closes = [float(c["close"]) for c in candles]
        highs = [float(c["high"]) for c in candles]
        lows = [float(c["low"]) for c in candles]
        return {"closes": closes, "highs": highs, "lows": lows, "price": closes[-1]}
    except:
        return None

def ema(data, period):
    if len(data) < period:
        return sum(data) / len(data)
    k = 2 / (period + 1)
    ema_val = sum(data[:period]) / period
    for price in data[period:]:
        ema_val = price * k + ema_val * (1 - k)
    return ema_val

def rsi(data, period=14):
    if len(data) < period + 1:
        return 50
    gains = 0
    losses = 0
    for i in range(1, period + 1):
        diff = data[i] - data[i-1]
        if diff > 0:
            gains += diff
        else:
            losses += abs(diff)
    avg_gain = gains / period
    avg_loss = losses / period
    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def analyze(symbol, pair_name, tp_dist, sl_dist, decimals):
    candles = get_candles(symbol)
    now = kenya_time()
    if not candles:
        return {"pair": pair_name, "signal": "WAIT", "entry": 0, "tp": 0, "sl": 0, "confidence": 0, "time": now, "reasons": ["No data - Check Twelve Key"], "price": 0, "rsi": 0, "ema50": 0, "score": 0}
    closes = candles["closes"]
    highs = candles["highs"]
    lows = candles["lows"]
    price = candles["price"]
    ema50 = ema(closes, 50)
    rsi_val = rsi(closes, 14)
    last_high = max(highs[-11:-1])
    last_low = min(lows[-11:-1])
    bos_up = price > last_high
    bos_down = price < last_low
    score = 0
    reasons = []
    if price > ema50:
        score += 30
        reasons.append(f"Price ABOVE EMA50 ({round(ema50, decimals)}) = Uptrend")
    else:
        reasons.append(f"Price BELOW EMA50 ({round(ema50, decimals)}) = Downtrend")
    if rsi_val > 55:
        score += 25
        reasons.append(f"RSI {round(rsi_val,1)} > 55 = Buyers Strong")
    elif rsi_val < 45:
        reasons.append(f"RSI {round(rsi_val,1)} < 45 = Sellers Strong")
    else:
        score += 10
        reasons.append(f"RSI {round(rsi_val,1)} Neutral")
    if bos_up:
        score += 25
        reasons.append(f"BOS UP - Broke High {round(last_high, decimals)}")
    elif bos_down:
        reasons.append(f"BOS DOWN - Broke Low {round(last_low, decimals)}")
    else:
        score += 5
        reasons.append("No BOS - Inside Range")
    if price > ema50 and rsi_val > 55 and bos_up:
        score += 20
    elif price < ema50 and rsi_val < 45 and bos_down:
        score += 20
    if price > ema50 and rsi_val > 50 and score >= 70:
        signal = "BUY"
        tp = round(price + tp_dist, decimals)
        sl = round(price - sl_dist, decimals)
    elif price < ema50 and rsi_val < 50 and score >= 70:
        signal = "SELL"
        tp = round(price - tp_dist, decimals)
        sl = round(price + sl_dist, decimals)
    elif score >= 50 and price > ema50 and rsi_val > 50:
        signal = "BUY"
        tp = round(price + tp_dist, decimals)
        sl = round(price - sl_dist, decimals)
    elif score >= 50 and price < ema50 and rsi_val < 50:
        signal = "SELL"
        tp = round(price - tp_dist, decimals)
        sl = round(price + sl_dist, decimals)
    else:
        signal = "WAIT"
        tp = round(price, decimals)
        sl = round(price, decimals)
    return {"pair": pair_name, "signal": signal, "entry": round(price, decimals), "tp": tp, "sl": sl, "confidence": min(score, 95), "time": now, "reasons": reasons, "price": round(price, decimals), "rsi": round(rsi_val, 1), "ema50": round(ema50, decimals), "score": score}

@app.route("/")
def home():
    return "JEFFY V5 AUTO - Kenya Time - NO WAIT - LIVE"

@app.route("/signal")
def signal():
    return jsonify(analyze("XAU/USD", "XAUUSD", 15, 10, 2))

@app.route("/signal_eurusd")
def signal_eurusd():
    return jsonify(analyze("EUR/USD", "EUR/USD", 0.0020, 0.0015, 5))

@app.route("/send_signal")
def send_signal_route():
    data = analyze("XAU/USD", "XAUUSD", 15, 10, 2)
    if data['signal'] in ["BUY", "SELL"] and data['score'] >= 70:
        msg = f"JEFFY V5 REAL SIGNAL\n\nPair: XAUUSD (GOLD)\nSignal: {data['signal']}\nEntry: {data['entry']}\nTake Profit: {data['tp']}\nStop Loss: {data['sl']}\nScore: {data['score']}/100\nRSI: {data['rsi']}\nTime Kenya: {data['time']}\n\nReasons:\n" + "\n".join(data['reasons'])
        send_telegram(msg)
        return jsonify({"sent": True, "data": data})
    else:
        return jsonify({"sent": False, "reason": "WAIT - Not sent", "data": data})

@app.route("/send_eurusd")
def send_eurusd_route():
    data = analyze("EUR/USD", "EUR/USD", 0.0020, 0.0015, 5)
    if data['signal'] in ["BUY", "SELL"] and data['score'] >= 70:
        msg = f"JEFFY V5 REAL SIGNAL\n\nPair: EUR/USD\nSignal: {data['signal']}\nEntry: {data['entry']}\nTake Profit: {data['tp']}\nStop Loss: {data['sl']}\nScore: {data['score']}/100\nRSI: {data['rsi']}\nTime Kenya: {data['time']}\n\nReasons:\n" + "\n".join(data['reasons'])
        send_telegram(msg)
        return jsonify({"sent": True, "data": data})
    else:
        return jsonify({"sent": False, "reason": "WAIT - Not sent", "data": data})

@app.route("/send_all")
def send_all_route():
    gold = analyze("XAU/USD", "XAUUSD", 15, 10, 2)
    if gold['signal'] in ["BUY", "SELL"] and gold['score'] >= 70:
        msg1 = f"JEFFY V5 REAL SIGNAL\n\nPair: XAUUSD (GOLD)\nSignal: {gold['signal']}\nEntry: {gold['entry']}\nTake Profit: {gold['tp']}\nStop Loss: {gold['sl']}\nScore: {gold['score']}/100\nRSI: {gold['rsi']}\nTime Kenya: {gold['time']}\n\nReasons:\n" + "\n".join(gold['reasons'])
        send_telegram(msg1)
    eur = analyze("EUR/USD", "EUR/USD", 0.0020, 0.0015, 5)
    if eur['signal'] in ["BUY", "SELL"] and eur['score'] >= 70:
        msg2 = f"JEFFY V5 REAL SIGNAL\n\nPair: EUR/USD\nSignal: {eur['signal']}\nEntry: {eur['entry']}\nTake Profit: {eur['tp']}\nStop Loss: {eur['sl']}\nScore: {eur['score']}/100\nRSI: {eur['rsi']}\nTime Kenya: {eur['time']}\n\nReasons:\n" + "\n".join(eur['reasons'])
        send_telegram(msg2)
    return jsonify({"sent": True, "gold": gold, "eurusd": eur, "note": "WAIT not sent"})

def auto_loop():
    time.sleep(20)
    last_sent = {}
    while True:
        try:
            for symbol, name, tp_d, sl_d, dec in [("XAU/USD", "XAUUSD", 15, 10, 2), ("EUR/USD", "EUR/USD", 0.0020, 0.0015, 5)]:
                data = analyze(symbol, name, tp_d, sl_d, dec)
                key = name + data['signal']
                if data['score'] >= 70 and data['signal'] in ["BUY", "SELL"] and last_sent.get(name) != key:
                    msg = f"AUTO SIGNAL - JEFFY V5\n\nPair: {name}\nSignal: {data['signal']}\nEntry: {data['entry']}\nTake Profit: {data['tp']}\nStop Loss: {data['sl']}\nScore: {data['score']}/100\nRSI: {data['rsi']}\nTime Kenya: {data['time']}\n\nReasons:\n" + "\n".join(data['reasons'])
                    send_telegram(msg)
                    last_sent[name] = key
            time.sleep(1800)
        except:
            time.sleep(300)

threading.Thread(target=auto_loop, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
