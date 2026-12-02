"""Stranger limits: the refusal banner, failure window, and block."""
from datetime import timedelta

from supabase import Client

from app.db import sender_state
from app.texts.common import REFUSAL_TEXT

from .support import _now, _parse_dt

FAILURE_LIMIT = 5
FAILURE_WINDOW = timedelta(hours=1)
BLOCK_DURATION = timedelta(hours=24)
BANNER_WINDOW = timedelta(hours=24)
BANNER_CAP = 20

_banner_cap_warned = False


def _is_blocked(row: dict | None) -> bool:
    """Return True when the number is inside a block window."""
    if not row:
        return False
    blocked_until = _parse_dt(row.get("blocked_until"))
    return blocked_until is not None and blocked_until > _now()


def stranger_reply(supabase: Client, number: str) -> str | None:
    """Send one refusal line to a stranger, then stay silent."""
    global _banner_cap_warned

    row = sender_state.get(supabase, number)
    if _is_blocked(row):
        return None
    if row and row.get("banner_sent_at"):
        return None

    since = (_now() - BANNER_WINDOW).isoformat()
    count = sender_state.count_banner_since(supabase, since)
    if count >= BANNER_CAP:
        if not _banner_cap_warned:
            print("[WARN] unknown-reply cap reached")
            _banner_cap_warned = True
        return None

    now_iso = _now().isoformat()
    if row:
        sender_state.update(supabase, number, {"banner_sent_at": now_iso})
    else:
        sender_state.insert(
            supabase, {"whatsapp_number": number, "banner_sent_at": now_iso}
        )
    return REFUSAL_TEXT


def _record_failure(supabase: Client, number: str) -> None:
    """Count one bad invite attempt and block after the limit."""
    now = _now()
    row = sender_state.get(supabase, number)

    if row is None:
        sender_state.insert(
            supabase,
            {
                "whatsapp_number": number,
                "join_failures": 1,
                "window_start": now.isoformat(),
            },
        )
        return

    window_start = _parse_dt(row.get("window_start")) or now
    failures = int(row.get("join_failures") or 0)
    values: dict[str, object] = {}

    if now - window_start > FAILURE_WINDOW:
        failures = 1
        values["window_start"] = now.isoformat()
        values["blocked_until"] = None
    else:
        failures += 1

    values["join_failures"] = failures
    if failures >= FAILURE_LIMIT:
        values["blocked_until"] = (now + BLOCK_DURATION).isoformat()

    sender_state.update(supabase, number, values)


def _clear_sender_state(supabase: Client, number: str) -> None:
    """Delete the sender_state row after a successful join."""
    sender_state.delete(supabase, number)
