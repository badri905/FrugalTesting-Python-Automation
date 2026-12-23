from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from fastapi import FastAPI, Header, HTTPException, Request, Response

app = FastAPI(title="Q2 HMAC Replay Test Mock")
transactions = {}
used_nonces = set()
SERVER_SECRET = b"local-demo-secret-change-before-production"


def signature(raw_body: bytes, timestamp: str, salt: str) -> str:
    message = raw_body + b"." + timestamp.encode() + b"." + salt.encode()
    return hmac.new(SERVER_SECRET, message, hashlib.sha512).hexdigest()


@app.post("/transactions", status_code=201)
async def create_transaction(response: Response):
    txid = secrets.token_hex(8)
    nonce = secrets.token_urlsafe(18)
    timestamp = str(time.time_ns() // 1_000)  # microsecond-resolution timestamp
    salt = secrets.token_hex(12)
    transactions[txid] = {"nonce": nonce, "timestamp": timestamp, "salt": salt, "updated": False}
    response.headers["X-Transaction-ID"] = txid
    return {"challenge": nonce, "timestamp": timestamp, "salt_sequence": salt}


@app.put("/transactions/{txid}")
async def update_transaction(
    txid: str,
    request: Request,
    x_frugal_mac: str | None = Header(default=None, alias="X-Frugal-Mac"),
    x_frugal_nonce: str | None = Header(default=None, alias="X-Frugal-Nonce"),
    x_frugal_timestamp: str | None = Header(default=None, alias="X-Frugal-Timestamp"),
):
    record = transactions.get(txid)
    if record is None:
        raise HTTPException(404, "Unknown transaction")
    raw = await request.body()

    if not all([x_frugal_mac, x_frugal_nonce, x_frugal_timestamp]):
        raise HTTPException(400, "Missing authentication headers")
    if x_frugal_nonce != record["nonce"]:
        raise HTTPException(401, "Invalid challenge nonce")
    if x_frugal_timestamp != record["timestamp"]:
        raise HTTPException(401, "Timestamp does not match issued challenge")

    expected = signature(raw, x_frugal_timestamp, record["salt"])
    if not hmac.compare_digest(expected, x_frugal_mac):
        raise HTTPException(401, "Invalid HMAC")

    replay_key = f"{txid}:{x_frugal_nonce}:{x_frugal_timestamp}:{x_frugal_mac}"
    if replay_key in used_nonces:
        raise HTTPException(409, "Replay rejected: nonce already consumed")

    used_nonces.add(replay_key)
    record["updated"] = True
    return {"status": "updated", "transaction_id": txid}
