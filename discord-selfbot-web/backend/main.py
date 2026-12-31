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
    merge_values,
)

AUTO_SYNC_INTERVAL = int(os.getenv("AUTO_SYNC_INTERVAL", "900"))
LAST_SYNC = {"time": 0, "count": 0, "ok": False}


async def sync_blox_values():
    import aiohttp
    primary_url = os.getenv("BLOX_VALUES_URL", "https://bloxfruitsvalues.com/api/v1/values")
    fallback_url = "https://raw.githubusercontent.com/testxu-2016/blox-fruits-values-json/main/values.json"

    data = None
    used_fallback = False

    # Try primary with short timeout
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(primary_url, timeout=8, headers={"User-Agent": "Mozilla/5.0"}) as r:
                if r.status == 200:
                    data = await r.json()
                    print("[sync] primary OK")
                else:
                    print(f"[sync] primary HTTP {r.status}")
    except Exception as e:
        print(f"[sync] primary failed: {e}")

    # Fallback to GitHub raw JSON
    if data is None:
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(fallback_url, timeout=15) as r:
                    if r.status == 200:
                        data = await r.json()
                        used_fallback = True
                        print("[sync] fallback OK")
                    else:
                        print(f"[sync] fallback HTTP {r.status}")
                        LAST_SYNC["ok"] = False
                        return
        except Exception as e:
            print(f"[sync] fallback failed: {e}")
            LAST_SYNC["ok"] = False
            return

    items = data if isinstance(data, list) else data.get("data") or data.get("fruits") or []
    if not isinstance(items, list):
        print("[sync] unexpected payload")
        LAST_SYNC["ok"] = False
        return

    old = load_auto_values()
    new_auto = {}
    for row in items:
        if not isinstance(row, dict):
            continue
        name = str(row.get("slug") or row.get("name") or row.get("fruit") or "").strip().lower()
        if not name:
            continue
        val = row.get("value") or row.get("physical_value") or row.get("price") or 0
        try:
            val = float(val)
        except Exception:
            val = 0
        demand = str(row.get("demand") or row.get("demand_text") or "")
        icon = str(row.get("emoji") or row.get("icon") or "")
        prev = old.get(name, {})
        prev_val = float(prev.get("value", 0)) if isinstance(prev, dict) else 0
        trend = int(val - prev_val) if prev_val else 0
        new_auto[name] = {
            "value": val,
            "icon": icon,
            "demand": demand,
            "trend": trend,
            "updated": int(time.time()),
        }

    save_auto_values(new_auto)
    merge_values()
    LAST_SYNC["time"] = int(time.time())
    LAST_SYNC["count"] = len(new_auto)
    LAST_SYNC["ok"] = True
    ist = time.gmtime(time.time() + 19800)
    src = "fallback" if used_fallback else "primary"
    print(f"[{time.strftime('%H:%M:%S', ist)} IST] ✅ Synced {len(new_auto)} auto values ({src})")


async def sync_loop():
    while True:
        await sync_blox_values()
        await asyncio.sleep(AUTO_SYNC_INTERVAL)


@asynccontextmanager
async def lifespan(app):
    asyncio.create_task(sync_loop())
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
    await sync_blox_values()
    return {"ok": LAST_SYNC["ok"], "count": LAST_SYNC["count"], "time": LAST_SYNC["time"]}


@app.get("/api/sync/status")
def sync_status():
    return LAST_SYNC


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
