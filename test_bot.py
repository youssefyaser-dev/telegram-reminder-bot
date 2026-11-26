import json, threading, http.server, socketserver
from urllib.parse import parse_qs
import bot

SENT = []

class FakeTelegram(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        if self.path.endswith("/sendMessage"):
            SENT.append((body["chat_id"][0], body["text"][0]))
        self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":true,"result":[]}')
    def log_message(self, *a): pass

def test_parse_delay():
    assert bot.parse_delay("10m") == 600 and bot.parse_delay("2H") == 7200 and bot.parse_delay("30s") == 30
    assert bot.parse_delay("0m") is None and bot.parse_delay("abc") is None and bot.parse_delay("5") is None

def test_flow():
    srv = socketserver.TCPServer(("127.0.0.1", 0), FakeTelegram)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    now = [1000.0]
    b = bot.Bot("T", api=f"http://127.0.0.1:{srv.server_address[1]}", clock=lambda: now[0])
    try:
        msg = lambda t, c=1: {"chat": {"id": c}, "text": t}
        b.handle(msg("/remind 10m call the bank"))
        b.handle(msg("/remind nonsense"))
        b.handle(msg("/list"))
        b.handle(msg("/list", 2))
        assert "OK, I will remind you in 10m." == SENT[0][1]
        assert SENT[1][1].startswith("Usage:")
        assert SENT[2][1] == "in 600s: call the bank"
        assert SENT[3][1] == "No pending reminders."
        assert b.fire_due() == 0
        now[0] += 601
        assert b.fire_due() == 1
        assert SENT[-1] == ("1", "Reminder: call the bank") and b.reminders == []
    finally:
        srv.shutdown()

if __name__ == "__main__":
    test_parse_delay(); test_flow(); print("tests passed")
