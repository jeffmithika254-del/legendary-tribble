# server.py - JEFFY V6 - FULL BRAIN - ALL SKILLS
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

def kenya_now():
    return datetime.datetime.now(KENYA)

def kenya_time():
    return kenya_now().strftime("%H:%M:%S")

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
        opens = [float(c["open"]) for c in candles]
        return {"closes": closes, "highs": highs, "lows": lows, "opens": opens, "candles": candles, "price": closes[-1]}
    except:
        return None

def ema(data, period):
    if len(data) < period:
        return sum(data) / len(data)
    k = 2 / (period + 1)
    v = sum(data[:period]) / period
    for p in data[period:]:
        v = p * k + v * (1 - k)
    return v

def rsi(data, period=14):
    if len(data) < period + 1:
        return 50
    gains = 0
    losses = 0
    for i in range(1, period + 1):
        d = data[i] - data[i-1]
        if d > 0:
            gains += d
        else:
            losses += abs(d)
    ag = gains / period
    al = losses / period
    if al == 0:
        return 100
    rs = ag / al
    return 100 - (100 / (1 + rs))

def atr_calc(highs, lows, closes, period=14):
    if len(closes) < period + 1:
        return abs(highs[-1] - lows[-1])
    trs = []
    for i in range(1, len(closes)):
        tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
        trs.append(tr)
    return sum(trs[-period:]) / period

def adx_calc(highs, lows, closes, period=14):
    # Simplified ADX - 0-100, >25 = strong trend
    if len(closes) < period + 2:
        return 20
    ups = []
    downs = []
    for i in range(1, len(closes)):
        up = highs[i] - highs[i-1]
        down = lows[i-1] - lows[i]
        ups.append(max(up, 0) if up > down else 0)
        downs.append(max(down, 0) if down > up else 0)
    avg_up = sum(ups[-period:]) / period
    avg_down = sum(downs[-period:]) / period
    total = avg_up + avg_down
    if total == 0:
        return 20
    dx = abs(avg_up - avg_down) / total * 100
    return round(min(dx * 1.2, 100), 1)

def vwap_calc(highs, lows, closes):
    # VWAP = typical price average last 20 candles
    tps = [(highs[i] + lows[i] + closes[i]) / 3 for i in range(-20, 0)]
    return sum(tps) / len(tps)

