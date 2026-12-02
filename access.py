"""
Access gate: invite redemption, stranger limits, and owner commands.

The users table is owned by db.py. The invites and sender_state tables are
owned here. Transactions and pockets are reached through Ledger.
"""
import calendar
import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from supabase import Client

import db
from app.texts.common import (
    ALREADY_REGISTERED_TEXT, INVALID_CODE_TEXT, REFUSAL_TEXT,
)
from app.texts.menu import MENU_INDEX
from config import WATZ
from ledger import Ledger

JOIN_WORDS = {"join", "gabung", "daftar"}

CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH = 10
FAILURE_LIMIT = 5
FAILURE_WINDOW = timedelta(hours=1)
BLOCK_DURATION = timedelta(hours=24)
BANNER_WINDOW = timedelta(hours=24)
BANNER_CAP = 20
PURGE_AGE_MONTHS = 2

_banner_cap_warned = False


# ---------------------------------------------------------------------------
# Time and format helpers
# ---------------------------------------------------------------------------

def _now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


def _parse_dt(value) -> datetime | None:
    """Parse a Supabase timestamp string into an aware datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _add_months(value: datetime, months: int) -> datetime:
    """Add calendar months, clamping the day to the target month."""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def _date(value: datetime) -> str:
    """Render a date in Jakarta time, for example 16 November 2026."""
    return value.astimezone(WATZ).strftime("%d %B %Y")


def _plural(count: int, word: str) -> str:
    """Return '1 invite' or '2 invites'."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _last_five(number: str) -> str:
    """Return the last five digits of a WhatsApp number."""
    return number[-5:]


def _parse_e164(raw: str) -> str | None:
    """Return digits-only form from a +E.164 input, or None."""
    text = raw.strip()
    if not text.startswith("+"):
        return None
    digits = re.sub(r"[^0-9]", "", text[1:])
    if len(digits) < 8 or len(digits) > 15 or digits[0] == "0":
        return None
    return digits


def _normalize_code(raw: str) -> str:
    """Uppercase a code and remove spaces and hyphens."""
    return raw.upper().replace(" ", "").replace("-", "")


def _hash_code(code: str) -> str:
    """Return the SHA-256 hash stored in invites.code_hash."""
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _generate_code() -> str:
    """Return a 10-character Crockford-base32 code."""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def _expiry(life: str) -> datetime | None:
    """Return the expiry for 30d, 1m, 1y, or forever. Raise on bad input."""
    now = _now()
    if life == "30d":
        return now + timedelta(days=30)
    if life == "1m":
        return _add_months(now, 1)
    if life == "1y":
        return _add_months(now, 12)
    if life in ("forever", "selamanya"):
        return None
    raise ValueError("bad life")


# ---------------------------------------------------------------------------
# Stranger and invite-attempt state
# ---------------------------------------------------------------------------

def _sender_state(supabase: Client, number: str) -> dict | None:
    """Return the sender_state row for a number, or None."""
    rows = (
        supabase.table("sender_state")
        .select("*")
        .eq("whatsapp_number", number)
        .limit(1)
        .execute()
    )
    return rows.data[0] if rows.data else None


def _is_blocked(row: dict | None) -> bool:
    """Return True when the number is inside a block window."""
    if not row:
        return False
    blocked_until = _parse_dt(row.get("blocked_until"))
    return blocked_until is not None and blocked_until > _now()


