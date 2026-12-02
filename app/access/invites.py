"""Owner invite commands."""
from supabase import Client

from app.db import invites
from app.texts import access as t
from app.texts.common import INVALID_CODE_TEXT

from .codes import _expiry, _generate_code, _hash_code, _normalize_code
from .support import _date, _now, _parse_dt


def invite_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Create one single-use invite code."""
    parts = text.split()
    if not parts or len(parts) > 2:
        return t.INVITE_USAGE

    label = parts[0]
    if not 1 <= len(label) <= 60:
        return t.INVITE_BAD_LABEL

    life = parts[1].lower() if len(parts) == 2 else "30d"
    try:
        expires_at = _expiry(life)
    except ValueError:
        return t.INVITE_BAD_LIFE

    code = None
    for _ in range(5):
        candidate = _generate_code()
        try:
            invites.create(
                supabase,
                _hash_code(candidate),
                label,
                user["id"],
                expires_at.isoformat() if expires_at else None,
            )
            code = candidate
            break
        except Exception as exc:
            if getattr(exc, "code", None) == "23505":
                continue
            raise

    if code is None:
        return t.INVITE_FAILED

    ends = t.INVITE_NEVER if expires_at is None else _date(expires_at)
    return t.INVITE_CREATED.format(code=code, label=label, ends=ends)


def revoke_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Revoke one unused invite code."""
    code = _normalize_code(text.strip())
    if not code:
        return t.REVOKE_USAGE

    invite = invites.find_by_hash(supabase, _hash_code(code))
    if invite is None:
        return INVALID_CODE_TEXT

    if invite.get("used_by"):
        return t.CODE_USED
    if invite.get("revoked_at"):
        return INVALID_CODE_TEXT

    updated = invites.revoke(supabase, invite["id"], _now().isoformat())
    if not updated:
        return INVALID_CODE_TEXT
    return t.CODE_REVOKED


def codes_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """List invites without their plain codes."""
    rows = invites.list_all(supabase)
    if not rows:
        return t.NO_CODES

    lines = []
    for invite in rows:
        expires_at = _parse_dt(invite.get("expires_at"))
        if invite.get("revoked_at"):
            status = t.STATUS_REVOKED
        elif invite.get("used_by"):
            status = t.STATUS_USED
        elif expires_at is not None and expires_at <= _now():
            status = t.STATUS_EXPIRED
        else:
            status = t.STATUS_ACTIVE
        ends = t.INVITE_NEVER if expires_at is None else _date(expires_at)
        lines.append(t.CODE_LINE.format(
            label=invite["label"], status=status, ends=ends
        ))
    return "\n".join(lines)