def analyze(symbol, pair_name, tp_mult, sl_mult, decimals):
    d = get_candles(symbol)
    now = kenya_now()
    now_str = kenya_time()
    h = now.hour + now.minute / 60
    weekday = now.weekday()  # 0 Mon, 4 Fri

    if not d:
        return {"pair": pair_name, "signal": "WAIT", "entry": 0, "tp": 0, "sl": 0, "confidence": 0, "time": now_str, "reasons": ["No data - Check Twelve Key"], "price": 0, "rsi": 0, "ema50": 0, "score": 0, "fvg": "None", "order_block": "None", "sweep": "No", "choch": "No", "adx": 0, "atr": 0, "vwap": 0, "killzone": "No", "news": "OK"}

    closes = d["closes"]; highs = d["highs"]; lows = d["lows"]; opens = d["opens"]; candles = d["candles"]
    price = d["price"]
    ema50 = ema(closes, 50)
    ema200 = ema(closes, 200) if len(closes) >= 200 else ema50
    rsi_val = rsi(closes, 14)
    atr_val = atr_calc(highs, lows, closes, 14)
    adx_val = adx_calc(highs, lows, closes, 14)
    vwap_val = vwap_calc(highs, lows, closes)

    # 1. BOS / CHoCH
    last_high = max(highs[-11:-1])
    last_low = min(lows[-11:-1])
    prev_high = max(highs[-21:-11])
    prev_low = min(lows[-21:-11])
    bos_up = price > last_high
    bos_down = price < last_low
    choch_up = price > last_high and closes[-11] < prev_low  # was down, now broke up
    choch_down = price < last_low and closes[-11] > prev_high

    # 2. FVG - Gap between candle i-2 high and i low (bullish) or vice versa
    fvg_bull = False
    fvg_bear = False
    fvg_zone = "None"
    for i in range(-5, -1):
        # Bullish FVG: low[i] > high[i-2]
        if lows[i] > highs[i-2]:
            fvg_bull = True
            fvg_zone = f"Bullish FVG {round(highs[i-2], decimals)} - {round(lows[i], decimals)}"
        if highs[i] < lows[i-2]:
            fvg_bear = True
            fvg_zone = f"Bearish FVG {round(highs[i], decimals)} - {round(lows[i-2], decimals)}"
    in_fvg_bull = fvg_bull and abs(price - highs[-3]) < atr_val * 1.5
    in_fvg_bear = fvg_bear and abs(price - lows[-3]) < atr_val * 1.5

    # 3. Order Block - Last opposite candle before strong move
    ob_bull = False
    ob_bear = False
    ob_zone = "None"
    # Look for strong bullish move, last red candle before it = demand OB
    for i in range(-10, -2):
        if closes[i] < opens[i] and closes[i+1] > opens[i+1] and (closes[i+1] - opens[i+1]) > atr_val * 0.8:
            ob_bull = True
            ob_zone = f"Demand OB {round(lows[i], decimals)} - {round(highs[i], decimals)}"
        if closes[i] > opens[i] and closes[i+1] < opens[i+1] and (opens[i+1] - closes[i+1]) > atr_val * 0.8:
            ob_bear = True
            ob_zone = f"Supply OB {round(lows[i], decimals)} - {round(highs[i], decimals)}"
    in_ob_bull = ob_bull and abs(price - lows[-5]) < atr_val * 1.2
    in_ob_bear = ob_bear and abs(price - highs[-5]) < atr_val * 1.2

    # 4. Liquidity Sweep - Wick below low then close back above
    sweep_up = False
    sweep_down = False
    sweep_text = "No"
    # Last 3 candles: wick took low then closed above
    if lows[-2] < last_low and closes[-1] > last_low and highs[-1] - lows[-1] > atr_val:
        sweep_up = True
        sweep_text = f"Sweep of Low {round(last_low, decimals)} - Reversal UP"
    if highs[-2] > last_high and closes[-1] < last_high and highs[-1] - lows[-1] > atr_val:
        sweep_down = True
        sweep_text = f"Sweep of High {round(last_high, decimals)} - Reversal DOWN"

    # 5. RSI Divergence
    div_bull = closes[-1] < min(closes[-10:-1]) and rsi_val > 40
    div_bear = closes[-1] > max(closes[-10:-1]) and rsi_val < 60
    div_text = ""
    if div_bull:
        div_text = "RSI Divergence Bullish"
    if div_bear:
        div_text = "RSI Divergence Bearish"

    # 6. Killzone - Kenya Time
    killzone = "No"
    killzone_score = 0
    if 10 <= h < 12:
        killzone = "London Killzone LIVE"
        killzone_score = 8
    if 15 <= h < 17:
        killzone = "New York Killzone LIVE"
        killzone_score = 8
    if 10 <= h < 11 or 15 <= h < 16:
        killzone += " + SILVER BULLET!"
    if killzone == "No":
        killzone = "Outside Killzone - Low Volume"

    # 7. News Filter - Block Friday 15:30 Kenya (NFP) + Daily 15:30 (CPI/Fed often)
    news = "OK"
    news_block = False
    if weekday == 4 and 15 <= h < 16:
        news = "HIGH IMPACT NFP - DO NOT TRADE"
        news_block = True
    if 15.4 <= h < 16 and weekday in [1, 2, 3]:  # Tue-Thu 15:30 often CPI/Fed
        # Don't fully block, just warn
        news = "Caution - US News Window 15:30"

    # 8. SCORING - Total 100
    score = 0
    reasons = []
    # Trend EMA 15
    if price > ema50 and price > ema200:
        score += 15
        reasons.append(f"Trend UP - Price > EMA50 {round(ema50, decimals)} + EMA200")
    elif price < ema50 and price < ema200:
        reasons.append(f"Trend DOWN - Price < EMA50 {round(ema50, decimals)}")
    elif price > ema50:
        score += 8
        reasons.append(f"Price > EMA50 {round(ema50, decimals)}")
    else:
        reasons.append(f"Price < EMA50 {round(ema50, decimals)}")
    # BOS 10
    if bos_up:
        score += 10
        reasons.append(f"BOS UP - Broke High {round(last_high, decimals)}")
    elif bos_down:
        reasons.append(f"BOS DOWN - Broke Low {round(last_low, decimals)}")
    else:
        score += 3
        reasons.append("No BOS - Inside Range")
    # CHoCH 12
    choch_text = "No"
    if choch_up:
        score += 12
        choch_text = "CHoCH UP - Trend Changing to UP"
        reasons.append(choch_text)
    elif choch_down:
        choch_text = "CHoCH DOWN - Trend Changing to DOWN"
        reasons.append(choch_text)
    # Sweep 15
    if sweep_up:
        score += 15
        reasons.append(sweep_text)
    elif sweep_down:
        reasons.append(sweep_text)
    # FVG / OB 12
    if in_fvg_bull or in_ob_bull:
        score += 12
        reasons.append(f"In Bullish Zone - {fvg_zone} / {ob_zone}")
    elif in_fvg_bear or in_ob_bear:
        reasons.append(f"In Bearish Zone - {fvg_zone} / {ob_zone}")
    elif fvg_bull or ob_bull:
        score += 5
        reasons.append(f"Bullish Zone Nearby - {fvg_zone}")
    elif fvg_bear or ob_bear:
        reasons.append(f"Bearish Zone Nearby - {fvg_zone}")
    # RSI 8 + Divergence
    if rsi_val > 55 and rsi_val < 70:
        score += 8
        reasons.append(f"RSI {round(rsi_val,1)} - Buyers Strong, Not Overbought")
    elif rsi_val < 45 and rsi_val > 30:
        reasons.append(f"RSI {round(rsi_val,1)} - Sellers Strong, Not Oversold")
    else:
        reasons.append(f"RSI {round(rsi_val,1)}")
    if div_text:
        score += 4
        reasons.append(div_text)
    # ADX 5
    if adx_val > 25:
        score += 5
        reasons.append(f"ADX {adx_val} >25 - Strong Trend")
    else:
        reasons.append(f"ADX {adx_val} <25 - Ranging, Careful")
    # VWAP 5
    if price > vwap_val:
        score += 5
        reasons.append(f"Price > VWAP {round(vwap_val, decimals)} - Buyers Control")
    else:
        reasons.append(f"Price < VWAP {round(vwap_val, decimals)} - Sellers Control")
    # Killzone 8
    score += killzone_score
    reasons.append(killzone)
    # News
    reasons.append(f"News: {news}")
    if news_block:
        score = 0
        reasons.append("BLOCKED BY NEWS - Score forced to 0")

    # DECISION - Only BUY/SELL if 70+ and not blocked
    tp_dist = atr_val * tp_mult
    sl_dist = atr_val * sl_mult
    if not news_block and price > ema50 and score >= 70 and (sweep_up or bos_up or in_fvg_bull or in_ob_bull or rsi_val > 55):
        signal = "BUY"
        tp = round(price + tp_dist, decimals)
        sl = round(price - sl_dist, decimals)
    elif not news_block and price < ema50 and score >= 70 and (sweep_down or bos_down or in_fvg_bear or in_ob_bear or rsi_val < 45):
        signal = "SELL"
        tp = round(price - tp_dist, decimals)
        sl = round(price + sl_dist, decimals)
    elif not news_block and score >= 50 and price > ema50 and rsi_val > 50:
        signal = "BUY"
        tp = round(price + tp_dist, decimals)
        sl = round(price - sl_dist, decimals)
    elif not news_block and score >= 50 and price < ema50 and rsi_val < 50:
        signal = "SELL"
        tp = round(price - tp_dist, decimals)
        sl = round(price + sl_dist, decimals)
    else:
        signal = "WAIT"
        tp = round(price, decimals)
        sl = round(price, decimals)

    return {
        "pair": pair_name, "signal": signal, "entry": round(price, decimals), "tp": tp, "sl": sl,
        "confidence": min(score, 95), "time": now_str, "reasons": reasons,
        "price": round(price, decimals), "rsi": round(rsi_val, 1), "ema50": round(ema50, decimals),
        "score": score, "fvg": fvg_zone, "order_block": ob_zone, "sweep": sweep_text,
        "choch": choch_text, "adx": adx_val, "atr": round(atr_val, decimals), "vwap": round(vwap_val, decimals),
        "killzone": killzone, "news": news, "divergence": div_text
    }

