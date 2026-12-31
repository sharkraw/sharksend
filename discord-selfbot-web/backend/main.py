import os
import time
import json
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from bot_engine import (
    manager,
    get_client_logs,
    load_tokens,
    save_tokens,
    load_values,
    save_values,
    load_demands,
    save_demands,
    load_emojis_config,
    save_emojis_config,
    load_manual_values,
    save_manual_values,
    load_auto_values,
    save_auto_values,
    load_autovalue_config,
    save_autovalue_config,
    merge_values,
)

LAST_SYNC = {"time": 0, "count": 0, "ok": False}


@asynccontextmanager
async def lifespan(app):
    for tok in load_tokens():
        try:
            await manager.start_client(tok)
        except Exception as e:
            print(f"Failed to start token: {e}")
    yield
    for c in list(manager.clients):
        try:
            await c.close()
        except Exception:
            pass


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class TokenBody(BaseModel):
    token: str


class ManualValueBody(BaseModel):
    fruit: str
    value: float
    icon: str | None = ""
    demand: str | None = ""


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/clients")
def list_clients():
    out = []
    for idx, name, uptime, lang, prefix in manager.list_clients_info():
        c = manager.get_client_by_index(idx)
        senders = []
        if c:
            for cid, info in c.auto_sender_info.items():
                task = c.auto_senders.get(cid)
                if task and not task.done():
                    ch = c.get_channel(cid)
                    senders.append({
                        "channel_id": cid,
                        "channel_name": getattr(ch, "name", str(cid)) if ch else str(cid),
                        "guild_name": getattr(getattr(ch, "guild", None), "name", "") if ch else "",
                        "delay": info.get("delay", 0),
                        "text": (info.get("text", "") or "").replace("\n", " ")[:90],
                        "state": "active",
                    })
            for cid, info in c.paused_senders.items():
                ch = c.get_channel(cid)
                senders.append({
                    "channel_id": cid,
                    "channel_name": getattr(ch, "name", str(cid)) if ch else str(cid),
                    "guild_name": getattr(getattr(ch, "guild", None), "name", "") if ch else "",
                    "delay": info.get("delay", 0),
                    "text": (info.get("text", "") or "").replace("\n", " ")[:90],
                    "state": "paused",
                })
        out.append({
            "index": idx,
            "username": name,
            "id": c.user.id if c and c.user else None,
            "uptime": int(time.time() - c.start_time) if c and c.start_time else 0,
            "lang": c.lang if c else (lang.lower() if isinstance(lang, str) else "ar"),
            "prefix": prefix,
            "active": c.active if c else False,
            "ready": c.is_ready() if c else False,
            "senders_active": sum(1 for t in c.auto_senders.values() if not t.done()) if c else 0,
            "senders_paused": len(c.paused_senders) if c else 0,
            "senders": senders,
        })
    return out


@app.post("/api/clients")
async def add_client(body: TokenBody):
    tok = body.token.strip()
    tokens = load_tokens()
    if tok in tokens:
        raise HTTPException(400, "Token already exists")
    tokens.append(tok)
    save_tokens(tokens)
    c = await manager.start_client(tok)
    return {"ok": True, "index": (c.manager_index + 1) if c.manager_index is not None else None}


@app.delete("/api/clients/{index}")
async def remove_client(index: int):
    ok = manager.remove_client(index - 1)
    if not ok:
        raise HTTPException(404, "Not found")
    tokens = load_tokens()
    if index - 1 < len(tokens):
        tokens.pop(index - 1)
        save_tokens(tokens)
    return {"ok": True}


@app.get("/api/values")
def get_values():
    return {"manual": load_manual_values(), "auto": load_auto_values()}


@app.post("/api/values/manual")
def set_manual_value(body: ManualValueBody):
    fruit = body.fruit.lower().strip()
    if not fruit:
        raise HTTPException(400, "Fruit required")
    manual = load_manual_values()
    manual[fruit] = {
        "value": body.value,
        "icon": body.icon or "",
        "demand": body.demand or "",
    }
    save_manual_values(manual)
    if body.icon:
        em = load_emojis_config()
        em.setdefault("fruit", {})[fruit] = body.icon
        save_emojis_config(em)
    merge_values()
    return {"ok": True}


@app.delete("/api/values/manual/{fruit}")
def del_manual_value(fruit: str):
    manual = load_manual_values()
    manual.pop(fruit.lower(), None)
    save_manual_values(manual)
    merge_values()
    return {"ok": True}


@app.post("/api/sync")
async def sync_now():
    total = 0
    for c in manager.clients:
        try:
            if c.is_ready():
                total += await c.sync_from_channel()
        except Exception as e:
            print(f"[sync] client error: {e}")
    cfg = load_autovalue_config()
    LAST_SYNC["time"] = int(time.time())
    LAST_SYNC["count"] = len(load_auto_values())
    LAST_SYNC["ok"] = total > 0 or len(load_auto_values()) > 0
    cfg["last_sync"] = LAST_SYNC["time"]
    save_autovalue_config(cfg)
    return {"ok": LAST_SYNC["ok"], "count": LAST_SYNC["count"], "time": LAST_SYNC["time"]}


@app.get("/api/sync/status")
def sync_status():
    cfg = load_autovalue_config()
    return {
        "time": cfg.get("last_sync", 0),
        "count": len(load_auto_values()),
        "ok": bool(cfg.get("last_sync", 0)),
    }


@app.get("/api/demands")
def get_demands():
    return load_demands()


@app.post("/api/demands")
def set_demand(body: dict):
    fruit = str(body.get("fruit", "")).lower().strip()
    text = str(body.get("text", ""))
    d = load_demands()
    d[fruit] = text
    save_demands(d)
    manual = load_manual_values()
    existing = manual.get(fruit, {})
    manual[fruit] = {
        "value": existing.get("value", 0),
        "icon": existing.get("icon", ""),
        "demand": text,
    }
    save_manual_values(manual)
    merge_values()
    return {"ok": True}


@app.delete("/api/demands/{fruit}")
def del_demand(fruit: str):
    d = load_demands()
    d.pop(fruit.lower(), None)
    save_demands(d)
    return {"ok": True}


@app.websocket("/ws/logs")
async def logs_ws(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            payload = {}
            for i, c in enumerate(manager.clients):
                payload[str(i + 1)] = get_client_logs(c)
            await ws.send_text(json.dumps(payload))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
