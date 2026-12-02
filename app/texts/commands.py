"""Command replies.

Data only: named placeholders, no branches, no loops, no queries.
"""

# --- Expense and income ---
EXPENSE_NO_AMOUNT = "I couldn't find an amount. Try: `expense food 50000 lunch`"
EXPENSE_BAD_CATEGORY = "I don't recognize that category. Categories: {categories}"
INCOME_NO_AMOUNT = "I couldn't find an amount. Try: `income 10jt gaji`"
INCOME_BAD_SOURCE = "I don't recognize that income source. Sources: {sources}"
LOGGED = "Logged: Rp {amount} → {category}{suffix}"
LOGGED_SUFFIX = " — {description}"

# --- Save and withdraw ---
SAVE_NO_AMOUNT = "I couldn't find an amount. Try: `save 3jt travel`"
WITHDRAW_NO_AMOUNT = "I couldn't find an amount. Try: `withdraw 500rb travel urgent`"
WHICH_POCKET = "Which savings pocket?\n{pockets}"
POCKET_EMPTY = "That pocket is already empty."
SAVED = "Saved: Rp {amount} → {pocket} — balance now: Rp {balance}"
WITHDREW = "Withdrew: Rp {amount} ← {pocket} — balance now: Rp {balance}"

# --- Report ---
REPORT_UNKNOWN_INCOME = "I don't know the income source '{text}'. Sources: {sources}"
REPORT_UNKNOWN_EXPENSE = "I don't know the expense category '{text}'. Categories: {categories}"
REPORT_NO_INCOME = "No {category} income {label}."
REPORT_NO_EXPENSE = "No {category} expenses {label}."
REPORT_CATEGORY = "{category} {label}: Rp {total} ({count})"
REPORT_INCOME_TOTAL = "Income {label}: Rp {total} ({count})"
REPORT_EXPENSE_TOTAL = "Expenses {label}: Rp {total} ({count})"
REPORT_POCKET = "{pocket} saving: Rp {balance}"
REPORT_POCKET_MONEY = "Pocket money: Rp {money}"
REPORT_NO_SUCH_POCKET = "You have no pocket called {text}.\n{pockets}"
REPORT_TITLE = "📊 *Report {label}*"
REPORT_INCOME_HEAD = "*Income:* Rp {total}"
REPORT_EXPENSE_HEAD = "*Expenses:* Rp {total}"
REPORT_CATEGORY_LINE = "  {category}: Rp {total} ({count})"
REPORT_NO_POCKETS = "No pockets yet. Make one with: `pocket add travel`"
REPORT_POCKET_MONEY_LINE = "*Pocket money:* Rp {money}"

# --- Pockets ---
POCKET_USAGE = (
    "Usage: `pocket add travel liburan, trip` / "
    "`pocket rename travel trip` / `pocket remove travel`"
)
POCKET_BAD_NAME = "Pocket names use 1-20 lowercase letters, digits, or underscores."
POCKET_BAD_ALIAS = "Aliases use one lowercase word, 1-20 characters."
POCKET_EXISTS = "You already have a pocket called {name}."
POCKET_LIMIT = "You have 20 pockets. Remove one first."
POCKET_NAME_TAKEN = "That name belongs to another pocket alias."
POCKET_ALIAS_TAKEN = "That alias belongs to another pocket."
POCKET_ADDED = "Pocket added: {name}"
POCKET_ALIASES = "Aliases: {aliases}"
POCKET_RENAME_USAGE = "Usage: `pocket rename travel trip`"
POCKET_NO_SUCH = "You have no pocket called {name}.\n{pockets}"
POCKET_RENAME_TAKEN = "That name belongs to another pocket or alias."
POCKET_RENAMED = "Renamed {old} to {new}. {count} updated."
POCKET_REMOVE_USAGE = "Usage: `pocket remove travel`"
POCKET_HAS_BALANCE = (
    "This pocket still holds Rp {balance}. "
    "Withdraw it first, then remove the pocket."
)
POCKET_REMOVED = "Pocket removed: {pocket}."
NO_POCKETS = "You have no pockets yet. Make one with: `pocket add travel`"
POCKETS = "Your pockets: {names}"
POCKET_BALANCE = "*{name}:* Rp {balance}"

# --- Init and reset ---
INIT_USAGE = "Usage: `init travel:2jt darurat:1jt`\n{pockets}"
INIT_ALREADY = "Pockets already initialized. Use `save` to add more."
INIT_BAD_PAIR = "I don't understand '{pair}'. Use format: `travel:2jt`"
INIT_UNKNOWN_POCKET = "I don't know the pocket '{pocket}'. {pockets}"
INIT_BAD_AMOUNT = "I couldn't parse the amount in '{pair}'. Try: `travel:2jt`"
INIT_SET = "Initial balances set:\n{lines}"
INIT_LINE = "  • {result}"
INIT_RESULT = "{pocket}: Rp {amount}"
RESET_DONE = "Deleted {count}. Your pockets are still here."

# --- Shared formatting ---
COUNT = "{count} {word}"
COUNT_MANY = "{count} {word}s"
