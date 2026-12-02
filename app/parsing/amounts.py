"""Amount extraction and rupiah formatting."""
import re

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


def format_rupiah(n) -> str:
    """Format a rupiah amount: 1234567 → '1.234.567'."""
    return f"{int(n):,}".replace(",", ".")
