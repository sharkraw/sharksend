import os
import json
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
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
    # start tokens saved on disk (empty on fresh Render boot is fine)
    tokens = be.load_tokens()
    for t in tokens:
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


# ---------- CLIENTS ----------

def _clients_payload():
    info = be.manager.list_clients_info()
    clients = []
    for i, u, t, l, p in info:
        clients.append({
            "index": i,
            "username": u,
            "uptime": t,
            "lang": l,
            "prefix": p,
        })
    return {
        "clients": clients,
        "count": len(clients),
        # also expose flat fields in case the UI reads status from here
        "active_senders": sum(
            sum(1 for task in c.auto_senders.values() if not task.done())
            for c in be.manager.clients
        ),
        "auto_values": len(be.load_auto_values()),
        "manual_values": len(be.load_manual_values()),
    }


@app.get("/api/clients")
def api_clients_get():
    return _clients_payload()


@app.post("/api/clients")
async def api_clients_post(request: Request):
    """Accepts JSON {"token": "..."} or {"tokens": [...]} or raw text token."""
    token_list = []

    ctype = (request.headers.get("content-type") or "").lower()
    try:
        if "application/json" in ctype:
            data = await request.json()
            if isinstance(data, dict):
                if "token" in data and data["token"]:
                    token_list.append(str(data["token"]).strip())
                if "tokens" in data and isinstance(data["tokens"], list):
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
    started = []
    for tok in token_list:
        if tok in existing:
            continue
        existing.append(tok)
        be.save_tokens(existing)
        try:
            await be.manager.start_client(tok)
            started.append(tok[:12] + "...")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to start token: {e}")

    return {"ok": True, "started": started, **_clients_payload()}


# Also support POST /api/clients/add (some UIs use this)
@app.post("/api/clients/add")
async def api_clients_add(request: Request):
    return await api_clients_post(request)


@app.delete("/api/clients/{index}")
def api_clients_delete(index: int):
    idx = index - 1
    if not (0 <= idx < len(be.manager.clients)):
        raise HTTPException(status_code=404, detail="Client not found")
    if be.manager.remove_client(idx):
        tokens = be.load_tokens()
        if idx < len(tokens):
            tokens.pop(idx)
            be.save_tokens(tokens)
        return {"ok": True, **_clients_payload()}
    raise HTTPException(status_code=500, detail="Failed to remove client")


# ---------- STATUS / DASHBOARD ----------

@app.get("/api/status")
def api_status():
    return _clients_payload()


@app.get("/api/values")
def api_values():
    values, demands, sources = be.merge_values()
    return {"values": values, "demands": demands, "sources": sources}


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


@app.get("/api/logs")
def api_logs():
    out = []
    for c in be.manager.clients:
        out.extend(getattr(c, "_logs", [])[-100:])
    return {"logs": out[-200:]}
