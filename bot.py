"""Telegram reminder bot using long polling. Python 3.8+, standard library only.
Commands:  /remind 10m call the bank   |   /remind 2h send invoice   |   /list   |   /help
Reminders are kept in memory, so they are lost when the bot restarts.
Usage: BOT_TOKEN=... python3 bot.py"""
import json, os, re, sys, time
from urllib.request import urlopen, Request
from urllib.parse import urlencode

API = "https://api.telegram.org"
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}

def parse_delay(text):
    m = re.fullmatch(r"(\d+)([smhd])", text.strip().lower())
    if not m or int(m.group(1)) == 0:
        return None
    return int(m.group(1)) * UNITS[m.group(2)]

class Bot:
    def __init__(self, token, api=API, clock=time.time):
        self.base = f"{api}/bot{token}"
        self.clock = clock
        self.reminders = []          # (due_time, chat_id, text)

    def call(self, method, **params):
        data = urlencode(params).encode()
        with urlopen(Request(f"{self.base}/{method}", data=data), timeout=40) as r:
            return json.load(r)

    def send(self, chat_id, text):
        self.call("sendMessage", chat_id=chat_id, text=text)

    def handle(self, msg):
        chat = msg["chat"]["id"]
        text = (msg.get("text") or "").strip()
        cmd, _, rest = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        if cmd == "/remind":
            delay_text, _, what = rest.strip().partition(" ")
            delay = parse_delay(delay_text)
            if delay is None or not what.strip():
                return self.send(chat, "Usage: /remind 10m call the bank (units: s, m, h, d)")
            self.reminders.append((self.clock() + delay, chat, what.strip()))
            return self.send(chat, f"OK, I will remind you in {delay_text}.")
        if cmd == "/list":
            mine = sorted(r for r in self.reminders if r[1] == chat)
            if not mine:
                return self.send(chat, "No pending reminders.")
            now = self.clock()
            return self.send(chat, "\n".join(f"in {max(0, int(d - now))}s: {t}" for d, _, t in mine))
        if cmd in ("/start", "/help"):
            return self.send(chat, "I send reminders. Try: /remind 10m call the bank. Other commands: /list")
        self.send(chat, "Unknown command. Send /help.")

    def fire_due(self):
        now = self.clock()
        due = [r for r in self.reminders if r[0] <= now]
        self.reminders = [r for r in self.reminders if r[0] > now]
        for _, chat, text in due:
            self.send(chat, f"Reminder: {text}")
        return len(due)

    def run(self):
        offset = 0
        while True:
            try:
                res = self.call("getUpdates", offset=offset, timeout=20)
                for upd in res.get("result", []):
                    offset = upd["update_id"] + 1
                    if "message" in upd:
                        self.handle(upd["message"])
            except Exception as e:
                print("poll error:", e, file=sys.stderr)
                time.sleep(5)
            self.fire_due()

if __name__ == "__main__":
    token = os.environ.get("BOT_TOKEN")
    if not token:
        sys.exit("Set BOT_TOKEN (from @BotFather).")
    Bot(token).run()
