"""
Message parsing: amount extraction, category matching, and time filters.
Pockets are per-user data. Their matching lives in Ledger.
"""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.taxonomy.categories import EXPENSE_MAP, INCOME_MAP
from config import WATZ, MONTH_NAMES

# --- Amount parsing ---
# A dotted group of three digits is a thousands separator: 5.000.000 → 5000000.
# A dot with one or two digits stays a decimal: 50000.00 → 50000.
AMOUNT_RE = re.compile(
    r"(?<![\d.])"
    r"(\d{1,3}(?:\.\d{3})+|\d+(?:\.\d+)?)"
    r"\s*(rb|k|jt|m)?\b",
    re.IGNORECASE,
)
AMOUNT_MULTIPLIERS = {"rb": 1_000, "k": 1_000, "jt": 1_000_000, "m": 1_000_000}
THOUSANDS_RE = re.compile(r"\d{1,3}(?:\.\d{3})+")


def _parse_number(raw: str) -> float:
    """Read `5.000.000` as 5000000 and `50000.00` as 50000."""
    if THOUSANDS_RE.fullmatch(raw):
        return float(raw.replace(".", ""))
    return float(raw)


def extract_amount(text: str) -> tuple[int | None, str]:
    """Pull the first amount from text.  Returns (amount, remaining_text)."""
    match = AMOUNT_RE.search(text)
    if match is None:
        return None, text

    suffix = (match.group(2) or "").lower()
    multiplier = AMOUNT_MULTIPLIERS.get(suffix, 1)
    value = int(_parse_number(match.group(1)) * multiplier)
    rest = (text[: match.start()] + " " + text[match.end():]).strip()
    rest = re.sub(r"\s+", " ", rest)
    return value, rest


def match_alias(text: str, alias_map: dict[str, str]) -> tuple[str | None, str]:
    """Find the first word in text that matches an alias (exact or prefix).
    Returns (canonical_name, text_with_word_removed)."""
    words = text.split()
    for index, word in enumerate(words):
        lowered = word.lower().rstrip(",.!?")
        if lowered in alias_map:
            rest = " ".join(words[:index] + words[index + 1:])
            return alias_map[lowered], rest
        # prefix match: "makan" ↔ "makanan"
        for alias, canonical in alias_map.items():
            if alias.startswith(lowered) or lowered.startswith(alias):
                rest = " ".join(words[:index] + words[index + 1:])
                return canonical, rest
    return None, text


def match_expense_category(text: str) -> tuple[str | None, str]:
    """Match an expense category alias in text."""
    return match_alias(text, EXPENSE_MAP)


def match_income_category(text: str) -> tuple[str | None, str]:
    """Match an income source alias in text."""
    return match_alias(text, INCOME_MAP)


def format_rupiah(n) -> str:
    """Format a rupiah amount: 1234567 → '1.234.567'."""
    return f"{int(n):,}".replace(",", ".")


@dataclass(frozen=True)
class TimeRange:
    """One report window and the words that name it.

    start and end are both None for all time. end is exclusive.
    """

    start: datetime | None
    end: datetime | None
    label: str


def parse_time_filter(text: str, now: datetime) -> tuple[TimeRange, str]:
    """Extract a time range from report text.

    Returns (window, remaining_text). The label is decided here, where the
    words that produced the window are still known.
    """
    lowered_text = text.lower()
    rest = text

    if "this week" in lowered_text:
        start = now - timedelta(days=now.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        rest = re.sub(r"this\s+week", "", text, flags=re.IGNORECASE).strip()
        return TimeRange(start, now, "(this week)"), rest

    if "last week" in lowered_text:
        end = now - timedelta(days=now.weekday())
        end = end.replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=7)
        rest = re.sub(r"last\s+week", "", text, flags=re.IGNORECASE).strip()
        return TimeRange(start, end, "(last week)"), rest

    if "this month" in lowered_text:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        rest = re.sub(r"this\s+month", "", text, flags=re.IGNORECASE).strip()
        return TimeRange(start, now, f"({start.strftime('%B %Y')})"), rest

    if "last month" in lowered_text:
        end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        start = (end - timedelta(days=1)).replace(day=1)
        rest = re.sub(r"last\s+month", "", text, flags=re.IGNORECASE).strip()
        return TimeRange(start, end, f"({start.strftime('%B %Y')})"), rest

    if "all" in lowered_text.split():
        rest = re.sub(r"\ball\b", "", text, flags=re.IGNORECASE).strip()
        return TimeRange(None, None, "(all time)"), rest

    # Named month: "juli", "july 2026"
    for name, month_num in MONTH_NAMES.items():
        if re.search(r"\b" + name + r"\b", lowered_text):
            year_match = re.search(r"\b(20\d{2})\b", lowered_text)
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
            return TimeRange(start, end, f"({start.strftime('%B %Y')})"), rest

    # Default: this month
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return TimeRange(start, now, f"({start.strftime('%B %Y')})"), rest