def stranger_reply(supabase: Client, number: str) -> str | None:
    """Send one refusal line to a stranger, then stay silent."""
    global _banner_cap_warned

    row = _sender_state(supabase, number)
    if _is_blocked(row):
        return None
    if row and row.get("banner_sent_at"):
        return None

    since = (_now() - BANNER_WINDOW).isoformat()
    recent = (
        supabase.table("sender_state")
        .select("whatsapp_number", count="exact")
        .gte("banner_sent_at", since)
        .execute()
    )
    count = recent.count if recent.count is not None else len(recent.data)
    if count >= BANNER_CAP:
        if not _banner_cap_warned:
            print("[WARN] unknown-reply cap reached")
            _banner_cap_warned = True
        return None

    now_iso = _now().isoformat()
    if row:
        (
            supabase.table("sender_state")
            .update({"banner_sent_at": now_iso})
            .eq("whatsapp_number", number)
            .execute()
        )
    else:
        (
            supabase.table("sender_state")
            .insert({"whatsapp_number": number, "banner_sent_at": now_iso})
            .execute()
        )
    return REFUSAL_TEXT


def _record_failure(supabase: Client, number: str) -> None:
    """Count one bad invite attempt and block after the limit."""
    now = _now()
    row = _sender_state(supabase, number)

    if row is None:
        (
            supabase.table("sender_state")
            .insert({
                "whatsapp_number": number,
                "join_failures": 1,
                "window_start": now.isoformat(),
            })
            .execute()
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

    (
        supabase.table("sender_state")
        .update(values)
        .eq("whatsapp_number", number)
        .execute()
    )


def _clear_sender_state(supabase: Client, number: str) -> None:
    """Delete the sender_state row after a successful join."""
    (
        supabase.table("sender_state")
        .delete()
        .eq("whatsapp_number", number)
        .execute()
    )


# ---------------------------------------------------------------------------
# Join
# ---------------------------------------------------------------------------

def join(supabase: Client, number: str, text: str) -> str | None:
    """Redeem an invite code for this number. Return a reply or silence."""
    state = _sender_state(supabase, number)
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

    rows = (
        supabase.table("invites")
        .select("*")
        .eq("code_hash", _hash_code(code))
        .limit(1)
        .execute()
    )
    if not rows.data:
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    invite = rows.data[0]
    if invite.get("used_by") or invite.get("revoked_at"):
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    expires_at = _parse_dt(invite.get("expires_at"))
    if expires_at is not None and expires_at <= _now():
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    try:
        user = db.create_user(supabase, number, name)
    except Exception as exc:
        if getattr(exc, "code", None) == "23505":
            return ALREADY_REGISTERED_TEXT
        raise

    consumed = (
        supabase.table("invites")
        .update({"used_by": user["id"], "used_at": _now().isoformat()})
        .eq("id", invite["id"])
        .is_("used_by", "null")
        .is_("revoked_at", "null")
        .select("id")
        .execute()
    )
    if not consumed.data:
        db.delete_user(supabase, user["id"])
        _record_failure(supabase, number)
        return INVALID_CODE_TEXT

    _clear_sender_state(supabase, number)
    display = name or _last_five(number)
    return f"Welcome, {display}.\n\n{MENU_INDEX}"


# ---------------------------------------------------------------------------
# Owner commands
# ---------------------------------------------------------------------------

def _admin_count(supabase: Client) -> int:
    """Return the number of admin users."""
    return sum(1 for user in db.list_users(supabase) if user["role"] == "admin")


def _find_by_number(supabase: Client, raw: str) -> tuple[dict | None, str | None]:
    """Resolve a +E.164 input to a user row, or return an error reply."""
    parts = raw.split()
    if not parts:
        return None, "Use E.164: `+6281234567890`"
    number = _parse_e164(parts[0])
    if number is None:
        return None, "Use E.164: `+6281234567890`"
    user = db.find_user(supabase, number)
    if user is None:
        return None, "No such User."
    return user, None


def invite_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Create one single-use invite code."""
    parts = text.split()
    if not parts or len(parts) > 2:
        return "Usage: `invite <label> [30d|1m|1y|forever]`"

    label = parts[0]
    if not 1 <= len(label) <= 60:
        return "The label must be 1 to 60 characters."

    life = parts[1].lower() if len(parts) == 2 else "30d"
    try:
        expires_at = _expiry(life)
    except ValueError:
        return "Use 30d, 1m, 1y, or forever."

    code = None
    for _ in range(5):
        candidate = _generate_code()
        try:
            (
                supabase.table("invites")
                .insert({
                    "code_hash": _hash_code(candidate),
                    "label": label,
                    "created_by": user["id"],
                    "expires_at": expires_at.isoformat() if expires_at else None,
                })
                .execute()
            )
            code = candidate
            break
        except Exception as exc:
            if getattr(exc, "code", None) == "23505":
                continue
            raise

    if code is None:
        return "Could not create a code. Try again."

    ends = "never" if expires_at is None else _date(expires_at)
    return f"Code: {code}\nLabel: {label}\nExpires: {ends}\nSingle use."


def revoke_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Revoke one unused invite code."""
    code = _normalize_code(text.strip())
    if not code:
        return "Usage: `revoke <CODE>`"

    rows = (
        supabase.table("invites")
        .select("*")
        .eq("code_hash", _hash_code(code))
        .limit(1)
        .execute()
    )
    if not rows.data:
        return INVALID_CODE_TEXT

    invite = rows.data[0]
    if invite.get("used_by"):
        return "That code is already used."
    if invite.get("revoked_at"):
        return INVALID_CODE_TEXT

    updated = (
        supabase.table("invites")
        .update({"revoked_at": _now().isoformat()})
        .eq("id", invite["id"])
        .is_("used_by", "null")
        .is_("revoked_at", "null")
        .select("id")
        .execute()
    )
    if not updated.data:
        return INVALID_CODE_TEXT
    return "Code revoked."


def codes_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """List invites without their plain codes."""
    rows = (
        supabase.table("invites")
        .select("label, expires_at, used_by, revoked_at")
        .order("created_at", desc=True)
        .execute()
    )
    if not rows.data:
        return "No invite codes."

    lines = []
    for invite in rows.data:
        expires_at = _parse_dt(invite.get("expires_at"))
        if invite.get("revoked_at"):
            status = "revoked"
        elif invite.get("used_by"):
            status = "used"
        elif expires_at is not None and expires_at <= _now():
            status = "expired"
        else:
            status = "active"
        ends = "never" if expires_at is None else _date(expires_at)
        lines.append(f"{invite['label']} — {status} — ends {ends}")
    return "\n".join(lines)


def users_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """List users with state. Never show balances."""
    rows = db.list_users(supabase)
    if not rows:
        return "No users."

    lines = []
    for person in rows:
        name = person.get("display_name") or _last_five(person["whatsapp_number"])
        line = f"{name}  +{person['whatsapp_number']}  "
        disabled_at = _parse_dt(person.get("disabled_at"))
        if disabled_at is not None:
            line += (
                f"disabled {_date(disabled_at)}, "
                f"deletes {_date(_add_months(disabled_at, PURGE_AGE_MONTHS))}"
            )
        else:
            line += "active"
        lines.append(line)
    return "\n".join(lines)


def disable_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Flag a user for removal after the purge clock."""
    target, error = _find_by_number(supabase, text)
    if error:
        return error
    assert target is not None

    if target["role"] == "admin" and _admin_count(supabase) == 1:
        return "That is the owner account. It cannot be disabled."

    disabled_at = _parse_dt(target.get("disabled_at"))
    if disabled_at is not None:
        return f"Already disabled since {_date(disabled_at)}."

    now = _now()
    db.update_user(
        supabase,
        target["id"],
        {"disabled_at": now.isoformat(), "disabled_reason": "owner"},
    )
    return (
        f"+{target['whatsapp_number']} is disabled. Their data will be deleted "
        f"on {_date(_add_months(now, PURGE_AGE_MONTHS))} unless you enable them."
    )


def enable_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Clear a user's disable flag."""
    target, error = _find_by_number(supabase, text)
    if error:
        return error
    assert target is not None

    if not target.get("disabled_at"):
        return "That user is already active."

    db.update_user(
        supabase,
        target["id"],
        {"disabled_at": None, "disabled_reason": None},
    )
    return f"+{target['whatsapp_number']} is enabled again."


def _invite_ids(supabase: Client, user_id: str) -> list[str]:
    """Return every invite id this user created or used."""
    created = (
        supabase.table("invites")
        .select("id")
        .eq("created_by", user_id)
        .execute()
    )
    used = (
        supabase.table("invites")
        .select("id")
        .eq("used_by", user_id)
        .execute()
    )
    return sorted({
        row["id"] for row in (created.data or []) + (used.data or [])
    })


def _preview_counts(supabase: Client, user: dict) -> tuple[int, int, int]:
    """Return (transactions, pockets, invites) for a removal preview."""
    ledger = Ledger(supabase, user["id"])
    return (
        ledger.count_transactions(),
        len(ledger.pockets()),
        len(_invite_ids(supabase, user["id"])),
    )


def _erase_user(supabase: Client, user: dict) -> tuple[int, int, int]:
    """Delete a user and every child row. Return the deleted counts."""
    ledger = Ledger(supabase, user["id"])
    transactions = ledger.reset()
    pockets = ledger.delete_all_pockets()

    invite_ids = _invite_ids(supabase, user["id"])
    if invite_ids:
        (
            supabase.table("invites")
            .delete()
            .in_("id", invite_ids)
            .execute()
        )

    (
        supabase.table("sender_state")
        .delete()
        .eq("whatsapp_number", user["whatsapp_number"])
        .execute()
    )
    db.delete_user(supabase, user["id"])
    return transactions, pockets, len(invite_ids)


def remove_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Preview or perform a hard delete. The second word must be confirm."""
    parts = text.split()
    if not parts or len(parts) > 2:
        return "Usage: `remove <+E164> [confirm]`"

    confirm = len(parts) == 2 and parts[1].lower() == "confirm"
    if len(parts) == 2 and not confirm:
        return "Usage: `remove <+E164> [confirm]`"

    target, error = _find_by_number(supabase, parts[0])
    if error:
        return error
    assert target is not None

    if target["role"] == "admin" and _admin_count(supabase) == 1:
        return "That is the owner account. It cannot be removed."

    if confirm:
        transactions, pockets, invites = _erase_user(supabase, target)
        return (
            f"Removed +{target['whatsapp_number']}. "
            f"{_plural(transactions, 'transaction')}, "
            f"{_plural(pockets, 'pocket')}, and "
            f"{_plural(invites, 'invite')} deleted."
        )

    transactions, pockets, invites = _preview_counts(supabase, target)
    return (
        f"This deletes {_plural(transactions, 'transaction')}, "
        f"{_plural(pockets, 'pocket')}, and "
        f"{_plural(invites, 'invite')} for +{target['whatsapp_number']}. "
        f"Send `remove +{target['whatsapp_number']} confirm` to continue."
    )


# ---------------------------------------------------------------------------
# Daily purge
# ---------------------------------------------------------------------------

def purge(supabase: Client) -> list[str]:
    """Erase every disabled non-admin user older than two months."""
    cutoff = _add_months(_now(), -PURGE_AGE_MONTHS)
    users = db.disabled_users_before(supabase, cutoff.isoformat())
    purged: list[str] = []

    for person in users:
        if person["role"] == "admin":
            print("[INFO] purge skip=admin")
            continue
        try:
            _erase_user(supabase, person)
        except Exception as exc:
            print(
                f"[ERROR] purge type={type(exc).__name__} "
                f"code={getattr(exc, 'code', '-')}"
            )
            continue
        purged.append(f"+{person['whatsapp_number']}")

    print(f"[INFO] purge run={int(_now().timestamp())} purged={len(purged)}")
    return purged


ADMIN_COMMANDS = {
    "invite": invite_cmd,
    "revoke": revoke_cmd,
    "codes": codes_cmd,
    "users": users_cmd,
    "disable": disable_cmd,
    "enable": enable_cmd,
    "remove": remove_cmd,
}
