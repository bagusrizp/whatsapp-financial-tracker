"""
Constants: categories, aliases, month names, reply text, and help text.
All category lookups are built at import time from the alias dictionaries.
Savings pockets are per-user data. They are not constants.
"""
from zoneinfo import ZoneInfo

# --- Timezone ---
WATZ = ZoneInfo("Asia/Jakarta")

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

# --- Fixed replies ---
REFUSAL_TEXT = "You need an invite code. Send: join <CODE>"
INVALID_CODE_TEXT = "That code is not valid."
ALREADY_REGISTERED_TEXT = "You are already registered."
UNKNOWN_COMMAND_TEXT = "Not sure what you mean. Type `menu` to see what I can do."

# --- Help text: normal user, English ---
HELP_TEXT = """💰 *Finance Tracker*

*Log expense:*
`expense 50rb food lunch`
`pengeluaran 30rb transport grab`

*Log income:*
`income 10jt gaji`
`pemasukan 5jt freelance`

*Pockets:*
`pocket` — list pockets
`pocket add travel liburan, trip`
`pocket rename travel trip`
`pocket remove travel`
`save 3jt travel`
`withdraw 500rb travel`
`withdraw all travel`

*Reports:*
`report` — this month summary
`report food` — category total
`report travel` — pocket balance
`report pocket` — pocket money
`report income` — income total
`report income gift` — one source
`report juli` — month filter
`report food this week`

*Initial balance:*
`init travel:2jt darurat:1jt`

*Reset:*
`reset` — delete all records

*Menu:* `menu` / `bantuan`"""

# --- Help text: normal user, Indonesian ---
HELP_TEXT_ID = """💰 *Pelacak Keuangan*

*Catat pengeluaran:*
`pengeluaran 50rb makanan makan siang`
`expense 30rb transport grab`

*Catat pemasukan:*
`pemasukan 10jt gaji`

*Kantong tabungan:*
`kantong` — lihat daftar kantong
`kantong add travel liburan, trip`
`kantong rename travel trip`
`kantong remove travel`
`tabung 3jt travel`
`ambil 500rb travel`
`ambil all travel`

*Laporan:*
`laporan` — ringkasan bulan ini
`laporan makanan` — total satu kategori
`laporan travel` — saldo kantong
`laporan saku` — uang saku
`laporan juli` — filter bulan
`laporan makanan minggu ini`

*Saldo awal:*
`init travel:2jt darurat:1jt`

*Hapus semua catatan:*
`hapus`

*Menu:* `menu` / `bantuan`"""

# --- Help text: owner extras, English ---
ADMIN_HELP_TEXT = """*Owner commands:*
`invite budi 30d` — create an invite (30d, 1m, 1y, forever)
`revoke CODE` — revoke an invite
`codes` — list invites
`users` — list users
`disable +6281234567890` — disable a user
`enable +6281234567890` — enable a user
`remove +6281234567890` — preview a removal
`remove +6281234567890 confirm` — delete a user"""

# --- Help text: owner extras, Indonesian ---
ADMIN_HELP_TEXT_ID = """*Perintah pemilik:*
`invite budi 30d` — kode undangan (30d, 1m, 1y, forever)
`revoke KODE` — batalkan kode
`codes` — daftar kode
`users` — daftar pengguna
`disable +6281234567890` — nonaktifkan pengguna
`enable +6281234567890` — aktifkan pengguna
`remove +6281234567890` — pratinjau hapus
`remove +6281234567890 confirm` — hapus pengguna"""
