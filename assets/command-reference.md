# Command Reference — WhatsApp Financial Bot

## Discovery

| Trigger | Response |
|---|---|
| Unknown number, any message | `You need an invite code. Send: join <CODE>` once, then silence |
| Unknown number, `join <CODE> [name]` | Welcome line, then the help text |
| `join` with an unknown, used, revoked, or expired code | `That code is not valid.` |
| Registered number, `join` | `You are already registered.` |
| `menu` / `help` | English menu index. An Admin also sees the `menu owner` line. |
| `bantuan` | Indonesian menu index. An Admin also sees the `bantuan pemilik` line. |
| `menu <topic>` / `help <topic>` | One English guide. The topic word can be English or Bahasa. |
| `bantuan <topic>` | One Indonesian guide. The topic word can be English or Bahasa. |
| Unrecognized message | `Not sure what you mean. Type \`menu\` to see what I can do.` |

A normal user who types an owner command receives the unknown-command text. The owner surface stays hidden.

## Menu

The menu goes top down. The first message is a list of guides. The second message is one guide.

Topics: `expense`, `income`, `pocket`, `save`, `withdraw`, `report`, `init`, `reset`, and `owner`.
Each topic accepts its command twins: `pengeluaran`/`keluar`, `pemasukan`/`masuk`, `kantong`, `tabung`/`simpan`, `ambil`/`tarik`, `laporan`/`ringkasan`, `hapus`, and `pemilik`.
`menu food` or `menu makanan` also opens the expense guide.

The command word sets the language. `menu expense` answers in English. `bantuan pengeluaran` answers in Bahasa Indonesia.

| What you type | What happens |
|---|---|
| `menu` | The 8 guides, one line each |
| `menu expense` | The expense format, all 9 categories, the aliases, and the category differences |
| `menu income` | The income format, all 5 sources, and the source differences |
| `menu pocket` | Pocket commands, name rules, and the pocket-versus-category difference |
| `menu save` | `save` format and the pocket prerequisite |
| `menu withdraw` | `withdraw` format and `withdraw all` |
| `menu report` | Report scopes, time words, and the read order |
| `menu init` | Opening balances, one time per user |
| `menu reset` | What is deleted and what stays |
| `menu owner` | The owner commands. Admin only; a normal user gets the unknown-command text |
| `menu food` | `I have no guide called 'food'.` then the valid topic words |

`join` welcomes the new user with `MENU_INDEX`, not the full command list.

## Parser design

Commands are **prefix-keyword dispatched**: the first word determines the action. After that, parsing is **order-agnostic** — the bot finds the amount, matches category or pocket aliases, and treats everything else as the description.

Amount shorthand:
- `50rb` / `50k` → 50000
- `1.5jt` / `1.5m` → 1500000
- `5.000` / `5.000.000` → 5000 / 5000000 (dot groups of three are thousands)
- `50000` / `50000.00` → raw number

Savings pockets are per-user data. Each user defines their own names and aliases. The owner's migrated pockets are `personal`, `marriage`, and `joint`; a new user starts with zero pockets.

## Access

### Join

Redeem a single-use invite code.

```
join <CODE> [name]
gabung <CODE> [name]
daftar <CODE> [name]
```

| What you type | What happens |
|---|---|
| `join ABCDE12345 Budi` | Creates the user with display name `Budi`, consumes the code, and shows the help text |
| `join ABCDE12345` | Creates the user; later listings show the last five digits |
| `join` with no code | The stranger refusal line |
| `join BADCODE` | `That code is not valid.` |

The code is 10 characters. Input ignores spaces and hyphens. The table stores only the hash.

The gate limits attempts by number:
- 5 failed `join` attempts inside one hour set a 24-hour block.
- A blocked number receives nothing, even for a correct code.
- A stranger who does not type `join` gets one refusal line, then silence.
- At most 20 refusal lines go out in 24 hours across all strangers.

