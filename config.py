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

# --- Menu: top-down help ---
MENU_INDEX = """💰 *Finance Tracker*

*Choose a guide:*
• `menu expense` — log spending (9 categories)
• `menu income` — log money in (5 sources)
• `menu pocket` — make and manage pockets
• `menu save` — move money into a pocket
• `menu withdraw` — take money out of a pocket
• `menu report` — totals, balances, and time filters
• `menu init` — set opening pocket balances
• `menu reset` — delete all your records
• `bantuan` — menu in Bahasa Indonesia

Example: `expense 50rb food lunch`"""

MENU_INDEX_ID = """💰 *Pelacak Keuangan*

*Pilih panduan:*
• `bantuan pengeluaran` — catat pengeluaran (9 kategori)
• `bantuan pemasukan` — catat pemasukan (5 sumber)
• `bantuan kantong` — buat dan atur kantong
• `bantuan tabung` — masukkan uang ke kantong
• `bantuan ambil` — ambil uang dari kantong
• `bantuan laporan` — total, saldo, dan filter waktu
• `bantuan init` — atur saldo awal kantong
• `bantuan hapus` — hapus semua catatan
• `menu` — menu in English

Contoh: `pengeluaran 50rb makanan makan siang`"""

# --- Menu: one guide per command ---
MENU_EXPENSE = """*Expense guide*

Format: `expense <amount> <category> [note]`
The amount and the category can be in any order.
Amount shorthand: `50rb`, `50k`, `1.5jt`, `5.000.000`.

*9 categories:*
1. *Food* — meals, drinks, and snacks. At home or outside.
   `makanan, makan, jajan, minum, snack, restoran, warung, cafe`
2. *Transport* — fuel, fares, and ride-hailing.
   `transportasi, bensin, ojek`
3. *Shopping* — goods you buy in a shop or online.
   `belanja, indomaret, alfamart, tokopedia, shopee, lazada`
4. *Utilities* — regular bills for the home or a credit card.
   `tagihan, listrik, air, internet, pln, pdam, kartu kredit`
5. *Entertainment* — leisure, streaming, and games.
   `hiburan, netflix, spotify, youtube, nonton, game`
6. *Health* — doctor, medicine, hospital, and pharmacy.
   `kesehatan, dokter, obat, rumah sakit, apotik`
7. *Education* — school fees, courses, and books.
   `pendidikan, edukasi`
8. *Gift* — a present you give to another person.
   `hadiah, kado`
9. *Other* — anything that fits no category above.
   `lainnya, lain`

*Food or shopping?* A meal or a drink is Food. Goods from a shop are Shopping.
*Gift or income?* A present you give is an expense. A present you receive is income. See `menu income`.

Example: `expense 50rb food lunch`
Reply: `Logged: Rp 50.000 → Food — lunch`"""

MENU_INCOME = """*Income guide*

Format: `income <amount> <source> [note]`
The amount and the source can be in any order.

*5 sources:*
1. *Salary* — regular pay from an employer. `gaji`
2. *Freelance* — one job, one client, or contract work. `freelance, konsultan`
3. *Gift* — money you receive as a present. `hadiah, kado`
4. *Refund* — money returned for a cancelled purchase. `pengembalian`
5. *Other* — any other money in. `lainnya`

*Salary or freelance?* Salary repeats each payday. Freelance is one job or one client.
*Gift or refund?* A gift is voluntary. A refund returns money you paid before.

Example: `income 10jt gaji bulan ini`
Reply: `Logged: Rp 10.000.000 → Salary — bulan ini`"""

MENU_POCKET = """*Pocket guide*

A pocket is a savings bucket. It belongs to you only. You can have 20.

`pocket` — show every pocket balance
`pocket add travel liburan, trip` — make a pocket
`pocket rename travel trip` — rename a pocket and its saved money
`pocket remove travel` — remove a pocket with a Rp 0 balance

Names use 1-20 lowercase letters, digits, or `_`. An alias is one word.
A name or an alias cannot belong to two pockets.

*Pocket or category?* A pocket holds money you keep for a goal. A category labels money you spend. `save` and `withdraw` use pockets. `expense` uses categories.

Next: `menu save` / `menu withdraw`"""

