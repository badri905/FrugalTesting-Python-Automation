import hashlib
import hmac
import json
import time

import httpx
import pytest

BASE = "http://127.0.0.1:8002"
DEMO_SECRET = b"local-demo-secret-change-before-production"


def make_mac(raw: bytes, timestamp: str, salt: str) -> str:
    message = raw + b"." + timestamp.encode() + b"." + salt.encode()
    return hmac.new(DEMO_SECRET, message, hashlib.sha512).hexdigest()


@pytest.mark.asyncio
async def test_dynamic_hmac_update_and_exact_replay_rejected():
    async with httpx.AsyncClient(base_url=BASE) as client:
        created = await client.post("/transactions")
        assert created.status_code == 201
        txid = created.headers["X-Transaction-ID"]
        challenge = created.json()

        # Deterministic serialization: these exact bytes are signed and replayed.
        body = json.dumps(
            {"amount": 125.75, "currency": "INR", "memo": "Q2 replay test"},
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
        timestamp = str(challenge["timestamp"])
        nonce = challenge["challenge"]
        salt = challenge["salt_sequence"]
        mac = make_mac(body, timestamp, salt)
        headers = {
            "Content-Type": "application/json",
            "X-Frugal-Nonce": nonce,
            "X-Frugal-Timestamp": timestamp,
            "X-Frugal-Mac": mac,
        }

        first = await client.put(f"/transactions/{txid}", content=body, headers=headers)
        assert first.status_code == 200, first.text

        # Resend the identical raw body and identical authentication headers.
        # This is deliberately immediate (well inside the assignment's 150 ms window).
        replay_started = time.perf_counter()
        replay = await client.put(f"/transactions/{txid}", content=body, headers=headers)
        replay_elapsed = time.perf_counter() - replay_started

        assert replay.status_code == 409, replay.text
        assert "Replay rejected" in replay.text
        assert replay_elapsed < 0.150, f"Replay check took {replay_elapsed:.3f}s"
