import os
import json
import time
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

import bot_engine as be

app = FastAPI(title="SharkSend Backend")

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    for t in be.load_tokens():
        try:
            await be.manager.start_client(t)
        except Exception as e:
            print(f"[startup] failed to start token: {e}")
    yield
    for c in list(be.manager.clients):
        try:
            await c.close()
        except Exception:
            pass

app.router.lifespan_context = lifespan

@app.get("/")
def root():
    return {"ok": True, "service": "sharksend-backend"}

# ---------- helpers ----------

def _clients_list():
    """Frontend expects an ARRAY here (it calls .reduce/.map)."""
    out = []
    for i, username, uptime, lang, prefix in be.manager.list_clients_info():
        out.append({
            "index": i,
            "username": username,
            "uptime": uptime,
            "lang": lang,
            "prefix": prefix,
        })
    return out

def _demands_list():
    """Frontend expects an ARRAY here (a.reduce is not a function)."""
    demands = be.load_demands()
    values = be.load_values()
    out = []
    for fruit, demand in demands.items():
        out.append({
            "fruit": fruit,
            "demand": demand,
            "value": values.get(fruit, 0),
        })
    return out

def _values_list():
    values = be.load_values()
    demands = be.load_demands()
    sources = {}
    for c in be.manager.clients:
        sources.update(getattr(c, "value_sources", {}))
    out = []
    for fruit, val in values.items():
        out.append({
            "fruit": fruit,
            "value": val,
            "demand": demands.get(fruit, ""),
            "source": sources.get(fruit, ""),
        })
    return out

# ---------- CLIENTS ----------

@app.get("/api/clients")
def api_clients_get():
    return _clients_list()

@app.post("/api/clients")
async def api_clients_post(request: Request):
    token_list = []
    ctype = (request.headers.get("content-type") or "").lower()
    try:
        if "application/json" in ctype:
            data = await request.json()
            if isinstance(data, dict):
                if data.get("token"):
                    token_list.append(str(data["token"]).strip())
                if isinstance(data.get("tokens"), list):
                    token_list.extend(str(t).strip() for t in data["tokens"] if t)
            elif isinstance(data, list):
                token_list.extend(str(t).strip() for t in data if t)
        else:
            body = (await request.body()).decode("utf-8", "ignore").strip()
            if body:
                if body.startswith("{") or body.startswith("["):
                    data = json.loads(body)
                    if isinstance(data, dict):
                        if data.get("token"):
                            token_list.append(str(data["token"]).strip())
                        if isinstance(data.get("tokens"), list):
                            token_list.extend(str(t).strip() for t in data["tokens"] if t)
                    elif isinstance(data, list):
                        token_list.extend(str(t).strip() for t in data if t)
                else:
                    token_list.append(body)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bad payload: {e}")

    token_list = [t for t in dict.fromkeys(token_list) if t]
    if not token_list:
        raise HTTPException(status_code=400, detail="No token provided")

    existing = be.load_tokens()
    for tok in token_list:
        if tok in existing:
            continue
        existing.append(tok)
        be.save_tokens(existing)
        await be.manager.start_client(tok)

    return _clients_list()

@app.post("/api/clients/add")
async def api_clients_add(request: Request):
    return await api_clients_post(request)

@app.delete("/api/clients/{index}")
def api_clients_delete(index: int):
    idx = index - 1
    if not (0 <= idx < len(be.manager.clients)):
        raise HTTPException(status_code=404, detail="Client not found")
    be.manager.remove_client(idx)
    tokens = be.load_tokens()
    if 0 <= idx < len(tokens):
        tokens.pop(idx)
        be.save_tokens(tokens)
    return _clients_list()

# ---------- DEMANDS / VALUES / STATUS ----------

@app.get("/api/demands")
def api_demands():
    return _demands_list()          # ARRAY

@app.get("/api/values")
def api_values():
    return _values_list()           # ARRAY

@app.get("/api/status")
def api_status():
    return {
        "clients": _clients_list(),
        "count": len(be.manager.clients),
        "active_senders": sum(
            sum(1 for t in c.auto_senders.values() if not t.done())
            for c in be.manager.clients
        ),
        "auto_values": len(be.load_auto_values()),
        "manual_values": len(be.load_manual_values()),
    }

@app.get("/api/logs")
def api_logs():
    out = []
    for c in be.manager.clients:
        out.extend(be.get_client_logs(c))
    return {"logs": out[-200:]}

# ---------- AUTOVALUE ----------

@app.get("/api/autovalue/status")
def api_autovalue_status():
    cfg = be.load_autovalue_config()
    auto = be.load_auto_values()
    return {
        "channel_id": cfg.get("channel_id"),
        "save_demand": cfg.get("save_demand", True),
        "last_sync": cfg.get("last_sync", 0),
        "interval_seconds": be.AUTOVALUE_INTERVAL_SECONDS,
        "fruit_count": len(auto),
    }

@app.post("/api/autovalue/channel/{channel_id}")
def api_set_channel(channel_id: int):
    cfg = be.load_autovalue_config()
    cfg["channel_id"] = channel_id
    be.save_autovalue_config(cfg)
    return {"ok": True, "channel_id": channel_id}

@app.post("/api/autovalue/sync")
async def api_autovalue_sync():
    updated = 0
    errors = []
    for c in be.manager.clients:
        if not c.is_ready():
            continue
        try:
            updated += await c.sync_from_channel()
        except Exception as e:
            errors.append(str(e))
    if not be.manager.clients:
        raise HTTPException(status_code=503, detail="No Discord clients connected yet")
    return {"updated": updated, "errors": errors, "ts": int(time.time())}

# ---------- WEBSOCKET LOGS ----------

@app.websocket("/ws/logs")
async def ws_logs(websocket: WebSocket):
    await websocket.accept()
    sent = 0
    try:
        while True:
            all_logs = []
            for c in be.manager.clients:
                all_logs.extend(getattr(c, "_logs", []))
            if len(all_logs) < sent:
                sent = 0
            for line in all_logs[sent:]:
                await websocket.send_text(line)
                sent += 1
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