MENU_SAVE = """*Save guide*

Format: `save <amount> <pocket> [note]`

`save` moves money into a pocket. It raises the pocket balance.
It does not change your income or expense totals.

Make the pocket first: `pocket add travel`.
If the pocket is missing, the bot shows your pocket list.

Example: `save 3jt travel`
Reply: `Saved: Rp 3.000.000 → Travel — balance now: ...`

Next: `menu withdraw`"""

MENU_WITHDRAW = """*Withdraw guide*

Format: `withdraw <amount> <pocket> [reason]`
`withdraw all travel` — empty the pocket

`withdraw` moves money out of a pocket. It lowers the pocket balance.
It does not count as income.

Example: `withdraw 500rb travel urgent`
Reply: `Withdrew: Rp 500.000 ← Travel — balance now: ...`

Next: `menu report`"""

MENU_REPORT = """*Report guide*

`report` — this month: income, expense, pockets, pocket money
`report food` — one expense category
`report income` — all income
`report expense` — all expense
`report income gift` — one income source
`report travel` — one pocket balance
`report pocket` — pocket money
`report juli` — one month
`report food this week` — a category in a time range

*Time words:* `this week`, `this month`, `last week`, `last month`, `all`, or a month name.
The default is the current month.
*Read order:* time words, then `income`/`expense`, then a pocket, then pocket money, then a category.
*Pocket or category?* A pocket name wins over a category name. Write `income` or `expense` first to choose the category.

Pocket money is the money that is not in a pocket. It is cumulative to the end of the report."""

MENU_INIT = """*Initial balance guide*

Format: `init travel:2jt darurat:1jt`

`init` sets the opening balance of each pocket. It also creates a missing pocket.
It does not count as income. The bot accepts `init` one time.

After `init`, use `save` to add money.

Example: `init travel:2jt`
Reply: `Initial balances set: Travel: Rp 2.000.000`"""

MENU_RESET = """*Reset guide*

`reset` or `hapus` — delete all your transactions.

Your pockets stay. Their balances become Rp 0 because a balance comes from the transactions.
You can set the balances again with `init`.
This cannot be undone."""

MENU_EXPENSE_ID = """*Panduan pengeluaran*

Format: `pengeluaran <nominal> <kategori> [catatan]`
Urutan nominal dan kategori bebas.
Singkatan nominal: `50rb`, `50k`, `1.5jt`, `5.000.000`.

*9 kategori:*
1. *Food* (makanan) — makan, minum, dan jajan. Di rumah atau di luar.
   `makanan, makan, jajan, minum, snack, restoran, warung, cafe`
2. *Transport* (transportasi) — bensin, ongkos, dan ojek online.
   `transportasi, bensin, ojek`
3. *Shopping* (belanja) — barang dari toko atau toko online.
   `belanja, indomaret, alfamart, tokopedia, shopee, lazada`
4. *Utilities* (tagihan) — tagihan rutin rumah atau kartu kredit.
   `tagihan, listrik, air, internet, pln, pdam, kartu kredit`
5. *Entertainment* (hiburan) — hiburan, streaming, dan game.
   `hiburan, netflix, spotify, youtube, nonton, game`
6. *Health* (kesehatan) — dokter, obat, rumah sakit, dan apotik.
   `kesehatan, dokter, obat, rumah sakit, apotik`
7. *Education* (pendidikan) — biaya sekolah, kursus, dan buku.
   `pendidikan, edukasi`
8. *Gift* (hadiah) — hadiah untuk orang lain.
   `hadiah, kado`
9. *Other* (lainnya) — hal lain di luar kategori di atas.
   `lainnya, lain`

*Food atau shopping?* Makanan dan minuman masuk Food. Barang dari toko masuk Shopping.
*Gift atau income?* Hadiah yang kamu beri adalah pengeluaran. Hadiah yang kamu terima adalah pemasukan. Lihat `bantuan pemasukan`.

Contoh: `pengeluaran 50rb makanan makan siang`
Balasan: `Logged: Rp 50.000 → Food — makan siang`"""

