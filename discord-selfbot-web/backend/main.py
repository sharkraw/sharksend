import os
import json
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import bot_engine as be

app = FastAPI(title="SharkSend Backend")

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "https://sharksend.vercel.app,*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start any tokens already saved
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

@app.get("/api/status")
def api_status():
    clients = be.manager.list_clients_info()
    active_senders = 0
    for c in be.manager.clients:
        active_senders += sum(1 for t in c.auto_senders.values() if not t.done())
    auto = be.load_auto_values()
    manual = be.load_manual_values()
    return {
        "clients": len(clients),
        "clients_info": clients,
        "active_senders": active_senders,
        "auto_values": len(auto),
        "manual_values": len(manual),
    }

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
    """Called by a Render Cron Job (or the dashboard) to force a sync."""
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
