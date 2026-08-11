"""
WhatsApp Financial Tracker — FastAPI webhook entry point.
Deploy to Cloud Run.  Reads all secrets from environment variables.
"""
import os
import hmac
import hashlib
import json

from fastapi import FastAPI, Request, Query, HTTPException
from fastapi.responses import PlainTextResponse, Response

from db import get_supabase
from whatsapp import send_message
from handlers import process_message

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
    Verifies HMAC, parses JSON, checks idempotency, dispatches command, replies."""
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

    # 4. Iterate all messages in the webhook payload
    supabase = get_supabase()
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue
            value = change.get("value", {})
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue

                user_id = msg.get("from", "")
                wamid = msg.get("id", "")
                body = msg.get("text", {}).get("body", "")

                # 5. Idempotency check — skip duplicate deliveries
                dup = (
                    supabase.table("transactions")
                    .select("id")
                    .eq("wamid", wamid)
                    .execute()
                )
                if dup.data:
                    continue

                # 6. Parse and execute the command
                try:
                    reply = await process_message(supabase, user_id, wamid, body)
                except Exception as e:
                    print(f"[ERROR] process_message: {e}")
                    raise HTTPException(status_code=500)

                # 7. Send the reply back to the user on WhatsApp
                await send_message(user_id, reply)

    return Response(status_code=200)


# ---------------------------------------------------------------------------
# HMAC verification helper
# ---------------------------------------------------------------------------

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
