"""Invite redemption."""
from supabase import Client

from app.db import invites, sender_state, users
from app.texts import access as t
from app.texts.common import ALREADY_REGISTERED_TEXT, INVALID_CODE_TEXT
from app.texts.menu import MENU_INDEX

from .codes import _hash_code, _normalize_code
from .strangers import (
    _clear_sender_state, _is_blocked, _record_failure, stranger_reply,
)
from .support import _last_five, _now, _parse_dt

JOIN_WORDS = {"join", "gabung", "daftar"}


def join(supabase: Client, number: str, text: str) -> str | None:
    """Redeem an invite code for this number. Return a reply or silence."""
    state = sender_state.get(supabase, number)
    if _is_blocked(state):
        return None

    parts = text.split(maxsplit=1)
    if not parts:
        return stranger_reply(supabase, number)

    code = _normalize_code(parts[0])
    if not code:
        return stranger_reply(supabase, number)

    name = None
    if len(parts) > 1:
        name = " ".join(parts[1].split())[:60] or None

    invite = invites.find_by_hash(supabase, _hash_code(code))
    if invite is None:
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    if invite.get("used_by") or invite.get("revoked_at"):
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    expires_at = _parse_dt(invite.get("expires_at"))
    if expires_at is not None and expires_at <= _now():
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    try:
        user = users.create_user(supabase, number, name)
    except Exception as exc:
        if getattr(exc, "code", None) == "23505":
            return ALREADY_REGISTERED_TEXT
        raise

    consumed = invites.consume(
        supabase, invite["id"], user["id"], _now().isoformat()
    )
    if not consumed:
        users.delete_user(supabase, user["id"])
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    _clear_sender_state(supabase, number)
    display = name or _last_five(number)
    return t.JOIN_WELCOME.format(display=display, menu=MENU_INDEX)
