import os, json, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{TOKEN}"

signals = ["🟢 BUY XAUUSD\nEntry: 2650\nSL: 2640\nTP: 2670\n\n⚠️ Example only. Manage risk."]

def call(method, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API + "/" + method, data=data, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(e)

def send(chat_id, text, buttons=False):
    p = {"chat_id": chat_id, "text": text}
    if buttons:
        p["reply_markup"] = {"inline_keyboard": [
            [{"text": "📈 Signals", "callback_data": "signals"}],
            [{"text": "❓ Help", "callback_data": "help"}]
        ]}
    call("sendMessage", p)

def show_signals(chat_id):
    send(chat_id, "📈 Today's Signals:\n\n" + "\n\n---\n\n".join(signals))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot is live")
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        self.send_response(200); self.end_headers()
        try:
            update = json.loads(body)
        except:
            return
        if "callback_query" in update:
            cq = update["callback_query"]
            chat_id = cq["message"]["chat"]["id"]
            call("answerCallbackQuery", {"callback_query_id": cq["id"]})
            if cq["data"] == "signals":
                show_signals(chat_id)
            elif cq["data"] == "help":
                send(chat_id, "Commands:\n/start\n/signals\n/help")
            return
        msg = update.get("message", {})
        text = msg.get("text", "")
        chat_id = msg.get("chat", {}).get("id")
        user_id = str(msg.get("from", {}).get("id", ""))
        if not chat_id:
            return
        if text.startswith("/start"):
            send(chat_id, "Welcome to SmarterPips AI! 👇", buttons=True)
        elif text.startswith("/signals"):
            show_signals(chat_id)
        elif text.startswith("/help"):
            send(chat_id, "Commands:\n/start\n/signals\n/help")
        elif text.startswith("/id"):
            send(chat_id, f"Your ID: {user_id}")
        elif text.startswith("/post "):
            if user_id != ADMIN_ID:
                send(chat_id, "⛔ Only admin can post.")
            else:
                signals.insert(0, text[6:].strip())
                send(chat_id, "✅ Signal posted!")
        elif text.startswith("/clear"):
            if user_id == ADMIN_ID:
                signals.clear()
                signals.append("No signal yet. Please check the channel later.")
                send(chat_id, "✅ Cleared.")

port = int(os.environ.get("PORT", 10000))
HTTPServer(("0.0.0.0", port), Handler).serve_forever()
