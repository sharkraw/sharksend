import asyncio, time, json, os
from datetime import timedelta
import discord
from storage import (
    load_tokens, save_tokens, load_values, save_values,
    load_demands, save_demands, load_emojis, save_emojis,
    load_full_access, save_full_access,
)

class SelfBotClient(discord.Client):
    def __init__(self, token):
        super().__init__(self_bot=True)
        self.token = token.strip()
        self.start_time = None
        self.active = True
        self.lang = "ar"
        self.prefix = "$"
        self.tax_rate = 5.0
        self.fruit_values = load_values()
        self.fruit_demands = load_demands()
        self.auto_senders = {}
        self.paused_senders = {}
        self.sender_order = []
        self.auto_sender_info = {}
        self.jitter_seconds = 0
        self.delay = 3
        self._logs = []
        self._shutting_down = False
        self.main_token, self.full_access_tokens = load_full_access()

    def log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        self._logs.append(line)
        if len(self._logs) > 500:
            self._logs = self._logs[-500:]
        print(f"[{self.user}] {line}" if self.user else line)

    def is_full_access(self):
        if not self.main_token: return False
        return self.token == self.main_token or self.token in self.full_access_tokens

    async def on_ready(self):
        self.start_time = time.time()
        self.log(f"✅ Logged in as {self.user}")
        if not self.main_token:
            self.main_token = self.token
            save_full_access(self.main_token, self.full_access_tokens)

    async def on_message(self, message):
        if self.user is None or message.author.id != self.user.id:
            return
        content = message.content.strip()
        if not content.startswith(self.prefix):
            return
        cmd_content = content[len(self.prefix):].strip()
        parts = cmd_content.split(maxsplit=4)
        if not parts: return
        cmd = parts[0].lower()
        handler = COMMAND_MAP.get(cmd)
        if not handler: return
        try:
            await handler(self, message, parts, cmd_content)
        except Exception as e:
            self.log(f"⚠️ {cmd}: {e}")

class BotManager:
    def __init__(self):
        self.clients = []
        self._tasks = []

    def add_client(self, token):
        c = SelfBotClient(token)
        self.clients.append(c)
        return c

    async def start_client(self, token):
        c = self.add_client(token)
        task = asyncio.create_task(c.start(token))
        self._tasks.append(task)
        task.add_done_callback(lambda t: self._on_done(c, t))
        return c

    def _on_done(self, client, task):
        if task.cancelled(): return
        exc = task.exception()
        if exc: client.log(f"⚠️ Login failed: {exc!r}")

    def list_clients(self):
        return [
            {
                "index": i + 1,
                "username": c.user.name if c.user else "Logging in...",
                "id": c.user.id if c.user else None,
                "uptime": int(time.time() - c.start_time) if c.start_time else 0,
                "lang": c.lang,
                "prefix": c.prefix,
                "active": c.active,
                "ready": c.is_ready(),
                "senders_active": sum(1 for t in c.auto_senders.values() if not t.done()),
                "senders_paused": len(c.paused_senders),
            }
            for i, c in enumerate(self.clients)
        ]

    async def remove_client(self, index):
        if 0 <= index < len(self.clients):
            c = self.clients.pop(index)
            c._shutting_down = True
            await c.close()
            return True
        return False

    async def shutdown(self):
        for c in self.clients:
            c._shutting_down = True
            await c.close()

manager = BotManager()

# command map (add the rest from your file)
async def _cmd_status(c, m, parts, _):
    await m.channel.send(f"Status: {c.user} | active={c.active}")

COMMAND_MAP = {
    "status": _cmd_status,
}
