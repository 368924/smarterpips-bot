import os, json, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"

def send(chat_id, text):
    data = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(API + "/sendMessage", data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot is alive")
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        update = json.loads(self.rfile.read(length) or b"{}")
        msg = update.get("message", {})
        chat_id = msg.get("chat", {}).get("id")
        text = msg.get("text", "")
        if chat_id:
            if text.startswith("/start"):
                send(chat_id, "Welcome to SmarterPips AI!\n\nUse /signals to see today's signals.")
            elif text.startswith("/signals"):
                send(chat_id, "No signal yet. Please check the channel later.")
            elif text.startswith("/risk"):
                send(chat_id, "Risk rule: Never risk more than 1-2% per trade.")
            elif text.startswith("/results"):
                send(chat_id, "Results will be posted in the channel.")
            elif text.startswith("/premium"):
                send(chat_id, "Premium info coming soon. Contact admin.")
            elif text.startswith("/help"):
                send(chat_id, "Commands:\n/start\n/signals\n/risk\n/results\n/premium\n/help")
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")

if __name__ == "__main__":
    url = os.environ.get("RENDER_EXTERNAL_URL")
    if url:
        data = json.dumps({"url": url}).encode()
        req = urllib.request.Request(API + "/setWebhook", data=data, headers={"Content-Type": "application/json"})
        print(urllib.request.urlopen(req).read())
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