---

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
| `expense 50000 food lunch at hawker` | Rp 50.000 → Food · "lunch at hawker" |
| `pengeluaran 50rb makan siang` | Rp 50.000 → Food · "siang" |
| `expense food 50rb nasi padang` | Rp 50.000 → Food · "nasi padang" |
| `expense 30rb grab ke kantor` | Rp 30.000 → Transport · "grab ke kantor" |
| `keluar 25rb belanja online shopee` | Rp 25.000 → Shopping · "online shopee" |

Reply: `Logged: Rp 50.000 → Food — lunch at hawker`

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
| `income 10jt gaji bulan ini` | Rp 10.000.000 → Salary · "bulan ini" |
| `pemasukan 5jt freelance proyek` | Rp 5.000.000 → Freelance · "proyek" |
| `masuk 500rb hadiah ultah` | Rp 500.000 → Gift · "ultah" |

Reply: `Logged: Rp 10.000.000 → Salary — bulan ini`

---

### Pockets

Each user defines their own savings pockets. A user may hold zero pockets. The cap is 20.

```
pocket
kantong
pocket add <name> [alias, alias]
kantong add <name> [alias, alias]
pocket rename <old> <new>
kantong rename <old> <new>
pocket remove <name>
kantong remove <name>
```

| What you type | What happens |
|---|---|
| `pocket` | One balance line per pocket, or the make-one hint |
| `pocket add travel liburan, trip` | Creates `travel` with aliases `liburan` and `trip` |
| `pocket rename travel trip` | Renames the pocket and rewrites its savings transactions |
| `pocket remove travel` | Removes the pocket when its balance is zero |

Names use `^[a-z0-9_]{1,20}$`. Aliases are one lowercase word. An alias cannot belong to another pocket.

Replies:
- `Pocket added: travel`
- `Renamed travel to trip. 12 Transactions updated.`
- `Pocket removed: travel.`
- `You have 20 pockets. Remove one first.`
- `This pocket still holds Rp 2.000.000. Withdraw it first, then remove the pocket.`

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
| `save 3jt travel` | Rp 3.000.000 → Travel pocket |
| `tabung 2jt liburan` | Rp 2.000.000 → Travel pocket through its alias |
| `simpan 1jt trip` | Rp 1.000.000 → Travel pocket through its alias |

Reply: `Saved: Rp 3.000.000 → Travel — balance now: Rp 8.200.000`

---

### Withdraw

Pull money from a savings pocket.

```
withdraw <amount> <pocket> [reason]
ambil <...>
tarik <...>
withdraw all <pocket>
ambil all <pocket>
```

| What you type | What happens |
|---|---|
| `withdraw 500rb travel urgent` | Rp 500.000 ← Travel · "urgent" |
| `ambil 300rb trip beli barang` | Rp 300.000 ← Travel through its alias |
| `withdraw all travel` | Empties the pocket in one command |

Reply: `Withdrew: Rp 500.000 ← Travel — balance now: Rp 7.700.000`
At zero: `That pocket is already empty.`

---

### Init

Set initial savings balances. A missing pocket is created first.

```
init <pocket>:<amount> ...
```

| What you type | What happens |
|---|---|
| `init travel:5jt` | Creates `travel` if needed and writes its initial balance |
| `init personal:5jt marriage:3jt` | Writes two initial balances |

The command runs once per user. A second `init` replies: `Pockets already initialized. Use \`save\` to add more.`

---

### Report

View balances and summaries.

```
report [time] [income|expense] [category] [time]
laporan ...
ringkasan ...
```

The report tests the message in this fixed order:

1. Remove the time words.
2. The scope word — `income` / `pemasukan` / `masuk`, or `expense` / `pengeluaran` / `keluar`.
3. The savings pocket.
4. Pocket money — `pocket` / `saku`.
5. The expense category.
6. The income category.
7. The full report.

An explicit scope word outranks a pocket. `report income gift` answers about the income source `gift` even when a pocket is named `gift`. Without a scope word, the pocket wins. `report gift` answers the pocket `gift` if it exists, then the expense category.

