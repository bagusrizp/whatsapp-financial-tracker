"""
Command handlers and the per-message dispatcher.

Every normal handler receives a Ledger. It cannot query another user's rows.
Owner commands live in access.py.
"""
from datetime import datetime

from supabase import Client

import access
from app.db import users
from app.pockets.rules import MAX_POCKETS, NAME_RE
from app.taxonomy.categories import EXPENSE_ALIASES, INCOME_ALIASES
from app.texts.common import (
    ALREADY_REGISTERED_TEXT, REFUSAL_TEXT, UNKNOWN_COMMAND_TEXT,
)
from app.texts.menu import (
    ADMIN_HELP_TEXT, ADMIN_HELP_TEXT_ID, MENU_CHOICES, MENU_CHOICES_ID,
    MENU_INDEX, MENU_INDEX_ID, MENU_OWNER_LINK, MENU_OWNER_LINK_ID,
    MENU_TOPIC_ALIASES, MENU_TOPICS,
)
from app.parsing.amounts import extract_amount, format_rupiah
from app.parsing.matching import match_expense_category, match_income_category
from app.parsing.time import WATZ, parse_time_filter
from app.ledger.store import Ledger

POCKET_USAGE = (
    "Usage: `pocket add travel liburan, trip` / "
    "`pocket rename travel trip` / `pocket remove travel`"
)


def _count_label(count: int, word: str) -> str:
    """Return '1 transaction' or '2 transactions'."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _pocket_list(ledger: Ledger) -> str:
    """Return the caller's pocket names, or the make-one hint."""
    pockets = ledger.pockets()
    if not pockets:
        return "You have no pockets yet. Make one with: `pocket add travel`"
    return "Your pockets: " + ", ".join(p["name"] for p in pockets)


