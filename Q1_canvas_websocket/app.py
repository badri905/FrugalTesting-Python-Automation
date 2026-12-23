from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

BASE = Path(__file__).parent
app = FastAPI(title="Q1 Canvas WebSocket Testbed")
clients: set[WebSocket] = set()
state: dict[str, Any] = {"status": "loading", "balance": "125.50", "version": 0}


@app.get("/")
async def index():
    return FileResponse(BASE / "static" / "index.html")


@app.websocket("/stream")
async def stream(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        await ws.send_text(json.dumps({"type": "state", **state}))
        while True:
            await ws.receive_text()  # keep connection alive; client may send ping
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)


async def broadcast(payload: dict[str, Any]):
    dead = []
    for ws in list(clients):
        try:
            await ws.send_text(json.dumps(payload))
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.discard(ws)


@app.post("/api/activate")
async def activate():
    state.update(status="active", version=state["version"] + 1)
    await broadcast({"type": "state", **state})
    return {"ok": True, "version": state["version"]}


@app.post("/api/corrupt")
async def corrupt():
    # Deliberately malformed application data for negative-boundary testing.
    await broadcast({
        "type": "state",
        "status": "active",
        "balance": "1e+7",
        "version": state["version"] + 1,
    })
    return JSONResponse({"sent": True, "payload": "1e+7"})
