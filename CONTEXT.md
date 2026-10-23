# Context

## Glossary

- **User**: An approved WhatsApp number with its own ledger. The number is stored in Meta's digits-only form (for example `6281234567890`). One user holds the `admin` role: the owner.

- **Admin**: The user whose `role` is `admin`. The Admin creates and revokes invite codes, lists users, disables and enables users, and removes users. The Admin never sees another user's balances. A normal user who types an Admin word receives the unknown-command reply.

- **Ledger**: The whole set of transactions owned by one user, together with the savings pockets that user defines. Ledgers are isolated; no query reads across users.

- **Transaction**: A single financial record, owned by one user. Has a type, amount, category (or savings pocket), optional description, and timestamp. Everything in the system is a transaction — balances are computed, never stored.

- **Expense**: A transaction recording money spent (`type = expense`), categorized into one of the predefined expense categories.

- **Income**: A transaction recording money received (`type = income`), labeled with an income source category.

- **Savings allocation**: A transaction that moves money from income into a savings pocket (`type = savings_allocation`). Reduces available pocket money.

- **Savings withdrawal**: A transaction that takes money out of a savings pocket (`type = savings_withdrawal`). Increases available pocket money (used when pocket money runs out).

- **Category**: A predefined label for classifying an expense (e.g., food, transport, shopping) or income source (e.g., salary, freelance). Each category has a canonical English name and recognized aliases in both English and Bahasa.

- **Savings pocket**: A named, tracked balance that one user defines for themselves, with aliases they choose. Its name is the category value on its savings transactions. Its balance is computed as `SUM(savings_allocation) - SUM(savings_withdrawal)` for that pocket. Pockets are mutable between months. A user may hold zero pockets. The cap is 20.

- **Pocket money**: The net spendable balance of one user. Computed as `SUM(income) - SUM(savings_allocation) - SUM(expenses) + SUM(savings_withdrawal)` across all time. Not scoped to a month — cumulative.

- **Month**: The accounting period. Transactions belong to the calendar month of their timestamp. No automatic transitions — reports filter by month on demand.

- **Invite code**: A single-use code that grants access. It has a label, an optional expiry (30 days, one month, one year, or forever), and a SHA-256 hash stored in the database. The plain code appears once, in the reply that created it. A successful `join` creates the User and consumes the code. Unknown, used, revoked, and expired codes receive the same failure reply.

- **Disabled user**: A user with `disabled_at` and `disabled_reason` set. The user keeps their data but receives the same refusal line as a stranger. The two-month clock starts when the flag is set. `enable` clears the flag. The daily purge erases a disabled non-admin user after two months.

- **Purge**: The daily Cloud Scheduler call to `POST /tasks/purge`. It erases disabled non-admin users whose clock has run. It skips every Admin row. A removed user loses transactions, pockets, invites they created or used, their sender state, and their User row.
