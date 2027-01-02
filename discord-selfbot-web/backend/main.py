import os, json, time, asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import bot_engine as be

app = FastAPI(title="SharkSend Backend")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_credentials=False, allow_methods=["*"], allow_headers=["*"],
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    for t in be.load_tokens():
        try: await be.manager.start_client(t)
        except Exception as e: print(f"[startup] failed to start token: {e}")
    yield
    for c in list(be.manager.clients):
        try: await c.close()
        except Exception: pass

app.router.lifespan_context = lifespan

@app.get("/")
def root(): return {"ok": True, "service": "sharksend-backend"}

def _clients_list():
    out = []
    for i, username, uptime, lang, prefix in be.manager.list_clients_info():
        cl = be.manager.clients[i - 1] if 1 <= i <= len(be.manager.clients) else None
        out.append({
            "index": i, "username": username, "uptime": uptime, "lang": lang, "prefix": prefix,
            "ready": cl.is_ready() if cl else False, "active": cl.active if cl else False,
            "senders_active": sum(1 for t in cl.auto_senders.values() if not t.done()) if cl else 0,
            "senders_paused": len(cl.paused_senders) if cl else 0, "senders": [],
        })
    return out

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

_GAMEPASS_SET = {
    "2x mastery", "2x money", "2x boss drops", "2x boss drop",
    "fast boats", "dark blade", "fruit notifier",
    "fruit storage", "+1 fruit storage", "1 fruit storage", "mythical scrolls", "legendary scrolls",
}

def _infer_type(name: str, info: dict) -> str:
    low = (name or "").lower().strip()
    cat = (info.get("category") or "").lower()
    reason = (info.get("reason") or "").lower()
    if "gamepass" in cat or "game pass" in cat or low in _GAMEPASS_SET or low.startswith("2x "):
        return "gamepass"
    if "permanent" in low or low.startswith("perm "):
        return "permanent"
    if ("skin" in cat or "limited" in cat or "skin" in reason
            or any(kw in low for kw in _SKIN_KEYWORDS)):
        return "limited"
    t = (info.get("type") or "").strip().lower()
    if t in ("physical", "permanent", "limited", "gamepass"):
        return t
    return "physical"

def _values_map(q: str = "", item_type: str = "all", sort: str = "value_desc"):
    auto = be.dedupe_auto_values(be.load_auto_values())
    qn = be._norm_fruit_name(q) if q else ""
    tf = (item_type or "all").strip().lower()
    rows = []
    for f, i in auto.items():
        if not isinstance(i, dict):
            continue
        t = _infer_type(f, i)
        if tf in ("physical", "permanent", "limited", "gamepass") and t != tf:
            continue
        if qn and qn not in be._norm_fruit_name(f) and qn not in f.lower():
            continue
        trend_lbl = i.get("trend_label") or i.get("trend") or ""
        if isinstance(trend_lbl, (int, float)):
            trend_lbl = ""
        rows.append((f, {
            "icon": "" if "gameful.com/media/" in str(i.get("icon", "")).lower() else i.get("icon", ""),
            "value": float(i.get("value", 0) or 0),
            "trend": trend_lbl,
            "trend_label": trend_lbl,
            "demand": i.get("demand", ""),
            "reason": i.get("reason", ""),
            "type": t,
            "category": i.get("category", "") or t.capitalize(),
            "updated": i.get("updated", 0),
        }))
    if sort == "value_asc":
        rows.sort(key=lambda kv: (0 if kv[1]["value"] > 0 else 1, kv[1]["value"], kv[0]))
    elif sort == "name_asc":
        rows.sort(key=lambda kv: kv[0])
    elif sort == "name_desc":
        rows.sort(key=lambda kv: kv[0], reverse=True)
    elif sort == "updated_desc":
        rows.sort(key=lambda kv: (-int(kv[1]["updated"] or 0), -kv[1]["value"], kv[0]))
    else:  # default: value_desc
        rows.sort(key=lambda kv: (-kv[1]["value"], kv[0]))
    return {k: v for k, v in rows}

@app.get("/api/values")
def api_values(q: str = "", type: str = "all", sort: str = "value_desc"):
    vals = _values_map(q=q, item_type=type, sort=sort)
    return {"values": vals, "auto": vals, "manual": {}}

@app.get("/api/demands")
def api_demands():
    d = be.load_demands()
    return {k: str(v) for k, v in d.items()} if isinstance(d, dict) else {}

@app.post("/api/demands")
async def api_demands_add(request: Request):
    data = await request.json()
    fruit = (data.get("fruit") or "").strip().lower(); text = (data.get("text") or "").strip()
    if not fruit: raise HTTPException(400, "fruit required")
    demands = be.load_demands(); demands[fruit] = text
    be.save_demands(demands); be.merge_values()
    return {"ok": True, "fruit": fruit, "demand": text}

@app.delete("/api/demands/{fruit}")
def api_demands_del(fruit: str):
    demands = be.load_demands(); demands.pop(fruit.lower(), None); be.save_demands(demands)
    return {"ok": True}

@app.get("/api/clients")
def api_clients_get(): return _clients_list()

