"""Clock constants that parsing still reads. Deleted in the parsing move."""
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