MENU_INCOME_ID = """*Panduan pemasukan*

Format: `pemasukan <nominal> <sumber> [catatan]`
Urutan nominal dan sumber bebas.

*5 sumber:*
1. *Salary* (gaji) — gaji rutin dari pemberi kerja. `gaji`
2. *Freelance* — satu pekerjaan, satu klien, atau kontrak. `freelance, konsultan`
3. *Gift* (hadiah) — uang yang kamu terima sebagai hadiah. `hadiah, kado`
4. *Refund* (pengembalian) — uang kembali dari pembelian yang batal. `pengembalian`
5. *Other* (lainnya) — uang masuk lain. `lainnya`

*Salary atau freelance?* Gaji berulang setiap periode. Freelance adalah satu pekerjaan atau satu klien.
*Gift atau refund?* Hadiah bersifat sukarela. Refund mengembalikan uang yang sudah kamu bayar.

Contoh: `pemasukan 10jt gaji`
Balasan: `Logged: Rp 10.000.000 → Salary`"""

MENU_POCKET_ID = """*Panduan kantong*

Kantong adalah tempat tabungan. Kantong hanya milikmu. Kamu bisa punya 20 kantong.

`kantong` — lihat saldo setiap kantong
`kantong add travel liburan, trip` — buat kantong
`kantong rename travel trip` — ganti nama kantong dan uang tersimpannya
`kantong remove travel` — hapus kantong dengan saldo Rp 0

Nama memakai 1-20 huruf kecil, angka, atau `_`. Alias hanya satu kata.
Satu nama atau alias tidak boleh dipakai dua kantong.

*Kantong atau kategori?* Kantong menyimpan uang untuk tujuan. Kategori memberi label uang yang kamu belanjakan. `tabung` dan `ambil` memakai kantong. `pengeluaran` memakai kategori.

Lanjut: `bantuan tabung` / `bantuan ambil`"""

MENU_SAVE_ID = """*Panduan tabung*

Format: `tabung <nominal> <kantong> [catatan]`

`tabung` memindahkan uang ke kantong. Saldo kantong naik.
Total pemasukan dan pengeluaran tidak berubah.

Buat kantong dulu: `kantong add travel`.
Kalau kantong tidak ada, bot menampilkan daftar kantongmu.

Contoh: `tabung 3jt travel`
Balasan: `Saved: Rp 3.000.000 → Travel — balance now: ...`

Lanjut: `bantuan ambil`"""

MENU_WITHDRAW_ID = """*Panduan ambil*

Format: `ambil <nominal> <kantong> [alasan]`
`ambil all travel` — kosongkan kantong

`ambil` memindahkan uang keluar dari kantong. Saldo kantong turun.
Uang ini tidak dihitung sebagai pemasukan.

Contoh: `ambil 500rb travel urgent`
Balasan: `Withdrew: Rp 500.000 ← Travel — balance now: ...`

Lanjut: `bantuan laporan`"""

MENU_REPORT_ID = """*Panduan laporan*

`laporan` — bulan ini: pemasukan, pengeluaran, kantong, uang saku
`laporan makanan` — satu kategori pengeluaran
`laporan pemasukan` — semua pemasukan
`laporan pengeluaran` — semua pengeluaran
`laporan pemasukan hadiah` — satu sumber pemasukan
`laporan travel` — saldo satu kantong
`laporan saku` — uang saku
`laporan juli` — satu bulan
`laporan makanan this week` — kategori dalam rentang waktu

*Kata waktu:* `this week`, `this month`, `last week`, `last month`, `all`, atau nama bulan.
Kata waktu memakai bahasa Inggris. Default adalah bulan ini.
*Urutan baca:* kata waktu, lalu `pemasukan`/`pengeluaran`, lalu kantong, lalu uang saku, lalu kategori.
*Kantong atau kategori?* Nama kantong menang atas nama kategori. Tulis `pemasukan` atau `pengeluaran` lebih dulu untuk memilih kategori.

Uang saku adalah uang yang tidak ada di kantong. Nilainya kumulatif sampai akhir laporan."""