@app.post("/api/clients")
async def api_clients_post(request: Request):
    token_list = []
    ctype = (request.headers.get("content-type") or "").lower()
    try:
        if "application/json" in ctype:
            data = await request.json()
            if isinstance(data, dict):
                if data.get("token"): token_list.append(str(data["token"]).strip())
                if isinstance(data.get("tokens"), list): token_list.extend(str(t).strip() for t in data["tokens"] if t)
            elif isinstance(data, list): token_list.extend(str(t).strip() for t in data if t)
        else:
            body = (await request.body()).decode("utf-8", "ignore").strip()
            if body:
                if body.startswith("{") or body.startswith("["):
                    data = json.loads(body)
                    if isinstance(data, dict):
                        if data.get("token"): token_list.append(str(data["token"]).strip())
                        if isinstance(data.get("tokens"), list): token_list.extend(str(t).strip() for t in data["tokens"] if t)
                    elif isinstance(data, list): token_list.extend(str(t).strip() for t in data if t)
                else: token_list.append(body)
    except Exception as e: raise HTTPException(400, f"Bad payload: {e}")
    token_list = [t for t in dict.fromkeys(token_list) if t]
    if not token_list: raise HTTPException(400, "No token provided")
    existing = be.load_tokens()
    for tok in token_list:
        if tok in existing: continue
        existing.append(tok); be.save_tokens(existing)
        await be.manager.start_client(tok)
    return _clients_list()

@app.post("/api/clients/add")
async def api_clients_add(request: Request): return await api_clients_post(request)

@app.delete("/api/clients/{index}")
def api_clients_delete(index: int):
    idx = index - 1
    if not (0 <= idx < len(be.manager.clients)): raise HTTPException(404, "Client not found")
    be.manager.remove_client(idx)
    tokens = be.load_tokens()
    if 0 <= idx < len(tokens): tokens.pop(idx); be.save_tokens(tokens)
    return _clients_list()

@app.get("/api/status")
def api_status():
    return {"clients": _clients_list(), "count": len(be.manager.clients),
            "active_senders": sum(sum(1 for t in c.auto_senders.values() if not t.done()) for c in be.manager.clients),
            "values": len(be.load_auto_values()), "auto_values": len(be.load_auto_values()), "manual_values": 0}

@app.get("/api/logs")
def api_logs():
    out = []
    for c in be.manager.clients: out.extend(be.get_client_logs(c))
    return {"logs": out[-200:]}

@app.get("/api/autovalue/status")
def api_autovalue_status():
    cfg = be.load_autovalue_config()
    return {"channel_id": cfg.get("channel_id"),
            "value_check_channel_id": cfg.get("value_check_channel_id"),
            "save_demand": cfg.get("save_demand", True),
            "last_sync": cfg.get("last_sync", 0), "interval_seconds": 86400,
            "fruit_count": len(be.load_auto_values())}

@app.post("/api/autovalue/channel/{channel_id}")
def api_set_channel(channel_id: int):
    cfg = be.load_autovalue_config(); cfg["channel_id"] = channel_id
    be.save_autovalue_config(cfg)
    return {"ok": True, "channel_id": channel_id}

@app.post("/api/autovalue/checkchannel/{channel_id}")
def api_set_checkchannel(channel_id: int):
    cfg = be.load_autovalue_config(); cfg["value_check_channel_id"] = channel_id
    be.save_autovalue_config(cfg)
    return {"ok": True, "value_check_channel_id": channel_id}

@app.post("/api/sync")
async def api_sync():
    updated = 0; errors = []
    for c in be.manager.clients:
        if not c.is_ready(): continue
        try:
            updated += await c.sync_from_channel()
            updated += await c.sync_from_value_check()
            if be.ENABLE_WEB_SYNC:
                updated += await c.sync_from_website()
        except Exception as e: errors.append(str(e))
    cfg = be.load_autovalue_config(); cfg["last_sync"] = int(time.time()); be.save_autovalue_config(cfg)
    return {"ok": True, "updated": updated, "count": len(be.load_auto_values()),
            "errors": errors, "time": cfg["last_sync"]}

@app.post("/api/sync/website")
async def api_sync_website():
    updated = 0
    for c in be.manager.clients:
        if not c.is_ready(): continue
        try: updated += await c.sync_from_website()
        except Exception as e: raise HTTPException(500, str(e))
    return {"ok": True, "updated": updated}

@app.get("/api/sync/status")
def api_sync_status():
    cfg = be.load_autovalue_config()
    return {"time": cfg.get("last_sync", 0), "count": len(be.load_auto_values())}

@app.websocket("/ws/logs")
async def ws_logs(websocket: WebSocket):
    await websocket.accept()
    sent = {}
    try:
        while True:
            payload = {}
            for i, c in enumerate(be.manager.clients, start=1):
                logs = list(getattr(c, "_logs", []))
                prev = sent.get(i, 0)
                if len(logs) < prev: prev = 0
                new_lines = logs[prev:]
                if new_lines:
                    sent[i] = len(logs)
                    payload[str(i)] = new_lines
            if payload:
                await websocket.send_json(payload)
            await asyncio.sleep(1)
    except WebSocketDisconnect: pass
    except Exception: pass
