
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