@app.route("/")
def home():
    return "JEFFY V6 FULL BRAIN - LIVE"

@app.route("/signal")
def signal():
    return jsonify(analyze("XAU/USD", "XAUUSD", 2.0, 1.0, 2))

@app.route("/signal_eurusd")
def signal_eurusd():
    return jsonify(analyze("EUR/USD", "EUR/USD", 2.0, 1.0, 5))

def build_msg(d):
    return f"JEFFY V6 FULL BRAIN SIGNAL\n\nPair: {d['pair']}\nSignal: {d['signal']}\nEntry: {d['entry']}\nTake Profit: {d['tp']} (2x ATR)\nStop Loss: {d['sl']} (1x ATR)\nScore: {d['score']}/100\nRSI: {d['rsi']} | ADX: {d['adx']} | ATR: {d['atr']}\nEMA50: {d['ema50']} | VWAP: {d['vwap']}\nFVG: {d['fvg']}\nOrder Block: {d['order_block']}\nSweep: {d['sweep']}\nCHoCH: {d['choch']}\nKillzone: {d['killzone']}\nNews: {d['news']}\nTime Kenya: {d['time']}\n\nReasons:\n" + "\n".join(d['reasons'])

@app.route("/send_signal")
def send_signal_route():
    data = analyze("XAU/USD", "XAUUSD", 2.0, 1.0, 2)
    if data['signal'] in ["BUY", "SELL"] and data['score'] >= 70:
        send_telegram(build_msg(data))
        return jsonify({"sent": True, "data": data})
    return jsonify({"sent": False, "reason": "WAIT - Not sent", "data": data})

