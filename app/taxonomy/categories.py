"""
Expense and income categories, their aliases, and the reverse lookups.

Edit a category by editing these tables only.
"""

# --- Expense categories (canonical → [aliases]) ---
EXPENSE_ALIASES = {
    "food":          ["makanan", "makan", "jajan", "minum", "snack", "restoran", "warung", "cafe"],
    "transport":     ["transportasi", "bensin", "ojek"],
    "shopping":      ["belanja", "indomaret", "alfamart", "tokopedia", "shopee", "lazada"],
    "utilities":     ["tagihan", "utilitas", "listrik", "air", "internet", "pln", "pdam", "kartu kredit"],
    "entertainment": ["hiburan", "netflix", "spotify", "youtube", "nonton", "game"],
    "health":        ["kesehatan", "dokter", "obat", "rumah sakit", "apotik"],
    "education":     ["pendidikan", "edukasi"],
    "gift":          ["hadiah", "kado"],
    "other":         ["lainnya", "lain"],
}

# --- Income source categories (canonical → [aliases]) ---
INCOME_ALIASES = {
    "salary":    ["gaji"],
    "freelance": ["freelance", "konsultan"],
    "gift":      ["hadiah", "kado"],
    "refund":    ["pengembalian"],
    "other":     ["lainnya"],
}


def _build_reverse_map(aliases: dict[str, list[str]]) -> dict[str, str]:
    """Build alias→canonical lookup from canonical→[aliases]."""
    lookup: dict[str, str] = {}
    for canonical, alias_list in aliases.items():
        lookup[canonical] = canonical
        for alias in alias_list:
            lookup[alias] = canonical
    return lookup


# Reverse maps: any alias (or canonical) → canonical name
EXPENSE_MAP = _build_reverse_map(EXPENSE_ALIASES)
INCOME_MAP = _build_reverse_map(INCOME_ALIASES)
