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
    """Send a text message to a WhatsApp user. Logs errors, does not raise."""
    url = f"https://graph.facebook.com/v22.0/{os.getenv('WHATSAPP_PHONE_ID')}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=_headers(), json=payload)
        if response.status_code == 200:
            return

        try:
            data = response.json()
        except ValueError:
            print(
                f"[ERROR] WhatsApp send failed: status={response.status_code}"
            )
            return

        error = data.get("error", {}) if isinstance(data, dict) else {}
        if not isinstance(error, dict):
            error = {}
        print(
            f"[ERROR] WhatsApp send failed: status={response.status_code} "
            f"code={error.get('code', '-')} "
            f"subcode={error.get('error_subcode', '-')} "
            f"fbtrace={error.get('fbtrace_id', '-')}"
        )
