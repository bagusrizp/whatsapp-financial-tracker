"""Time, date, and plural helpers for the access layer."""
import calendar
import re
from datetime import datetime, timedelta, timezone

from app.parsing.time import WATZ
from app.texts import commands as tc

PURGE_AGE_MONTHS = 2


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
    template = tc.COUNT if count == 1 else tc.COUNT_MANY
    return template.format(count=count, word=word)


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
