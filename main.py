import os, json, urllib.request, urllib.parse, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ.get("ADMIN_ID", "")
TD_KEY = os.environ.get("TWELVE_DATA_API_KEY", "")
CHANNEL = "@SmarterPipsAI"
API = f"https://api.telegram.org/bot{TOKEN}"
signals, pending, last_candle = [], {}, ""

def call(method, payload):
    req = urllib.request.Request(API + "/" + method, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try: urllib.request.urlopen(req)
    except Exception as e: print(e)

def send(chat_id, text, buttons=False, approve=False):
    p = {"chat_id": chat_id, "text": text}
    if approve:
        p["reply_markup"] = {"inline_keyboard": [[{"text": "✅ Approve", "callback_data": "approve"}, {"text": "❌ Reject", "callback_data": "reject"}]]}
    elif buttons:
        p["reply_markup"] = {"inline_keyboard": [
            [{"text": "📈 Signals", "callback_data": "signals"}, {"text": "❓ Help", "callback_data": "help"}],
            [{"text": "📢 Free Channel", "url": "https://t.me/SmarterPipsAI"}],
            [{"text": "💎 VIP Signal - $20/month", "callback_data": "premium"}],
            [{"text": "👤 Contact Admin", "url": "https://t.me/SamGyTv"}]]}
    call("sendMessage", p)

def ema(prices, period):
    k, v = 2 / (period + 1), prices[0]
    for p in prices[1:]: v = p * k + v * (1 - k)
    return v

def analyze():
    q = urllib.parse.urlencode({"symbol": "XAU/USD", "interval": "15min", "outputsize": 60, "apikey": TD_KEY})
    with urllib.request.urlopen("https://api.twelvedata.com/time_series?" + q, timeout=20) as r:
        data = json.loads(r.read())
    values = list(reversed(data["values"]))
    closes = [float(v["close"]) for v in values]
    highs = [float(v["high"]) for v in values]
    lows = [float(v["low"]) for v in values]
    price, e9, e21 = closes[-1], ema(closes, 9), ema(closes, 21)
    gains = [max(closes[i] - closes[i-1], 0) for i in range(-14, 0)]
    losses = [max(closes[i-1] - closes[i], 0) for i in range(-14, 0)]
    rsi = 100 - 100 / (1 + (sum(gains) / 14) / ((sum(losses) / 14) or 0.0001))
    atr = sum(highs[i] - lows[i] for i in range(-14, 0)) / 14
    bias = "🟢 BUY bias" if e9 > e21 else "🔴 SELL bias"
    side = None
    if e9 > e21 and 50 < rsi < 70: side = "BUY"
    if e9 < e21 and 30 < rsi < 50: side = "SELL"
    if not side:
        reason = "RSI too low, wait for bounce" if rsi <= 30 else "RSI too high, wait for pullback" if rsi >= 70 else "RSI not confirming trend yet"
        return values[-1]["datetime"], None, f"📊 XAUUSD Analysis\nPrice: {price:.2f}\nBias: {bias}\nEMA9: {e9:.2f} | EMA21: {e21:.2f}\nRSI: {rsi:.1f}\n\n⏸ Action: WAIT\n{reason}"
    sl = price - atr * 1.5 if side == "BUY" else price + atr * 1.5
    tp = price + atr * 3 if side == "BUY" else price - atr * 3
    icon = "🟢" if side == "BUY" else "🔴"
    text = f"{icon} {side} XAUUSD\n\nEntry: {price:.2f}\nSL: {sl:.2f}\nTP: {tp:.2f}\n\nBias: {bias}\nRSI: {rsi:.1f} | 15m EMA Trend\n⚠️ Risk 1-2% only"
    return values[-1]["datetime"], text, text

def auto_check():
    global last_candle
    while True:
        time.sleep(900)
        try:
            candle, signal, _ = analyze()
            if signal and candle != last_candle:
                last_candle = candle
                pending["text"] = signal
                send(ADMIN_ID, "🤖 New auto signal:\n\n" + signal, approve=True)
        except Exception as e: print(e)

def premium(chat_id):
    call("sendMessage", {"chat_id": chat_id, "text": "💎 SmarterPips | VIP Signal\n\nPrice: $20/month\nStarter price\n\n✅ Premium Forex Signals\n✅ Entry, Stop Loss & Take Profit\n✅ Private VIP Channel\n\nTo join, message admin: @SamGyTv", "reply_markup": {"inline_keyboard": [[{"text": "💬 Join VIP", "url": "https://t.me/SamGyTv"}]]}})

def handle(chat_id, text, user_id=""):
    if text.startswith("/start"): send(chat_id, "Welcome to SmarterPips AI 🤖\n\n📈 Forex Signals\n📢 Free signals in our channel\n💎 VIP signals for serious traders\n\nChoose an option below:", True)
    elif text.startswith("/premium"): premium(chat_id)
    elif text.startswith("/channel"): send(chat_id, "📢 Join our free channel:\nhttps://t.me/SmarterPipsAI", True)
    elif text.startswith("/signals"): send(chat_id, "📈 Today's Signals:\n\n" + ("\n\n".join(signals) if signals else "No signals yet. Check the channel."), True)
    elif text.startswith("/risk"): send(chat_id, "⚠️ Risk Management\n\nRisk only 1-2% per trade.\nExample: $100 account = risk $1-$2 max.\nAlways use Stop Loss.", True)
    elif text.startswith("/results"): send(chat_id, "🏆 Results\n\nResults will be posted in our channel:\nhttps://t.me/SmarterPipsAI", True)
    elif text.startswith("/help"): send(chat_id, "Commands:\n/start\n/signals\n/risk\n/results\n/premium\n/channel\n/help", True)
    elif text.startswith("/analyze") and user_id == ADMIN_ID:
        try:
            _, signal, report = analyze()
            if signal:
                pending["text"] = signal
                send(chat_id, report, approve=True)
            else: send(chat_id, report, True)
        except Exception as e: send(chat_id, f"❌ Analysis failed: {e}")
    elif text.startswith("/post ") and user_id == ADMIN_ID:
        signals.append(text[6:]); send(CHANNEL, text[6:]); send(chat_id, "✅ Posted to channel!")
    else: send(chat_id, "Use /start to open the menu.", True)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"SmarterPips Bot Running")
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        update = json.loads(self.rfile.read(length) or b"{}")
        if "callback_query" in update:
            cq = update["callback_query"]; chat_id = cq["message"]["chat"]["id"]
            call("answerCallbackQuery", {"callback_query_id": cq["id"]})
            if cq["data"] == "approve" and pending.get("text"):
                signals.append(pending["text"]); send(CHANNEL, pending.pop("text")); send(chat_id, "✅ Posted to @SmarterPipsAI")
            elif cq["data"] == "reject":
                pending.pop("text", None); send(chat_id, "❌ Signal rejected")
            else: handle(chat_id, "/" + cq.get("data", "start"), str(cq["from"]["id"]))
        msg = update.get("message", {})
        if msg.get("chat", {}).get("id") and msg.get("text"):
            handle(msg["chat"]["id"], msg["text"], str(msg.get("from", {}).get("id", "")))
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *args): pass

if __name__ == "__main__":
    threading.Thread(target=auto_check, daemon=True).start()
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), H).serve_forever()
