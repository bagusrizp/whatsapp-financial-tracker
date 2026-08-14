"""
Constants: categories, pockets, aliases, month names, help text.
All lookups are built at import time from the alias dictionaries.
"""
from zoneinfo import ZoneInfo

# --- Timezone ---
WATZ = ZoneInfo("Asia/Jakarta")

# --- Expense categories (canonical → [aliases]) ---
EXPENSE_ALIASES = {
    "food":          ["makanan", "makan"],
    "transport":     ["transportasi"],
    "shopping":      ["belanja"],
    "utilities":     ["tagihan", "utilitas"],
    "entertainment": ["hiburan"],
    "health":        ["kesehatan"],
    "education":     ["pendidikan", "edukasi"],
    "gift":          ["hadiah"],
    "other":         ["lainnya", "lain"],
}

# --- Income source categories (canonical → [aliases]) ---
INCOME_ALIASES = {
    "salary":    ["gaji"],
    "freelance": [],
    "gift":      ["hadiah"],
    "refund":    ["pengembalian"],
    "other":     ["lainnya"],
}

# --- Savings pockets (canonical → [aliases]) ---
POCKET_ALIASES = {
    "personal":  ["pribadi", "tabungan pribadi"],
    "marriage":  ["nikah", "pernikahan", "tabungan pernikahan"],
    "joint":     ["bersama", "tabungan bersama"],
}


def _build_reverse_map(aliases: dict[str, list[str]]) -> dict[str, str]:
    """Build alias→canonical lookup from canonical→[aliases]."""
    m: dict[str, str] = {}
    for canon, alias_list in aliases.items():
        m[canon] = canon
        for a in alias_list:
            m[a] = canon
    return m


# Reverse maps: any alias (or canonical) → canonical name
EXPENSE_MAP = _build_reverse_map(EXPENSE_ALIASES)
INCOME_MAP  = _build_reverse_map(INCOME_ALIASES)
POCKET_MAP  = _build_reverse_map(POCKET_ALIASES)

# --- Month name lookup (for report time filters) ---
MONTH_NAMES: dict[str, int] = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
    "september": 9, "oktober": 10, "november": 11, "desember": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

# --- Help text (shown on /menu) ---
HELP_TEXT = """💰 *Finance Tracker*

*Log expense:*
`expense 50rb food lunch`
`pengeluaran 30rb transport grab`

*Log income:*
`income 10jt gaji`
`pemasukan 5jt freelance`

*Save to pocket:*
`save 3jt personal`
`tabung 2jt nikah`

*Withdraw from pocket:*
`withdraw 500rb personal`
`ambil 300rb bersama`

*Reports:*
`report` — this month summary
`report food` — category total
`report personal` — pocket balance
`report pocket` — pocket money
`report juli` — month filter
`report food this week`
*Setup:*
`init personal:5jt marriage:3jt`

*Reset:*
`reset` — delete all records

*Menu:* `menu` / `help`"""
