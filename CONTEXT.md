# Context

## Glossary

- **Transaction**: A single financial record. Has a type, amount, category (or savings pocket), optional description, and timestamp. Everything in the system is a transaction — balances are computed, never stored.

- **Expense**: A transaction recording money spent (`type = expense`), categorized into one of the predefined expense categories.

- **Income**: A transaction recording money received (`type = income`), labeled with an income source category.

- **Savings allocation**: A transaction that moves money from income into a savings pocket (`type = savings_allocation`). Reduces available pocket money.

- **Savings withdrawal**: A transaction that takes money out of a savings pocket (`type = savings_withdrawal`). Increases available pocket money (used when pocket money runs out).

- **Category**: A predefined label for classifying an expense (e.g., food, transport, shopping) or income source (e.g., salary, freelance). Each category has a canonical English name and recognized aliases in both English and Bahasa.

- **Savings pocket**: A named, tracked balance (e.g., personal, marriage, joint). Its balance is computed as `SUM(savings_allocation) - SUM(savings_withdrawal)` for that pocket. Pockets are mutable between months.
- **Pocket money**: The net spendable balance. Computed as `SUM(income) - SUM(savings_allocation) - SUM(expenses) + SUM(savings_withdrawal)` across all time. Not scoped to a month — cumulative.
- **Month**: The accounting period. Transactions belong to the calendar month of their timestamp. No automatic transitions — reports filter by month on demand.