**Full report, default month**:
```
report        → Income and expense totals, every pocket balance, pocket money
laporan       → Same in Bahasa
```

**Category scope**:
```
report food              → "Food (October 2026): Rp 1.200.000 (8 transactions)"
laporan transport        → Same in Bahasa
report income gift       → "Gift (October 2026): Rp 100.000 (1 transaction)"
report expense gift      → The expense total only
report income            → The whole income total for the window
report expense           → The whole expense total for the window
```

**Savings pocket scope**:
```
report travel            → "Travel saving: Rp 8.200.000"
report <unknown name>    → "You have no pocket called travel." then the pocket list
```

**Pocket money**:
```
report pocket            → "Pocket money: Rp 800.000"
laporan saku             → Same in Bahasa
```

Pocket money is a running balance: cumulative as of the report end. Leftover from earlier months carries forward into the current month. Negative balances are real.

**Time filters** — combine with scope:
```
report food this week    → "Food (this week): Rp 350.000"
report last month        → Full report for the previous month
report food juli         → "Food (July 2026): Rp 1.100.000"
laporan juli             → Full report for July
report food july 2026    → Explicit year
report all               → All-time totals
```

Time keywords: `this week`, `this month`, `last week`, `last month`, month names (`januari`–`desember`, `january`–`december`, `jan`–`dec`), `all`.

---

### Reset

Delete the caller's transactions. Pockets stay.

```
reset
hapus
```

Reply: `Deleted 42 transactions. Your pockets are still here.`

---

## Owner commands

Owner words are English only. A user must be an Admin. Number input uses `+E.164`; the bot stores digits only.

| Command | Reply |
|---|---|
| `invite <label> [30d\|1m\|1y\|forever]` | The plain code, the label, the end date, and `Single use.` |
| `revoke <CODE>` | `Code revoked.` or `That code is already used.` |
| `codes` | One line per invite: label, status, end date. No plain codes. |
| `users` | One line per user: display name, number, state. No balances. |
| `disable <+E164>` | Names the deletion date two months ahead |
| `enable <+E164>` | `+6281234567890 is enabled again.` |
| `remove <+E164>` | Counts and asks for `confirm` |
| `remove <+E164> confirm` | Deletes the user and child rows |

`invite` defaults to 30 days. `1m` is one calendar month. `1y` is twelve calendar months. `forever` and `selamanya` mean no expiry.

`remove` cannot take a Bahasa twin, because `hapus` already belongs to `reset`.

The only Admin cannot be disabled or removed. The daily purge skips every Admin.

## Error responses

| Problem | Bot reply |
|---|---|
| No amount found | "I couldn't find an amount. Try: `expense food 50000 lunch`" |
| Unknown expense category | "I don't recognize that category. Categories: food, transport, shopping, utilities, entertainment, health, education, gift, other" |
| Unknown income source | "I don't recognize that income source. Sources: salary, freelance, gift, refund, other" |
| Unknown pocket (save/withdraw) | "Which savings pocket?" then the caller's pockets or the make-one hint |
| Unknown pocket (report) | "You have no pocket called travel." then the caller's pockets |
| Unknown scope for a kind | "I don't know the income source 'food'. Sources: …" |
| Unknown command | "Not sure what you mean. Type `menu` to see what I can do." |
| Unknown number | "You need an invite code. Send: join <CODE>" once, then silence |
| Bad invite code | "That code is not valid." |
| Already registered | "You are already registered." |
| Disabled user | The same refusal line as a stranger |
| Pocket name out of range | "Pocket names use 1-20 lowercase letters, digits, or underscores." |
| Alias conflict | "That alias belongs to another pocket." |
| Pocket not empty | "This pocket still holds Rp 2.000.000. Withdraw it first, then remove the pocket." |
| Pocket cap | "You have 20 pockets. Remove one first." |
| Owner account | "That is the owner account. It cannot be disabled." or "That is the owner account. It cannot be removed." |