@app.route("/send_eurusd")
def send_eurusd_route():
    data = analyze("EUR/USD", "EUR/USD", 2.0, 1.0, 5)
    if data['signal'] in ["BUY", "SELL"] and data['score'] >= 70:
        send_telegram(build_msg(data))
        return jsonify({"sent": True, "data": data})
    return jsonify({"sent": False, "reason": "WAIT - Not sent", "data": data})

@app.route("/send_all")
def send_all_route():
    gold = analyze("XAU/USD", "XAUUSD", 2.0, 1.0, 2)
    if gold['signal'] in ["BUY", "SELL"] and gold['score'] >= 70:
        send_telegram(build_msg(gold))
    eur = analyze("EUR/USD", "EUR/USD", 2.0, 1.0, 5)
    if eur['signal'] in ["BUY", "SELL"] and eur['score'] >= 70:
        send_telegram(build_msg(eur))
    return jsonify({"sent": True, "gold": gold, "eurusd": eur, "note": "WAIT not sent - Only 70+ BUY/SELL"})

def auto_loop():
    time.sleep(20)
    last_sent = {}
    while True:
        try:
            for symbol, name, tp_m, sl_m, dec in [("XAU/USD", "XAUUSD", 2.0, 1.0, 2), ("EUR/USD", "EUR/USD", 2.0, 1.0, 5)]:
                data = analyze(symbol, name, tp_m, sl_m, dec)
                key = name + data['signal']
                if data['score'] >= 70 and data['signal'] in ["BUY", "SELL"] and last_sent.get(name) != key:
                    send_telegram("AUTO SIGNAL - " + build_msg(data))
                    last_sent[name] = key
            time.sleep(1800)
        except:
            time.sleep(300)

threading.Thread(target=auto_loop, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