MENU_INIT_ID = """*Panduan saldo awal*

Format: `init travel:2jt darurat:1jt`

`init` mengatur saldo awal setiap kantong. Kantong yang belum ada akan dibuat.
Saldo awal tidak dihitung sebagai pemasukan. Bot menerima `init` satu kali.

Setelah `init`, pakai `tabung` untuk menambah uang.

Contoh: `init travel:2jt`
Balasan: `Initial balances set: Travel: Rp 2.000.000`"""

MENU_RESET_ID = """*Panduan hapus*

`reset` atau `hapus` — hapus semua catatanmu.

Kantong tetap ada. Saldonya menjadi Rp 0 karena saldo berasal dari catatan.
Kamu bisa mengatur saldo lagi dengan `init`.
Tindakan ini tidak bisa dibatalkan."""

MENU_OWNER_LINK = "• `menu owner` — owner commands (invites and users)"
MENU_OWNER_LINK_ID = "• `bantuan pemilik` — perintah pemilik (undangan dan pengguna)"

MENU_CHOICES = "expense, income, pocket, save, withdraw, report, init, reset"
MENU_CHOICES_ID = "pengeluaran, pemasukan, kantong, tabung, ambil, laporan, init, hapus"

MENU_TOPICS: dict[str, tuple[str, str]] = {
    "expense":  (MENU_EXPENSE, MENU_EXPENSE_ID),
    "income":   (MENU_INCOME, MENU_INCOME_ID),
    "pocket":   (MENU_POCKET, MENU_POCKET_ID),
    "save":     (MENU_SAVE, MENU_SAVE_ID),
    "withdraw": (MENU_WITHDRAW, MENU_WITHDRAW_ID),
    "report":   (MENU_REPORT, MENU_REPORT_ID),
    "init":     (MENU_INIT, MENU_INIT_ID),
    "reset":    (MENU_RESET, MENU_RESET_ID),
}

MENU_TOPIC_ALIASES: dict[str, str] = {
    "expense": "expense", "pengeluaran": "expense", "keluar": "expense",
    "food": "expense", "makanan": "expense",
    "income": "income", "pemasukan": "income", "masuk": "income",
    "pocket": "pocket", "kantong": "pocket",
    "save": "save", "tabung": "save", "simpan": "save",
    "withdraw": "withdraw", "ambil": "withdraw", "tarik": "withdraw",
    "report": "report", "laporan": "report", "ringkasan": "report",
    "init": "init",
    "reset": "reset", "hapus": "reset",
    "owner": "owner", "pemilik": "owner",
}

# --- Menu: owner guide, English ---
ADMIN_HELP_TEXT = """*Owner commands:*
`invite budi 30d` — create an invite (30d, 1m, 1y, forever)
`revoke CODE` — revoke an invite
`codes` — list invites
`users` — list users
`disable +6281234567890` — disable a user
`enable +6281234567890` — enable a user
`remove +6281234567890` — preview a removal
`remove +6281234567890 confirm` — delete a user"""

# --- Menu: owner guide, Indonesian ---
ADMIN_HELP_TEXT_ID = """*Perintah pemilik:*
`invite budi 30d` — kode undangan (30d, 1m, 1y, forever)
`revoke KODE` — batalkan kode
`codes` — daftar kode
`users` — daftar pengguna
`disable +6281234567890` — nonaktifkan pengguna
`enable +6281234567890` — aktifkan pengguna
`remove +6281234567890` — pratinjau hapus
`remove +6281234567890 confirm` — hapus pengguna"""
