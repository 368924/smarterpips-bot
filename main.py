import os, json, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = os.environ.get("ADMIN_ID", "")
API = f"https://api.telegram.org/bot{TOKEN}"

signals = ["🟢 BUY XAUUSD\nEntry: 2650\nSL: 2640\nTP: 2670"]

def call(method, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API + "/" + method, data=data, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(e)

def send(chat_id, text, buttons=False):
    payload = {"chat_id": chat_id, "text": text}
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": [
            [{"text": "📢 Free Channel", "url": "https://t.me/SmarterPipsAI"}],
            [{"text": "💎 VIP Signal - $20/month", "callback_data": "premium"}],
            [{"text": "👤 Contact Admin", "url": "https://t.me/SamGyTv"}]
        ]}
    call("sendMessage", payload)

def premium(chat_id):
    payload = {"chat_id": chat_id, "text": "💎 SmarterPips | VIP Signal\n\nPrice: $20/month\nStarter price\n\n✅ Premium Forex Signals\n✅ Entry, Stop Loss & Take Profit\n✅ Private VIP Channel\n\nTo join, message admin: @SamGyTv", "reply_markup": {"inline_keyboard": [[{"text": "💬 Join VIP", "url": "https://t.me/SamGyTv"}]]}}
    call("sendMessage", payload)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"SmarterPips Bot Running")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        update = json.loads(self.rfile.read(length) or b"{}")

        if "callback_query" in update:
            cq = update["callback_query"]
            chat_id = cq["message"]["chat"]["id"]
            call("answerCallbackQuery", {"callback_query_id": cq["id"]})
            if cq.get("data") == "premium":
                premium(chat_id)

        msg = update.get("message", {})
        text = msg.get("text", "")
        chat_id = msg.get("chat", {}).get("id")
        user_id = str(msg.get("from", {}).get("id", ""))

        if chat_id and text:
            if text.startswith("/start"):
                send(chat_id, "Welcome to SmarterPips AI 🤖\n\n📈 Forex Signals\n📢 Free signals in our channel\n💎 VIP signals for serious traders\n\nChoose an option below:", True)
            elif text.startswith("/premium"):
                premium(chat_id)
            elif text.startswith("/channel"):
                send(chat_id, "📢 Join our free channel:\nhttps://t.me/SmarterPipsAI", True)
            elif text.startswith("/signals"):
                send(chat_id, "\n\n".join(signals) if signals else "No signals yet.", True)
            elif text.startswith("/add ") and user_id == ADMIN_ID:
                signals.append(text[5:])
                send(chat_id, "✅ Signal added")
            else:
                send(chat_id, "Use /start to open the menu.", True)

        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), H).serve_forever()
