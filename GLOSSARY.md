# Financial chatbot

Invite-only multi-user WhatsApp cashflow tracker. Each approved WhatsApp number
is one person with one private ledger.

## Language

### Access

**User**:
An approved WhatsApp number with its own private ledger. The number is kept in
Meta's digits-only form.
_Avoid_: account, member, customer

**Admin**:
The one user who holds the admin role — the owner. Creates and revokes invite
codes, lists users, disables and enables users, and removes users. Never sees
another user's balances; a normal user who types an admin word receives the
unknown-command reply.
_Avoid_: superuser, root, moderator

**Invite code**:
A single-use code that grants access. It has a label and an optional expiry
(30 days, one month, one year, or forever). The plain code is shown once, in
the reply that creates it; only a hash is kept. A successful join creates the
user and consumes the code. Unknown, used, revoked, and expired codes receive
the same failure reply.
_Avoid_: token, passcode, referral

**Disabled user**:
A user who keeps their data but receives the same refusal line as a stranger.
The two-month clock starts when the flag is set; enable clears it. The daily
purge erases a disabled non-admin user after two months. Not the same thing as
a stranger blocked after repeated failed joins.
_Avoid_: banned, suspended, blocked

**Purge**:
The daily scheduled call that erases disabled non-admin users whose two-month
clock has run. It skips every admin. A removed user loses every trace:
transactions, pockets, invites they created or used, and their refusal record.

### Money

**Ledger**:
The whole set of transactions one user owns, together with the savings pockets
that user defines. Ledgers are isolated; no query reads across users.
_Avoid_: book, account book

**Transaction**:
One financial record owned by one user: a type, an amount, a category or
savings pocket, an optional description, and a timestamp. Everything
financial is a transaction; balances are computed from transactions, never
stored.
_Avoid_: record, entry, item

**Expense**:
A transaction recording money spent, classified into one predefined expense
category.
_Avoid_: spend, outflow, debit, cost

**Income**:
A transaction recording money received, labelled with an income source
category.
_Avoid_: earning, inflow, credit

**Savings allocation**:
A transaction that moves money from income into a savings pocket.
_Avoid_: deposit, top-up, transfer

**Savings withdrawal**:
A transaction that takes money out of a savings pocket.
_Avoid_: payout, draw

**Pocket money**:
One user's net spendable balance: income, minus savings allocations, minus
expenses, plus savings withdrawals, across all time. Cumulative — never
scoped to a month.
_Avoid_: balance, available balance, cash on hand

### Classification and time

**Category**:
A predefined label for one expense type (food, transport, shopping) or income
source (salary, freelance). Each category has one canonical English name and
recognised aliases in English and Bahasa.
_Avoid_: tag, label, type

**Savings pocket**:
A named, tracked balance a user defines for themselves, with aliases they
choose. Its name is the category on its savings transactions, and its balance
is the allocations minus the withdrawals for that pocket. Pockets are mutable
between months; a user may hold zero, and the cap is 20.
_Avoid_: bucket, envelope, fund, wallet, goal

**Month**:
The accounting period. A transaction belongs to the calendar month of its
timestamp. No automatic transitions; a report filters by month on demand.
_Avoid_: period, cycle
