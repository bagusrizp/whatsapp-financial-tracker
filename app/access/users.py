"""Owner user commands: list, disable, and enable."""
from supabase import Client

from app.db import users
from app.texts import access as t

from .support import (
    PURGE_AGE_MONTHS, _add_months, _date, _last_five, _now, _parse_dt,
    _parse_e164,
)


def _admin_count(supabase: Client) -> int:
    """Return the number of admin users."""
    return sum(1 for user in users.list_users(supabase) if user["role"] == "admin")


def _find_by_number(supabase: Client, raw: str) -> tuple[dict | None, str | None]:
    """Resolve a +E.164 input to a user row, or return an error reply."""
    parts = raw.split()
    if not parts:
        return None, t.E164_USAGE
    number = _parse_e164(parts[0])
    if number is None:
        return None, t.E164_USAGE
    user = users.find_user(supabase, number)
    if user is None:
        return None, t.NO_SUCH_USER
    return user, None


def users_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """List users with state. Never show balances."""
    rows = users.list_users(supabase)
    if not rows:
        return t.NO_USERS

    lines = []
    for person in rows:
        name = person.get("display_name") or _last_five(person["whatsapp_number"])
        disabled_at = _parse_dt(person.get("disabled_at"))
        if disabled_at is not None:
            state = t.USER_DISABLED.format(
                date=_date(disabled_at),
                delete_date=_date(_add_months(disabled_at, PURGE_AGE_MONTHS)),
            )
        else:
            state = t.USER_ACTIVE
        lines.append(t.USER_ROW.format(
            name=name,
            number=person["whatsapp_number"],
            state=state,
        ))
    return "\n".join(lines)


def disable_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Flag a user for removal after the purge clock."""
    target, error = _find_by_number(supabase, text)
    if error:
        return error
    assert target is not None

    if target["role"] == "admin" and _admin_count(supabase) == 1:
        return t.DISABLE_ADMIN

    disabled_at = _parse_dt(target.get("disabled_at"))
    if disabled_at is not None:
        return t.DISABLED_ALREADY.format(date=_date(disabled_at))

    now = _now()
    users.update_user(
        supabase,
        target["id"],
        {"disabled_at": now.isoformat(), "disabled_reason": "owner"},
    )
    return t.DISABLED_DONE.format(
        number=target["whatsapp_number"],
        date=_date(_add_months(now, PURGE_AGE_MONTHS)),
    )


def enable_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Clear a user's disable flag."""
    target, error = _find_by_number(supabase, text)
    if error:
        return error
    assert target is not None

    if not target.get("disabled_at"):
        return t.ENABLE_NOOP

    users.update_user(
        supabase,
        target["id"],
        {"disabled_at": None, "disabled_reason": None},
    )
    return t.ENABLED_DONE.format(number=target["whatsapp_number"])
