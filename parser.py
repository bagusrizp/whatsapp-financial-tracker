"""
Message parsing: amount extraction, category/pocket matching, time filter parsing.
"""
import re
from datetime import datetime, timedelta

from config import (
    WATZ, MONTH_NAMES, EXPENSE_MAP, INCOME_MAP, POCKET_MAP,
)

# --- Amount patterns (tried in order; raw-number pattern must be last) ---
AMOUNT_PATTERNS: list[tuple[re.Pattern, int]] = [
    (re.compile(r"(\d+(?:\.\d+)?)\s*(?:rb|k)\b", re.IGNORECASE), 1_000),
    (re.compile(r"(\d+(?:\.\d+)?)\s*(?:jt|m)\b",  re.IGNORECASE), 1_000_000),
    (re.compile(r"(\d+(?:\.\d{1,2})?)\b"),                         1),
]


def extract_amount(text: str) -> tuple[int | None, str]:
    """Pull the first amount from text.  Returns (amount, remaining_text)."""
    for pat, mul in AMOUNT_PATTERNS:
        m = pat.search(text)
        if m:
            val = int(float(m.group(1)) * mul)
            rest = (text[: m.start()] + " " + text[m.end() :]).strip()
            rest = re.sub(r"\s+", " ", rest)
            return val, rest
    return None, text


def match_alias(text: str, alias_map: dict[str, str]) -> tuple[str | None, str]:
    """Find the first word in text that matches an alias (exact or prefix).
    Returns (canonical_name, text_with_word_removed)."""
    words = text.split()
    for i, w in enumerate(words):
        wlow = w.lower().rstrip(",.!?")
        if wlow in alias_map:
            rest = " ".join(words[:i] + words[i + 1 :])
            return alias_map[wlow], rest
        # prefix match: "makan" ↔ "makanan"
        for alias, canon in alias_map.items():
            if alias.startswith(wlow) or wlow.startswith(alias):
                rest = " ".join(words[:i] + words[i + 1 :])
                return canon, rest
    return None, text


def match_pocket(text: str) -> tuple[str | None, str]:
    """Match a savings pocket alias in text."""
    return match_alias(text, POCKET_MAP)


def match_expense_category(text: str) -> tuple[str | None, str]:
    """Match an expense category alias in text."""
    return match_alias(text, EXPENSE_MAP)


def match_income_category(text: str) -> tuple[str | None, str]:
    """Match an income source alias in text."""
    return match_alias(text, INCOME_MAP)


def format_rupiah(n: int) -> str:
    """Format integer as rupiah string: 1234567 → '1.234.567'."""
    return f"{n:,}".replace(",", ".")


def parse_time_filter(text: str, now: datetime) -> tuple[datetime | None, datetime | None, str]:
    """Extract a time range from report text.
    Returns (start, end, remaining_text).  (None, None) = all time."""
    t = text.lower()
    rest = text

    if "this week" in t:
        start = now - timedelta(days=now.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        rest = re.sub(r"this\s+week", "", text, flags=re.IGNORECASE).strip()
        return start, now, rest

    if "last week" in t:
        end = now - timedelta(days=now.weekday())
        start = end - timedelta(days=7)
        rest = re.sub(r"last\s+week", "", text, flags=re.IGNORECASE).strip()
        return start, end, rest

    if "this month" in t:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        rest = re.sub(r"this\s+month", "", text, flags=re.IGNORECASE).strip()
        return start, now, rest

    if "last month" in t:
        end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start = (end - timedelta(days=1)).replace(day=1)
        rest = re.sub(r"last\s+month", "", text, flags=re.IGNORECASE).strip()
        return start, end, rest

    if "all" in t.split():
        rest = re.sub(r"\ball\b", "", text, flags=re.IGNORECASE).strip()
        return None, None, rest

    # Named month: "juli", "july 2026"
    for name, month_num in MONTH_NAMES.items():
        if name in t:
            year_match = re.search(r"\b(20\d{2})\b", t)
            year = int(year_match.group(1)) if year_match else now.year
            start = datetime(year, month_num, 1, tzinfo=WATZ)
            if month_num == 12:
                end_month, end_year = 1, year + 1
            else:
                end_month, end_year = month_num + 1, year
            end = datetime(end_year, end_month, 1, tzinfo=WATZ)
            rest = re.sub(r"\b" + name + r"\b", "", text, flags=re.IGNORECASE)
            rest = re.sub(r"\b20\d{2}\b", "", rest, flags=re.IGNORECASE).strip()
            rest = re.sub(r"\s+", " ", rest).strip()
            return start, end, rest

    # Default: this month
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start, now, rest


def time_label(start: datetime | None, end: datetime | None) -> str:
    """Human-readable label for a time range.  Used in report replies."""
    if start is None and end is None:
        return "(all time)"
    if start is None:
        return f"(until {end.strftime('%d %b %Y')})"
    if end is None:
        return f"(since {start.strftime('%d %b %Y')})"
    if (end - start).days < 8 and start.weekday() == 0:
        return "(this week)"
    if start.day == 1 and (end - start).days < 32:
        return f"({start.strftime('%B %Y')})"
    return f"({start.strftime('%d %b')} – {end.strftime('%d %b %Y')})"
