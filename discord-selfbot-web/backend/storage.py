import json, os

DATA_DIR = os.getenv("DATA_DIR", "./data")
os.makedirs(DATA_DIR, exist_ok=True)

def _path(name): return os.path.join(DATA_DIR, name)

def _load(name, default):
    try:
        with open(_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def _save(name, data):
    with open(_path(name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# tokens
def load_tokens():          return _load("tokens.json", [])
def save_tokens(t):         _save("tokens.json", t)

# values
def load_values():          return _load("fruit_values.json", {})
def save_values(v):         _save("fruit_values.json", v)

# demands
def load_demands():         return _load("fruit_demands.json", {})
def save_demands(d):        _save("fruit_demands.json", d)

# emojis
def load_emojis():          return _load("emojis_config.json", {})
def save_emojis(e):         _save("emojis_config.json", e)

# full access
def load_full_access():
    d = _load("full_access.json", {"main_token": "", "full_access_tokens": []})
    return d.get("main_token", ""), d.get("full_access_tokens", [])
def save_full_access(main, acc):
    _save("full_access.json", {"main_token": main, "full_access_tokens": acc})
