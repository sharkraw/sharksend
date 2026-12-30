import discord
import os
import re
import json
import time
import random
import asyncio
import shutil
import traceback
from datetime import timedelta

# ===================== CONFIG =====================
TOKENS_FILE = "tokens.json"
FULL_ACCESS_FILE = "full_access.json"
VALUES_FILE = "fruit_values.json"
DEMANDS_FILE = "fruit_demands.json"
EMOJIS_CONFIG_FILE = "emojis_config.json"

RE_DURATION = re.compile(r'(\d+)([smh])', re.IGNORECASE)
RE_DURATION_STRICT = re.compile(r'^(?:\d+[smh])+$', re.IGNORECASE)
RE_AMOUNT = re.compile(r'^(\d+(?:\.\d+)?)\s*(.+)$')
RE_SPLIT_FOR = re.compile(r'\s+(?:for|vs|against)\s+', re.IGNORECASE)
RE_MULTIADD_TARGET = re.compile(r'^(\d+[smh]+)\s+(\d{17,})\s*$', re.IGNORECASE)
RE_TRAILING_NUM = re.compile(r'\s+(\d+)$')
RE_VALUE_LINE = re.compile(r'^(\S+)\s+([+\-=]?\s*[\d.,]+\s*[kmb]?)\s*(.*)$', re.IGNORECASE)
RE_QUOTED = re.compile(r'"([^"]*)"|(\S+)')
RE_DICE = re.compile(r'^(\d*)d(\d+)$', re.IGNORECASE)
RE_CUSTOM_EMOJI = re.compile(r'^<a?:(\w+):(\d+)>$')

PERMANENT_HTTP_CODES = {50006, 50035, 200000}
POLL_EMOJI = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
GIVEAWAY_EMOJI = "🎉"

EIGHT_BALL = [
    "It is certain.", "Without a doubt.", "Yes — definitely.",
    "You may rely on it.", "Most likely.", "Outlook good.",
    "Signs point to yes.", "Reply hazy, try again.",
    "Ask again later.", "Better not tell you now.",
    "Cannot predict now.", "Concentrate and ask again.",
    "Don't count on it.", "My reply is no.",
    "My sources say no.", "Outlook not so good.",
    "Very doubtful.",
]
ROASTS = [
    "Your keyboard misses you. It's been waiting for you to type something useful.",
    "You have the personality of a default Discord avatar.",
    "If procrastination were an Olympic sport, you'd still be delaying the training.",
    "You're the human equivalent of a 'skip tutorial' button.",
    "You bring everyone so much joy... when you leave the room.",
    "You have something on your chin... no, the third one down.",
    "You're not stupid; you just have bad luck when thinking.",
    "You're proof that evolution can go in reverse.",
    "Your secrets are safe with me. I wasn't even listening.",
    "You have a face for radio and a voice for silent films.",
]

_FANCY_UPPER = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭"
_FANCY_LOWER = "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇"
_FANCY_DIGIT = "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"
_FANCY_TABLE = {}
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _FANCY_TABLE[ord(_c)] = _FANCY_UPPER[_i]
for _i, _c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    _FANCY_TABLE[ord(_c)] = _FANCY_LOWER[_i]
for _i, _c in enumerate("0123456789"):
    _FANCY_TABLE[ord(_c)] = _FANCY_DIGIT[_i]

DEFAULT_EMOJIS = {
    "ok": "", "error": "", "info": "", "fruit": {},
    "calc_win": "", "calc_loss": "", "calc_tie": "",
    "give": "", "receive": "", "tax": "", "help": "",
    "sender": "", "afk": "",
}

