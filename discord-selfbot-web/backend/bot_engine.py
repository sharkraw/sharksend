import discord, os, re, json, time, random, asyncio, shutil, traceback
from datetime import timedelta

ENABLE_WEB_SYNC = True

TOKENS_FILE = "tokens.json"
FULL_ACCESS_FILE = "full_access.json"
VALUES_FILE = "fruit_values.json"
DEMANDS_FILE = "fruit_demands.json"
MANUAL_VALUES_FILE = "manual_values.json"
AUTO_VALUES_FILE = "auto_values.json"
EMOJIS_CONFIG_FILE = "emojis_config.json"
AUTOVALUE_CONFIG_FILE = "autovalue_config.json"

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
RE_EMOJI_SHORTCODE = re.compile(r'(?<!<)(?<!<a):([a-zA-Z0-9_~]+):(?!\d+>)')

PERMANENT_HTTP_CODES = {50006, 50035, 200000}
POLL_EMOJI = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
GIVEAWAY_EMOJI = "🎉"

EIGHT_BALL = ["It is certain.", "Without a doubt.", "Yes — definitely.", "You may rely on it.",
    "Most likely.", "Outlook good.", "Signs point to yes.", "Reply hazy, try again.",
    "Ask again later.", "Better not tell you now.", "Cannot predict now.",
    "Concentrate and ask again.", "Don't count on it.", "My reply is no.",
    "My sources say no.", "Outlook not so good.", "Very doubtful."]
ROASTS = ["Your keyboard misses you. It's been waiting for you to type something useful.",
    "You have the personality of a default Discord avatar.",
    "If procrastination were an Olympic sport, you'd still be delaying the training.",
    "You're the human equivalent of a 'skip tutorial' button.",
    "You bring everyone so much joy... when you leave the room.",
    "You have something on your chin... no, the third one down.",
    "You're not stupid; you just have bad luck when thinking.",
    "You're proof that evolution can go in reverse.",
    "Your secrets are safe with me. I wasn't even listening.",
    "You have a face for radio and a voice for silent films."]

_FANCY_UPPER = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭"
_FANCY_LOWER = "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇"
_FANCY_DIGIT = "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"
_FANCY_TABLE = {}
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"): _FANCY_TABLE[ord(_c)] = _FANCY_UPPER[_i]
for _i, _c in enumerate("abcdefghijklmnopqrstuvwxyz"): _FANCY_TABLE[ord(_c)] = _FANCY_LOWER[_i]
for _i, _c in enumerate("0123456789"): _FANCY_TABLE[ord(_c)] = _FANCY_DIGIT[_i]

DEFAULT_EMOJIS = {"ok": "", "error": "", "info": "", "fruit": {}, "calc_win": "", "calc_loss": "", "calc_tie": "",
    "give": "", "receive": "", "tax": "", "help": "", "sender": "", "afk": ""}

def load_emojis_config():
    if not os.path.exists(EMOJIS_CONFIG_FILE):
        save_emojis_config(DEFAULT_EMOJIS); return dict(DEFAULT_EMOJIS)
    try:
        with open(EMOJIS_CONFIG_FILE, "r", encoding="utf-8") as f: data = json.load(f)
        for k, v in DEFAULT_EMOJIS.items():
            if k not in data: data[k] = v
        return data
    except Exception: return dict(DEFAULT_EMOJIS)

def save_emojis_config(c):
    try:
        with open(EMOJIS_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(c, f, indent=2, ensure_ascii=False)
    except Exception: pass

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception: pass

def load_tokens(): return load_json(TOKENS_FILE, [])
def save_tokens(t): save_json(TOKENS_FILE, t)

def load_full_access():
    d = load_json(FULL_ACCESS_FILE, {})
    return d.get("main_token", "").strip(), d.get("full_access_tokens", [])

def save_full_access(main_token, full_access_tokens):
    save_json(FULL_ACCESS_FILE, {"main_token": main_token.strip(), "full_access_tokens": full_access_tokens})

def load_values(): return load_json(VALUES_FILE, {})
def save_values(v): save_json(VALUES_FILE, v)

def load_demands():
    d = load_json(DEMANDS_FILE, {})
    return {k: str(x) for k, x in d.items()} if isinstance(d, dict) else {}

def save_demands(d): save_json(DEMANDS_FILE, d)
def load_manual_values(): return load_json(MANUAL_VALUES_FILE, {})
def save_manual_values(d): save_json(MANUAL_VALUES_FILE, d)
def load_auto_values(): return load_json(AUTO_VALUES_FILE, {})
def save_auto_values(d): save_json(AUTO_VALUES_FILE, d)

def load_autovalue_config():
    default = {"channel_id": None, "value_check_channel_id": None, "save_demand": True, "last_sync": 0}
    data = load_json(AUTOVALUE_CONFIG_FILE, {})
    if not isinstance(data, dict): return default
    for k, v in default.items():
        if k not in data: data[k] = v
    return data

def save_autovalue_config(d): save_json(AUTOVALUE_CONFIG_FILE, d)

def merge_values():
    auto = seed_catalog(load_auto_values())
    values, demands, sources = {}, {}, {}
    for fruit, info in auto.items():
        if isinstance(info, dict):
            values[fruit] = float(info.get("value", 0))
            demands[fruit] = str(info.get("demand", ""))
            sources[fruit] = "auto"
    save_values(values); save_demands(demands)
    return values, demands, sources

def parse_value_number(text):
    if text is None: return None
    t = str(text).lower().replace(",", "").replace(" ", "").strip()
    if not t: return None
    mult = 1
    if t.endswith("k"): mult = 1_000; t = t[:-1]
    elif t.endswith("m"): mult = 1_000_000; t = t[:-1]
    elif t.endswith("b"): mult = 1_000_000_000; t = t[:-1]
    elif t.endswith("t"): mult = 1_000_000_000_000; t = t[:-1]
    try: return float(t) * mult
    except ValueError: return None

def format_value(v):
    try: return f"{v:,.0f}"
    except Exception: return str(v)

def compact_value(v):
    try:
        v = float(v)
        if abs(v) >= 1_000_000_000_000: return f"{v/1_000_000_000_000:.2f}T".rstrip("0").rstrip(".")
        if abs(v) >= 1_000_000_000: return f"{v/1_000_000_000:.2f}B".rstrip("0").rstrip(".")
        if abs(v) >= 1_000_000: return f"{v/1_000_000:.2f}M".rstrip("0").rstrip(".")
        if abs(v) >= 1_000: return f"{v/1_000:.1f}K".rstrip("0").rstrip(".")
        return f"{v:,.0f}"
    except Exception: return str(v)

# ===================== BFV PARSERS =====================
def _strip_md(s):
    return (s or "").replace("**", "").replace("__", "").replace("`", "").replace("*", "").replace("_", "").strip()

def _norm_fruit_name(name):
    n = _strip_md(name).lower()
    n = re.sub(r'\s*\(\d+\s*of\s*\d+\)\s*$', '', n)
    n = re.sub(r'\(perm(?:anent)?\)', ' permanent', n)
    n = re.sub(r'\(phys(?:ical)?\)', ' physical', n)
    n = re.sub(r'\(regular\)', ' regular', n)
    n = re.sub(r'\bperm\b', 'permanent', n)
    n = re.sub(r'\bphys\b', 'physical', n)
    n = re.sub(r'\(north\)', ' north', n)
    n = re.sub(r'\(west\)', ' west', n)
    n = re.sub(r'\(east\)', ' east', n)
    n = re.sub(r'\(south\)', ' south', n)
    n = re.sub(r'^[^\w]+', '', n)
    n = re.sub(r'[^\w\s\-\(\)]', ' ', n)
    n = re.sub(r'\s+', ' ', n).strip()
    return n

def resolve_fruit_key(name, auto, manual=None):
    n = _norm_fruit_name(name)
    if not n: return name
    if n in auto: return n
    fp = _dedupe_fingerprint(n)
    for k in auto:
        if _dedupe_fingerprint(k) == fp:
            return k
    if manual and n in manual: return n
    for k in auto:
        if _norm_fruit_name(k) == n: return k
    if manual:
        for k in manual:
            if _norm_fruit_name(k) == n: return k
    n_set = set(n.split())
    for k in auto:
        if set(_norm_fruit_name(k).split()) == n_set: return k
    if manual:
        for k in manual:
            if set(_norm_fruit_name(k).split()) == n_set: return k
    return n

def parse_bfv_bulletin(full_text):
    out = []
    for raw_line in (full_text or "").splitlines():
        line = raw_line.strip()
        if not line: continue
        clean = re.sub(r'^[•\-*⬆️⬇️\s]+', '', line)
        clean = re.sub(r'<a?:\w+:\d+>', '', clean)
        clean = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF]', '', clean)
        clean = _strip_md(clean).strip()
        m = re.match(r'^([A-Za-z0-9\s\-\(\)&]+?)\s*[:—-]\s*([\d.,]+\s*[KMBT]?)\b', clean, re.IGNORECASE)
        if not m: continue
        fruit = _norm_fruit_name(m.group(1))
        val = parse_value_number(m.group(2))
        if not fruit or val is None: continue
        em = re.search(r'(<a?:\w+:\d+>|[\U0001F000-\U0001FAFF\u2600-\u27BF])', line)
        dm = re.search(r'(\d{1,2})\s*/\s*10', line)
        tr = re.search(r'\b(Stable|Rising|Lowering|Unstable|Fluctuating|Overpaid)\b', line, re.IGNORECASE)
        out.append({"fruit": fruit, "value": val, "icon": em.group(1) if em else "",
                    "demand": dm.group(0) if dm else "", "trend": tr.group(1).capitalize() if tr else ""})
    return out

TREND_WORDS = r'(?:Overpaid|Underpaid|Unstable|Stable|Rising|Increasing|Declining|Lowering|Decreasing|Dropping|Fluctuating|Hype|Hyped)'
_TREND_NORM = {
    "increasing": "Rising",
    "decreasing": "Lowering",
    "dropping": "Lowering",
}

def _strip_emojis(s):
    s = re.sub(r'<a?:\w+:\d+>', ' ', s or '')
    s = re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def _norm_trend(t):
    low = (t or "").strip().lower()
    return _TREND_NORM.get(low, low.capitalize())

def _extract_trend(text):
    clean = _strip_emojis(_strip_md(text or ""))
    # Arrow transition e.g. "Unstable → Stable"
    tm_t = re.search(
        rf'({TREND_WORDS})\s*(?:→|->|=>|to)\s*({TREND_WORDS})',
        clean, re.IGNORECASE)
    if tm_t:
        return f"{_norm_trend(tm_t.group(1))} → {_norm_trend(tm_t.group(2))}"
    # Explicit "Trend: Overpaid" (even across a newline)
    tm_lbl = re.search(
        rf'\bTrend\b\s*[:\-–—]?\s*(?:\n\s*)?({TREND_WORDS})\b',
        clean, re.IGNORECASE)
    if tm_lbl:
        return _norm_trend(tm_lbl.group(1))
    # Fallback: standalone trend word
    tm_single = re.search(rf'\b({TREND_WORDS})\b', clean, re.IGNORECASE)
    if tm_single:
        return _norm_trend(tm_single.group(1))
    return ""

def _extract_demand(text):
    clean = _strip_emojis(_strip_md(text or ""))
    dm = re.search(r'\bDemand\b\s*[:\-–—]?\s*(?:\n\s*)?(\d{1,2})\s*/\s*10\b', clean, re.IGNORECASE)
    if dm:
        return f"{dm.group(1)}/10"
    dm2 = re.search(r'\b(\d{1,2})\s*/\s*10\b', clean)
    if dm2:
        return f"{dm2.group(1)}/10"
    dm3 = re.search(r'\bDemand\b\s*[:\-–—]?\s*(?:\n\s*)?(\d{1,2})\b', clean, re.IGNORECASE)
    if dm3 and 0 <= int(dm3.group(1)) <= 10:
        return f"{dm3.group(1)}/10"
    return ""

def _extract_card_value(lines):
    # 1. Explicit arrow transition e.g. "60,000,000 → 70,000,000" or "60M -> 70M"
    joined = "\n".join(lines)
    rm_reg = re.search(
        r'\b(?:reg(?:ular)?|physical|trade)[ \t]+value\b[ \t]*[:\-–—]?[ \t]*\$?[ \t]*[\d.,]+[ \t]*[KMBT]?[ \t]*(?:→|->|=>)[ \t]*([\d.,]+[ \t]*[KMBT]?)(?![A-Za-z])',
        joined, re.IGNORECASE)
    if rm_reg:
        v = parse_value_number(rm_reg.group(1))
        if v is not None and v >= 1000:
            return v
    for ln in lines:
        low_ln = ln.lower()
        if any(bad in low_ln for bad in ("history", "perm value", "permanent value", "beli", "robux", "price")):
            continue
        am = re.search(
            r'([\d.,]+[ \t]*[KMBT]?)(?![A-Za-z])[ \t]*(?:→|->|=>)[ \t]*([\d.,]+[ \t]*[KMBT]?)(?![A-Za-z])',
            ln, re.IGNORECASE)
        if am:
            v = parse_value_number(am.group(2))
            if v is not None and v >= 1000:
                return v
    # 2. Labeled value line (prefer regular/trade value, skip price/beli/robux)
    for ln in lines:
        low = ln.lower()
        if any(bad in low for bad in ("beli", "robux", "price", "stock", "cooldown", "chance")):
            continue
        lm = re.search(
            r'\b(?:reg(?:ular)?[ \t]+|physical[ \t]+|trade[ \t]+)?value\b[ \t]*[:\-–—]?[ \t]*\$?[ \t]*([\d.,]+[ \t]*[KMBT]?)(?![A-Za-z])',
            ln, re.IGNORECASE)
        if lm:
            v = parse_value_number(lm.group(1))
            if v is not None and v >= 1000:
                return v
    # 3. Value label on one line, number on the next line
    for i, ln in enumerate(lines[:-1]):
        low = ln.lower().strip(" :-–—")
        if low in ("value", "reg value", "regular value", "physical value", "trade value"):
            v = parse_value_number(lines[i + 1].lstrip("$ "))
            if v is not None and v >= 1000:
                return v
    # 4. Fallback: first standalone number >= 1000 or with K/M/B/T suffix (ignore small UI numbers)
    for ln in lines[:25]:
        low = ln.lower()
        if any(bad in low for bad in ("beli", "robux", "price", "demand", "/10", "id:", "http", "history", "over ")):
            continue
        if re.match(r'^\$?[ \t]*[\d.,]+[ \t]*[KMBT]?$', ln.strip(), re.IGNORECASE):
            has_suffix = bool(re.search(r'[KMBT]$', ln.strip(), re.IGNORECASE))
            v = parse_value_number(ln.lstrip("$ "))
            if v is not None and (v >= 1000 or (has_suffix and v > 0)):
                return v
    return None

_SKIN_KEYWORDS = (
    "skin", "limited", "frame break", "empyrean", "chromatic", "eclipse",
    "parrot", "doghouse", "vibes", "meme-meme", "rabid", "ravenous",
    "galaxy ", "crimson ", "ember ", "frostbound ", "starlight ", "daydream ",
    "moonstone ", "sundown ", "snow leopard", "runic fiend", "fiend", "werewolf",
    "sadness ", "celestial ", "frustration ", "torment ", "hellfire",
    "matrix ", "requiem ", "glacier ", "topaz ", "bluesteel ",
    "dog blade", "lime blade", "red lightning", "green lightning",
    "yellow lightning", "purple lightning", "super spirit", "arcsteel",
    "divine portal", "azura bomb", "nuclear bomb", "thermite bomb",
    "celebration bomb", "rose quartz", "emerald diamond", "ruby diamond",
    "scarlet ghost",
)

# ===================== MASTER CATALOG (PRE-SEEDED) =====================
CATALOG_GAMEPASSES = [
    "Fruit Notifier", "Mythical Scrolls", "Dark Blade", "Legendary Scrolls",
    "2x Mastery", "2x Money", "+1 Fruit Storage", "2x Boss Drops", "Fast Boats",
]

CATALOG_PHYSICAL_FRUITS = [
    "Rocket",
    "Spin",
    "Blade",
    "Spring",
    "Bomb",
    "Smoke",
    "Spike",
    "Flame",
    "Ice",
    "Sand",
    "Dark",
    "Eagle",
    "Diamond",
    "Light",
    "Rubber",
    "Ghost",
    "Magma",
    "Quake",
    "Buddha",
    "Love",
    "Creation",
    "Spider",
    "Sound",
    "Phoenix",
    "Portal",
    "Lightning",
    "Pain",
    "Blizzard",
    "Gravity",
    "Mammoth",
    "T-Rex",
    "Dough",
    "Shadow",
    "Gas",
    "Spirit",
    "Tiger",
    "Yeti",
    "Magnet",
    "Venom",
    "Kitsune",
    "Control",
    "Dragon (East)",
    "Dragon (West)",
]

CATALOG_LIMITEDS = [
    "Eclipse Dragon",
    "Rabid Dog Blade",
    "Frosty (Frame Break)",
    "Doghouse (Frame Break)",
    "Frostbound Dragon (North)",
    "Vibes (Frame Break)",
    "Galaxy Empyrean (Kitsune)",
    "Empyrean (Kitsune)",
    "Ember Dragon (West)",
    "Parrot Eagle",
    "Meme-Meme",
    "Purple Lightning",
    "Super Spirit Pain",
    "Arcsteel Magnet",
    "Ravenous Venom",
    "Runic Fiend (Yeti)",
    "Divine Portal",
    "Red Lightning",
    "Dog Blade",
    "Celestial Pain",
    "Fiend Yeti",
    "Werewolf",
    "Sadness Pain",
    "Azura Bomb",
    "Nuclear Bomb",
    "Thermite Bomb",
    "Frustration Pain",
    "Matrix Eagle",
    "Starlight Gravity",
    "Requiem Eagle",
    "Green Lightning",
    "Rose Quartz Diamond",
    "Emerald Diamond",
    "Yellow Lightning",
    "Hellfire Gas",
    "Ruby Diamond",
    "Torment Pain",
    "Glacier Eagle",
    "Scarlet Ghost",
    "Celebration Bomb",
    "Lime Blade",
    "Topaz Diamond",
    "Daydream Portal",
    "Snow Leopard Tiger",
    "Bluesteel Rocket",
    "Moonstone Ice",
    "Sundown Dark",
]

