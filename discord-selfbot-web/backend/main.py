import os, asyncio, json, time
from contextlib import asynccontextmanager
from faimport os, asyncio, json, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bot_engine import (
    manager, get_client_logs,
    load_tokens, save_tokens,
    load_values, save_values,
    load_demands, save_demands,
    load_emojis_config, save_emojis_config,
)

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
    allow_methods=["*"], allow_headers=["*"],
)

class TokenBody(BaseModel):
    token: str

class ValueBody(BaseModel):
    fruit: str
    value: float
    emoji: str | None = None

class DemandBody(BaseModel):
    fruit: str
    text: str

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/clients")
def list_clients():
    out = []
    for idx, name, uptime, lang, prefix in manager.list_clients_info():
        c = manager.get_client_by_index(idx)
        out.append({
            "index": idx,
            "username": name,
            "id": c.user.id if c and c.user else None,
            "uptime": int(time.time() - c.start_time) if c and c.start_time else 0,
            "lang": c.lang if c else lang.lower(),
            "prefix": prefix,
            "active": c.active if c else False,
            "ready": c.is_ready() if c else False,
            "senders_active": sum(1 for t in c.auto_senders.values() if not t.done()) if c else 0,
            "senders_paused": len(c.paused_senders) if c else 0,
        })
    return out

@app.post("/api/clients")
async def add_client(body: TokenBody):
    tok = body.token.strip()
    tokens = load_tokens()
    if tok in tokens:
        raise HTTPException(400, "Token already exists")
    tokens.append(tok); save_tokens(tokens)
    c = await manager.start_client(tok)
    return {"ok": True, "index": (c.manager_index + 1) if c.manager_index is not None else None}

@app.delete("/api/clients/{index}")
async def remove_client(index: int):
    ok = manager.remove_client(index - 1)
    if not ok:
        raise HTTPException(404, "Not found")
    tokens = load_tokens()
    if index - 1 < len(tokens):
        tokens.pop(index - 1); save_tokens(tokens)
    return {"ok": True}

@app.get("/api/values")
def get_values():
    return load_values()

@app.post("/api/values")
def set_value(body: ValueBody):
    vals = load_values()
    vals[body.fruit.lower()] = body.value
    save_values(vals)
    if body.emoji:
        em = load_emojis_config()
        em.setdefault("fruit", {})[body.fruit.lower()] = body.emoji
        save_emojis_config(em)
    return {"ok": True}

@app.delete("/api/values/{fruit}")
def del_value(fruit: str):
    vals = load_values()
    vals.pop(fruit.lower(), None)
    save_values(vals)
    return {"ok": True}

@app.get("/api/demands")
def get_demands():
    return load_demands()

@app.post("/api/demands")
def set_demand(body: DemandBody):
    d = load_demands()
    d[body.fruit.lower()] = body.text
    save_demands(d)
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
    allow_methods=["*"], allow_headers=["*"],
)

class TokenBody(BaseModel):
    token: str

class ValueBody(BaseModel):
    fruit: str
    value: float
    emoji: str | None = None

class DemandBody(BaseModel):
    fruit: str
    text: str

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/clients")
def list_clients():
    out = []
    for idx, name, uptime, lang, prefix in manager.list_clients_info():
        c = manager.get_client_by_index(idx)
        out.append({
            "index": idx,
            "username": name,
            "id": c.user.id if c and c.user else None,
            "uptime": int(time.time() - c.start_time) if c and c.start_time else 0,
            "lang": c.lang if c else lang.lower(),
            "prefix": prefix,
            "active": c.active if c else False,
            "ready": c.is_ready() if c else False,
            "senders_active": sum(1 for t in c.auto_senders.values() if not t.done()) if c else 0,
            "senders_paused": len(c.paused_senders) if c else 0,
        })
    return out

