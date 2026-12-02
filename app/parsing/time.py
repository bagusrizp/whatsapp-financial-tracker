"""Report time windows, month names, and the Jakarta timezone."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# --- Timezone ---
WATZ = ZoneInfo("Asia/Jakarta")

# --- Month name lookup (for report time filters) ---
MONTH_NAMES: dict[str, int] = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "january": 1, "february": 2, "march": 3,
    "june": 6, "july": 7, "august": 8, "october": 10,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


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