_ALIAS_TO_CANONICAL = {
    "parrot": "parrot eagle",
    "werewolf tiger": "werewolf",
    "runic fiend": "runic fiend yeti",
    "fiend": "fiend yeti",
    "empyrean": "empyrean kitsune",
    "galaxy empyrean": "galaxy empyrean kitsune",
    "hellfire": "hellfire gas",
}

# Known alias word-sets -> canonical display key (dedupes parenthetical & reordered names)
def _dedupe_fingerprint(name):
    n = _norm_fruit_name(name)
    n = n.replace("(", " ").replace(")", " ")
    n = " ".join(n.split())
    if n in _ALIAS_TO_CANONICAL:
        n = _ALIAS_TO_CANONICAL[n]
    # Remove redundant filler word "hydra" in "ravenous hydra venom"
    toks = [t for t in n.split() if t and t != "hydra"]
    # Keep Permanent Dragon (East) and Permanent Dragon (West) separate (43 perms total)
    return tuple(sorted(toks))

def dedupe_auto_values(auto):
    """Merge duplicate entries that share the same normalized word-set (e.g. 'Galaxy Empyrean (Kitsune)' vs 'Galaxy Empyrean Kitsune')."""
    if not isinstance(auto, dict):
        return {}
    buckets = {}
    for k, v in auto.items():
        if not isinstance(v, dict):
            continue
        fp = _dedupe_fingerprint(k)
        val = float(v.get("value", 0) or 0)
        ts = int(v.get("updated", 0) or 0)
        if isinstance(v.get("icon"), str) and "gameful.com/media/" in v["icon"].lower():
            v = dict(v)
            v["icon"] = ""
        has_icon = 1 if (isinstance(v.get("icon"), str) and v["icon"].startswith("http")) else 0
        existing = buckets.get(fp)
        if existing is None:
            buckets[fp] = (k, dict(v))
        else:
            ek, ev = existing
            eval_num = float(ev.get("value", 0) or 0)
            ets = int(ev.get("updated", 0) or 0)
            # Prefer non-zero value, then newer timestamp, then canonical display key
            pick_new = False
            if val > 0 and eval_num <= 0:
                pick_new = True
            elif val > 0 and eval_num > 0 and ts > ets:
                pick_new = True
            elif val == eval_num and ts > ets:
                pick_new = True
            winner_k, winner_v = (k, dict(v)) if pick_new else (ek, dict(ev))
            loser_v = ev if pick_new else v
            # Preserve best non-empty metadata across merged duplicates
            if not winner_v.get("trend_label") and loser_v.get("trend_label"):
                winner_v["trend_label"] = loser_v["trend_label"]
            if not winner_v.get("demand") and loser_v.get("demand"):
                winner_v["demand"] = loser_v["demand"]
            if (not str(winner_v.get("icon", "")).startswith("http")) and str(loser_v.get("icon", "")).startswith("http"):
                winner_v["icon"] = loser_v["icon"]
            if not winner_v.get("reason") and loser_v.get("reason"):
                winner_v["reason"] = loser_v["reason"]
            buckets[fp] = (winner_k, winner_v)
    return {k: v for k, v in buckets.values()}

def seed_catalog(auto=None):
    """Ensure every Gamepass (9), Physical Fruit (43), Permanent Fruit (42), and known Limited/Skin exists."""
    data = dedupe_auto_values(auto if auto is not None else load_auto_values())
    existing_fps = {_dedupe_fingerprint(k): k for k in data}
    changed = False

    def _ensure(display_name, item_type, category):
        nonlocal changed
        key = _canonical_key(display_name, item_type)
        fp = _dedupe_fingerprint(key)
        if fp in existing_fps:
            ek = existing_fps[fp]
            if data[ek].get("type") != item_type:
                data[ek]["type"] = item_type
                data[ek]["category"] = category
                changed = True
            return
        data[key] = {
            "value": 0,
            "icon": "",
            "demand": "",
            "trend": 0,
            "trend_label": "",
            "reason": "",
            "type": item_type,
            "category": category,
            "updated": 0,
        }
        existing_fps[fp] = key
        changed = True

    for name in CATALOG_GAMEPASSES:
        _ensure(name, "gamepass", "Gamepass")
    for name in CATALOG_PHYSICAL_FRUITS:
        _ensure(name, "physical", "Fruit")
    # Permanent fruits (all 43 matching Physical Fruits)
    for name in CATALOG_PHYSICAL_FRUITS:
        _ensure(f"Permanent {name}", "permanent", "Permanent")
    for name in CATALOG_LIMITEDS:
        _ensure(name, "limited", "Skins")

    if changed or auto is None:
        save_auto_values(data)
    return data

_GAMEPASS_NAMES = {
    "2x mastery", "2x money", "2x boss drops", "2x boss drop",
    "fast boats", "dark blade", "fruit notifier",
    "fruit storage", "+1 fruit storage", "1 fruit storage",
    "mythical scroll", "mythical scrolls", "legendary scroll", "legendary scrolls",
}

def _extract_icon_url(obj):
    """Extract first non-chart HTTPS icon/thumbnail URL from a Discord message dict or embeds."""
    found = []
    def _scan(o, depth=0, key_hint=""):
        if depth > 14 or o is None: return
        if isinstance(o, str):
            low_o = o.lower()
            if "gameful.com/media/" in low_o:
                return
            if o.startswith("https://") and any(ext in low_o for ext in (".png", ".webp", ".jpg", ".jpeg", ".gif", "cdn.discordapp.com", "media.discordapp.net", "static.wikia.nocookie.net")):
                score = 0
                if key_hint in ("thumbnail", "accessory"): score += 10
                if "chart" in o.lower() or "graph" in o.lower() or "history" in o.lower(): score -= 10
                if "avatar" in o.lower() or "emoji" in o.lower(): score -= 2
                found.append((score, o))
            return
        if isinstance(o, dict):
            thumb = o.get("thumbnail")
            if isinstance(thumb, dict) and isinstance(thumb.get("url"), str):
                _scan(thumb["url"], depth + 1, "thumbnail")
            media = o.get("media")
            if isinstance(media, dict) and isinstance(media.get("url"), str):
                _scan(media["url"], depth + 1, key_hint or "media")
            acc = o.get("accessory")
            if isinstance(acc, dict):
                _scan(acc, depth + 1, "accessory")
            for k, v in o.items():
                if k in ("thumbnail", "media", "accessory"): continue
                if isinstance(v, (dict, list)):
                    _scan(v, depth + 1, k)
                elif isinstance(v, str) and k in ("url", "proxy_url"):
                    _scan(v, depth + 1, key_hint or k)
        elif isinstance(o, list):
            for item in o:
                _scan(item, depth + 1, key_hint)
    _scan(obj)
    if not found:
        return ""
    found.sort(key=lambda x: x[0], reverse=True)
    return found[0][1]

def _extract_category_and_type(full_text, fruit_name=""):
    clean_lines = [_strip_emojis(_strip_md(ln)).strip() for ln in (full_text or "").splitlines()]
    clean_lines = [ln for ln in clean_lines if ln]
    clean = "\n".join(clean_lines)
    low = clean.lower()
    low_lines = [ln.lower() for ln in clean_lines]
    fname_low = _norm_fruit_name(fruit_name or "")
    fp = _dedupe_fingerprint(fname_low)
    phys_fps = {_dedupe_fingerprint(x) for x in CATALOG_PHYSICAL_FRUITS}
    lim_fps = {_dedupe_fingerprint(x) for x in CATALOG_LIMITEDS}
    gp_fps = {_dedupe_fingerprint(x) for x in CATALOG_GAMEPASSES}
    category = ""
    cm = re.search(r'\bCategory\b[ \t]*[:\-–—]?[ \t]*([A-Za-z][A-Za-z0-9 &/\-]{1,25})', clean, re.IGNORECASE)
    if cm:
        category = cm.group(1).strip()
    cat_low = category.lower()
    has_reg = ("reg value" in low or "regular value" in low)
    has_perm_label = ("perm value" in low or "permanent value" in low)
    has_perm_line = any(ln == "permanent" for ln in low_lines)
    if ("gamepass" in cat_low or "game pass" in cat_low or cat_low == "pass"
            or fname_low in _GAMEPASS_NAMES or fp in gp_fps or fname_low.startswith("2x ")):
        item_type = "gamepass"
    elif ("permanent" in fname_low or "blox fruits · permanent" in low
            or "blox fruits • permanent" in low or "permanent" in cat_low
            or has_perm_line or (has_perm_label and not has_reg)):
        item_type = "permanent"
    elif fp in lim_fps:
        item_type = "limited"
    elif fp in phys_fps:
        item_type = "physical"
    elif ("blox fruits · limited" in low or "blox fruits • limited" in low
            or "skins" in cat_low or "skin" in cat_low or "limited" in cat_low
            or any(kw in fname_low for kw in _SKIN_KEYWORDS)):
        item_type = "limited"
    else:
        item_type = "physical"
    if not category:
        if item_type == "gamepass": category = "Gamepass"
        elif item_type == "permanent": category = "Permanent"
        elif item_type == "limited": category = "Limited"
        else: category = "Fruit"
    return item_type, category

def _canonical_key(fruit_name, item_type):
    base = _norm_fruit_name(fruit_name)
    if item_type == "permanent":
        if "permanent" not in base.split():
            base = f"permanent {base}".strip()
        pass
    return base

def parse_bfv_card(full_text):
    if not full_text: return None
    clean_full = _strip_emojis(full_text)
    tm = re.search(r'([A-Za-z0-9][A-Za-z0-9\s\-\(\)\']+?)\s*\(\s*\d+\s*of\s*\d+\s*\)', clean_full, re.IGNORECASE)
    if not tm: return None
    fruit = _norm_fruit_name(tm.group(1))
    if not fruit or len(fruit) < 2: return None
    lines = [_strip_emojis(_strip_md(ln)).strip().lstrip("#").strip() for ln in full_text.splitlines()]
    lines = [ln for ln in lines if ln]
    trend_label = _extract_trend(full_text)
    demand = _extract_demand(full_text)
    value = _extract_card_value(lines)
    reason = ""
    rm = re.search(r'(?:why\s+it\s+changed|reason)\s*[:\-]?\s*(.+)', clean_full, re.IGNORECASE)
    if rm:
        r_raw = rm.group(1).strip().splitlines()[0]
        r_raw = re.split(r'\s*-#\s*|\s*Vote on this change|\s+[A-Za-z0-9\s\-\(\)]+\(\d+\s*of\s*\d+\)', r_raw, flags=re.IGNORECASE)[0]
        reason = _strip_md(r_raw).strip(" >·-")
    item_type, category = _extract_category_and_type(full_text, fruit)
    fruit = _canonical_key(fruit, item_type)
    return {"fruit": fruit, "value": value, "trend_label": trend_label, "demand": demand, "reason": reason, "type": item_type, "category": category}

_VC_SKIP_SUBSTRINGS = (
    "blox fruits", "value update", "value check", "reg value", "perm value",
    "physical value", "trade value", "trend", "demand", "category", "listings",
    "item page", "value list", "gamepass", "skins", "fruits", "calculator",
    "beli", "robux", "price", "status", "updated", "click here", "powered by",
    "http://", "https://", "discord.gg",
)
_VC_SKIP_EXACT = {
    "view", "check", "share", "compare", "details", "trade", "value",
    "stable", "rising", "increasing", "lowering", "decreasing", "dropping",
    "unstable", "fluctuating", "overpaid", "underpaid", "high", "low", "medium",
    "yes", "no", "ok", "back", "next", "prev", "close", "info", "help",
}

def parse_value_check_card(full_text):
    """Parse #value-check cards cleanly, stripping emojis/markdown and preferring labeled values."""
    if not full_text: return None
    lines = []
    for raw_ln in full_text.splitlines():
        ln = _strip_emojis(_strip_md(raw_ln)).strip().lstrip("#").strip()
        if ln: lines.append(ln)
    if not lines: return None

    fruit = ""
    for ln in lines[:8]:
        low = ln.lower()
        if low in _VC_SKIP_EXACT:
            continue
        if any(skip in low for skip in _VC_SKIP_SUBSTRINGS):
            continue
        if re.search(r'^[A-Za-z0-9][A-Za-z0-9\s\-\(\)\'&]+$', ln) and not re.match(r'^\d+(?:[.,]\d+)?\s*[KMBT]?$', ln, re.IGNORECASE) and 2 <= len(ln) <= 40:
            fruit = _norm_fruit_name(ln)
            break
    if not fruit: return None

    val = _extract_card_value(lines)
    if val is None or val <= 0: return None

    trend = _extract_trend(full_text)
    demand = _extract_demand(full_text)
    item_type, category = _extract_category_and_type(full_text, fruit)
    fruit = _canonical_key(fruit, item_type)
    return {"fruit": fruit, "value": val, "trend_label": trend, "demand": demand, "type": item_type, "category": category}

def parse_duration(text, strict=False):
    if strict and not RE_DURATION_STRICT.match(text.strip()): return 0
    total = 0
    for num, unit in RE_DURATION.findall(text):
        n = int(num)
        if unit == 's': total += n
        elif unit == 'm': total += n * 60
        elif unit == 'h': total += n * 3600
    return total

def fancy_text(text): return text.translate(_FANCY_TABLE)

def parse_indices(args, max_n):
    result = set()
    for arg in args:
        for piece in arg.split(','):
            piece = piece.strip()
            if piece.lower() == "all": return set(range(1, max_n + 1))
            if "-" in piece:
                try:
                    a, b = piece.split("-", 1); a, b = int(a), int(b)
                    result.update(range(min(a, b), max(a, b) + 1))
                except ValueError: pass
            elif piece.isdigit(): result.add(int(piece))
    return {n for n in result if 1 <= n <= max_n}

def _truncate(text, limit=1900):
    text = text or "—"
    return text if len(text) <= limit else text[:limit - 10] + "\n..."

EMOJIS_CONFIG = load_emojis_config()

def ok_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("ok", ""); space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def err_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("error", ""); space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def info_text(lang, ar, en):
    e = EMOJIS_CONFIG.get("info", ""); space = " " if e else ""
    return _truncate(f"{e}{space}" + (ar if lang == "ar" else en))

def list_text(title, lines):
    body = "\n".join(lines) if lines else "—"
    return _truncate(f"**{title}**\n{body}")

