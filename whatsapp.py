"""
WhatsApp Cloud API integration: send text messages via Graph API.
"""
import os
import httpx


def _headers() -> dict[str, str]:
    """Build authorization headers for the WhatsApp Graph API."""
    return {
        "Authorization": f"Bearer {os.getenv('WHATSAPP_ACCESS_TOKEN')}",
        "Content-Type": "application/json",
    }


async def send_message(to: str, body: str) -> None:
    """Send a text message to a WhatsApp user.  Logs errors, does not raise."""
    url = f"https://graph.facebook.com/v22.0/{os.getenv('WHATSAPP_PHONE_ID')}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(url, headers=_headers(), json=payload)
        if r.status_code != 200:
            print(f"[ERROR] WhatsApp send failed: {r.status_code} {r.text}")
