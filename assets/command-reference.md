# Command Reference — WhatsApp Financial Bot

## Discovery

| Trigger | Response |
|---|---|
| First message ever | "Halo! I'm your finance tracker. Here's what I can do: [command list]" |
| `menu` / `help` / `bantuan` | Full command list |
| Unrecognized message | "Not sure what you mean. Type `menu` to see what I can do." |

## Parser design

Commands are **prefix-keyword dispatched**: the first word determines the action. After that, parsing is **order-agnostic** — the bot spots the amount (number or shorthand), matches category/pocket aliases, and treats everything else as description.

Amount shorthand:
- `50rb` / `50k` → 50000
- `1.5jt` / `1.5m` → 1500000
- `50000` / `50000.00` → raw number

## Commands

### Expense

Log money spent.

```
expense <anything that contains an amount + category>
pengeluaran <...>
keluar <...>
```

| What you type | What happens |
|---|---|
| `expense 50000 food lunch at hawker` | $50,000 → Food · "lunch at hawker" |
| `pengeluaran 50rb makan siang` | $50,000 → Food · "siang" |
| `expense food 50rb nasi padang` | $50,000 → Food · "nasi padang" |
| `expense 30rb grab ke kantor` | $30,000 → Transport · "grab ke kantor" |
| `keluar 25rb belanja online shopee` | $25,000 → Shopping · "online shopee" |

Bot replies: `"Logged: Rp 50.000 → Food — lunch at hawker"`

---

### Income

Log money received.

```
income <amount> <source> [note]
pemasukan <...>
masuk <...>
```

| What you type | What happens |
|---|---|
| `income 10jt gaji bulan ini` | $10,000,000 → Salary · "bulan ini" |
| `pemasukan 5jt freelance proyek` | $5,000,000 → Freelance · "proyek" |
| `masuk 500rb hadiah ultah` | $500,000 → Gift · "ultah" |

Bot replies: `"Logged: Rp 10.000.000 → Salary — bulan ini"`

---

### Save

Allocate income to a savings pocket.

```
save <amount> <pocket> [note]
tabung <...>
simpan <...>
```

| What you type | What happens |
|---|---|
| `save 3jt personal` | $3,000,000 → Personal pocket |
| `tabung 2jt nikah` | $2,000,000 → Marriage pocket |
| `simpan 1jt bersama` | $1,000,000 → Joint pocket |

Bot replies: `"Saved: Rp 3.000.000 → Personal — balance now: Rp 8.200.000"`

---

### Withdraw

Pull money from a savings pocket (when pocket money runs out).

```
withdraw <amount> <pocket> [reason]
ambil <...>
tarik <...>
```

| What you type | What happens |
|---|---|
| `withdraw 500rb personal urgent` | $500,000 ← Personal · "urgent" |
| `ambil 300rb bersama beli barang` | $300,000 ← Joint · "beli barang" |

Bot replies: `"Withdrew: Rp 500.000 ← Personal — balance now: Rp 7.700.000"`

---

### Report

View balances and spending summaries.

```
report [scope] [time]
laporan [scope] [time]
ringkasan [scope] [time]
```

**No scope, default month** — shows everything:
```
report        → Categories + income for this month; pocket money = available balance (leftover carries forward)
laporan       → (same in Bahasa)
```

**Category scope** — narrows to one expense category:
```
report food              → "Food this month: Rp 1.200.000 (8 transactions)"
laporan transport        → "Transport this month: Rp 300.000 (5 transactions)"
```

**Savings pocket scope**:
```
report personal          → "Personal saving: Rp 8.200.000"
```

**Pocket money**:
```
report pocket            → "Pocket money left: Rp 800.000"
laporan saku             → (same in Bahasa)
```
Pocket money is a running balance: cumulative as of the report end.
Leftover from earlier months carries forward into the current month.

**Time filters** — combine with scope:
```
report food this week    → "Food this week: Rp 350.000"
report last month        → Full report for previous month
report food juli         → "Food (July): Rp 1.100.000"
laporan juli             → Full report for July
report food july 2026    → Explicit year
report all               → All-time totals
```

Time keywords: `this week`, `this month`, `last week`, `last month`, month names (`januari`–`desember`, `jan`–`dec`), `all`

## Error responses

| Problem | Bot reply |
|---|---|
| No amount found | "I couldn't find an amount. Try: `expense food 50000 lunch`" |
| Unknown category | "I don't recognize 'xxx'. Categories: food, transport, shopping, utilities, entertainment, health, education, gift, other" |
| Unknown pocket | "I don't know that pocket. Your pockets: personal, marriage, joint" |
| Unknown command | "Not sure what you mean. Type `menu` to see what I can do." |
| Missing pocket (save/withdraw) | "Which savings pocket? Your pockets: personal, marriage, joint" |