async def paginate_text(channel, entries, title, per_page=5, lang="en", author=None):
    if not entries: await channel.send(info_text(lang, "لا توجد نتائج.", "No results.")); return
    pages = []
    total_pages = ((len(entries) - 1) // per_page) + 1
    for i in range(0, len(entries), per_page):
        body = "\n\n".join(entries[i:i + per_page]); page_no = i // per_page + 1
        pages.append(_truncate(f"**{title}**\n\n{body}\n\n*{page_no}/{total_pages}*"))
    if len(pages) == 1: await channel.send(pages[0]); return
    msg = await channel.send(pages[0])
    try: await msg.add_reaction("◀️"); await msg.add_reaction("▶️"); await msg.add_reaction("❌")
    except Exception: return
    current = 0
    def check(reaction, user):
        return (author is None or user == author) and reaction.message.id == msg.id and str(reaction.emoji) in ("◀️", "▶️", "❌")
    while True:
        try: reaction, user = await msg.client.wait_for('reaction_add', timeout=60.0, check=check)
        except asyncio.TimeoutError:
            try: await msg.clear_reactions()
            except Exception: pass
            return
        except Exception: return
        emoji = str(reaction.emoji)
        if emoji == "▶️" and current + 1 < len(pages): current += 1; await msg.edit(content=pages[current])
        elif emoji == "◀️" and current > 0: current -= 1; await msg.edit(content=pages[current])
        elif emoji == "❌":
            try: await msg.delete()
            except Exception: pass
            return
        try: await msg.remove_reaction(emoji, user)
        except Exception: pass

# ===================== BOT MANAGER =====================
class BotManager:
    def __init__(self): self.clients = []; self._login_tasks = []
    def add_client(self, client):
        self.clients.append(client); client.manager_index = len(self.clients) - 1
    def remove_client(self, index):
        if 0 <= index < len(self.clients):
            client = self.clients.pop(index); client._shutting_down = True
            asyncio.create_task(client.close())
            for i, c in enumerate(self.clients): c.manager_index = i
            return True
        return False
    def list_clients_info(self):
        return [(idx, cl.user.name if cl.user else "Logging in...",
                 str(timedelta(seconds=int(time.time() - cl.start_time))) if cl.start_time else "",
                 "SA" if cl.lang == "ar" else "EN", cl.prefix)
                for idx, cl in enumerate(self.clients, start=1)]
    def get_client_by_index(self, index):
        return self.clients[index - 1] if 1 <= index <= len(self.clients) else None
    def get_client_indices(self, targets_str):
        if targets_str.lower() == "all": return list(range(1, len(self.clients) + 1))
        out = []
        for part in targets_str.split(','):
            try:
                idx = int(part.strip())
                if 1 <= idx <= len(self.clients): out.append(idx)
            except ValueError: pass
        return out
    def track_login(self, task, label):
        self._login_tasks.append(task)
        def _done(t):
            if t.cancelled(): return
            exc = t.exception()
            if exc: print(f"⚠️ Login task '{label}' failed: {exc!r}")
        task.add_done_callback(_done)
    async def start_client(self, token):
        c = SelfBotClient(token); self.add_client(c)
        task = asyncio.create_task(c.start(token))
        self.track_login(task, token[:10] + "..."); return c

manager = BotManager()

SECTIONS_DATA = {"core": [
        "`{p}status` – Bot status", "`{p}setprefix <prefix>` – Change prefix",
        "`{p}lang ar/en/all ar/all en` – Switch language",
        "`{p}on` / `{p}off` – Activate/deactivate", "`{p}delay <seconds>` – Change delay",
        "`{p}a <time> <msg> [channel]` – Start auto-sender",
        "`{p}multiadd <message>` then `<delay> <channel>` lines",
        "`{p}alist` – List senders", "`{p}stop [numbers]` – Pause senders",
        "`{p}start [numbers]` – Resume paused senders", "`{p}s [numbers]` – Delete senders permanently",
        "`{p}jitter <seconds>` – Randomize intervals", "`{p}react <user_id> <emoji>` – Auto-react to user",
        "`{p}sh <trigger> <reply>` – Auto-reply in channels",
        "`{p}value <fruit> <value> [emoji...]` – Set fruit value",
        "`{p}value emoji <fruit> <emoji...>` – Replace emojis",
        "`{p}value addemoji <fruit> <emoji...>` – Add emojis",
        "`{p}value noemoji <fruit>` – Remove emojis",
        "`{p}demand <fruit> <text>` – Set demand", "`{p}demand list` / `remove` / `clear` – Manage demands",
        "`{p}fv <fruit1> [fruit2] ...` – Get fruit value(s)",
        "`{p}calc <give> for <receive>` – Trade calculator",
        "`{p}remind <time> <msg>` – Set reminder", "`{p}del <number>` – Delete your own messages",
        "`{p}purge <number>` – Bulk delete your messages", "`{p}autovalue` – Sync values from #value-updates",
    ], "utility": [
        "`{p}tax <amount>` – Calculate tax", "`{p}settax <percent>` – Change tax rate",
        "`{p}font <text>` – Fancy font", "`{p}av [@user]` – Avatar",
        "`{p}banner [@user]` – Banner", "`{p}userinfo [@user]` – User card",
        "`{p}afk [reason]` – AFK mode", "`{p}dm <user_id> <msg>` – Send DM",
        "`{p}serverlist` – Server list", "`{p}massdm <msg> [limit]` – Mass DM",
        "`{p}watchlist add/remove/list` – Watchlist",
        "`{p}autoreply add/remove/list` – DM auto-reply", "`{p}aidm on/off` – AI DM",
        "`{p}aiprompt <prompt>` – Set AI prompt", "`{p}ping` – Latency",
        "`{p}snipe` – Last deleted message", "`{p}tts <text>` – Send TTS",
        "`{p}note save/list/get/remove` – Personal notes",
    ], "fun": [
        "`{p}roast [@user]` – Playful roast", "`{p}8ball <question>` – Magic 8-ball",
        "`{p}roll NdM` – Dice roll", "`{p}coinflip` – Heads or tails",
        "`{p}choose a | b | c` – Pick one randomly", "`{p}poll <q> | opt1 | opt2` – Reaction poll",
        "`{p}gstart <time> | <prize>` – Giveaway", "`{p}jumbo <emoji>` – Enlarge emoji",
        "`{p}weather <city>` – Weather", "`{p}github <user>` – GitHub profile",
    ], "translate": [
        "`{p}tr <text>` – Translate", "`{p}tr <lang> <text>` – Translate to lang",
        "`{p}tr list` – Supported languages",
    ], "multi": [
        "`{p}token <token>` – Add account", "`{p}tokenlist` – List accounts",
        "`{p}removetoken <number>` – Remove account",
    ], "fullaccess": [
        "`{p}setmain <token>` – Set main token", "`{p}addaccess <token>` – Add authorized token",
        "`{p}removeaccess <token>` – Remove authorized token",
    ], "exec": [
        "`{p}exec <targets> <command>`", "`{p}exec-lang <targets> <ar/en>`",
        "`{p}sync leave <guild_id>`", "`{p}sync send <channel_id> <message>`",
        "`{p}sync react <message_id> <emoji>`", "`{p}sync voice <channel_id>`",
        "`{p}clone full/roles/emojis/channels/messages <src> <tgt> [--delete]`",
        "`{p}roleall <role_id>`",
    ]}

class _FakeChannelProxy:
    def __init__(self, real_channel): self._real = real_channel
    def __getattr__(self, name): return getattr(self._real, name)
    async def send(self, *args, **kwargs): return await self._real.send(*args, **kwargs)
    async def fetch_message(self, *args, **kwargs): return await self._real.fetch_message(*args, **kwargs)
    def typing(self): return self._real.typing()
    def history(self, *args, **kwargs): return self._real.history(*args, **kwargs)

class FakeMessage:
    def __init__(self, author, channel, content, guild, jump_url="#"):
        self.author = author; self.channel = channel; self.content = content
        self.guild = guild; self.id = random.randint(1, 10**9)
        self.reference = None; self.jump_url = jump_url
        self.mentions = []; self.attachments = []; self._deleted = False
    async def reply(self, content=None, **kwargs):
        if content is None: content = "—"
        return await self.channel.send(str(content))
    async def delete(self): self._deleted = True

class SelfBotClient(discord.Client):
    def __init__(self, token, *args, **kwargs):
        super().__init__(self_bot=True, *args, **kwargs)
        self.token = token.strip()
        self.manager_index = None; self.start_time = None; self.active = True
        self.delay = 3; self.last_command_id = None; self.command_cooldown = {}
        self.afk_users = {}; self.auto_senders = {}; self.auto_sender_info = {}
        self.sender_order = []; self.paused_senders = {}; self._sender_gen = {}
        self._shutting_down = False; self.jitter_seconds = 0; self.last_sent_file = None
        self.lang = "ar"; self.prefix = "$"; self.tax_rate = 5.0
        self.config_file = None; self.watchlist = set(); self.watchlist_log_channel = None
        self.auto_replies = {}; self._auto_reply_patterns = {}; self.auto_reactions = {}
        self.sh_replies = {}; self._sh_patterns = {}
        self.fruit_values = {}; self.fruit_demands = {}; self.value_sources = {}
        self.ai_dm_enabled = False
        self.ai_prompt = "You are a helpful assistant. Keep responses short and friendly."
        self.senders_file = None; self._dm_cooldowns = {}; self._translate_available = None
        self._snipe = {}; self.notes = {}; self._processed_msg_ids = set()
        self.main_token, self.full_access_tokens = load_full_access()
        self.main_token = self.main_token.strip()
        self._logs = []; self._autovalue_task = None
        self._guild_emoji_cache = {}

    def log(self, msg):
        ist = time.gmtime(time.time() + 19800)
        line = f"[{time.strftime('%H:%M:%S', ist)} IST] {msg}"
        self._logs.append(line)
        if len(self._logs) > 300: self._logs = self._logs[-300:]
        print(f"[{self.user}] {msg}" if self.user else msg)

    def _(self, ar, en): return ar if self.lang == "ar" else en

    def fruit_label(self, fruit):
        name = (fruit or "").strip()
        emoji = EMOJIS_CONFIG.get("fruit", {}).get(name.lower(), "")
        return f"{emoji} {name}" if emoji else name

    def fruit_display(self, fruit, value=None, show_demand=True):
        label = self.fruit_label(fruit); parts = [label]
        if value is not None: parts.append(f"`{format_value(value)}`")
        if show_demand:
            demand = self.fruit_demands.get(fruit.lower())
            if demand: parts.append(f"· {demand}")
        return " — ".join(parts) if value is not None else " ".join(parts)

    def fruit_source_label(self, fruit):
        src = getattr(self, "value_sources", {}).get(fruit.lower(), "")
        if src == "manual": return "📌 Manual"
        if src == "auto": return "⚡ Auto"
        return ""

    def _build_emoji_map(self, guild=None):
        emoji_map = {}
        pools = []
        if guild is not None:
            pools.append(getattr(guild, "emojis", None) or [])
            cached = self._guild_emoji_cache.get(guild.id)
            if cached:
                pools.append(cached)
        pools.append(getattr(self, "emojis", None) or [])
        for pool in pools:
            for e in pool:
                name = getattr(e, "name", None)
                if not name:
                    continue
                key = name.lower()
                if key not in emoji_map:
                    emoji_map[key] = str(e)
        # Fallback: check fruit emoji config if it holds a valid custom emoji markup
        for fruit_name, raw_emoji in (EMOJIS_CONFIG.get("fruit") or {}).items():
            if not isinstance(raw_emoji, str):
                continue
            key = fruit_name.lower()
            if key not in emoji_map and RE_CUSTOM_EMOJI.match(raw_emoji.strip()):
                emoji_map[key] = raw_emoji.strip()
        return emoji_map

    def resolve_emojis(self, text, guild=None):
        if not text or ":" not in text:
            return text
        emoji_map = self._build_emoji_map(guild)
        if not emoji_map:
            return text
        return RE_EMOJI_SHORTCODE.sub(
            lambda m: emoji_map.get(m.group(1).lower(), m.group(0)),
            text,
        )

    async def resolve_emojis_async(self, text, guild=None):
        resolved = self.resolve_emojis(text, guild)
        if not resolved or guild is None or not RE_EMOJI_SHORTCODE.search(resolved):
            return resolved
        # Fetch target guild emojis once if any shortcode is still unresolved
        if guild.id not in self._guild_emoji_cache:
            try:
                fetched = await guild.fetch_emojis()
                self._guild_emoji_cache[guild.id] = list(fetched)
            except Exception as e:
                self.log(f"⚠️ fetch_emojis failed for guild {guild.id}: {e}")
                self._guild_emoji_cache[guild.id] = []
        return self.resolve_emojis(resolved, guild)

    def is_full_access(self):
        if not self.main_token: return False
        return self.token == self.main_token or self.token in self.full_access_tokens

    async def close(self):
        self._shutting_down = True
        if self._autovalue_task and not self._autovalue_task.done(): self._autovalue_task.cancel()
        try: await super().close()
        except Exception: pass

    def load_config(self):
        if self.config_file and os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r") as f: c = json.load(f)
                self.prefix = c.get("prefix", "$"); self.lang = c.get("lang", "ar")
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
            except Exception: pass
        values, demands, sources = merge_values()
        self.fruit_values = values; self.fruit_demands = demands; self.value_sources = sources
        self._compile_sh(); self._compile_auto_replies()

    def _compile_sh(self):
        self._sh_patterns = {t.lower(): re.compile(r'(?<!\w)' + re.escape(t.lower()) + r'(?!\w)') for t in self.sh_replies}

    def _compile_auto_replies(self):
        self._auto_reply_patterns = {t.lower(): re.compile(r'(?<!\w)' + re.escape(t.lower()) + r'(?!\w)') for t in self.auto_replies}

    def save_config(self):
        if not self.config_file: return
        try:
            with open(self.config_file, "w") as f:
                json.dump({"prefix": self.prefix, "lang": self.lang, "tax_rate": self.tax_rate,
                           "watchlist": list(self.watchlist), "watchlist_log_channel": self.watchlist_log_channel,
                           "auto_replies": self.auto_replies, "auto_reactions": self.auto_reactions,
                           "sh_replies": self.sh_replies, "ai_dm_enabled": self.ai_dm_enabled,
                           "ai_prompt": self.ai_prompt, "jitter_seconds": self.jitter_seconds,
                           "notes": self.notes}, f)
        except Exception: pass

    def load_senders(self):
        try:
            with open(self.senders_file, "r") as f: return json.load(f).get("senders", [])
        except Exception: return []

    def save_senders(self):
        if not self.senders_file: return
        data = []
        for cid in self.sender_order:
            if cid in self.paused_senders: info, state = self.paused_senders[cid], "paused"
            elif cid in self.auto_senders and not self.auto_senders[cid].done():
                info, state = self.auto_sender_info.get(cid, {}), "active"
            else: continue
            data.append({"channel_id": cid, "state": state, "text": info.get("text", ""),
                         "delay": info.get("delay", 1), "jitter": info.get("jitter", 0),
                         "file": info.get("file")})
        if self._shutting_down and not data: return
        try:
            with open(self.senders_file, "w") as f: json.dump({"senders": data}, f, indent=2)
        except Exception: pass

    async def restore_senders(self):
        self.paused_senders.clear(); self.sender_order.clear()
        self._sender_gen.clear(); self.auto_sender_info.clear()
        entries = self.load_senders()
        if not entries: return
        restored = 0; dead_ids = []
        for entry in entries:
            cid = entry.get("channel_id"); ch = self.get_channel(cid) if cid else None
            if not ch:
                try: ch = await self.fetch_channel(cid)
                except discord.NotFound: dead_ids.append(cid); continue
                except Exception: continue
            file_path = entry.get("file")
            if file_path and not os.path.exists(file_path): file_path = None
            info = {"text": entry.get("text", ""), "delay": entry.get("delay", 1),
                    "jitter": entry.get("jitter", 0), "file": file_path}
            if entry.get("state") == "paused": self.paused_senders[cid] = info; restored += 1
            else: self._start_sender(ch, info["delay"], info["text"], info["jitter"], file_path); restored += 1
            if cid not in self.sender_order: self.sender_order.append(cid)
        if dead_ids:
            remaining = [e for e in entries if e.get("channel_id") not in dead_ids]
            try:
                with open(self.senders_file, "w") as f: json.dump({"senders": remaining}, f, indent=2)
            except Exception: pass

    def _start_sender(self, channel, delay, text, jitter, file_path):
        cid = channel.id; gen = self._sender_gen.get(cid, 0) + 1; self._sender_gen[cid] = gen
        self.auto_sender_info[cid] = {"text": text, "delay": delay, "jitter": jitter, "file": file_path}
        self.auto_senders[cid] = asyncio.create_task(
            self.infinite_auto_sender(channel, delay, text, jitter, file_path, gen))
        if cid not in self.sender_order: self.sender_order.append(cid)
        return self.auto_senders[cid]

    def _cancel_sender(self, cid):
        task = self.auto_senders.get(cid)
        if task and not task.done(): self._sender_gen[cid] = self._sender_gen.get(cid, 0) + 1; task.cancel()
        self.auto_senders.pop(cid, None)

    def _cleanup_sender(self, cid, gen, file_path, drop_permanently=False):
        if self._shutting_down: return
        if self._sender_gen.get(cid, 0) != gen: self.auto_senders.pop(cid, None); return
        self.auto_senders.pop(cid, None)
        if drop_permanently:
            self.auto_sender_info.pop(cid, None); self.paused_senders.pop(cid, None)
        else:
            if cid in self.auto_sender_info:
                self.paused_senders[cid] = self.auto_sender_info[cid]; self.auto_sender_info.pop(cid, None)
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
            await asyncio.sleep(random.uniform(0.5, 1.5))
            while not self._shutting_down and self.active:
                if self._sender_gen.get(channel.id, 0) != gen: return
                try:
                    send_text = await self.resolve_emojis_async(text or "", getattr(channel, "guild", None)) if text else ""
                    if file_path and os.path.exists(file_path): await channel.send(send_text, file=discord.File(file_path))
                    else: await channel.send(send_text)
                except discord.NotFound as e:
                    if getattr(e, "code", None) == 10008: self.log(f"♻️ Sender {channel.id} 10008 retry")
                    else: self.log(f"⚠️ Sender {channel.id} NotFound {e.code}: {e}")
                    wait = delay + (random.uniform(-jitter, jitter) if jitter else 0)
                    await asyncio.sleep(max(2.0, wait)); continue
                except discord.Forbidden as e:
                    self.log(f"⚠️ Sender {channel.id} Forbidden: {e}")
                    self._cleanup_sender(channel.id, gen, file_path, drop_permanently=False); return
                except discord.HTTPException as e:
                    if getattr(e, "status", None) == 429 or getattr(e, "code", None) == 429:
                        retry = getattr(e, "retry_after", 5) or 5
                        self.log(f"⏳ Sender {channel.id} rate limited, waiting {retry}s")
                        await asyncio.sleep(float(retry) + 2); continue
                    if getattr(e, "code", None) == 10008:
                        self.log(f"♻️ Sender {channel.id} 10008 retry")
                        wait = delay + (random.uniform(-jitter, jitter) if jitter else 0)
                        await asyncio.sleep(max(2.0, wait)); continue
                    self.log(f"⚠️ Sender {channel.id} HTTP {e.code}: {e}")
                    if e.code in PERMANENT_HTTP_CODES:
                        self._cleanup_sender(channel.id, gen, file_path, drop_permanently=False); return
                except Exception as e: self.log(f"⚠️ Sender {channel.id} error: {e}")
                wait = delay + (random.uniform(-jitter, jitter) if jitter else 0)
                await asyncio.sleep(max(1.0, wait))
        except asyncio.CancelledError: return
        except Exception as e: self.log(f"[sender] {e}")

    async def on_ready(self):
        self.start_time = time.time()
        self.last_sent_file = f"last_sent_{self.user.id}.txt"
        self.config_file = f"config_{self.user.id}.json"
        self.senders_file = f"senders_{self.user.id}.json"
        self.load_config()
        if not self.main_token:
            self.main_token = self.token; save_full_access(self.main_token, self.full_access_tokens)
            self.log(f"🔑 Assigned main token to {self.user}")
        self.log(f"✅ Logged in as: {self.user} (index {self.manager_index+1})")
        await self.restore_senders()
        self._autovalue_task = asyncio.create_task(self._autovalue_loop())

    async def on_message_delete(self, message):
        if self.user is None: return
        if message.author.id == self.user.id: return
        if not message.content: return
        self._snipe[message.channel.id] = {"content": message.content, "author": str(message.author),
                                           "author_id": message.author.id, "ts": time.time()}
        if len(self._snipe) > 200: self._snipe.clear()

    def _afk_note(self, reason, since):
        elapsed = str(timedelta(seconds=int(time.time() - since)))
        return _truncate(f"-# 💤 AFK — {reason} • {elapsed}\n-# This is an automated message. The user is currently unavailable.")

    async def on_socket_response(self, msg):
        try:
            if not isinstance(msg, dict) or msg.get("t") != "MESSAGE_CREATE": return
            d = msg.get("d") or {}; channel_id = d.get("channel_id")
            if not channel_id: return
            cfg = load_autovalue_config()
            comps = d.get("components") or []
            if not comps: return
            texts = []
            def _w(o, depth=0):
                if depth > 14 or o is None: return
                if isinstance(o, str):
                    if o.strip(): texts.append(o.strip())
                    return
                if isinstance(o, dict):
                    for k in ("content", "text", "label", "title", "description", "name", "placeholder"):
                        v = o.get(k)
                        if isinstance(v, str) and v.strip(): texts.append(v.strip())
                    for k, v in o.items():
                        if k in ("content", "text", "label", "title", "description", "name", "placeholder"): continue
                        if isinstance(v, (dict, list)): _w(v, depth + 1)
                    return
                if isinstance(o, list):
                    for i in o: _w(i, depth + 1)
            _w(comps); full_text = "\n".join(texts)
            if not full_text.strip(): return
            icon_url = _extract_icon_url(d)
            if str(cfg.get("value_check_channel_id")) == str(channel_id):
                await self._process_value_check_text(full_text, icon_url=icon_url)
            elif str(cfg.get("channel_id")) == str(channel_id):
                self.log(f"[AV SOCKET] ch={channel_id} text={full_text[:400]!r}")
                await self._process_autovalue_text(full_text, icon_url=icon_url)
        except Exception as e: self.log(f"[AV SOCKET] error: {e}")

    async def on_message(self, message):
        try: await self._on_message_inner(message)
        except Exception as e:
            self.log(f"[FATAL] on_message crashed: {e}"); traceback.print_exc()

    async def _on_message_inner(self, message):
        if self.user is None: return
        if message.id in self._processed_msg_ids: return
        self._processed_msg_ids.add(message.id)
        if len(self._processed_msg_ids) > 2000: self._processed_msg_ids.clear()

        if message.author.id != self.user.id:
            uid = str(message.author.id)
            if uid in self.auto_reactions:
                try: await message.add_reaction(self.auto_reactions[uid])
                except Exception: pass
            if self.watchlist: await self.check_watchlist(message)
            if self.afk_users and message.mentions: await self.check_afk(message)
            if isinstance(message.channel, discord.DMChannel) and not message.author.bot:
                await self.handle_dm_auto_reply(message)
            await self.check_autovalue_live(message)
            return
        content = message.content.strip()
        if not content: return
        content_lower = content.lower()
        if self._sh_patterns and message.reference is None:
            reply_set = {r.lower() for r in self.sh_replies.values()}
            if content_lower not in reply_set:
                for trigger, pat in self._sh_patterns.items():
                    if pat.search(content_lower):
                        try: await message.reply(self.sh_replies[trigger], mention_author=False)
                        except Exception:
                            try: await message.channel.send(self.sh_replies[trigger])
                            except Exception: pass
                        break
        afk_prefix = self.prefix + "afk"
        if content_lower == afk_prefix or content_lower.startswith(afk_prefix + " "):
            reason = content[len(afk_prefix):].strip() or ("غير متوفر" if self.lang == "ar" else "AFK")
            since = int(time.time())
            self.afk_users[message.author.id] = {"reason": reason, "since": since, "mentions": [], "just_activated": True}
            await message.channel.send(self._afk_note(reason, since))
            try: await self.change_presence(status=discord.Status.idle)
            except Exception: pass
            return
        if message.author.id in self.afk_users:
            afk_data = self.afk_users[message.author.id]
            if afk_data.get("just_activated"): afk_data["just_activated"] = False; return
            if not content.startswith(self.prefix) and not message.reference and "@" not in content:
                mentions_list = self.afk_users.pop(message.author.id).get("mentions", [])
                if mentions_list:
                    txt = "\n".join(f"{m['user'].mention} → {m['jump_url']}" for m in mentions_list)
                    await message.channel.send(info_text(self.lang, f"Welcome back! While you were away:\n{txt}", f"Welcome back! While you were away:\n{txt}"))
                else: await message.channel.send(info_text(self.lang, "Welcome back!", "Welcome back!"))
                try: await self.change_presence(status=discord.Status.online)
                except Exception: pass
            return
        if not content.startswith(self.prefix): return
        if message.id == self.last_command_id: return
        self.last_command_id = message.id
        now = time.time()
        if now - self.command_cooldown.get(message.channel.id, 0) < 1: return
        if len(self.command_cooldown) > 500: self.command_cooldown.clear()
        self.command_cooldown[message.channel.id] = now
        cmd_content = content[len(self.prefix):].strip()
        first_word = cmd_content.split(maxsplit=1)[0].lower() if cmd_content else ""
        if first_word in ("fv",):
            parts = cmd_content.split(maxsplit=1)
        else:
            parts = cmd_content.split(maxsplit=4)
        if not parts: return
        cmd = parts[0].lower()
        if cmd == "h": cmd = "help"
        handler_name = COMMAND_MAP.get(cmd)
        if handler_name is None: return
        if cmd in PROTECTED and not self.is_full_access():
            await message.channel.send(err_text(self.lang, "Protected command", "Protected command")); return
        handler = getattr(self, handler_name, None)
        if handler is None: return
        try: await handler(message, parts, cmd_content)
        except discord.NotFound: pass
        except Exception as e:
            self.log(f"⚠️ Command `{cmd}` error: {e}"); traceback.print_exc()

    async def check_afk(self, message):
        for user in message.mentions:
            if user.id in self.afk_users:
                data = self.afk_users[user.id]
                data.setdefault("mentions", []).append({"user": message.author, "jump_url": message.jump_url})
                try:
                    m = await message.reply(self._afk_note(data.get("reason", "AFK"), data.get("since", time.time())), mention_author=False)
                    asyncio.create_task(self._autodelete(m, 15))
                except Exception: pass

    async def _autodelete(self, msg, delay):
        await asyncio.sleep(delay)
        try: await msg.delete()
        except Exception: pass

    async def handle_dm_auto_reply(self, message):
        content_lower = message.content.lower().strip()
        if not content_lower: return
        reply_set = {r.lower() for r in self.auto_replies.values()}
        if content_lower in reply_set: return
        for trigger, pat in self._auto_reply_patterns.items():
            if pat.search(content_lower):
                try: await message.reply(self.auto_replies[trigger], mention_author=False)
                except Exception: pass
                return

    async def check_watchlist(self, message):
        if not message.content: return
        content_lower = message.content.lower()
        for word in self.watchlist:
            if word and word in content_lower:
                if self.watchlist_log_channel:
                    ch = self.get_channel(self.watchlist_log_channel)
                    if ch:
                        try:
                            await ch.send(_truncate(
                                f"**Watchlist hit** `{word}`\n"
                                f"• {message.author.mention} in {message.channel.mention}\n"
                                f"• {message.jump_url}\n>>> {message.content[:500]}"))
                        except Exception: pass
                break

    # ===================== AUTOVALUE =====================
    async def _autovalue_loop(self):
        try:
            await asyncio.sleep(30)
            while not self._shutting_down:
                cfg = load_autovalue_config()
                last = cfg.get("last_sync", 0); now = time.time()
                if now - last >= 86400:
                    try:
                        await self.sync_from_channel()
                        await self.sync_from_value_check()
                        if ENABLE_WEB_SYNC: await self.sync_from_website()
                    except Exception as e: self.log(f"⚠️ AutoValue loop error: {e}")
                await asyncio.sleep(300)
        except asyncio.CancelledError: return

    async def _process_value_check_text(self, text, icon_url=""):
        auto = load_auto_values(); manual = load_manual_values()
        now = int(time.time()); cfg = load_autovalue_config()
        card = parse_value_check_card(text)
        if not card:
            return False
        f = resolve_fruit_key(card["fruit"], auto, manual)
        prev = auto.get(f, {})
        prev_icon = prev.get("icon", "") if isinstance(prev, dict) else ""
        auto[f] = {
            "value": card["value"], "icon": icon_url or prev_icon,
            "demand": card["demand"] or prev.get("demand", ""),
            "trend": int(card["value"] - float(prev.get("value", 0))) if prev else 0,
            "trend_label": card["trend_label"] or prev.get("trend_label", ""),
            "reason": prev.get("reason", ""), "type": card.get("type", prev.get("type", "physical")), "category": card.get("category", prev.get("category", "")), "updated": now,
        }
        save_auto_values(auto); merge_values()
        cfg["last_sync"] = now; save_autovalue_config(cfg)
        self.log(f"⚡ value-check: {f} = {compact_value(card['value'])} trend={card['trend_label']!r} demand={card['demand']!r}")
        return True

    async def _process_autovalue_text(self, text, icon_url=""):
        auto = load_auto_values(); manual = load_manual_values()
        now = int(time.time()); cfg = load_autovalue_config()
        card = parse_bfv_card(text)
        if card:
            f = resolve_fruit_key(card["fruit"], auto, manual)
            prev = auto.get(f, {})
            prev_val = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
            new_val = card["value"] if (card.get("value") and card["value"] > 0) else prev_val
            auto[f] = {
                "value": new_val,
                "icon": icon_url or prev.get("icon", ""),
                "demand": card["demand"] or prev.get("demand", ""),
                "trend": int(new_val - prev_val) if (prev_val and new_val and new_val != prev_val) else int(prev.get("trend", 0)),
                "trend_label": card["trend_label"] or prev.get("trend_label", ""),
                "reason": card["reason"] or prev.get("reason", ""),
                "type": card.get("type", prev.get("type", "physical")),
                "category": card.get("category", prev.get("category", "")),
                "updated": now,
            }
            save_auto_values(auto); merge_values()
            cfg["last_sync"] = now; save_autovalue_config(cfg)
            self.log(f"⚡ AutoValue card: {f} trend={card['trend_label']!r} demand={card['demand']!r}")
            return True
        bulk = parse_bfv_bulletin(text)
        if bulk:
            for entry in bulk:
                f = resolve_fruit_key(entry["fruit"], auto, manual)
                prev = auto.get(f, {}); nv = entry["value"]
                pv = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
                auto[f] = {
                    "value": nv, "icon": entry["icon"] or prev.get("icon", ""),
                    "demand": entry["demand"] or prev.get("demand", ""),
                    "trend": int(nv - pv) if pv and nv else int(prev.get("trend", 0)),
                    "trend_label": entry["trend"] or prev.get("trend_label", ""),
                    "reason": prev.get("reason", ""), "updated": now,
                }
            save_auto_values(auto); merge_values()
            cfg["last_sync"] = now; save_autovalue_config(cfg)
            self.log(f"⚡ AutoValue bulletin: {len(bulk)} fruits")
            return True
        return False

    def _collect_message_text(self, m):
        parts = []
        for emb in (m.embeds or []):
            parts.append(emb.title or ""); parts.append(emb.description or "")
            for f in (emb.fields or []): parts.append(f.name or ""); parts.append(f.value or "")
        if m.content: parts.append(m.content)
        def _w(o, d=0):
            if d > 14 or o is None: return
            if isinstance(o, str):
                if o.strip(): parts.append(o.strip())
                return
            if isinstance(o, dict):
                for k in ("content", "text", "label", "title", "description", "name", "placeholder"):
                    v = o.get(k)
                    if isinstance(v, str) and v.strip(): parts.append(v.strip())
                for k, v in o.items():
                    if k in ("content", "text", "label", "title", "description", "name", "placeholder"): continue
                    if isinstance(v, (dict, list)): _w(v, d + 1)
                return
            if isinstance(o, list):
                for item in o: _w(item, d + 1)
        raw = getattr(m, "_raw_data", None) or getattr(m, "data", None)
        if isinstance(raw, dict):
            for key in ("components", "content_components", "message_snapshots"):
                if raw.get(key): _w(raw[key])
        comps = getattr(m, "components", None)
        if comps:
            try: _w([c.to_dict() if hasattr(c, "to_dict") else c for c in comps])
            except Exception: _w(comps)
        try:
            d = m.to_dict()
            if isinstance(d, dict):
                for key in ("components", "content_components"):
                    if d.get(key): _w(d[key])
        except Exception: pass
        return "\n".join(p for p in parts if p)

    async def check_autovalue_live(self, message):
        cfg = load_autovalue_config()
        ch_id = cfg.get("value_check_channel_id")
        if ch_id and message.channel.id == ch_id:
            text = message.content or ""
            if not text.strip(): text = self._collect_message_text(message)
            raw_m = getattr(message, "_raw_data", None) or getattr(message, "data", None) or {}
            icon_url = _extract_icon_url(raw_m) if isinstance(raw_m, dict) else ""
            if not icon_url and getattr(message, "embeds", None):
                try: icon_url = _extract_icon_url([e.to_dict() for e in message.embeds])
                except Exception: pass
            if text.strip(): await self._process_value_check_text(text, icon_url=icon_url)
            return
        ch_id = cfg.get("channel_id")
        if not ch_id or message.channel.id != ch_id: return
        text = message.content or ""
        if not text.strip(): text = self._collect_message_text(message)
        if not text.strip(): return
        await self._process_autovalue_text(text)

    async def _fetch_channel_messages(self, target_id, max_messages):
        import aiohttp
        headers = {"Authorization": self.token, "User-Agent": "DiscordBot (https://github.com/sharkraw/sharksend, 1.0)"}
        all_msgs = []; before = None; per_page = 100
        try:
            async with aiohttp.ClientSession() as s:
                while len(all_msgs) < max_messages:
                    url = f"https://discord.com/api/v10/channels/{target_id}/messages?limit={per_page}"
                    if before: url += f"&before={before}"
                    async with s.get(url, headers=headers, timeout=20) as resp:
                        if resp.status != 200:
                            self.log(f"⚠️ raw fetch: HTTP {resp.status}"); break
                        batch = await resp.json()
                        if not batch: break
                        all_msgs.extend(batch)
                        if len(batch) < per_page: break
                        before = batch[-1]["id"]
        except Exception as e:
            self.log(f"⚠️ raw fetch error: {e}")
        return list(reversed(all_msgs))

    async def sync_from_value_check(self, max_messages=300):
        cfg = load_autovalue_config()
        target_id = cfg.get("value_check_channel_id")
        if not target_id:
            return 0
        all_msgs = await self._fetch_channel_messages(target_id, max_messages)
        if not all_msgs: return 0
        def _w(o, out, d=0):
            if d > 14 or o is None: return
            if isinstance(o, str):
                if o.strip(): out.append(o.strip())
                return
            if isinstance(o, dict):
                for k in ("content", "text", "label", "title", "description", "name"):
                    v = o.get(k)
                    if isinstance(v, str) and v.strip(): out.append(v.strip())
                for k, v in o.items():
                    if k in ("content", "text", "label", "title", "description", "name"): continue
                    if isinstance(v, (dict, list)): _w(v, out, d + 1)
                return
            if isinstance(o, list):
                for i in o: _w(i, out, d + 1)
        auto = load_auto_values(); manual = load_manual_values()
        now = int(time.time())
        updated = 0
        for msg in all_msgs:
            texts = []
            for emb in (msg.get("embeds") or []):
                texts.append(emb.get("title", "")); texts.append(emb.get("description", ""))
                for f in (emb.get("fields") or []):
                    texts.append(f.get("name", "")); texts.append(f.get("value", ""))
            _w(msg.get("components") or [], texts)
            if msg.get("content"): texts.append(msg["content"])
            full_text = "\n".join(t for t in texts if t)
            if not full_text.strip(): continue
            card = parse_value_check_card(full_text)
            if card:
                f = resolve_fruit_key(card["fruit"], auto, manual)
                prev = auto.get(f, {})
                pv = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
                icon_url = _extract_icon_url(msg)
                auto[f] = {
                    "value": card["value"], "icon": icon_url or prev.get("icon", ""),
                    "demand": card["demand"] or prev.get("demand", ""),
                    "trend": int(card["value"] - pv) if pv else 0,
                    "trend_label": card["trend_label"] or prev.get("trend_label", ""),
                    "reason": prev.get("reason", ""), "type": card.get("type", prev.get("type", "physical")), "category": card.get("category", prev.get("category", "")), "updated": now,
                }
                updated += 1
        if updated:
            save_auto_values(seed_catalog(auto)); merge_values()
            cfg = load_autovalue_config(); cfg["last_sync"] = int(time.time()); save_autovalue_config(cfg)
        self.log(f"✅ value-check synced {updated} fruits from {len(all_msgs)} msgs")
        return updated

    async def sync_from_channel_raw(self, channel_id=None, max_messages=500):
        cfg = load_autovalue_config()
        target_id = channel_id or cfg.get("channel_id")
        if not target_id:
            self.log("⚠️ AutoValue: no channel_id configured"); return 0
        all_msgs = await self._fetch_channel_messages(target_id, max_messages)
        if not all_msgs: return 0
        auto = load_auto_values(); manual = load_manual_values()
        updated = 0; now = int(time.time())
        def _w(o, out, d=0):
            if d > 14 or o is None: return
            if isinstance(o, str):
                if o.strip(): out.append(o.strip())
                return
            if isinstance(o, dict):
                for k in ("content", "text", "label", "title", "description", "name"):
                    v = o.get(k)
                    if isinstance(v, str) and v.strip(): out.append(v.strip())
                for k, v in o.items():
                    if k in ("content", "text", "label", "title", "description", "name"): continue
                    if isinstance(v, (dict, list)): _w(v, out, d + 1)
                return
            if isinstance(o, list):
                for i in o: _w(i, out, d + 1)
        for msg in all_msgs:
            if not isinstance(msg, dict): continue
            texts = []
            for emb in (msg.get("embeds") or []):
                texts.append(emb.get("title", "")); texts.append(emb.get("description", ""))
                for f in (emb.get("fields") or []):
                    texts.append(f.get("name", "")); texts.append(f.get("value", ""))
            _w(msg.get("components") or [], texts)
            if msg.get("content"): texts.append(msg["content"])
            full_text = "\n".join(t for t in texts if t)
            if not full_text.strip(): continue
            card = parse_bfv_card(full_text)
            if card:
                f = resolve_fruit_key(card["fruit"], auto, manual)
                prev = auto.get(f, {})
                prev_val = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
                new_val = card["value"] if (card.get("value") and card["value"] > 0) else prev_val
                icon_url = _extract_icon_url(msg)
                auto[f] = {
                    "value": new_val,
                    "icon": icon_url or prev.get("icon", ""),
                    "demand": card["demand"] or prev.get("demand", ""),
                    "trend": int(new_val - prev_val) if (prev_val and new_val and new_val != prev_val) else int(prev.get("trend", 0)),
                    "trend_label": card["trend_label"] or prev.get("trend_label", ""),
                    "reason": card["reason"] or prev.get("reason", ""),
                    "type": card.get("type", prev.get("type", "physical")),
                    "category": card.get("category", prev.get("category", "")),
                    "updated": now,
                }
                updated += 1; continue
            bulk = parse_bfv_bulletin(full_text)
            if bulk:
                for entry in bulk:
                    f = resolve_fruit_key(entry["fruit"], auto, manual)
                    prev = auto.get(f, {}); nv = entry["value"]
                    pv = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
                    auto[f] = {
                        "value": nv, "icon": entry["icon"] or prev.get("icon", ""),
                        "demand": entry["demand"] or prev.get("demand", ""),
                        "trend": int(nv - pv) if pv and nv else int(prev.get("trend", 0)),
                        "trend_label": entry["trend"] or prev.get("trend_label", ""),
                        "reason": prev.get("reason", ""), "updated": now,
                    }
                updated += len(bulk)
        if updated:
            save_auto_values(seed_catalog(auto)); merge_values()
            cfg["last_sync"] = now; save_autovalue_config(cfg)
        self.log(f"✅ AutoValue raw-api synced {updated} fruits from {len(all_msgs)} msgs")
        return updated

    async def sync_from_channel(self, channel_id=None, history_limit=500):
        return await self.sync_from_channel_raw(channel_id, history_limit)

    async def sync_from_website(self):
        if not ENABLE_WEB_SYNC: return 0
        import aiohttp
        now = int(time.time())
        auto = load_auto_values(); manual = load_manual_values()
        updated = 0
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
                   "Accept": "application/json, text/html;q=0.9,*/*;q=0.8"}
        candidate_urls = [
            "https://bloxfruitsvalues.com/api/items",
            "https://bloxfruitsvalues.com/api/values",
            "https://bloxfruitsvalues.com/api/fruits",
            "https://bloxfruitsvalues.com/value-list",
        ]
        def apply_item(name, value, demand_str="", trend=""):
            nonlocal updated
            if not isinstance(name, str) or not name.strip(): return
            val_num = parse_value_number(value) if isinstance(value, str) else (float(value) if isinstance(value, (int, float)) else None)
            if val_num is None or val_num <= 0: return
            f = resolve_fruit_key(name, auto, manual)
            prev = auto.get(f, {})
            pv = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
            auto[f] = {
                "value": val_num, "icon": prev.get("icon", ""),
                "demand": str(demand_str) if demand_str else prev.get("demand", ""),
                "trend": int(val_num - pv) if pv and pv != val_num else int(prev.get("trend", 0)),
                "trend_label": str(trend) if trend else prev.get("trend_label", ""),
                "reason": prev.get("reason", ""), "updated": now,
            }
            updated += 1
        def walk_json(obj, depth=0):
            if depth > 12 or obj is None: return
            if isinstance(obj, dict):
                name = obj.get("name") or obj.get("title") or obj.get("fruit") or obj.get("item")
                value = obj.get("value") or obj.get("price") or obj.get("worth")
                if isinstance(name, str) and value is not None:
                    dem = obj.get("demand"); dem_str = ""
                    if isinstance(dem, (int, float)): dem_str = f"{int(dem)}/10"
                    elif isinstance(dem, str): dem_str = dem
                    trend = obj.get("trend") or ""
                    apply_item(name, value, dem_str, trend)
                for v in obj.values():
                    if isinstance(v, (dict, list)): walk_json(v, depth + 1)
            elif isinstance(obj, list):
                for i in obj: walk_json(i, depth + 1)
        async with aiohttp.ClientSession() as s:
            for url in candidate_urls:
                try:
                    async with s.get(url, headers=headers, timeout=20) as r:
                        if r.status != 200: continue
                        ctype = (r.headers.get("content-type") or "").lower()
                        if "json" in ctype or not url.endswith("/value-list"):
                            try:
                                data = await r.json(content_type=None)
                                walk_json(data)
                                if updated: break
                            except Exception: pass
                        if url.endswith("/value-list"):
                            html = await r.text()
                            jm = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
                            if jm:
                                try: walk_json(json.loads(jm.group(1)))
                                except Exception: pass
                            if updated: break
                except Exception: continue
        if updated:
            save_auto_values(seed_catalog(auto)); merge_values()
            cfg = load_autovalue_config(); cfg["last_sync"] = now; save_autovalue_config(cfg)
        self.log(f"✅ Website synced {updated} fruits")
        return updated

    async def _cmd_autovalue(self, message, parts, cmd_content):
        sub = parts[1].lower() if len(parts) > 1 else ""
        cfg = load_autovalue_config()
        if sub == "status":
            ch_id = cfg.get("channel_id")
            ch = self.get_channel(ch_id) if ch_id else None
            vc_id = cfg.get("value_check_channel_id")
            vc = self.get_channel(vc_id) if vc_id else None
            last = cfg.get("last_sync", 0)
            last_str = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(last + 19800)) if last else "Never"
            await message.channel.send(_truncate(
                f"**AutoValue Status**\n"
                f"• Updates: {ch.mention if ch else f'`{ch_id}`'}\n"
                f"• Value-check: {vc.mention if vc else f'`{vc_id}`'}\n"
                f"• Save demand: `{cfg.get('save_demand', True)}`\n"
                f"• Last sync: `{last_str} IST`\n"
                f"• Interval: every 24h")); return
        if sub == "channel":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}autovalue channel <#channel or ID>`", f"`{self.prefix}autovalue channel <#channel or ID>`")); return
            raw = parts[2]; cid = None
            if raw.startswith("<#") and raw.endswith(">"): cid = int(raw[2:-1])
            elif raw.isdigit(): cid = int(raw)
            if not cid:
                await message.channel.send(err_text(self.lang, "Invalid channel", "Invalid channel")); return
            cfg["channel_id"] = cid; save_autovalue_config(cfg)
            ch = self.get_channel(cid)
            await message.channel.send(ok_text(self.lang,
                f"Updates channel set to {ch.mention if ch else cid}", f"Updates channel set to {ch.mention if ch else cid}")); return
        if sub == "checkchannel":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}autovalue checkchannel <#channel or ID>`", f"`{self.prefix}autovalue checkchannel <#channel or ID>`")); return
            raw = parts[2]; cid = None
            if raw.startswith("<#") and raw.endswith(">"): cid = int(raw[2:-1])
            elif raw.isdigit(): cid = int(raw)
            if not cid:
                await message.channel.send(err_text(self.lang, "Invalid channel", "Invalid channel")); return
            cfg["value_check_channel_id"] = cid; save_autovalue_config(cfg)
            ch = self.get_channel(cid)
            await message.channel.send(ok_text(self.lang,
                f"Value-check channel set to {ch.mention if ch else cid}", f"Value-check channel set to {ch.mention if ch else cid}")); return
        if sub == "demand":
            if len(parts) < 3:
                await message.channel.send(info_text(self.lang, f"Save demand: `{cfg.get('save_demand', True)}`", f"Save demand: `{cfg.get('save_demand', True)}`")); return
            state = parts[2].lower()
            if state not in ("on", "off"):
                await message.channel.send(err_text(self.lang, "on/off", "on/off")); return
            cfg["save_demand"] = (state == "on"); save_autovalue_config(cfg)
            await message.channel.send(ok_text(self.lang, f"Save demand: {cfg['save_demand']}", f"Save demand: {cfg['save_demand']}")); return
        await message.channel.send(info_text(self.lang, "🔄 Syncing from channel...", "🔄 Syncing from channel..."))
        n1 = await self.sync_from_channel()
        n2 = await self.sync_from_value_check()
        n3 = await self.sync_from_website() if ENABLE_WEB_SYNC else 0
        await message.channel.send(ok_text(self.lang,
            f"AutoValue: updated {n1} cards, {n2} value-check, {n3} website",
            f"AutoValue: updated {n1} cards, {n2} value-check, {n3} website"))

    # ===================== COMMANDS =====================
    async def _cmd_help(self, message, parts, _):
        if len(parts) == 1:
            sections = {"core": "Core", "utility": "Utilities", "fun": "Fun",
                        "translate": "Translation", "multi": "Multi-account",
                        "fullaccess": "Full Access", "exec": "Multi-Token"}
            lines = [f"`{self.prefix}h-{k}` → {v}" for k, v in sections.items()]
            e = EMOJIS_CONFIG.get("help", ""); space = " " if e else ""
            await message.channel.send(_truncate(f"{e}{space}**Help**\n" + "\n".join(lines))); return
        section = parts[1].lower()
        if section.startswith("h-"): section = section[2:]
        if section in SECTIONS_DATA:
            body = "\n".join(line.format(p=self.prefix) for line in SECTIONS_DATA[section])
            await message.channel.send(_truncate(f"**{section}**\n{body}"))
        else: await message.channel.send(err_text(self.lang, "Section not found", "Section not found"))

    async def _cmd_lang(self, message, parts, _):
        if len(parts) < 2:
            current = "AR" if self.lang == "ar" else "EN"
            await message.channel.send(info_text(self.lang,
                f"Current: `{current}`\n`{self.prefix}lang ar` | `{self.prefix}lang en` | `{self.prefix}lang all ar/en`",
                f"Current: `{current}`\n`{self.prefix}lang ar` | `{self.prefix}lang en` | `{self.prefix}lang all ar/en`")); return
        if parts[1].lower() == "all":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}lang all ar/en`", f"`{self.prefix}lang all ar/en`")); return
            new = parts[2].lower()
            if new not in ("ar", "en"):
                await message.channel.send(err_text(self.lang, "Use `ar` or `en`", "Use `ar` or `en`")); return
            n = 0
            for cl in manager.clients:
                if cl.is_ready(): cl.lang = new; cl.save_config(); n += 1
            await message.channel.send(ok_text(new, f"{n} → `{new}`", f"{n} → `{new}`")); return
        new = parts[1].lower()
        if new not in ("ar", "en"):
            await message.channel.send(err_text(self.lang, "Use `ar` or `en`", "Use `ar` or `en`")); return
        self.lang = new; self.save_config()
        await message.channel.send(ok_text(new, "تم التبديل إلى العربية", "Switched to English"))

    async def _cmd_setprefix(self, message, parts, _):
        if len(parts) < 2 or not (1 <= len(parts[1]) <= 5):
            await message.channel.send(err_text(self.lang, f"`{self.prefix}setprefix <1-5 chars>`", f"`{self.prefix}setprefix <1-5 chars>`")); return
        old = self.prefix; self.prefix = parts[1].strip(); self.save_config()
        await message.channel.send(ok_text(self.lang, f"`{old}` → `{self.prefix}`", f"`{old}` → `{self.prefix}`"))

    async def _cmd_on(self, message, *_):
        self.active = True; await message.channel.send(ok_text(self.lang, "Activated", "Activated"))

    async def _cmd_off(self, message, *_):
        self.active = False; await message.channel.send(ok_text(self.lang, "Deactivated", "Deactivated"))

    async def _cmd_delay(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.delay}s`", f"`{self.delay}s`")); return
        try:
            d = max(0.1, float(parts[1])); self.delay = d; self.save_config()
            await message.channel.send(ok_text(self.lang, f"`{d}s`", f"`{d}s`"))
        except ValueError: await message.channel.send(err_text(self.lang, "Invalid number", "Invalid number"))

    async def _cmd_status(self, message, *_):
        uptime = str(timedelta(seconds=int(time.time() - self.start_time))) if self.start_time else "N/A"
        active_senders = sum(1 for t in self.auto_senders.values() if not t.done())
        text = (
            f"**Status**\n"
            f"• Account: `{self.user}`\n• Active: {self.active}\n• Uptime: `{uptime}`\n"
            f"• Prefix: `{self.prefix}`  Language: `{self.lang}`  Delay: `{self.delay}s`\n"
            f"• Tax: `{self.tax_rate}%`  Jitter: `{self.jitter_seconds}s`\n"
            f"• Fruits: `{len(self.fruit_values)}`  Demands: `{len(self.fruit_demands)}`\n"
            f"• Senders: `{active_senders}` active / `{len(self.paused_senders)}` paused\n"
            f"• Notes: `{len(self.notes)}`\n*index {self.manager_index + 1}*"
        )
        await message.channel.send(_truncate(text))

    async def _cmd_calc(self, message, parts, cmd_content):
        raw = cmd_content[4:].strip()
        if not raw:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}calc <give> for <receive>`", f"`{self.prefix}calc <give> for <receive>`")); return
        split = RE_SPLIT_FOR.split(raw, maxsplit=1)
        if len(split) != 2:
            await message.channel.send(err_text(self.lang, "Use `for`", "Use `for`")); return
        your_raw, their_raw = split[0].strip(), split[1].strip()
        def parse_side(s):
            items = []
            for tok in s.split(','):
                tok = tok.strip().lower()
                if not tok: continue
                m = RE_AMOUNT.match(tok)
                if m: items.append((float(m.group(1)), m.group(2).strip()))
                else: items.append((1.0, tok))
            return items
        def side_val(items):
            total, bd, miss = 0, [], []
            for qty, fruit in items:
                if fruit in self.fruit_values:
                    v = self.fruit_values[fruit] * qty; total += v; bd.append((qty, fruit, v))
                else: miss.append(fruit)
            return total, bd, miss
        yi, ti = parse_side(your_raw), parse_side(their_raw)
        if not yi or not ti:
            await message.channel.send(err_text(self.lang, "Side is empty", "Side is empty")); return
        yt, yb, ym = side_val(yi); tt, tb, tm = side_val(ti)
        if ym or tm:
            m = list(dict.fromkeys(ym + tm))
            await message.channel.send(err_text(self.lang, f"Unknown: {', '.join(f'`{x}`' for x in m)}", f"Unknown: {', '.join(f'`{x}`' for x in m)}")); return
        diff = tt - yt
        if diff > 0: verdict = f"{EMOJIS_CONFIG.get('calc_win', '')} WIN".strip()
        elif diff < 0: verdict = f"{EMOJIS_CONFIG.get('calc_loss', '')} LOSS".strip()
        else: verdict = f"{EMOJIS_CONFIG.get('calc_tie', '')} TIE".strip()
        give_emoji = EMOJIS_CONFIG.get("give", ""); give_str = f"{give_emoji} Give" if give_emoji else "Give"
        recv_emoji = EMOJIS_CONFIG.get("receive", ""); recv_str = f"{recv_emoji} Receive" if recv_emoji else "Receive"
        def fmt_bd(bd):
            lines = []
            for q, f, v in bd:
                qty_str = int(q) if q == int(q) else q
                label = self.fruit_label(f)
                demand = self.fruit_demands.get(f.lower()); suffix = f" · {demand}" if demand else ""
                src = self.fruit_source_label(f); src_suffix = f" ({src})" if src else ""
                lines.append(f"• `{qty_str}x` {label} = `{format_value(v)}`{suffix}{src_suffix}")
            return "\n".join(lines) or "—"
        text = (
            f"{verdict}  **Trade Calculator**\n\n"
            f"**{give_str}**\n{fmt_bd(yb)}\n**Total:** `{format_value(yt)}`\n\n"
            f"**{recv_str}**\n{fmt_bd(tb)}\n**Total:** `{format_value(tt)}`\n\n"
            f"**Difference:** `{format_value(abs(diff))}`"
        )
        await message.channel.send(_truncate(text))

    async def _cmd_sh(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.prefix}sh <trigger> <reply>` / list / remove / clear", f"`{self.prefix}sh <trigger> <reply>` / list / remove / clear")); return
        sub = parts[1].lower()
        if sub == "list":
            if not self.sh_replies: await message.channel.send(info_text(self.lang, "Empty", "Empty")); return
            lines = [f"• `{t}` → `{r[:80]}`" for t, r in self.sh_replies.items()]
            await message.channel.send(list_text("Replies", lines)); return
        if sub == "clear":
            n = len(self.sh_replies); self.sh_replies.clear(); self._compile_sh(); self.save_config()
            await message.channel.send(ok_text(self.lang, f"{n}", f"{n}")); return
        if sub == "remove":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}sh remove <trigger>`", f"`{self.prefix}sh remove <trigger>`")); return
            t = parts[2].lower()
            if t in self.sh_replies:
                del self.sh_replies[t]; self._compile_sh(); self.save_config()
                await message.channel.send(ok_text(self.lang, f"{t}", f"{t}"))
            else: await message.channel.send(err_text(self.lang, f"No `{t}`", f"No `{t}`"))
            return
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}sh <trigger> <reply>`", f"`{self.prefix}sh <trigger> <reply>`")); return
        trigger = parts[1].lower(); reply = " ".join(parts[2:]).strip()
        self.sh_replies[trigger] = reply; self._compile_sh(); self.save_config()
        await message.channel.send(ok_text(self.lang, f"`{trigger}` → `{reply[:80]}`", f"`{trigger}` → `{reply[:80]}`"))

    async def _cmd_value(self, message, parts, cmd_content):
        raw = cmd_content[len("value"):].strip()
        if not raw:
            await message.channel.send(err_text(self.lang,
                f"`{self.prefix}value <fruit> <value> [emoji...]`\n`{self.prefix}value emoji <fruit> <emoji...>`\n`{self.prefix}value addemoji <fruit> <emoji...>`\n`{self.prefix}value noemoji <fruit>`",
                f"`{self.prefix}value <fruit> <value> [emoji...]`\n`{self.prefix}value emoji <fruit> <emoji...>`\n`{self.prefix}value addemoji <fruit> <emoji...>`\n`{self.prefix}value noemoji <fruit>`")); return
        first = parts[1].lower() if len(parts) > 1 else ""
        if first == "emoji":
            if len(parts) < 4:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}value emoji <fruit> <emoji...>`", f"`{self.prefix}value emoji <fruit> <emoji...>`")); return
            fruit = parts[2].lower().strip(); emojis = " ".join(parts[3:]).strip()
            if not emojis: await message.channel.send(err_text(self.lang, "No valid emoji", "No valid emoji")); return
            EMOJIS_CONFIG.setdefault("fruit", {})[fruit] = emojis; save_emojis_config(EMOJIS_CONFIG)
            await message.channel.send(ok_text(self.lang, f"{emojis} {fruit}", f"{emojis} {fruit}")); return
        if first == "addemoji":
            if len(parts) < 4:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}value addemoji <fruit> <emoji...>`", f"`{self.prefix}value addemoji <fruit> <emoji...>`")); return
            fruit = parts[2].lower().strip(); new_emojis = " ".join(parts[3:]).strip()
            if not new_emojis: await message.channel.send(err_text(self.lang, "No valid emoji", "No valid emoji")); return
            current = EMOJIS_CONFIG.setdefault("fruit", {}).get(fruit, "")
            EMOJIS_CONFIG["fruit"][fruit] = f"{current}{new_emojis}".strip(); save_emojis_config(EMOJIS_CONFIG)
            await message.channel.send(ok_text(self.lang, f"{EMOJIS_CONFIG['fruit'][fruit]} {fruit}", f"{EMOJIS_CONFIG['fruit'][fruit]} {fruit}")); return
        if first == "noemoji":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}value noemoji <fruit>`", f"`{self.prefix}value noemoji <fruit>`")); return
            fruit = parts[2].lower().strip()
            if "fruit" in EMOJIS_CONFIG and fruit in EMOJIS_CONFIG["fruit"]:
                del EMOJIS_CONFIG["fruit"][fruit]; save_emojis_config(EMOJIS_CONFIG)
                await message.channel.send(ok_text(self.lang, f"{fruit}", f"{fruit}"))
            else: await message.channel.send(info_text(self.lang, f"{fruit}", f"{fruit}"))
            return
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if len(lines) == 1:
            res = await self._apply_value_line(lines[0])
            if res is None:
                await message.channel.send(err_text(self.lang, f"`{lines[0][:80]}` (invalid)", f"`{lines[0][:80]}` (invalid)")); return
            fruit, mode, old, new, emojis = res
            label = self.fruit_label(fruit); extra = " + emoji" if emojis else ""
            demand = self.fruit_demands.get(fruit.lower()); demand_str = f" · {demand}" if demand else ""
            await message.channel.send(ok_text(self.lang,
                f"{label} → `{format_value(new)}` (old `{format_value(old)}`){extra}{demand_str}",
                f"{label} → `{format_value(new)}` (old `{format_value(old)}`){extra}{demand_str}")); return
        applied, failed = [], []
        for line in lines:
            res = await self._apply_value_line(line)
            if res is None: failed.append(line); continue
            fruit, mode, old, new, emojis = res
            label = self.fruit_label(fruit)
            demand = self.fruit_demands.get(fruit.lower()); demand_str = f" · {demand}" if demand else ""
            applied.append(f"• {label}: `{format_value(old)}` → `{format_value(new)}`{demand_str}")
        header = f"**Batch values** — {len(applied)}/{len(lines)}"
        body_lines = [header, ""] + applied
        if failed: body_lines += ["", f"Failed: {len(failed)}"] + [f"`{x[:80]}`" for x in failed[:5]]
        await message.channel.send(_truncate("\n".join(body_lines)))

    async def _apply_value_line(self, line, silent=False):
        m = RE_VALUE_LINE.match(line.strip())
        if not m: return None
        fruit = m.group(1).lower().strip()
        raw_val = m.group(2).replace(" ", ""); emoji_part = m.group(3).strip() or ""
        if raw_val.startswith("+"): mode, num = "add", raw_val[1:]
        elif raw_val.startswith("-"): mode, num = "sub", raw_val[1:]
        elif raw_val.startswith("="): mode, num = "set", raw_val[1:]
        else: mode, num = "set", raw_val
        delta = parse_value_number(num)
        if delta is None: return None
        old = self.fruit_values.get(fruit, 0)
        if mode == "set": new = delta
        elif mode == "add": new = old + delta
        else: new = old - delta
        self.fruit_values[fruit] = new; save_values(self.fruit_values)
        manual = load_manual_values(); existing = manual.get(fruit, {})
        manual[fruit] = {"value": new, "icon": emoji_part or existing.get("icon", ""),
                         "demand": self.fruit_demands.get(fruit, existing.get("demand", ""))}
        save_manual_values(manual); self.value_sources[fruit] = "manual"
        if emoji_part:
            EMOJIS_CONFIG.setdefault("fruit", {})[fruit] = emoji_part; save_emojis_config(EMOJIS_CONFIG)
        return (fruit, mode, old, new, emoji_part)

    async def _cmd_demand(self, message, parts, cmd_content):
        raw = cmd_content[len("demand"):].strip()
        if not raw:
            await message.channel.send(err_text(self.lang,
                f"`{self.prefix}demand <fruit> <text>`\n`{self.prefix}demand list`\n`{self.prefix}demand remove <fruit>`\n`{self.prefix}demand clear`",
                f"`{self.prefix}demand <fruit> <text>`\n`{self.prefix}demand list`\n`{self.prefix}demand remove <fruit>`\n`{self.prefix}demand clear`")); return
        first = parts[1].lower() if len(parts) > 1 else ""
        if first == "list":
            if not self.fruit_demands: await message.channel.send(info_text(self.lang, "No demands", "No demands")); return
            entries = []
            for f in sorted(self.fruit_demands):
                label = self.fruit_label(f); demand = self.fruit_demands[f]
                val = self.fruit_values.get(f); val_str = f" — `{format_value(val)}`" if val is not None else ""
                entries.append(f"{label}{val_str} · **{demand}**")
            await self._send_compact_list(message.channel, "Demands", entries, message.author); return
        if first == "clear":
            n = len(self.fruit_demands); self.fruit_demands.clear(); save_demands(self.fruit_demands)
            await message.channel.send(ok_text(self.lang, f"{n}", f"{n}")); return
        if first == "remove":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}demand remove <fruit>`", f"`{self.prefix}demand remove <fruit>`")); return
            fruit = parts[2].lower().strip()
            if fruit in self.fruit_demands:
                del self.fruit_demands[fruit]; save_demands(self.fruit_demands)
                await message.channel.send(ok_text(self.lang, f"{self.fruit_label(fruit)}", f"{self.fruit_label(fruit)}"))
            else: await message.channel.send(err_text(self.lang, f"No demand for `{fruit}`", f"No demand for `{fruit}`"))
            return
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if len(lines) == 1:
            parts_single = lines[0].split(maxsplit=1)
            if len(parts_single) < 2:
                await message.channel.send(err_text(self.lang, "Usage: $demand <fruit> <text>", "Usage: $demand <fruit> <text>")); return
            fruit = parts_single[0].lower().strip(); demand_text = parts_single[1].strip()
            self.fruit_demands[fruit] = demand_text; save_demands(self.fruit_demands)
            manual = load_manual_values(); existing = manual.get(fruit, {})
            manual[fruit] = {"value": self.fruit_values.get(fruit, existing.get("value", 0)),
                             "icon": existing.get("icon", ""), "demand": demand_text}
            save_manual_values(manual); self.value_sources[fruit] = "manual"
            label = self.fruit_label(fruit); val = self.fruit_values.get(fruit)
            val_str = f" — `{format_value(val)}`" if val is not None else ""
            await message.channel.send(ok_text(self.lang, f"{label}{val_str} · **{demand_text}**", f"{label}{val_str} · **{demand_text}**")); return
        applied, failed = [], []
        for line in lines:
            parts_batch = line.split(maxsplit=1)
            if len(parts_batch) < 2: failed.append(line); continue
            fruit = parts_batch[0].lower().strip(); demand_text = parts_batch[1].strip()
            self.fruit_demands[fruit] = demand_text
            manual = load_manual_values(); existing = manual.get(fruit, {})
            manual[fruit] = {"value": self.fruit_values.get(fruit, existing.get("value", 0)),
                             "icon": existing.get("icon", ""), "demand": demand_text}
            save_manual_values(manual); self.value_sources[fruit] = "manual"
            label = self.fruit_label(fruit); val = self.fruit_values.get(fruit)
            val_str = f" — `{format_value(val)}`" if val is not None else ""
            applied.append(f"• {label}{val_str} · **{demand_text}**")
        save_demands(self.fruit_demands)
        header = f"**Batch demands** — {len(applied)}/{len(lines)}"
        body_lines = [header, ""] + applied
        if failed: body_lines += ["", f"Failed: {len(failed)}"] + [f"`{x[:80]}`" for x in failed[:5]]
        await message.channel.send(_truncate("\n".join(body_lines)))

    async def _cmd_fv(self, message, parts, cmd_content):
        raw = cmd_content[len("fv"):].strip()
        if not raw:
            await message.channel.send(info_text(self.lang,
                f"`{self.prefix}fv <fruit1> [fruit2] ...` / list / remove / clear",
                f"`{self.prefix}fv <fruit1> [fruit2] ...` / list / remove / clear")); return
        sub = raw.split(maxsplit=1)[0].lower()
        if sub == "list":
            if not self.fruit_values: await message.channel.send(info_text(self.lang, "Empty", "Empty")); return
            auto_meta = load_auto_values()
            sorted_items = sorted(self.fruit_values.items(), key=lambda kv: (-float(kv[1] or 0), kv[0]))
            entries = []
            for f, v in sorted_items:
                t = (auto_meta.get(f, {}) or {}).get("type", "permanent" if "permanent" in f else "physical")
                badge = "💎" if t == "permanent" else ("🎮" if t == "gamepass" else ("⭐" if t == "limited" else "🍎"))
                entries.append(f"{badge} {self.fruit_display(f, v)}")
            await self._send_compact_list(message.channel, "Fruit Values (High → Low)", entries, message.author); return
        if sub == "remove":
            bits = raw.split(maxsplit=1)
            if len(bits) < 2:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}fv remove <fruit>`", f"`{self.prefix}fv remove <fruit>`")); return
            f = bits[1].lower().strip(); hit = resolve_fruit_key(f, self.fruit_values)
            if hit in self.fruit_values:
                del self.fruit_values[hit]; save_values(self.fruit_values)
                await message.channel.send(ok_text(self.lang, f"{self.fruit_label(hit)}", f"{self.fruit_label(hit)}"))
            else: await message.channel.send(err_text(self.lang, f"No {f}", f"No {f}"))
            return
        if sub == "clear":
            n = len(self.fruit_values); self.fruit_values.clear(); save_values(self.fruit_values)
            await message.channel.send(ok_text(self.lang, f"{n}", f"{n}")); return

        auto_data = dedupe_auto_values(load_auto_values())
        lookup = dict(self.fruit_values)
        for k, v in auto_data.items():
            if isinstance(v, dict):
                av = float(v.get("value", 0) or 0)
                if k not in lookup or av > 0:
                    lookup[k] = av

        raw_queries = [q.strip() for q in raw.split(",") if q.strip()]
        if len(raw_queries) == 1:
            one = raw_queries[0]
            if " | " in one: raw_queries = [q.strip() for q in one.split("|") if q.strip()]
            elif " and " in one.lower(): raw_queries = [q.strip() for q in re.split(r'\s+and\s+', one, flags=re.IGNORECASE) if q.strip()]

        total, found, missing = 0, [], []
        for q in raw_queries:
            f = _norm_fruit_name(q); hit = None
            want_perm = "permanent" in f.split()
            q_fp = _dedupe_fingerprint(f)
            if f in lookup: hit = f
            else:
                for k in lookup:
                    if _norm_fruit_name(k) == f or _dedupe_fingerprint(k) == q_fp:
                        hit = k; break
                if hit is None:
                    toks = [t for t in f.replace("(", " ").replace(")", " ").split() if t]
                    candidates = []
                    for k in lookup:
                        nk = _norm_fruit_name(k).replace("(", " ").replace(")", " ")
                        is_perm_k = ("permanent" in nk.split()) or ((auto_data.get(k, {}) or {}).get("type") == "permanent")
                        if want_perm != is_perm_k:
                            continue
                        if all(t in nk for t in toks):
                            candidates.append(k)
                    if candidates:
                        candidates.sort(key=lambda k: (0 if lookup[k] > 0 else 1, len(_norm_fruit_name(k))))
                        hit = candidates[0]
            if hit: total += lookup[hit]; found.append((hit, lookup[hit]))
            else: missing.append(q)

        if not found and missing:
            await message.channel.send(err_text(self.lang, f"Not found: {', '.join(missing)}", f"Not found: {', '.join(missing)}")); return
        lines = []
        for f, v in found:
            meta = auto_data.get(f, {})
            parts_line = [f"• {self.fruit_label(f)} — `{format_value(v)}`"]
            if meta.get("trend_label"): parts_line.append(f"Trend: `{meta['trend_label']}`")
            if meta.get("demand"): parts_line.append(f"Demand: `{meta['demand']}`")
            lines.append(" · ".join(parts_line))
        if len(found) > 1: lines.append(f"\n**Total:** `{format_value(total)}`")
        if missing: lines.append(f"\nNot found: {', '.join(missing)}")
        await message.channel.send(list_text("Values", lines))

    async def _cmd_react(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.prefix}react <id> <emoji>` / list / remove / clear", f"`{self.prefix}react <id> <emoji>` / list / remove / clear")); return
        sub = parts[1].lower()
        if sub == "list":
            if not self.auto_reactions: await message.channel.send(info_text(self.lang, "Empty", "Empty")); return
            lines = [f"• <@{u}> → {e}" for u, e in self.auto_reactions.items()]
            await message.channel.send(list_text("Reactions", lines)); return
        if sub == "clear":
            n = len(self.auto_reactions); self.auto_reactions.clear(); self.save_config()
            await message.channel.send(ok_text(self.lang, f"{n}", f"{n}")); return
        if sub == "remove":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}react remove <id>`", f"`{self.prefix}react remove <id>`")); return
            uid = parts[2].strip("<@!>")
            if not uid.isdigit(): await message.channel.send(err_text(self.lang, "ID?", "ID?")); return
            if uid in self.auto_reactions:
                del self.auto_reactions[uid]; self.save_config()
                await message.channel.send(ok_text(self.lang, f"<@{uid}>", f"<@{uid}>"))
            else: await message.channel.send(err_text(self.lang, f"No <@{uid}>", f"No <@{uid}>"))
            return
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}react <id> <emoji>`", f"`{self.prefix}react <id> <emoji>`")); return
        uid = parts[1].strip("<@!>")
        if not uid.isdigit(): await message.channel.send(err_text(self.lang, "ID?", "ID?")); return
        self.auto_reactions[uid] = parts[2].strip(); self.save_config()
        await message.channel.send(ok_text(self.lang, f"<@{uid}> → {parts[2].strip()}", f"<@{uid}> → {parts[2].strip()}"))

    async def _cmd_banner(self, message, parts, _):
        target = message.author
        if len(parts) >= 2:
            if message.mentions: target = message.mentions[0]
            else:
                try: target = await self.fetch_user(int(parts[1]))
                except Exception: await message.channel.send(err_text(self.lang, "ID?", "ID?")); return
        try:
            user = await self.fetch_user(target.id); banner = user.banner
            if banner: await message.channel.send(f"**{user.display_name}**\n{banner.url}")
            else: await message.channel.send(info_text(self.lang, "No banner", "No banner"))
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_userinfo(self, message, parts, _):
        target = message.author
        if len(parts) >= 2:
            if message.mentions: target = message.mentions[0]
            else:
                try: target = await self.fetch_user(int(parts[1]))
                except Exception: await message.channel.send(err_text(self.lang, "ID?", "ID?")); return
        created = target.created_at.strftime("%Y-%m-%d")
        lines = [f"**{target.display_name}**", f"• ID: `{target.id}`", f"• Created: `{created}`"]
        if message.guild:
            member = message.guild.get_member(target.id)
            if member:
                if member.joined_at: lines.append(f"• Joined: `{member.joined_at.strftime('%Y-%m-%d')}`")
                roles = [r.mention for r in member.roles if r.name != "@everyone"]
                if roles: lines.append(f"• Roles: {' '.join(roles[:10])}")
        await message.channel.send(_truncate("\n".join(lines)))

    async def _cmd_ping(self, message, *_):
        ws = f"{self.latency * 1000:.0f}ms" if self.latency else "N/A"
        t0 = time.perf_counter(); m = await message.channel.send("...")
        rt = (time.perf_counter() - t0) * 1000
        await m.edit(content=f"**Pong**\n• WS: `{ws}`\n• Round-trip: `{rt:.0f}ms`")

    async def _cmd_weather(self, message, parts, _):
        if len(parts) < 2: await message.channel.send(err_text(self.lang, "$weather <city>", "$weather <city>")); return
        city = "+".join(parts[1:])
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                async with s.get(f"https://wttr.in/{city}?format=%l:+%c+%t+(feels+%f),+humidity+%h,+wind+%w", timeout=10) as r:
                    text = (await r.text()).strip(); await message.channel.send(_truncate(f"**Weather**\n{text}"))
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_github(self, message, parts, _):
        if len(parts) < 2: await message.channel.send(err_text(self.lang, "$github <user>", "$github <user>")); return
        user = parts[1]
        try:
            import aiohttp
            async with aiohttp.ClientSession() as s:
                async with s.get(f"https://api.github.com/users/{user}", timeout=10) as r:
                    if r.status != 200: await message.channel.send(err_text(self.lang, "Not found", "Not found")); return
                    d = await r.json()
            lines = [f"**{d.get('name') or d['login']}** (@{d['login']})",
                     f"• Repos: `{d.get('public_repos', 0)}`  Followers: `{d.get('followers', 0)}`",
                     f"• Bio: {d.get('bio') or '—'}", f"• {d['html_url']}"]
            await message.channel.send(_truncate("\n".join(lines)))
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_roast(self, message, parts, _):
        target = message.mentions[0] if message.mentions else message.author
        await message.channel.send(f"{target.mention} {random.choice(ROASTS)}")

    async def _cmd_8ball(self, message, parts, cmd_content):
        q = cmd_content[len("8ball"):].strip()
        if not q: await message.channel.send(err_text(self.lang, "$8ball <question>", "$8ball <question>")); return
        await message.channel.send(f"🎱 **Q:** {q}\n**A:** {random.choice(EIGHT_BALL)}")

    async def _cmd_roll(self, message, parts, _):
        expr = parts[1] if len(parts) > 1 else "1d6"; m = RE_DICE.match(expr)
        if not m: await message.channel.send(err_text(self.lang, "Format: NdM", "Format: NdM")); return
        n = int(m.group(1) or 1); faces = int(m.group(2))
        if not (1 <= n <= 20) or not (2 <= faces <= 1000):
            await message.channel.send(err_text(self.lang, "1-20 dice, 2-1000 faces", "1-20 dice, 2-1000 faces")); return
        rolls = [random.randint(1, faces) for _ in range(n)]
        await message.channel.send(f"🎲 **{expr}** → {', '.join(f'`{r}`' for r in rolls)}\n**Total:** `{sum(rolls)}`")

    async def _cmd_coinflip(self, message, *_): await message.channel.send(f"🪙 **{random.choice(['Heads', 'Tails'])}**")

    async def _cmd_choose(self, message, parts, cmd_content):
        raw = cmd_content[len("choose"):].strip()
        if "|" not in raw: await message.channel.send(err_text(self.lang, "$choose a | b | c", "$choose a | b | c")); return
        opts = [s.strip() for s in raw.split("|") if s.strip()]
        if len(opts) < 2: await message.channel.send(err_text(self.lang, "2+ options", "2+ options")); return
        await message.channel.send(f"🎯 **{random.choice(opts)}**")

    async def _cmd_poll(self, message, parts, cmd_content):
        raw = cmd_content[len("poll"):].strip()
        if "|" not in raw: await message.channel.send(err_text(self.lang, "$poll <question> | opt1 | opt2", "$poll <question> | opt1 | opt2")); return
        segs = [s.strip() for s in raw.split("|") if s.strip()]
        if len(segs) < 3 or len(segs) > 11: await message.channel.send(err_text(self.lang, "2-10 options", "2-10 options")); return
        q, opts = segs[0], segs[1:]
        body = "\n".join(f"{POLL_EMOJI[i]} {o}" for i, o in enumerate(opts))
        msg = await message.channel.send(f"📊 **{q}**\n\n{body}")
        for i in range(len(opts)):
            try: await msg.add_reaction(POLL_EMOJI[i])
            except Exception: pass

    async def _cmd_snipe(self, message, parts, _):
        d = self._snipe.get(message.channel.id)
        if not d: await message.channel.send(info_text(self.lang, "Nothing to snipe", "Nothing to snipe")); return
        age = int(time.time() - d["ts"])
        await message.channel.send(f"**Sniped** <@{d['author_id']}> ({age}s ago)\n>>> {d['content'][:1500]}")

    async def _cmd_tts(self, message, parts, cmd_content):
        txt = cmd_content[len("tts"):].strip()
        if not txt: await message.channel.send(err_text(self.lang, "$tts <text>", "$tts <text>")); return
        try: await message.channel.send(txt, tts=True)
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_note(self, message, parts, cmd_content):
        raw = cmd_content[len("note"):].strip()
        if not raw:
            await message.channel.send(info_text(self.lang, "$note save <name> <text> | list | get <name> | remove <name>", "$note save <name> <text> | list | get <name> | remove <name>")); return
        sub = raw.split(maxsplit=1)[0].lower(); rest = raw[len(sub):].strip()
        if sub == "save":
            bits = rest.split(maxsplit=1)
            if len(bits) < 2: await message.channel.send(err_text(self.lang, "Name + text", "Name + text")); return
            name, text = bits[0].lower(), bits[1]; self.notes[name] = text; self.save_config()
            await message.channel.send(ok_text(self.lang, f"`{name}`", f"`{name}`"))
        elif sub == "list":
            if not self.notes: await message.channel.send(info_text(self.lang, "Empty", "Empty")); return
            await message.channel.send(list_text("Notes", [f"• `{k}`" for k in self.notes]))
        elif sub == "get":
            name = rest.lower()
            if name in self.notes: await message.channel.send(_truncate(f"**{name}**\n{self.notes[name]}"))
            else: await message.channel.send(err_text(self.lang, f"No `{name}`", f"No `{name}`"))
        elif sub == "remove":
            name = rest.lower()
            if name in self.notes:
                del self.notes[name]; self.save_config(); await message.channel.send(ok_text(self.lang, f"`{name}`", f"`{name}`"))
            else: await message.channel.send(err_text(self.lang, f"No `{name}`", f"No `{name}`"))
        else: await message.channel.send(err_text(self.lang, "save/list/get/remove", "save/list/get/remove"))

    async def _cmd_gstart(self, message, parts, cmd_content):
        raw = cmd_content[len("gstart"):].strip()
        if "|" not in raw: await message.channel.send(err_text(self.lang, "$gstart <time> | <prize>", "$gstart <time> | <prize>")); return
        segs = [s.strip() for s in raw.split("|", 1)]; d = parse_duration(segs[0])
        if d <= 0: await message.channel.send(err_text(self.lang, "Invalid time", "Invalid time")); return
        prize = segs[1]
        msg = await message.channel.send(f"🎉 **GIVEAWAY** — **{prize}**\nReact with 🎉 to enter! Ends in `{segs[0]}`")
        try: await msg.add_reaction(GIVEAWAY_EMOJI)
        except Exception: pass
        async def finish():
            await asyncio.sleep(d)
            try:
                fresh = await message.channel.fetch_message(msg.id)
                reaction = discord.utils.get(fresh.reactions, emoji=GIVEAWAY_EMOJI)
                users = []
                if reaction:
                    async for u in reaction.users():
                        if u.id != self.user.id and not u.bot: users.append(u)
                if users:
                    winner = random.choice(users); await message.channel.send(f"🎉 **{prize}** → {winner.mention}")
                else: await message.channel.send("🎉 No entries.")
            except Exception as e: self.log(f"[giveaway] {e}")
        asyncio.create_task(finish())

    async def _cmd_jumbo(self, message, parts, _):
        if len(parts) < 2: await message.channel.send(err_text(self.lang, "$jumbo <emoji>", "$jumbo <emoji>")); return
        e = parts[1]; m = RE_CUSTOM_EMOJI.match(e)
        if m:
            ext = "gif" if e.startswith("<a:") else "png"
            await message.channel.send(f"https://cdn.discordapp.com/emojis/{m.group(2)}.{ext}")
        else: await message.channel.send(f"# {e}  {e}  {e}")

    async def _cmd_purge(self, message, parts, _):
        if not message.guild: await message.channel.send(err_text(self.lang, "Servers only", "Servers only")); return
        if len(parts) < 2: await message.channel.send(err_text(self.lang, "$purge <1-100>", "$purge <1-100>")); return
        try:
            n = int(parts[1])
            if not (1 <= n <= 100): raise ValueError
        except ValueError: await message.channel.send(err_text(self.lang, "1-100", "1-100")); return
        try: await message.delete()
        except Exception: pass
        mine = []
        async for m in message.channel.history(limit=n * 3):
            if m.author.id == self.user.id: mine.append(m)
            if len(mine) >= n: break
        if not mine: await message.channel.send(info_text(self.lang, "None", "None")); return
        try:
            if len(mine) == 1: await mine[0].delete()
            else: await message.channel.purge(limit=len(mine), check=lambda m: m.author.id == self.user.id)
            await message.channel.send(ok_text(self.lang, f"{len(mine)}", f"{len(mine)}"), delete_after=3)
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _send_compact_list(self, channel, title, entries, author=None):
        if not entries: await channel.send(info_text(self.lang, "No results.", "No results.")); return
        lines_2 = [" • ".join(entries[i:i+2]) for i in range(0, len(entries), 2)]
        full_text_2 = f"**{title}**\n" + "\n".join(lines_2)
        if len(full_text_2) <= 1900: await channel.send(full_text_2); return
        current_msg = f"**{title}**\n"; part = 1
        for line in lines_2:
            if len(current_msg) + len(line) + 2 > 1900:
                await channel.send(current_msg); part += 1; current_msg = f"**{title}** ({part})\n"
            current_msg += line + "\n"
        if current_msg.strip() and current_msg != f"**{title}** ({part})\n": await channel.send(current_msg)

    async def _download_attachment(self, message):
        try:
            att = message.attachments[0]; safe = re.sub(r'[^\w\.\-]', '_', att.filename)
            path = f"auto_file_{message.id}_{safe}"; await att.save(path)
            try:
                await message.channel.send(info_text(self.lang, f"`{safe}` ({os.path.getsize(path)/1024:.1f} KB)", f"`{safe}` ({os.path.getsize(path)/1024:.1f} KB)"))
            except discord.NotFound: pass
            return path
        except discord.NotFound: return None
        except Exception as e:
            try: await message.channel.send(err_text(self.lang, f"Failed: {e}", f"Failed: {e}"))
            except Exception: pass
            return None

    async def _cmd_a(self, message, parts, cmd_content):
        if len(parts) == 1:
            if not self.auto_senders: await message.channel.send(info_text(self.lang, "None", "None")); return
            for cid in list(self.auto_senders): self._cancel_sender(cid)
            self.auto_senders.clear(); self.auto_sender_info.clear()
            self.sender_order.clear(); self._sender_gen.clear(); self.save_senders()
            await message.channel.send(ok_text(self.lang, "Stopped", "Stopped")); return
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}a <time> <msg> [channel]`", f"`{self.prefix}a <time> <msg> [channel]`")); return
        time_str = parts[1]; total = parse_duration(time_str)
        if total <= 0: await message.channel.send(err_text(self.lang, "Invalid time", "Invalid time")); return
        after_time = cmd_content.split(maxsplit=2)
        raw_after = after_time[2].strip() if len(after_time) > 2 else ""
        target_ch, text = message.channel, raw_after
        if raw_after:
            last = raw_after.split()[-1] if raw_after.split() else ""
            if last.startswith("<#") and last.endswith(">"):
                try:
                    ch = self.get_channel(int(last[2:-1]))
                    if ch: target_ch = ch; text = raw_after[:raw_after.rfind(last)].strip()
                except Exception: pass
            elif last.isdigit() and len(last) >= 17:
                try:
                    ch = self.get_channel(int(last))
                    if ch: target_ch = ch; text = raw_after[:raw_after.rfind(last)].strip()
                except Exception: pass
        if not text: await message.channel.send(err_text(self.lang, "Empty message", "Empty message")); return
        local_file = await self._download_attachment(message) if message.attachments else None
        if target_ch.id in self.auto_senders:
            self._cancel_sender(target_ch.id)
            if target_ch.id in self.sender_order: self.sender_order.remove(target_ch.id)
        resolved_text = await self.resolve_emojis_async(text, getattr(target_ch, "guild", None))
        self._start_sender(target_ch, total, resolved_text, self.jitter_seconds, local_file); self.save_senders()
        await message.channel.send(_truncate(
            f"**Started**\n• Channel: {getattr(target_ch, 'mention', f'<#{target_ch.id}>')}\n"
            f"• Interval: `{time_str}`\n• Message: `{resolved_text[:100]}`"))

    async def _cmd_multiadd(self, message, parts, cmd_content):
        raw = cmd_content[len("multiadd"):].lstrip()
        if not raw:
            await message.channel.send(err_text(self.lang,
                f"`{self.prefix}multiadd <message>` (new line) `<delay> <channel_id>`",
                f"`{self.prefix}multiadd <message>` (new line) `<delay> <channel_id>`")); return
        msg_lines, targets = [], []
        for line in raw.splitlines():
            stripped = line.strip()
            if not stripped: continue
            m = RE_MULTIADD_TARGET.match(stripped)
            if m: targets.append((m.group(1).lower(), int(m.group(2))))
            elif not targets: msg_lines.append(line)
            else:
                await message.channel.send(err_text(self.lang, f"Invalid line after targets: `{stripped[:60]}`", f"Invalid line after targets: `{stripped[:60]}`")); return
        text = "\n".join(msg_lines).strip()
        if not text:
            await message.channel.send(err_text(self.lang, "Missing message body (lines before the targets)", "Missing message body (lines before the targets)")); return
        if not targets:
            await message.channel.send(err_text(self.lang, "No valid `<delay> <channel_id>` lines found", "No valid `<delay> <channel_id>` lines found")); return
        base_file = await self._download_attachment(message) if message.attachments else None
        results = []; started = 0; preview_text = text
        for delay_str, cid in targets:
            ch = self.get_channel(cid)
            if not ch:
                try: ch = await self.fetch_channel(cid)
                except discord.NotFound: results.append(f"`{cid}` → not found"); continue
                except Exception as e: results.append(f"`{cid}` → {str(e)[:40]}"); continue
            total = parse_duration(delay_str, strict=True)
            if total <= 0: results.append(f"{getattr(ch, 'mention', f'<#{cid}>')} → bad time"); continue
            if cid in self.auto_senders:
                self._cancel_sender(cid)
                if cid in self.sender_order:
                    try: self.sender_order.remove(cid)
                    except ValueError: pass
            file_copy = None
            if base_file and os.path.exists(base_file):
                file_copy = f"auto_file_{message.id}_{cid}_{os.path.basename(base_file)}"
                try: shutil.copy(base_file, file_copy)
                except Exception: file_copy = base_file
            try:
                resolved_text = await self.resolve_emojis_async(text, getattr(ch, "guild", None))
                preview_text = resolved_text
                self._start_sender(ch, total, resolved_text, self.jitter_seconds, file_copy)
                started += 1; results.append(f"{getattr(ch, 'mention', f'<#{cid}>')} `{delay_str}`")
            except Exception as e: results.append(f"`{cid}` → {str(e)[:40]}")
        if base_file and os.path.exists(base_file):
            try: os.remove(base_file)
            except Exception: pass
        self.save_senders()
        await message.channel.send(_truncate(
            f"**{started}/{len(targets)}** senders started\n• Message: `{preview_text[:100]}`\n" + "\n".join(results[:15])))

    async def _cmd_alist(self, message, parts, _):
        live, seen = [], set()
        for cid in self.sender_order:
            if cid in seen: continue
            if (cid in self.auto_senders and not self.auto_senders[cid].done()) or cid in self.paused_senders:
                live.append(cid); seen.add(cid)
        for cid in self.auto_senders:
            if cid not in seen and not self.auto_senders[cid].done(): live.append(cid); seen.add(cid)
        for cid in self.paused_senders:
            if cid not in seen: live.append(cid); seen.add(cid)
        self.sender_order = live
        if not live: await message.channel.send(info_text(self.lang, "No senders", "No senders")); return
        lines = []
        for i, cid in enumerate(live, 1):
            ch = self.get_channel(cid)
            if ch is None:
                try: ch = await self.fetch_channel(cid)
                except Exception: ch = None
            mention = getattr(ch, "mention", None) or f"`{cid}`"
            if cid in self.paused_senders: info = self.paused_senders[cid]; state = "⏸️ PAUSED"
            elif cid in self.auto_senders and not self.auto_senders[cid].done():
                info = self.auto_sender_info.get(cid, {}); state = "▶️ ACTIVE"
            else: continue
            delay = info.get("delay", "?"); jitter = info.get("jitter", 0)
            jit_str = f" ±{jitter}s" if jitter else ""
            preview = (info.get("text", "") or "").replace("\n", " ")[:60]
            file_marker = " 📎" if info.get("file") else ""
            lines.append(f"`{i}.` {state} {mention} `{delay}s{jit_str}`{file_marker}\n      ↳ `{preview or '(no text)'}`")
        lines.append("")
        lines.append(f"`{self.prefix}stop <n>` pause · `{self.prefix}start <n>` resume · `{self.prefix}s <n>` delete")
        await message.channel.send(list_text(f"Senders ({len(live)})", lines))

    async def _cmd_stop(self, message, parts, _):
        self.sender_order = [c for c in self.sender_order
                             if (c in self.auto_senders and not self.auto_senders[c].done()) or c in self.paused_senders]
        if not self.sender_order: await message.channel.send(info_text(self.lang, "None", "None")); return
        if len(parts) == 1:
            paused = []
            for cid in list(self.sender_order):
                if cid in self.paused_senders: continue
                if cid in self.auto_senders and not self.auto_senders[cid].done():
                    self.paused_senders[cid] = self.auto_sender_info.get(cid, {})
                    self._cancel_sender(cid); paused.append(cid)
            self.save_senders()
            await message.channel.send(ok_text(self.lang, f"{len(paused)}", f"{len(paused)}")); return
        idx = parse_indices(parts[1:], len(self.sender_order))
        paused, failed = [], []
        for n in sorted(idx):
            cid = self.sender_order[n - 1]
            if cid in self.paused_senders or cid not in self.auto_senders or self.auto_senders[cid].done():
                failed.append(n); continue
            self.paused_senders[cid] = self.auto_sender_info.get(cid, {})
            self._cancel_sender(cid); paused.append(n)
        self.save_senders()
        if paused: await message.channel.send(ok_text(self.lang, f"{paused}", f"{paused}"))
        if failed: await message.channel.send(err_text(self.lang, f"{failed}", f"{failed}"))

    async def _cmd_start(self, message, parts, _):
        if not self.paused_senders: await message.channel.send(info_text(self.lang, "None", "None")); return
        if len(parts) == 1:
            resumed = 0
            for cid, info in list(self.paused_senders.items()):
                ch = self.get_channel(cid)
                if not ch:
                    try: ch = await self.fetch_channel(cid)
                    except Exception:
                        del self.paused_senders[cid]
                        if cid in self.sender_order: self.sender_order.remove(cid)
                        continue
                self._start_sender(ch, info.get("delay", 1), info.get("text", ""), info.get("jitter", 0), info.get("file"))
                del self.paused_senders[cid]; resumed += 1
            self.save_senders()
            await message.channel.send(ok_text(self.lang, f"{resumed}", f"{resumed}")); return
        idx = parse_indices(parts[1:], len(self.sender_order))
        resumed, failed = [], []
        for n in sorted(idx):
            cid = self.sender_order[n - 1] if n - 1 < len(self.sender_order) else None
            if not cid or cid not in self.paused_senders: failed.append(n); continue
            ch = self.get_channel(cid)
            if not ch:
                try: ch = await self.fetch_channel(cid)
                except Exception: failed.append(n); continue
            info = self.paused_senders[cid]
            self._start_sender(ch, info.get("delay", 1), info.get("text", ""), info.get("jitter", 0), info.get("file"))
            del self.paused_senders[cid]; resumed.append(n)
        self.save_senders()
        if resumed: await message.channel.send(ok_text(self.lang, f"{resumed}", f"{resumed}"))
        if failed: await message.channel.send(err_text(self.lang, f"{failed}", f"{failed}"))

    async def _cmd_s(self, message, parts, _):
        self.sender_order = [c for c in self.sender_order
                             if (c in self.auto_senders and not self.auto_senders[c].done()) or c in self.paused_senders]
        if not self.sender_order and not self.paused_senders:
            await message.channel.send(info_text(self.lang, "None", "None")); return
        if len(parts) == 1:
            for cid in list(self.auto_senders): self._cancel_sender(cid)
            self.auto_senders.clear(); self.auto_sender_info.clear()
            self.paused_senders.clear(); self.sender_order.clear(); self._sender_gen.clear()
            self.save_senders(); await message.channel.send(ok_text(self.lang, "Cleared", "Cleared")); return
        idx = parse_indices(parts[1:], len(self.sender_order))
        to_remove, deleted = [], []
        for n in sorted(idx):
            cid = self.sender_order[n - 1]
            self._cancel_sender(cid); self.paused_senders.pop(cid, None); self.auto_sender_info.pop(cid, None)
            to_remove.append(cid); deleted.append(n)
        self.sender_order = [c for c in self.sender_order if c not in to_remove]
        self.save_senders()
        await message.channel.send(ok_text(self.lang, f"{deleted}", f"{deleted}"))

    async def _cmd_jitter(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.jitter_seconds}s`", f"`{self.jitter_seconds}s`")); return
        try:
            s = float(parts[1].replace("s", "").replace("sec", ""))
            if s < 0: raise ValueError
            self.jitter_seconds = s; self.save_config()
            await message.channel.send(ok_text(self.lang, f"`{s}s`", f"`{s}s`"))
        except ValueError: await message.channel.send(err_text(self.lang, "Invalid number", "Invalid number"))

    async def _cmd_tax(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}tax <amount>`", f"`{self.prefix}tax <amount>`")); return
        try:
            amount = parse_value_number(parts[1])
            if amount is None or amount <= 0: raise ValueError
            ta = amount * (self.tax_rate / 100)
            t_emoji = EMOJIS_CONFIG.get("tax", ""); t_str = f"{t_emoji} Tax" if t_emoji else "Tax"
            await message.channel.send(_truncate(
                f"**{t_str}**\n• Amount: `{amount:,.2f}`\n• Tax ({self.tax_rate}%): `{ta:,.2f}`\n• Total: `{amount + ta:,.2f}`"))
        except Exception: await message.channel.send(err_text(self.lang, "Invalid number", "Invalid number"))

    async def _cmd_settax(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}settax <pct>`", f"`{self.prefix}settax <pct>`")); return
        try:
            r = float(parts[1])
            if r < 0: raise ValueError
            self.tax_rate = r; self.save_config()
            await message.channel.send(ok_text(self.lang, f"{r}%", f"{r}%"))
        except ValueError: await message.channel.send(err_text(self.lang, "Invalid number", "Invalid number"))

    async def _cmd_font(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}font <text>`", f"`{self.prefix}font <text>`")); return
        await message.channel.send(fancy_text(" ".join(parts[1:])))

    async def _cmd_av(self, message, parts, _):
        target = message.author
        if len(parts) >= 2:
            if message.mentions: target = message.mentions[0]
            else:
                try: target = await self.fetch_user(int(parts[1]))
                except Exception: await message.channel.send(err_text(self.lang, "ID?", "ID?")); return
        await message.channel.send(f"**{target.display_name}**\n{target.display_avatar.url}")

    async def _cmd_del(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}del <n>`", f"`{self.prefix}del <n>`")); return
        try:
            n = int(parts[1])
            if not (1 <= n <= 1000): raise ValueError
        except ValueError: await message.channel.send(err_text(self.lang, "1-1000", "1-1000")); return
        try: await message.delete()
        except Exception: pass
        deleted = 0
        async for m in message.channel.history(limit=n):
            if m.author.id == self.user.id:
                try: await m.delete(); deleted += 1; await asyncio.sleep(0.3)
                except Exception: pass
        await message.channel.send(ok_text(self.lang, f"{deleted}", f"{deleted}"), delete_after=3)

    async def _cmd_remind(self, message, parts, _):
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}remind <time> <msg>`", f"`{self.prefix}remind <time> <msg>`")); return
        d = parse_duration(parts[1])
        if d <= 0: await message.channel.send(err_text(self.lang, "Invalid time", "Invalid time")); return
        txt = " ".join(parts[2:])
        asyncio.create_task(self._remind_task(message.channel, message.author, txt, d))
        await message.channel.send(ok_text(self.lang, f"{parts[1]}\n{txt}", f"{parts[1]}\n{txt}"))

    async def _remind_task(self, channel, user, txt, d):
        await asyncio.sleep(d)
        try: await channel.send(info_text(self.lang, f"{user.mention}\n{txt}", f"{user.mention}\n{txt}"))
        except Exception: pass

    async def _cmd_tr(self, message, parts, _):
        if self._translate_available is None:
            try: from deep_translator import GoogleTranslator; self._translate_available = True
            except ImportError: self._translate_available = False
        if not self._translate_available:
            await message.channel.send(err_text(self.lang, "`pip install deep-translator`", "`pip install deep-translator`")); return
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}tr <text>`", f"`{self.prefix}tr <text>`")); return
        if parts[1].lower() == "list":
            await message.channel.send(info_text(self.lang, "ar, en, fr, es, de, it, pt, ru, zh-cn, ja, ko, tr", "ar, en, fr, es, de, it, pt, ru, zh-cn, ja, ko, tr")); return
        from deep_translator import GoogleTranslator
        if len(parts) == 2: target, text = ("ar" if self.lang == "ar" else "en"), parts[1]
        else: target, text = parts[1].lower(), " ".join(parts[2:])
        async with message.channel.typing():
            try:
                translated = GoogleTranslator(source='auto', target=target).translate(text)
                await message.channel.send(_truncate(f"**→ {target}**\n{translated}"))
            except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_dm(self, message, parts, _):
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}dm <user_id> <msg>`", f"`{self.prefix}dm <user_id> <msg>`")); return
        try:
            user = await self.fetch_user(int(parts[1])); await user.send(" ".join(parts[2:]))
            await message.channel.send(ok_text(self.lang, "Sent", "Sent"))
        except Exception as e: await message.channel.send(err_text(self.lang, f"{e}", f"{e}"))

    async def _cmd_serverlist(self, message, parts, _):
        if not self.guilds: await message.channel.send(info_text(self.lang, "Empty", "Empty")); return
        lines = [f"`{g.id}` – **{g.name}** ({len(g.members)})" for g in self.guilds]
        await paginate_text(message.channel, lines, "Servers", per_page=15, lang=self.lang, author=message.author)

    async def _cmd_massdm(self, message, parts, cmd_content):
        if not message.guild: await message.channel.send(err_text(self.lang, "Servers only", "Servers only")); return
        raw = cmd_content[len("massdm"):].strip()
        if not raw:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}massdm <msg> [limit]`", f"`{self.prefix}massdm <msg> [limit]`")); return
        limit = None; msg_text = raw
        m = RE_TRAILING_NUM.search(raw)
        if m: limit = int(m.group(1)); msg_text = raw[:m.start()].strip()
        if not msg_text: await message.channel.send(err_text(self.lang, "Empty", "Empty")); return
        members = message.guild.members[:limit] if limit else message.guild.members
        count = 0; progress = await message.channel.send(info_text(self.lang, "Sending...", "Sending..."))
        for member in members:
            if member.id != self.user.id and not member.bot:
                try:
                    await member.send(msg_text); count += 1; await asyncio.sleep(1)
                    if count % 10 == 0:
                        try: await progress.edit(content=info_text(self.lang, f"Sent: {count}", f"Sent: {count}"))
                        except Exception: pass
                except Exception: pass
        try: await progress.edit(content=ok_text(self.lang, f"{count}", f"{count}"))
        except Exception: pass

    async def _cmd_watchlist(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.prefix}watchlist add/remove/list/logchannel`", f"`{self.prefix}watchlist add/remove/list/logchannel`")); return
        sub = parts[1].lower()
        if sub == "add":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}watchlist add <word>`", f"`{self.prefix}watchlist add <word>`")); return
            word = " ".join(parts[2:]).lower(); self.watchlist.add(word); self.save_config()
            await message.channel.send(ok_text(self.lang, f"{word}", f"{word}"))
        elif sub == "remove":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}watchlist remove <word>`", f"`{self.prefix}watchlist remove <word>`")); return
            word = " ".join(parts[2:]).lower()
            if word in self.watchlist:
                self.watchlist.remove(word); self.save_config()
                await message.channel.send(ok_text(self.lang, f"{word}", f"{word}"))
            else: await message.channel.send(err_text(self.lang, f"No {word}", f"No {word}"))
        elif sub == "list":
            if not self.watchlist: await message.channel.send(info_text(self.lang, "Empty", "Empty"))
            else: await message.channel.send(list_text("Watchlist", [f"• {w}" for w in self.watchlist]))
        elif sub == "logchannel":
            if len(parts) < 3:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}watchlist logchannel <id>`", f"`{self.prefix}watchlist logchannel <id>`")); return
            try:
                cid = int(parts[2]); ch = self.get_channel(cid)
                if not ch: await message.channel.send(err_text(self.lang, "Not found", "Not found")); return
                self.watchlist_log_channel = cid; self.save_config()
                await message.channel.send(ok_text(self.lang, f"{ch.mention}", f"{ch.mention}"))
            except Exception: await message.channel.send(err_text(self.lang, "ID?", "ID?"))

    async def _cmd_autoreply(self, message, parts, cmd_content):
        raw = cmd_content[len("autoreply"):].strip()
        if not raw:
            await message.channel.send(info_text(self.lang, f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`\n`{self.prefix}autoreply remove <trigger>`\n`{self.prefix}autoreply list`", f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`\n`{self.prefix}autoreply remove <trigger>`\n`{self.prefix}autoreply list`")); return
        sub = raw.split(maxsplit=1)[0].lower(); rest = raw[len(sub):].strip()
        if sub == "add":
            toks = [a or b for a, b in RE_QUOTED.findall(rest)]
            if len(toks) < 2:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`", f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`")); return
            trigger = toks[0].lower(); response = " ".join(toks[1:])
            if not trigger or not response:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`", f"`{self.prefix}autoreply add \"<trigger>\" \"<response>\"`")); return
            self.auto_replies[trigger] = response; self._compile_auto_replies(); self.save_config()
            await message.channel.send(ok_text(self.lang, f"`{trigger}` → `{response[:60]}`", f"`{trigger}` → `{response[:60]}`"))
        elif sub == "remove":
            if not rest:
                await message.channel.send(err_text(self.lang, f"`{self.prefix}autoreply remove <trigger>`", f"`{self.prefix}autoreply remove <trigger>`")); return
            toks = [a or b for a, b in RE_QUOTED.findall(rest)]
            trigger = " ".join(toks).lower()
            if trigger in self.auto_replies:
                del self.auto_replies[trigger]; self._compile_auto_replies(); self.save_config()
                await message.channel.send(ok_text(self.lang, f"{trigger}", f"{trigger}"))
            else: await message.channel.send(err_text(self.lang, f"No {trigger}", f"No {trigger}"))
        elif sub == "list":
            if not self.auto_replies: await message.channel.send(info_text(self.lang, "Empty", "Empty"))
            else:
                lines = [f"`{t}` → {r[:50]}" for t, r in self.auto_replies.items()]
                await paginate_text(message.channel, lines, "Replies", per_page=10, lang=self.lang, author=message.author)
        else:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}autoreply add/remove/list`", f"`{self.prefix}autoreply add/remove/list`"))

    async def _cmd_aidm(self, message, parts, _):
        if len(parts) < 2:
            status = "enabled" if self.ai_dm_enabled else "disabled"
            await message.channel.send(info_text(self.lang, f"AI DM: **{status}**", f"AI DM: **{status}**")); return
        state = parts[1].lower()
        if state == "on": self.ai_dm_enabled = True; self.save_config(); await message.channel.send(ok_text(self.lang, "Enabled", "Enabled"))
        elif state == "off": self.ai_dm_enabled = False; self.save_config(); await message.channel.send(ok_text(self.lang, "Disabled", "Disabled"))

    async def _cmd_aiprompt(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(info_text(self.lang, f"`{self.prefix}aiprompt <prompt>`\n{self.ai_prompt}", f"`{self.prefix}aiprompt <prompt>`\n{self.ai_prompt}")); return
        new_prompt = " ".join(parts[1:]).strip()
        if not new_prompt: await message.channel.send(err_text(self.lang, "Empty", "Empty")); return
        self.ai_prompt = new_prompt; self.save_config()
        await message.channel.send(ok_text(self.lang, f"`{new_prompt[:80]}`", f"`{new_prompt[:80]}`"))

    async def _cmd_tokenlist(self, message, parts, _):
        info = manager.list_clients_info()
        if not info: await message.channel.send(info_text(self.lang, "None", "None")); return
        lines = [f"`{i}` – **{u}** {l} – `{t}`" for i, u, t, l, _p in info]
        await message.channel.send(list_text("Tokens", lines))

    async def _cmd_removetoken(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}removetoken <n>`", f"`{self.prefix}removetoken <n>`")); return
        try:
            idx = int(parts[1]) - 1
            if manager.remove_client(idx):
                tokens = load_tokens()
                if idx < len(tokens): tokens.pop(idx); save_tokens(tokens)
                await message.channel.send(ok_text(self.lang, f"{parts[1]}", f"{parts[1]}"))
            else: await message.channel.send(err_text(self.lang, "ID?", "ID?"))
        except ValueError: await message.channel.send(err_text(self.lang, "ID?", "ID?"))

    async def _cmd_token(self, message, parts, _):
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}token <token>`", f"`{self.prefix}token <token>`")); return
        new_token = parts[1].strip(); tokens = load_tokens()
        if new_token in tokens: await message.channel.send(err_text(self.lang, "Exists", "Exists")); return
        tokens.append(new_token); save_tokens(tokens); await manager.start_client(new_token)
        await message.channel.send(ok_text(self.lang, "Starting", "Starting"))

    async def _cmd_setmain(self, message, parts, _):
        if self.main_token and self.token != self.main_token:
            await message.channel.send(err_text(self.lang, "Main only", "Main only")); return
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}setmain <token>`", f"`{self.prefix}setmain <token>`")); return
        self.main_token = parts[1].strip(); save_full_access(self.main_token, self.full_access_tokens)
        await message.channel.send(ok_text(self.lang, "Set", "Set"))

    async def _cmd_addaccess(self, message, parts, _):
        if self.token != self.main_token:
            await message.channel.send(err_text(self.lang, "Main only", "Main only")); return
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}addaccess <token>`", f"`{self.prefix}addaccess <token>`")); return
        acc = parts[1].strip()
        if acc in self.full_access_tokens: await message.channel.send(err_text(self.lang, "Exists", "Exists")); return
        self.full_access_tokens.append(acc); save_full_access(self.main_token, self.full_access_tokens)
        await message.channel.send(ok_text(self.lang, "Added", "Added"))

    async def _cmd_removeaccess(self, message, parts, _):
        if self.token != self.main_token:
            await message.channel.send(err_text(self.lang, "Main only", "Main only")); return
        if len(parts) < 2:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}removeaccess <token>`", f"`{self.prefix}removeaccess <token>`")); return
        acc = parts[1].strip()
        if acc not in self.full_access_tokens: await message.channel.send(err_text(self.lang, "Not found", "Not found")); return
        self.full_access_tokens.remove(acc); save_full_access(self.main_token, self.full_access_tokens)
        await message.channel.send(ok_text(self.lang, "Removed", "Removed"))

    async def _cmd_exec(self, message, parts, cmd_content):
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}exec <targets> <command>`", f"`{self.prefix}exec <targets> <command>`")); return
        targets_str = parts[1]; split = cmd_content.split(maxsplit=2)
        command_to_run = split[2] if len(split) > 2 else ""
        if not command_to_run: await message.channel.send(err_text(self.lang, "Empty", "Empty")); return
        indices = manager.get_client_indices(targets_str)
        if not indices: await message.channel.send(err_text(self.lang, "None", "None")); return
        results = []
        for idx in indices:
            client = manager.get_client_by_index(idx)
            if client and client.is_ready():
                proxy = _FakeChannelProxy(message.channel)
                fake = FakeMessage(author=client.user, channel=proxy, content=command_to_run, guild=message.guild, jump_url=message.jump_url)
                try: await client.on_message(fake); results.append(f"OK {idx}")
                except Exception as e: results.append(f"FAIL {idx}: {str(e)[:60]}")
            else: results.append(f"SKIP {idx}")
        await message.channel.send(list_text("Exec", results))

    async def _cmd_exec_lang(self, message, parts, _):
        if len(parts) < 3:
            await message.channel.send(err_text(self.lang, f"`{self.prefix}exec-lang <targets> <ar/en>`", f"`{self.prefix}exec-lang <targets> <ar/en>`")); return
        targets_str = parts[1]; new_lang = parts[2].lower()
        if new_lang not in ("ar", "en"): await message.channel.send(err_text(self.lang, "ar/en", "ar/en")); return
        indices = manager.get_client_indices(targets_str); count = 0
        for idx in indices:
            c = manager.get_client_by_index(idx)
            if c and c.is_ready(): c.lang = new_lang; c.save_config(); count += 1
        await message.channel.send(ok_text(new_lang, f"{count}", f"{count}"))

PROTECTED = {"exec", "exec-lang", "sync", "clone", "roleall", "token", "removetoken",
             "setmain", "addaccess", "removeaccess", "tokenlist"}

COMMAND_MAP = {
    "help": "_cmd_help", "h": "_cmd_help", "lang": "_cmd_lang",
    "setprefix": "_cmd_setprefix", "on": "_cmd_on", "off": "_cmd_off",
    "delay": "_cmd_delay", "status": "_cmd_status", "calc": "_cmd_calc",
    "sh": "_cmd_sh", "value": "_cmd_value", "demand": "_cmd_demand",
    "fv": "_cmd_fv", "react": "_cmd_react", "banner": "_cmd_banner",
    "userinfo": "_cmd_userinfo", "ping": "_cmd_ping", "weather": "_cmd_weather",
    "github": "_cmd_github", "roast": "_cmd_roast", "8ball": "_cmd_8ball",
    "roll": "_cmd_roll", "coinflip": "_cmd_coinflip", "choose": "_cmd_choose",
    "poll": "_cmd_poll", "snipe": "_cmd_snipe", "tts": "_cmd_tts",
    "note": "_cmd_note", "gstart": "_cmd_gstart", "jumbo": "_cmd_jumbo",
    "purge": "_cmd_purge", "a": "_cmd_a", "multiadd": "_cmd_multiadd",
    "alist": "_cmd_alist", "stop": "_cmd_stop", "start": "_cmd_start",
    "s": "_cmd_s", "jitter": "_cmd_jitter", "tax": "_cmd_tax",
    "settax": "_cmd_settax", "font": "_cmd_font", "av": "_cmd_av",
    "del": "_cmd_del", "remind": "_cmd_remind", "tr": "_cmd_tr",
    "dm": "_cmd_dm", "serverlist": "_cmd_serverlist", "massdm": "_cmd_massdm",
    "watchlist": "_cmd_watchlist", "autoreply": "_cmd_autoreply",
    "aidm": "_cmd_aidm", "aiprompt": "_cmd_aiprompt",
    "tokenlist": "_cmd_tokenlist", "removetoken": "_cmd_removetoken",
    "token": "_cmd_token", "setmain": "_cmd_setmain",
    "addaccess": "_cmd_addaccess", "removeaccess": "_cmd_removeaccess",
    "exec": "_cmd_exec", "exec-lang": "_cmd_exec_lang", "autovalue": "_cmd_autovalue",
}

def get_client_logs(c):
    return getattr(c, "_logs", [])[-100:]
