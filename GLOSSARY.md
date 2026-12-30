# Financial chatbot

This glossary defines the domain terms for the product in `PRODUCT.md`.

## Language

### Access

**User**:
An approved WhatsApp number in Meta's digits-only format with its own private ledger.
_Avoid_: account, member, customer

**Owner**:
The User whose data a row belongs to. Every owner-scoped read and write filters by the owner. A ledger port is opened for one owner.
_Avoid_: account, member, tenant

**Admin**:
The role that manages invite codes and users without seeing other users' balances. A non-admin gets an unknown-command reply.
_Avoid_: superuser, root, moderator, owner role

**Invite code**:
A labeled, single-use code with optional expiry (30 days, 1 month, 1 year, or forever) that is shown once at creation, stored as a hash, consumed on join, and gives one failure reply if invalid.
_Avoid_: token, passcode, referral

**Disabled user**:
A user whose data stays for two months while they receive a dedicated refusal line on every message until `enable` clears the timer or the daily purge erases non-admins.
_Avoid_: banned, suspended, blocked

**Stranger**:
An unknown WhatsApp number that is not an approved User.
_Avoid_: guest, outsider, anonymous

**Sender state**:
The record for one WhatsApp number: failed joins, the active block, and the last refusal time.
_Avoid_: gate state, throttle record, banner

**Source ID**:
The WhatsApp message id used once as an idempotency key. The adapter supplies it. A duplicate source id is silently skipped for a transaction write. No domain rule reads it.
_Avoid_: wamid, message id, dedupe key

**Refusal line**:
One line sent to a stranger for the first message, or to a disabled user on every message.
_Avoid_: banner, refusal text

**Refusal cap**:
At most 20 stranger refusal lines in 24 hours across all numbers. Disabled-user refusals do not count.
_Avoid_: banner cap, rate limit

**Purge**:
A daily scheduled job that skips admins and erases all data (transactions, pockets, invites, and refusal records) for non-admin users disabled for two months.

### Money

**Ledger**:
All transactions and savings pockets owned by one user, isolated from all other users.
_Avoid_: book, account book

**Transaction**:
One user-owned financial record (kind, amount, category or pocket, optional description, occurred time, and origin) from which all balances are calculated.
_Avoid_: record, entry, item

**Initial balance**:
Money a user declares already inside a savings pocket at setup. It raises the pocket balance and never counts as pocket money.
_Avoid_: starting amount, seed money, opening balance

**Expense**:
A transaction that records money spent under one predefined expense category.
_Avoid_: spend, outflow, debit, cost

**Income**:
A transaction that records money received under one predefined income source category.
_Avoid_: earning, inflow, credit

**Savings allocation**:
A transaction that moves money from income into a savings pocket.
_Avoid_: deposit, top-up, transfer

**Savings withdrawal**:
A transaction that moves money out of a savings pocket.
_Avoid_: payout, draw

**Pocket money**:
A user's cumulative net spendable balance across all time: income minus allocations and expenses, plus withdrawals.
_Avoid_: balance, available balance, cash on hand

### Classification and time

**Category**:
A predefined expense type or income source with one canonical English name and English/Bahasa aliases.
_Avoid_: tag, label, type

**Savings pocket**:
A user-defined balance (0 to 20 per user) with custom aliases, calculated as its allocations minus its withdrawals.
_Avoid_: bucket, envelope, fund, wallet, goal

**Month**:
The calendar month of a transaction's timestamp, used for on-demand report filtering without automatic transitions.
_Avoid_: period, cycle

**Report window**:
The half-open time span a report reads, from its start to its end.
_Avoid_: range, period, date filter

**Alias**:
A user word that resolves to one Category or Savings pocket.
_Avoid_: synonym, keyword