def _pocket_balances(ledger: Ledger) -> str:
    """Return one balance line per pocket, or the make-one hint."""
    pockets = ledger.pockets()
    if not pockets:
        return "You have no pockets yet. Make one with: `pocket add travel`"
    lines = []
    for pocket in pockets:
        balance = ledger.pocket_balance(pocket["name"])
        lines.append(f"*{pocket['name'].title()}:* Rp {format_rupiah(balance)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Individual command handlers
# ---------------------------------------------------------------------------

async def handle_expense(ledger: Ledger, wamid: str, text: str) -> str:
    """Log an expense: amount + category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `expense food 50000 lunch`"

    category, text = match_expense_category(text)
    if category is None:
        categories = ", ".join(EXPENSE_ALIASES.keys())
        return f"I don't recognize that category. Categories: {categories}"

    description = text.strip() or None
    ledger.add("expense", amount, category, wamid, description)

    suffix = f" — {description}" if description else ""
    return f"Logged: Rp {format_rupiah(amount)} → {category.title()}{suffix}"


async def handle_income(ledger: Ledger, wamid: str, text: str) -> str:
    """Log income: amount + source category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `income 10jt gaji`"

    category, text = match_income_category(text)
    if category is None:
        categories = ", ".join(INCOME_ALIASES.keys())
        return f"I don't recognize that income source. Sources: {categories}"

    description = text.strip() or None
    ledger.add("income", amount, category, wamid, description)

    suffix = f" — {description}" if description else ""
    return f"Logged: Rp {format_rupiah(amount)} → {category.title()}{suffix}"


async def handle_save(ledger: Ledger, wamid: str, text: str) -> str:
    """Allocate money to a savings pocket."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `save 3jt travel`"

    pocket, text = ledger.match_pocket(text)
    if pocket is None:
        return "Which savings pocket?\n" + _pocket_list(ledger)

    description = text.strip() or None
    ledger.add("savings_allocation", amount, pocket, wamid, description)

    balance = ledger.pocket_balance(pocket)
    return (
        f"Saved: Rp {format_rupiah(amount)} → {pocket.title()}"
        f" — balance now: Rp {format_rupiah(balance)}"
    )


async def handle_withdraw(ledger: Ledger, wamid: str, text: str) -> str:
    """Withdraw from a savings pocket. `withdraw all` empties it."""
    raw = text.strip()
    words = raw.split()
    take_all = bool(words) and words[0].lower() in ("all", "semua")

    if take_all:
        rest = " ".join(words[1:])
        pocket, rest = ledger.match_pocket(rest)
        if pocket is None:
            return "Which savings pocket?\n" + _pocket_list(ledger)
        amount = ledger.pocket_balance(pocket)
        if amount <= 0:
            return "That pocket is already empty."
        description = rest.strip() or None
    else:
        amount, rest = extract_amount(raw)
        if amount is None:
            return "I couldn't find an amount. Try: `withdraw 500rb travel urgent`"
        pocket, rest = ledger.match_pocket(rest)
        if pocket is None:
            return "Which savings pocket?\n" + _pocket_list(ledger)
        description = rest.strip() or None

    ledger.add("savings_withdrawal", amount, pocket, wamid, description)

    balance = ledger.pocket_balance(pocket)
    return (
        f"Withdrew: Rp {format_rupiah(amount)} ← {pocket.title()}"
        f" — balance now: Rp {format_rupiah(balance)}"
    )


async def handle_report(ledger: Ledger, wamid: str, text: str) -> str:
    """Show balances and summaries. Time, scope, pocket, category, full."""
    now = datetime.now(WATZ)
    window, text = parse_time_filter(text, now)
    text = text.strip()
    start, end, label = window.start, window.end, window.label

    # 2. Explicit kind word outranks a pocket.
    words = text.split()
    scope = None
    if words and words[0].lower() in ("income", "pemasukan", "masuk"):
        scope = "income"
        text = " ".join(words[1:]).strip()
    elif words and words[0].lower() in ("expense", "pengeluaran", "keluar"):
        scope = "expense"
        text = " ".join(words[1:]).strip()

    if scope == "income":
        if text:
            category, _ = match_income_category(text)
            if category is None:
                sources = ", ".join(INCOME_ALIASES.keys())
                return f"I don't know the income source '{text}'. Sources: {sources}"
            total, count = ledger.category_summary(category, "income", start, end)
            if count == 0:
                return f"No {category} income {label}."
            return (
                f"{category.title()} {label}: Rp {format_rupiah(total)} "
                f"({_count_label(count, 'transaction')})"
            )
        summary = ledger.all_category_summary("income", start, end)
        total = sum(value[0] for value in summary.values())
        count = sum(value[1] for value in summary.values())
        return (
            f"Income {label}: Rp {format_rupiah(total)} "
            f"({_count_label(count, 'transaction')})"
        )

    if scope == "expense":
        if text:
            category, _ = match_expense_category(text)
            if category is None:
                categories = ", ".join(EXPENSE_ALIASES.keys())
                return (
                    f"I don't know the expense category '{text}'. "
                    f"Categories: {categories}"
                )
            total, count = ledger.category_summary(category, "expense", start, end)
            if count == 0:
                return f"No {category} expenses {label}."
            return (
                f"{category.title()} {label}: Rp {format_rupiah(total)} "
                f"({_count_label(count, 'transaction')})"
            )
        summary = ledger.all_category_summary("expense", start, end)
        total = sum(value[0] for value in summary.values())
        count = sum(value[1] for value in summary.values())
        return (
            f"Expenses {label}: Rp {format_rupiah(total)} "
            f"({_count_label(count, 'transaction')})"
        )

    # 3. Savings pocket.
    pocket, _ = ledger.match_pocket(text)
    if pocket:
        balance = ledger.pocket_balance(pocket)
        return f"{pocket.title()} saving: Rp {format_rupiah(balance)}"

    # 4. Pocket money.
    if text.lower() in ("pocket", "saku"):
        pocket_money = ledger.pocket_money(end)
        return f"Pocket money: Rp {format_rupiah(pocket_money)}"

    # 5. Expense category, then 6. Income category.
    category, _ = match_expense_category(text)
    if category:
        total, count = ledger.category_summary(category, "expense", start, end)
        if count == 0:
            return f"No {category} expenses {label}."
        return (
            f"{category.title()} {label}: Rp {format_rupiah(total)} "
            f"({_count_label(count, 'transaction')})"
        )

    category, _ = match_income_category(text)
    if category:
        total, count = ledger.category_summary(category, "income", start, end)
        if count == 0:
            return f"No {category} income {label}."
        return (
            f"{category.title()} {label}: Rp {format_rupiah(total)} "
            f"({_count_label(count, 'transaction')})"
        )

    if text and len(text.split()) == 1:
        return f"You have no pocket called {text}.\n{_pocket_list(ledger)}"

    # 7. Full report.
    snapshot = ledger.summary(start, end)
    lines = [f"📊 *Report {label}*", ""]

    total_income = sum(value[0] for value in snapshot.income.values())
    lines.append(f"*Income:* Rp {format_rupiah(total_income)}")
    for category in sorted(snapshot.income):
        total, count = snapshot.income[category]
        lines.append(
            f"  {category.title()}: Rp {format_rupiah(total)} ({count})"
        )

    lines.append("")

    total_expense = sum(value[0] for value in snapshot.expense.values())
    lines.append(f"*Expenses:* Rp {format_rupiah(total_expense)}")
    for category in sorted(snapshot.expense):
        total, count = snapshot.expense[category]
        lines.append(
            f"  {category.title()}: Rp {format_rupiah(total)} ({count})"
        )

    lines.append("")

    if snapshot.pockets:
        for name, balance in snapshot.pockets.items():
            lines.append(f"*{name.title()}:* Rp {format_rupiah(balance)}")
    else:
        lines.append("No pockets yet. Make one with: `pocket add travel`")

    lines.append(f"*Pocket money:* Rp {format_rupiah(snapshot.pocket_money)}")

    return "\n".join(lines)


async def handle_init(ledger: Ledger, wamid: str, text: str) -> str:
    """Seed initial savings balances. `init travel:2jt darurat:1jt`."""
    pairs = text.strip().split()
    if not pairs:
        return "Usage: `init travel:2jt darurat:1jt`\n" + _pocket_list(ledger)

    if ledger.has_initial_balance():
        return "Pockets already initialized. Use `save` to add more."

    results: list[str] = []
    for pair in pairs:
        if ":" not in pair:
            return f"I don't understand '{pair}'. Use format: `travel:2jt`"

        pocket_raw, amount_raw = pair.split(":", 1)
        pocket, _ = ledger.match_pocket(pocket_raw)
        if pocket is None:
            name = pocket_raw.strip().lower()
            if not NAME_RE.fullmatch(name):
                return (
                    f"I don't know the pocket '{pocket_raw}'. "
                    f"{_pocket_list(ledger)}"
                )
            if len(ledger.pockets()) >= MAX_POCKETS:
                return "You have 20 pockets. Remove one first."
            ledger.create_pocket(name, [])
            pocket = name

        amount, _ = extract_amount(amount_raw)
        if amount is None:
            return f"I couldn't parse the amount in '{pair}'. Try: `travel:2jt`"

        ledger.add_initial_balance(pocket, amount)
        results.append(f"{pocket.title()}: Rp {format_rupiah(amount)}")

    return "Initial balances set:\n" + "\n".join(f"  • {result}" for result in results)


async def handle_pocket(ledger: Ledger, wamid: str, text: str) -> str:
    """List, add, rename, or remove the caller's savings pockets."""
    parts = text.split(maxsplit=1)
    subcommand = parts[0].lower() if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    if subcommand in ("", "list"):
        return _pocket_balances(ledger)
    if subcommand == "add":
        return _pocket_add(ledger, rest)
    if subcommand == "rename":
        return _pocket_rename(ledger, rest)
    if subcommand == "remove":
        return _pocket_remove(ledger, rest)
    return POCKET_USAGE


def _pocket_add(ledger: Ledger, rest: str) -> str:
    """Handle `pocket add <name> [alias, alias]`."""
    parts = rest.split(maxsplit=1)
    if not parts:
        return POCKET_USAGE

    name = parts[0].lower()
    if not NAME_RE.fullmatch(name):
        return "Pocket names use 1-20 lowercase letters, digits, or underscores."

    aliases: list[str] = []
    if len(parts) > 1:
        for raw_alias in parts[1].split(","):
            alias = raw_alias.strip().lower()
            if not alias:
                continue
            if not NAME_RE.fullmatch(alias):
                return "Aliases use one lowercase word, 1-20 characters."
            if alias not in aliases:
                aliases.append(alias)

    pockets = ledger.pockets()
    if any(pocket["name"] == name for pocket in pockets):
        return f"You already have a pocket called {name}."
    if len(pockets) >= MAX_POCKETS:
        return "You have 20 pockets. Remove one first."

    taken: set[str] = set()
    for pocket in pockets:
        taken.add(pocket["name"].lower())
        for alias in pocket.get("aliases") or []:
            taken.add(str(alias).lower())
    if name in taken:
        return "That name belongs to another pocket alias."
    if any(alias in taken for alias in aliases):
        return "That alias belongs to another pocket."

    ledger.create_pocket(name, aliases)
    reply = f"Pocket added: {name}"
    if aliases:
        reply += f"\nAliases: {', '.join(aliases)}"
    return reply


def _pocket_rename(ledger: Ledger, rest: str) -> str:
    """Handle `pocket rename <old> <new>`."""
    parts = rest.split()
    if len(parts) != 2:
        return "Usage: `pocket rename travel trip`"

    old_raw, new = parts[0], parts[1].lower()
    if not NAME_RE.fullmatch(new):
        return "Pocket names use 1-20 lowercase letters, digits, or underscores."

    old, _ = ledger.match_pocket(old_raw)
    if old is None:
        return f"You have no pocket called {old_raw}.\n{_pocket_list(ledger)}"
    if old == new:
        return f"You already have a pocket called {new}."

    taken: set[str] = set()
    for pocket in ledger.pockets():
        if pocket["name"] == old:
            continue
        taken.add(pocket["name"].lower())
        for alias in pocket.get("aliases") or []:
            taken.add(str(alias).lower())
    if new in taken:
        return f"That name belongs to another pocket or alias."

    count = ledger.rename_pocket(old, new)
    return f"Renamed {old} to {new}. {_count_label(count, 'Transaction')} updated."


def _pocket_remove(ledger: Ledger, rest: str) -> str:
    """Handle `pocket remove <name>`. The balance must be zero."""
    parts = rest.split()
    if len(parts) != 1:
        return "Usage: `pocket remove travel`"

    pocket, _ = ledger.match_pocket(parts[0])
    if pocket is None:
        return f"You have no pocket called {parts[0]}.\n{_pocket_list(ledger)}"

    balance = ledger.pocket_balance(pocket)
    if balance != 0:
        return (
            f"This pocket still holds Rp {format_rupiah(balance)}. "
            f"Withdraw it first, then remove the pocket."
        )

    ledger.delete_pocket(pocket)
    return f"Pocket removed: {pocket}."


async def handle_reset(ledger: Ledger, wamid: str, text: str) -> str:
    """Delete this caller's transactions. Keep the pockets."""
    count = ledger.reset()
    return (
        f"Deleted {_count_label(count, 'transaction')}. "
        f"Your pockets are still here."
    )


# ---------------------------------------------------------------------------
# Command dispatch table
# ---------------------------------------------------------------------------

COMMAND_MAP: dict[str, object] = {
    "expense":      handle_expense,
    "pengeluaran":  handle_expense,
    "keluar":       handle_expense,
    "income":       handle_income,
    "pemasukan":    handle_income,
    "masuk":        handle_income,
    "save":         handle_save,
    "tabung":       handle_save,
    "simpan":       handle_save,
    "withdraw":     handle_withdraw,
    "ambil":        handle_withdraw,
    "tarik":        handle_withdraw,
    "report":       handle_report,
    "laporan":      handle_report,
    "ringkasan":    handle_report,
    "pocket":       handle_pocket,
    "kantong":      handle_pocket,
    "menu":         None,
    "help":         None,
    "bantuan":      None,
    "init":         handle_init,
    "reset":        handle_reset,
    "hapus":        handle_reset,
}

_KNOWN_COMMANDS = (
    frozenset(COMMAND_MAP)
    | frozenset(access.ADMIN_COMMANDS)
    | access.JOIN_WORDS
)


def command_word(body: str) -> str:
    """Return a known command word, 'unknown', or '-' for an empty body.

    Safe to log: the result is a fixed word, never the message body.
    """
    text = body.strip()
    if not text:
        return "-"
    word = text.split(maxsplit=1)[0].lower()
    return word if word in _KNOWN_COMMANDS else "unknown"


def _menu_reply(rest: str, indonesian: bool, is_admin: bool) -> str:
    """Return the menu index or one guide. The owner guide is admin-only."""
    index = MENU_INDEX_ID if indonesian else MENU_INDEX
    if is_admin:
        link = MENU_OWNER_LINK_ID if indonesian else MENU_OWNER_LINK
        index = f"{index}\n\n{link}"

    words = rest.split(maxsplit=1)
    if not words:
        return index

    topic_raw = words[0].lower()
    topic = MENU_TOPIC_ALIASES.get(topic_raw)
    if topic is None:
        choices = MENU_CHOICES_ID if indonesian else MENU_CHOICES
        if indonesian:
            return f"Tidak ada panduan '{topic_raw}'.\nPilih: {choices}"
        return f"I have no guide called '{topic_raw}'.\nChoose: {choices}"

    if topic == "owner":
        if not is_admin:
            return UNKNOWN_COMMAND_TEXT
        return ADMIN_HELP_TEXT_ID if indonesian else ADMIN_HELP_TEXT

    english, bahasa = MENU_TOPICS[topic]
    return bahasa if indonesian else english


async def process_message(
    supabase: Client, whatsapp_number: str, wamid: str, body: str
) -> str | None:
    """Gate the sender, then dispatch the command. Return a reply or silence."""
    text = body.strip()
    parts = text.split(maxsplit=1)
    command = parts[0].lower() if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    user = users.find_user(supabase, whatsapp_number)

    if user is None:
        if command in access.JOIN_WORDS:
            return access.join(supabase, whatsapp_number, rest)
        return access.stranger_reply(supabase, whatsapp_number)

    if user.get("disabled_at"):
        print(f"[INFO] disabled write number={whatsapp_number}")
        return REFUSAL_TEXT

    if command in access.JOIN_WORDS:
        return ALREADY_REGISTERED_TEXT

    if command in access.ADMIN_COMMANDS:
        if user.get("role") != "admin":
            return UNKNOWN_COMMAND_TEXT
        return access.ADMIN_COMMANDS[command](supabase, user, wamid, rest)

    if command in ("menu", "help", "bantuan"):
        return _menu_reply(
            rest, command == "bantuan", user.get("role") == "admin"
        )

    if not text:
        return "Send a command. Type `menu` to see what I can do."

    handler = COMMAND_MAP.get(command)
    if handler is None:
        return UNKNOWN_COMMAND_TEXT

    ledger = Ledger(supabase, user["id"])
    return await handler(ledger, wamid, rest)
