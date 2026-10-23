"""
WhatsApp Financial Tracker — FastAPI webhook entry point.
Deploy to Cloud Run. Reads all secrets from environment variables.
"""
import hashlib
import hmac
import json
import os

from fastapi import FastAPI, Request, Query, HTTPException
from fastapi.responses import PlainTextResponse, Response

import access
import db
from db import get_supabase
from handlers import process_message, COMMAND_MAP
from whatsapp import send_message

app = FastAPI()


# ---------------------------------------------------------------------------
# Webhook: GET  (Meta verification handshake)
# ---------------------------------------------------------------------------

@app.get("/webhook")
async def webhook_verify(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
):
    """Respond to Meta's webhook verification challenge."""
    if hub_mode == "subscribe" and hub_verify_token == os.getenv("WHATSAPP_VERIFY_TOKEN"):
        return PlainTextResponse(hub_challenge)
    raise HTTPException(status_code=403)


# ---------------------------------------------------------------------------
# Webhook: POST (incoming messages)
# ---------------------------------------------------------------------------

@app.post("/webhook")
async def webhook_post(request: Request):
    """Receive a WhatsApp message notification from Meta.
    Verifies HMAC, parses JSON, dedupes, dispatches, and replies."""
    # 1. Read raw body once (needed for HMAC and JSON parse)
    raw_body = await request.body()

    # 2. Verify HMAC signature
    sig_header = request.headers.get("X-Hub-Signature-256", "")
    if not _verify_signature(raw_body, sig_header):
        raise HTTPException(status_code=403)

    # 3. Parse JSON from the same bytes
    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400)

    # 4. Build one client for the whole payload
    try:
        supabase = get_supabase()
    except Exception as exc:
        _log_error(exc, "-", "-")
        raise HTTPException(status_code=500)

    # 5. Iterate all messages in the webhook payload
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue
            value = change.get("value", {})
            for msg in value.get("messages", []):
                print(f"[INFO] inbound type={msg.get('type')}")

                if msg.get("type") != "text":
                    continue

                whatsapp_number = msg.get("from", "")
                wamid = msg.get("id", "")
                body = msg.get("text", {}).get("body", "")
                command = _command_word(body)

                try:
                    if db.message_seen(supabase, wamid):
                        continue

                    reply = await process_message(
                        supabase, whatsapp_number, wamid, body
                    )
                    if reply is not None:
                        await send_message(whatsapp_number, reply)
                except Exception as exc:
                    _log_error(exc, command, wamid)
                    raise HTTPException(status_code=500)

    return Response(status_code=200)


# ---------------------------------------------------------------------------
# Daily purge route (Cloud Scheduler)
# ---------------------------------------------------------------------------

@app.post("/tasks/purge")
async def purge_task(request: Request):
    """Erase disabled users whose two-month clock has run."""
    token = request.headers.get("X-Purge-Token", "")
    expected = os.getenv("PURGE_TOKEN", "")
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=403)

    try:
        supabase = get_supabase()
        numbers = access.purge(supabase)
    except Exception as exc:
        print(
            f"[ERROR] purge type={type(exc).__name__} "
            f"code={getattr(exc, 'code', '-')}"
        )
        raise HTTPException(status_code=500)

    return {"purged": len(numbers), "numbers": numbers}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _command_word(body: str) -> str:
    """Return a known command word, 'unknown', or '-' for an empty body."""
    text = body.strip()
    if not text:
        return "-"
    word = text.split(maxsplit=1)[0].lower()
    known = (
        set(COMMAND_MAP)
        | set(access.ADMIN_COMMANDS)
        | access.JOIN_WORDS
        | {"menu", "help", "bantuan"}
    )
    return word if word in known else "unknown"


def _log_error(exc: Exception, command: str, wamid: str) -> None:
    """Log one safe line. Never include the exception text or a row."""
    code = getattr(exc, "code", None)
    print(
        f"[ERROR] cmd={command} wamid={wamid} "
        f"type={type(exc).__name__} code={code if code is not None else '-'}"
    )


def _verify_signature(raw_body: bytes, header: str) -> bool:
    """Check the X-Hub-Signature-256 header against the raw request body."""
    if not header.startswith("sha256="):
        return False
    expected = header[7:]
    secret = os.getenv("WHATSAPP_APP_SECRET", "")
    computed = hmac.new(
        secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(computed, expected)