@app.post("/api/clients")
async def add_client(body: TokenBody):
    tok = body.token.strip()
    tokens = load_tokens()
    if tok in tokens:
        raise HTTPException(400, "Token already exists")
    tokens.append(tok); save_tokens(tokens)
    c = await manager.start_client(tok)
    return {"ok": True, "index": (c.manager_index + 1) if c.manager_index is not None else None}

@app.delete("/api/clients/{index}")
async def remove_client(index: int):
    ok = manager.remove_client(index - 1)
    if not ok:
        raise HTTPException(404, "Not found")
    tokens = load_tokens()
    if index - 1 < len(tokens):
        tokens.pop(index - 1); save_tokens(tokens)
    return {"ok": True}

@app.get("/api/values")
def get_values():
    return load_values()

@app.post("/api/values")
def set_value(body: ValueBody):
    vals = load_values()
    vals[body.fruit.lower()] = body.value
    save_values(vals)
    if body.emoji:
        em = load_emojis_config()
        em.setdefault("fruit", {})[body.fruit.lower()] = body.emoji
        save_emojis_config(em)
    return {"ok": True}

@app.delete("/api/values/{fruit}")
def del_value(fruit: str):
    vals = load_values()
    vals.pop(fruit.lower(), None)
    save_values(vals)
    return {"ok": True}

@app.get("/api/demands")
def get_demands():
    return load_demands()

@app.post("/api/demands")
def set_demand(body: DemandBody):
    d = load_demands()
    d[body.fruit.lower()] = body.text
    save_demands(d)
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
@asynccontextmanager
async def lifespan(app):
    # auto-start saved tokens on boot
    for tok in load_tokens():
        try:
            await manager.start_client(tok)
        except Exception as e:
            print(f"Failed to start token: {e}")
    yield
    await manager.shutdown()

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"], allow_headers=["*"],
)

class TokenBody(BaseModel):
    token: str

class ValueBody(BaseModel):
    fruit: str
    value: float
    emoji: str | None = None

class DemandBody(BaseModel):
    fruit: str
    text: str

@app.get("/api/health")
def health(): return {"ok": True}

@app.get("/api/clients")
def list_clients(): return manager.list_clients()

@app.post("/api/clients")
async def add_client(body: TokenBody):
    tok = body.token.strip()
    tokens = load_tokens()
    if tok in tokens:
        raise HTTPException(400, "Token already exists")
    tokens.append(tok); save_tokens(tokens)
    await manager.start_client(tok)
    return {"ok": True}

@app.delete("/api/clients/{index}")
async def remove_client(index: int):
    ok = await manager.remove_client(index - 1)
    if not ok: raise HTTPException(404, "Not found")
    tokens = load_tokens()
    if index - 1 < len(tokens): tokens.pop(index - 1); save_tokens(tokens)
    return {"ok": True}

@app.get("/api/values")
def get_values(): return load_values()

@app.post("/api/values")
def set_value(body: ValueBody):
    vals = load_values()
    vals[body.fruit.lower()] = body.value
    save_values(vals)
    if body.emoji:
        em = load_emojis()
        em.setdefault("fruit", {})[body.fruit.lower()] = body.emoji
        save_emojis(em)
    return {"ok": True}

@app.delete("/api/values/{fruit}")
def del_value(fruit: str):
    vals = load_values(); vals.pop(fruit.lower(), None); save_values(vals)
    return {"ok": True}

@app.get("/api/demands")
def get_demands(): return load_demands()

@app.post("/api/demands")
def set_demand(body: DemandBody):
    d = load_demands(); d[body.fruit.lower()] = body.text; save_demands(d)
    return {"ok": True}

@app.delete("/api/demands/{fruit}")
def del_demand(fruit: str):
    d = load_demands(); d.pop(fruit.lower(), None); save_demands(d)
    return {"ok": True}

@app.websocket("/ws/logs")
async def logs_ws(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            payload = {}
            for i, c in enumerate(manager.clients):
                payload[str(i + 1)] = c._logs[-100:]
            await ws.send_text(json.dumps(payload))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