def load_emojis_config():
    if not os.path.exists(EMOJIS_CONFIG_FILE):
        save_emojis_config(DEFAULT_EMOJIS)
        return dict(DEFAULT_EMOJIS)
    try:
        with open(EMOJIS_CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in DEFAULT_EMOJIS.items():
            if k not in data:
                data[k] = v
        return data
    except Exception:
        return dict(DEFAULT_EMOJIS)

def save_emojis_config(config):
    try:
        with open(EMOJIS_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

def load_tokens():
    try:
        with open(TOKENS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return []

def save_tokens(tokens):
    try:
        with open(TOKENS_FILE, "w") as f:
            json.dump(tokens, f, indent=2)
    except Exception:
        pass

def load_full_access():
    try:
        with open(FULL_ACCESS_FILE, "r") as f:
            data = json.load(f)
            return data.get("main_token", "").strip(), data.get("full_access_tokens", [])
    except Exception:
        return "", []

def save_full_access(main_token, full_access_tokens):
    try:
        with open(FULL_ACCESS_FILE, "w") as f:
            json.dump({"main_token": main_token.strip(), "full_access_tokens": full_access_tokens}, f, indent=2)
    except Exception:
        pass

def load_values():
    try:
        with open(VALUES_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_values(values):
    try:
        with open(VALUES_FILE, "w") as f:
            json.dump(values, f, indent=2)
    except Exception:
        pass

def load_demands():
    try:
        with open(DEMANDS_FILE, "r") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {k: str(v) for k, v in data.items()}
        return {}
    except Exception:
        return {}

def save_demands(demands):
    try:
        with open(DEMANDS_FILE, "w") as f:
            json.dump(demands, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

def parse_value_number(text):
    t = text.lower().replace(",", "").replace(" ", "").strip()
    if not t:
        return None
    mult = 1
    if t.endswith("k"):
        mult = 1_000; t = t[:-1]
    elif t.endswith("m"):
        mult = 1_000_000; t = t[:-1]
    elif t.endswith("b"):
        mult = 1_000_000_000; t = t[:-1]
    try:
        return float(t) * mult
    except ValueError:
        return None

def format_value(v):
    try:
        return f"{v:,.0f}"
    except Exception:
        return str(v)

def parse_duration(text, strict=False):
    if strict and not RE_DURATION_STRICT.match(text.strip()):
        return 0
    total = 0
    for num, unit in RE_DURATION.findall(text):
        n = int(num)
        if unit == 's': total += n
        elif unit == 'm': total += n * 60
        elif unit == 'h': total += n * 3600
    return total

def fancy_text(text):
    return text.translate(_FANCY_TABLE)

def parse_indices(args, max_n):
    result = set()
    for arg in args:
        for piece in arg.split(','):
            piece = piece.strip()
            if piece.lower() == "all":
                return set(range(1, max_n + 1))
            if "-" in piece:
                try:
                    a, b = piece.split("-", 1)
                    a, b = int(a), int(b)
                    result.update(range(min(a, b), max(a, b) + 1))
                except ValueError:
                    pass
            elif piece.isdigit():
                result.add(int(piece))
    return {n for n in result if 1 <= n <= max_n}

def _truncate(text, limit=1900):
    text = text or "—"
    return text if len(text) <= limit else text[:limit - 10] + "\n..."

EMOJIS_CONFIG = load_emojis_config()

def ok_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("ok", "")
    space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def err_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("error", "")
    space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def info_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("info", "")
    space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def list_text(title, lines):
    body = "\n".join(lines) if lines else "—"
    return _truncate(f"**{title}**\n{body}")

async def paginate_text(channel, entries, title, per_page=5, lang="en", author=None):
    if not entries:
        await channel.send(info_text(lang, "لا توجد نتائج.", "No results."))
        return
    pages = []
    total_pages = ((len(entries) - 1) // per_page) + 1
    for i in range(0, len(entries), per_page):
        body = "\n\n".join(entries[i:i + per_page])
        page_no = i // per_page + 1
        pages.append(_truncate(f"**{title}**\n\n{body}\n\n*{page_no}/{total_pages}*"))
    if len(pages) == 1:
        await channel.send(pages[0])
        return
    msg = await channel.send(pages[0])
    try:
        await msg.add_reaction("◀️"); await msg.add_reaction("▶️"); await msg.add_reaction("❌")
    except Exception:
        return
    current = 0
    def check(reaction, user):
        return (author is None or user == author) and reaction.message.id == msg.id \
               and str(reaction.emoji) in ("◀️", "▶️", "❌")
    while True:
        try:
            reaction, user = await msg.client.wait_for('reaction_add', timeout=60.0, check=check)
        except asyncio.TimeoutError:
            try: await msg.clear_reactions()
            except Exception: pass
            return
        except Exception:
            return
        emoji = str(reaction.emoji)
        if emoji == "▶️" and current + 1 < len(pages):
            current += 1; await msg.edit(content=pages[current])
        elif emoji == "◀️" and current > 0:
            current -= 1; await msg.edit(content=pages[current])
        elif emoji == "❌":
            try: await msg.delete()
            except Exception: pass
            return
        try: await msg.remove_reaction(emoji, user)
        except Exception: pass

# ===================== BOT MANAGER =====================
class BotManager:
    def __init__(self):
        self.clients = []
        self._login_tasks = []

    def add_client(self, client):
        self.clients.append(client)
        client.manager_index = len(self.clients) - 1

    def remove_client(self, index):
        if 0 <= index < len(self.clients):
            client = self.clients.pop(index)
            client._shutting_down = True
            asyncio.create_task(client.close())
            for i, c in enumerate(self.clients):
                c.manager_index = i
            return True
        return False

    def list_clients_info(self):
        return [
            (idx, cl.user.name if cl.user else "Logging in...",
             str(timedelta(seconds=int(time.time() - cl.start_time))) if cl.start_time else "",
             "SA" if cl.lang == "ar" else "EN", cl.prefix)
            for idx, cl in enumerate(self.clients, start=1)
        ]

    def get_client_by_index(self, index):
        return self.clients[index - 1] if 1 <= index <= len(self.clients) else None

    def get_client_indices(self, targets_str):
        if targets_str.lower() == "all":
            return list(range(1, len(self.clients) + 1))
        out = []
        for part in targets_str.split(','):
            try:
                idx = int(part.strip())
                if 1 <= idx <= len(self.clients):
                    out.append(idx)
            except ValueError:
                pass
        return out

    def track_login(self, task, label):
        self._login_tasks.append(task)
        def _done(t):
            if t.cancelled(): return
            exc = t.exception()
            if exc: print(f"⚠️ Login task '{label}' failed: {exc!r}")
        task.add_done_callback(_done)

    async def start_client(self, token):
        c = SelfBotClient(token)
        self.add_client(c)
        task = asyncio.create_task(c.start(token))
        self.track_login(task, token[:10] + "...")
        return c

manager = BotManager()

SECTIONS_DATA = {
    "core": [
        "`{p}status` – Bot status", "`{p}setprefix <prefix>` – Change prefix",
        "`{p}lang ar/en/all ar/all en` – Switch language",
        "`{p}on` / `{p}off` – Activate/deactivate",
        "`{p}delay <seconds>` – Change delay",
        "`{p}a <time> <msg> [channel]` – Start auto-sender",
        "`{p}multiadd <message>` then `<delay> <channel>` lines",
        "`{p}alist` – List senders", "`{p}stop [numbers]` – Pause senders",
        "`{p}start [numbers]` – Resume paused senders",
        "`{p}s [numbers]` – Delete senders permanently",
        "`{p}jitter <seconds>` – Randomize intervals",
        "`{p}react <user_id> <emoji>` – Auto-react to user",
        "`{p}sh <trigger> <reply>` – Auto-reply in channels",
        "`{p}value <fruit> <value> [emoji...]` – Set fruit value",
        "`{p}value emoji <fruit> <emoji...>` – Replace emojis",
        "`{p}value addemoji <fruit> <emoji...>` – Add emojis",
        "`{p}value noemoji <fruit>` – Remove emojis",
        "`{p}demand <fruit> <text>` – Set demand",
        "`{p}demand list` / `remove` / `clear` – Manage demands",
        "`{p}fv <fruit1> [fruit2] ...` – Get fruit value(s)",
        "`{p}calc <give> for <receive>` – Trade calculator",
        "`{p}remind <time> <msg>` – Set reminder",
        "`{p}del <number>` – Delete your own messages",
        "`{p}purge <number>` – Bulk delete your messages",
    ],
    "utility": [
        "`{p}tax <amount>` – Calculate tax", "`{p}settax <percent>` – Change tax rate",
        "`{p}font <text>` – Fancy font", "`{p}av [@user]` – Avatar",
        "`{p}banner [@user]` – Banner", "`{p}userinfo [@user]` – User card",
        "`{p}afk [reason]` – AFK mode", "`{p}dm <user_id> <msg>` – Send DM",
        "`{p}serverlist` – Server list", "`{p}massdm <msg> [limit]` – Mass DM",
        "`{p}watchlist add/remove/list` – Watchlist",
        "`{p}autoreply add/remove/list` – DM auto-reply",
        "`{p}aidm on/off` – AI DM", "`{p}aiprompt <prompt>` – Set AI prompt",
        "`{p}ping` – Latency", "`{p}snipe` – Last deleted message",
        "`{p}tts <text>` – Send TTS",
        "`{p}note save/list/get/remove` – Personal notes",
    ],
    "fun": [
        "`{p}roast [@user]` – Playful roast",
        "`{p}8ball <question>` – Magic 8-ball",
        "`{p}roll NdM` – Dice roll",
        "`{p}coinflip` – Heads or tails",
        "`{p}choose a | b | c` – Pick one randomly",
        "`{p}poll <q> | opt1 | opt2` – Reaction poll",
        "`{p}gstart <time> | <prize>` – Giveaway",
        "`{p}jumbo <emoji>` – Enlarge emoji",
        "`{p}weather <city>` – Weather",
        "`{p}github <user>` – GitHub profile",
    ],
    "translate": [
        "`{p}tr <text>` – Translate", "`{p}tr <lang> <text>` – Translate to lang",
        "`{p}tr list` – Supported languages",
    ],
    "multi": [
        "`{p}token <token>` – Add account", "`{p}tokenlist` – List accounts",
        "`{p}removetoken <number>` – Remove account",
    ],
    "fullaccess": [
        "`{p}setmain <token>` – Set main token",
        "`{p}addaccess <token>` – Add authorized token",
        "`{p}removeaccess <token>` – Remove authorized token",
    ],
    "exec": [
        "`{p}exec <targets> <command>`", "`{p}exec-lang <targets> <ar/en>`",
        "`{p}sync leave <guild_id>`", "`{p}sync send <channel_id> <message>`",
        "`{p}sync react <message_id> <emoji>`", "`{p}sync voice <channel_id>`",
        "`{p}clone full/roles/emojis/channels/messages <src> <tgt> [--delete]`",
        "`{p}roleall <role_id>`",
    ],
}

class _FakeChannelProxy:
    def __init__(self, real_channel):
        self._real = real_channel
    def __getattr__(self, name):
        return getattr(self._real, name)
    async def send(self, *args, **kwargs):
        return await self._real.send(*args, **kwargs)
    async def fetch_message(self, *args, **kwargs):
        return await self._real.fetch_message(*args, **kwargs)
    def typing(self):
        return self._real.typing()
    def history(self, *args, **kwargs):
        return self._real.history(*args, **kwargs)

class FakeMessage:
    def __init__(self, author, channel, content, guild, jump_url="#"):
        self.author = author; self.channel = channel; self.content = content
        self.guild = guild; self.id = random.randint(1, 10**9)
        self.reference = None; self.jump_url = jump_url
        self.mentions = []; self.attachments = []; self._deleted = False
    async def reply(self, content=None, **kwargs):
        if content is None: content = "—"
        return await self.channel.send(str(content))
    async def delete(self):
        self._deleted = True

class SelfBotClient(discord.Client):
    def __init__(self, token, *args, **kwargs):
        super().__init__(self_bot=True, *args, **kwargs)
        self.token = token.strip()
        self.manager_index = None
        self.start_time = None
        self.active = True
        self.delay = 3
        self.last_command_id = None
        self.command_cooldown = {}
        self.afk_users = {}
        self.auto_senders = {}
        self.auto_sender_info = {}
        self.sender_order = []
        self.paused_senders = {}
        self._sender_gen = {}
        self._shutting_down = False
        self.jitter_seconds = 0
        self.last_sent_file = None
        self.lang = "ar"
        self.prefix = "$"
        self.tax_rate = 5.0
        self.config_file = None
        self.watchlist = set()
        self.watchlist_log_channel = None
        self.auto_replies = {}
        self._auto_reply_patterns = {}
        self.auto_reactions = {}
        self.sh_replies = {}
        self._sh_patterns = {}
        self.fruit_values = {}
        self.fruit_demands = {}
        self.ai_dm_enabled = False
        self.ai_prompt = "You are a helpful assistant. Keep responses short and friendly."
        self.senders_file = None
        self._dm_cooldowns = {}
        self._translate_available = None
        self._snipe = {}
        self.notes = {}
        self._processed_msg_ids = set()
        self.main_token, self.full_access_tokens = load_full_access()
        self.main_token = self.main_token.strip()
        self._logs = []

    def log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        self._logs.append(line)
        if len(self._logs) > 300:
            self._logs = self._logs[-300:]
        print(f"[{self.user}] {msg}" if self.user else msg)

    def _(self, ar, en):
        return ar if self.lang == "ar" else en

    def fruit_label(self, fruit):
        name = (fruit or "").strip()
        emoji = EMOJIS_CONFIG.get("fruit", {}).get(name.lower(), "")
        return f"{emoji} {name}" if emoji else name

    def fruit_display(self, fruit, value=None, show_demand=True):
        label = self.fruit_label(fruit)
        parts = [label]
        if value is not None:
            parts.append(f"`{format_value(value)}`")
        if show_demand:
            demand = self.fruit_demands.get(fruit.lower())
            if demand:
                parts.append(f"· {demand}")
        return " — ".join(parts) if value is not None else " ".join(parts)

    def is_full_access(self):
        if not self.main_token: return False
        return self.token == self.main_token or self.token in self.full_access_tokens

    async def close(self):
        self._shutting_down = True
        try:
            await super().close()
        except Exception:
            pass

    def load_config(self):
        if self.config_file and os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r") as f:
                    c = json.load(f)
                self.prefix = c.get("prefix", "$")
                self.lang = c.get("lang", "ar")
                self.tax_rate = c.get("tax_rate", 5.0)
                self.watchlist = set(c.get("watchlist", []))
                self.watchlist_log_channel = c.get("watchlist_log_channel")
                self.auto_replies = c.get("auto_replies", {})
                self.auto_reactions = c.get("auto_reactions", {})
                self.sh_replies = c.get("sh_replies", {})
                self.ai_dm_enabled = c.get("ai_dm_enabled", False)
                self.ai_prompt = c.get("ai_prompt", self.ai_prompt)
                self.jitter_seconds = c.get("jitter_seconds", 0)
                self.notes = c.get("notes", {})
            except Exception:
                pass
        self.fruit_values = load_values()
        self.fruit_demands = load_demands()
        self._compile_sh()
        self._compile_auto_replies()

    def _compile_sh(self):
        self._sh_patterns = {
            t.lower(): re.compile(r'(?<!\w)' + re.escape(t.lower()) + r'(?!\w)')
            for t in self.sh_replies
        }

    def _compile_auto_replies(self):
        self._auto_reply_patterns = {
            t.lower(): re.compile(r'(?<!\w)' + re.escape(t.lower()) + r'(?!\w)')
            for t in self.auto_replies
        }

    def save_config(self):
        if not self.config_file: return
        try:
            with open(self.config_file, "w") as f:
                json.dump({
                    "prefix": self.prefix, "lang": self.lang, "tax_rate": self.tax_rate,
                    "watchlist": list(self.watchlist), "watchlist_log_channel": self.watchlist_log_channel,
                    "auto_replies": self.auto_replies, "auto_reactions": self.auto_reactions,
                    "sh_replies": self.sh_replies, "ai_dm_enabled": self.ai_dm_enabled,
                    "ai_prompt": self.ai_prompt, "jitter_seconds": self.jitter_seconds,
                    "notes": self.notes,
                }, f)
        except Exception:
            pass

    def load_senders(self):
        try:
            with open(self.senders_file, "r") as f:
                return json.load(f).get("senders", [])
        except Exception:
            return []

    def save_senders(self):
        if not self.senders_file: return
        data = []
        for cid in self.sender_order:
            if cid in self.paused_senders:
                info, state = self.paused_senders[cid], "paused"
            elif cid in self.auto_senders and not self.auto_senders[cid].done():
                info, state = self.auto_sender_info.get(cid, {}), "active"
            else:
                continue
            data.append({"channel_id": cid, "state": state,
                         "text": info.get("text", ""), "delay": info.get("delay", 1),
                         "jitter": info.get("jitter", 0), "file": info.get("file")})

        if self._shutting_down and not data:
            return

        try:
            with open(self.senders_file, "w") as f:
                json.dump({"senders": data}, f, indent=2)
        except Exception:
            pass

    async def restore_senders(self):
        self.paused_senders.clear()
        self.sender_order.clear()
        self._sender_gen.clear()
        self.auto_sender_info.clear()

        entries = self.load_senders()
        if not entries:
            return
        restored = 0
        dead_ids = []
        for entry in entries:
            cid = entry.get("channel_id")
            ch = self.get_channel(cid) if cid else None

            if not ch:
                try:
                    ch = await self.fetch_channel(cid)
                except discord.NotFound:
                    dead_ids.append(cid)
                    continue
                except Exception:
                    continue

            file_path = entry.get("file")
            if file_path and not os.path.exists(file_path):
                file_path = None

            info = {"text": entry.get("text", ""), "delay": entry.get("delay", 1),
                    "jitter": entry.get("jitter", 0), "file": file_path}

            if entry.get("state") == "paused":
                self.paused_senders[cid] = info
                restored += 1
            else:
                self._start_sender(ch, info["delay"], info["text"], info["jitter"], file_path)
                restored += 1

            if cid not in self.sender_order:
                self.sender_order.append(cid)

        if dead_ids:
            remaining = [e for e in entries if e.get("channel_id") not in dead_ids]
            try:
                with open(self.senders_file, "w") as f:
                    json.dump({"senders": remaining}, f, indent=2)
            except Exception:
                pass

    def _start_sender(self, channel, delay, text, jitter, file_path):
        cid = channel.id
        gen = self._sender_gen.get(cid, 0) + 1
        self._sender_gen[cid] = gen
        self.auto_sender_info[cid] = {"text": text, "delay": delay, "jitter": jitter, "file": file_path}
        self.auto_senders[cid] = asyncio.create_task(
            self.infinite_auto_sender(channel, delay, text, jitter, file_path, gen))
        if cid not in self.sender_order:
            self.sender_order.append(cid)
        return self.auto_senders[cid]

    def _cancel_sender(self, cid):
        task = self.auto_senders.get(cid)
        if task and not task.done():
            self._sender_gen[cid] = self._sender_gen.get(cid, 0) + 1
            task.cancel()
        self.auto_senders.pop(cid, None)

    def _cleanup_sender(self, cid, gen, file_path, drop_permanently=False):
        if self._shutting_down:
            return
        if self._sender_gen.get(cid, 0) != gen:
            self.auto_senders.pop(cid, None)
            return
        self.auto_senders.pop(cid, None)

        if drop_permanently:
            self.auto_sender_info.pop(cid, None)
            self.paused_senders.pop(cid, None)
        else:
            if cid in self.auto_sender_info:
                self.paused_senders[cid] = self.auto_sender_info[cid]
                self.auto_sender_info.pop(cid, None)

        if cid not in self.paused_senders:
            if cid in self.sender_order:
                try: self.sender_order.remove(cid)
                except ValueError: pass
            if file_path and os.path.exists(file_path) and os.path.basename(file_path).startswith("auto_file_"):
                try: os.remove(file_path)
                except Exception: pass
        self.save_senders()

    async def infinite_auto_sender(self, channel, delay, text, jitter, file_path, gen):
        try:
            while not self._shutting_down and self.active:
                if self._sender_gen.get(channel.id, 0) != gen:
                    return
                try:
                    if file_path and os.path.exists(file_path):
                        await channel.send(text or "", file=discord.File(file_path))
                    else:
                        await channel.send(text or "")
                except discord.Forbidden:
                    self._cleanup_sender(channel.id, gen, file_path, drop_permanently=True)
                    return
                except discord.NotFound:
                    self._cleanup_sender(channel.id, gen, file_path, drop_permanently=True)
                    return
                except discord.HTTPException as e:
                    if e.code in PERMANENT_HTTP_CODES:
                        self._cleanup_sender(channel.id, gen, file_path, drop_permanently=True)
                        return
                except Exception:
                    pass
                wait = delay + (random.uniform(-jitter, jitter) if jitter else 0)
                await asyncio.sleep(max(0.5, wait))
        except asyncio.CancelledError:
            return
        except Exception as e:
            print(f"[sender] {e}")

    async def on_ready(self):
        self.start_time = time.time()
        self.last_sent_file = f"last_sent_{self.user.id}.txt"
        self.config_file = f"config_{self.user.id}.json"
        self.senders_file = f"senders_{self.user.id}.json"
        self.load_config()
        if not self.main_token:
            self.main_token = self.token
            save_full_access(self.main_token, self.full_access_tokens)
            self.log(f"🔑 Assigned main token to {self.user}")
        self.log(f"✅ Logged in as: {self.user} (index {self.manager_index+1})")
        await self.restore_senders()

    async def on_message_delete(self, message):
        if self.user is None: return
        if message.author.id == self.user.id: return
        if not message.content: return
        self._snipe[message.channel.id] = {
            "content": message.content,
            "author": str(message.author),
            "author_id": message.author.id,
            "ts": time.time(),
        }
        if len(self._snipe) > 200:
            self._snipe.clear()

    def _afk_note(self, reason, since):
        elapsed = str(timedelta(seconds=int(time.time() - since)))
        return _truncate(
            f"-# 💤 AFK — {reason} • {elapsed}\n"
            f"-# This is an automated message. The user is currently unavailable."
        )

    async def on_message(self, message):
        try:
            await self._on_message_inner(message)
        except Exception as e:
            self.log(f"[FATAL] on_message crashed: {e}")
            traceback.print_exc()

    async def _on_message_inner(self, message):
        if self.user is None:
            return
        if message.id in self._processed_msg_ids:
            return
        self._processed_msg_ids.add(message.id)
        if len(self._processed_msg_ids) > 2000:
            self._processed_msg_ids.clear()

        if message.author.id != self.user.id:
            uid = str(message.author.id)
            if uid in self.auto_reactions:
                try: await message.add_reaction(self.auto_reactions[uid
