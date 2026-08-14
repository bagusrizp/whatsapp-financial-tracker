"""
Command handlers: each WhatsApp command maps to one async handler function.
All handlers receive (supabase, user_id, wamid, remaining_text) and return a reply string.
"""
from datetime import datetime

from supabase import Client

from config import (
    WATZ, EXPENSE_ALIASES, INCOME_ALIASES, POCKET_ALIASES, HELP_TEXT,
)
from parser import (
    extract_amount, match_expense_category, match_income_category, match_pocket,
    format_rupiah, parse_time_filter, time_label,
)
from db import pocket_balance, pocket_money, category_summary, all_category_summary


# ---------------------------------------------------------------------------
# Individual command handlers
# ---------------------------------------------------------------------------

async def handle_expense(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Log an expense: amount + category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `expense food 50000 lunch`"

    category, text = match_expense_category(text)
    if category is None:
        cats = ", ".join(EXPENSE_ALIASES.keys())
        return f"I don't recognize that category. Categories: {cats}"

    description = text.strip() or None

    supabase.table("transactions").insert({
        "type": "expense",
        "amount": amount,
        "category": category,
        "description": description,
        "wamid": wamid,
    }).execute()

    desc = f" — {description}" if description else ""
    return f"Logged: Rp {format_rupiah(amount)} → {category.title()}{desc}"


async def handle_income(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Log income: amount + source category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `income 10jt gaji`"

    category, text = match_income_category(text)
    if category is None:
        cats = ", ".join(INCOME_ALIASES.keys())
        return f"I don't recognize that income source. Sources: {cats}"

    description = text.strip() or None

    supabase.table("transactions").insert({
        "type": "income",
        "amount": amount,
        "category": category,
        "description": description,
        "wamid": wamid,
    }).execute()

    desc = f" — {description}" if description else ""
    return f"Logged: Rp {format_rupiah(amount)} → {category.title()}{desc}"


async def handle_save(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Allocate money to a savings pocket."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `save 3jt personal`"

    pocket, text = match_pocket(text)
    if pocket is None:
        pockets = ", ".join(POCKET_ALIASES.keys())
        return f"Which savings pocket? Your pockets: {pockets}"

    description = text.strip() or None

    supabase.table("transactions").insert({
        "type": "savings_allocation",
        "amount": amount,
        "category": pocket,
        "description": description,
        "wamid": wamid,
    }).execute()

    bal = pocket_balance(supabase, pocket)
    return (
        f"Saved: Rp {format_rupiah(amount)} → {pocket.title()}"
        f" — balance now: Rp {format_rupiah(bal)}"
    )


async def handle_withdraw(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Withdraw money from a savings pocket."""
    amount, text = extract_amount(text)
    if amount is None:
        return "I couldn't find an amount. Try: `withdraw 500rb personal urgent`"

    pocket, text = match_pocket(text)
    if pocket is None:
        pockets = ", ".join(POCKET_ALIASES.keys())
        return f"Which savings pocket? Your pockets: {pockets}"

    description = text.strip() or None

    supabase.table("transactions").insert({
        "type": "savings_withdrawal",
        "amount": amount,
        "category": pocket,
        "description": description,
        "wamid": wamid,
    }).execute()

    bal = pocket_balance(supabase, pocket)
    return (
        f"Withdrew: Rp {format_rupiah(amount)} ← {pocket.title()}"
        f" — balance now: Rp {format_rupiah(bal)}"
    )


async def handle_report(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Show balances and spending summaries, with optional scope and time filter."""
    now = datetime.now(WATZ)
    start, end, text = parse_time_filter(text, now)
    text = text.strip()

    # Savings pocket scope
    pocket, _ = match_pocket(text)
    if pocket:
        bal = pocket_balance(supabase, pocket)
        return f"{pocket.title()} saving: Rp {format_rupiah(bal)}"

    # Pocket money scope
    if text.lower() in ("pocket", "saku"):
        pm = pocket_money(supabase, start, end)
        return f"Pocket money: Rp {format_rupiah(pm)}"

    # Single category scope (expense)
    cat, _ = match_expense_category(text)
    if cat:
        total, count = category_summary(supabase, cat, start, end)
        if count == 0:
            return f"No {cat} expenses {time_label(start, end)}."
        return (
            f"{cat.title()} {time_label(start, end)}: "
            f"Rp {format_rupiah(total)} ({count} transactions)"
        )

    # Single category scope (income)
    cat, _ = match_income_category(text)
    if cat:
        total, count = category_summary(supabase, cat, start, end)
        if count == 0:
            return f"No {cat} income {time_label(start, end)}."
        return (
            f"{cat.title()} {time_label(start, end)}: "
            f"Rp {format_rupiah(total)} ({count} transactions)"
        )

    # Full summary
    label = time_label(start, end)
    lines = [f"📊 *Report {label}*", ""]

    income_cats = all_category_summary(supabase, "income", start, end)
    total_income = sum(v[0] for v in income_cats.values())
    lines.append(f"*Income:* Rp {format_rupiah(total_income)}")
    for cat in sorted(income_cats):
        t, c = income_cats[cat]
        lines.append(f"  {cat.title()}: Rp {format_rupiah(t)} ({c})")

    lines.append("")

    expense_cats = all_category_summary(supabase, "expense", start, end)
    total_expense = sum(v[0] for v in expense_cats.values())
    lines.append(f"*Expenses:* Rp {format_rupiah(total_expense)}")
    for cat in sorted(expense_cats):
        t, c = expense_cats[cat]
        lines.append(f"  {cat.title()}: Rp {format_rupiah(t)} ({c})")

    lines.append("")

    for pocket_name in POCKET_ALIASES:
        bal = pocket_balance(supabase, pocket_name)
        lines.append(f"*{pocket_name.title()}:* Rp {format_rupiah(bal)}")

    pm = pocket_money(supabase, start, end)
    lines.append(f"*Pocket money:* Rp {format_rupiah(pm)}")

    return "\n".join(lines)


async def handle_init(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Seed initial savings balances.  Usage: `init personal:5jt marriage:3jt`."""
    pairs = text.strip().split()
    if not pairs:
        pockets = ", ".join(f"{p}" for p in POCKET_ALIASES)
        return (
            f"Usage: `init personal:5jt marriage:3jt joint:2jt`\n"
            f"Your pockets: {pockets}"
        )

    # Prevent double-initialization
    existing = (
        supabase.table("transactions")
        .select("id", count="exact")
        .eq("type", "savings_allocation")
        .eq("description", "[initial balance]")
        .execute()
    )
    if existing.count and existing.count > 0:
        return "Pockets already initialized. Use `save` to add more."

    results: list[str] = []
    for pair in pairs:
        if ":" not in pair:
            return f"I don't understand '{pair}'. Use format: `personal:5jt`"

        pocket_raw, amount_raw = pair.split(":", 1)
        pocket, _ = match_pocket(pocket_raw)
        if pocket is None:
            pockets = ", ".join(POCKET_ALIASES.keys())
            return f"I don't know the pocket '{pocket_raw}'. Your pockets: {pockets}"

        amount, _ = extract_amount(amount_raw)
        if amount is None:
            return f"I couldn't parse the amount in '{pair}'. Try: `personal:5jt`"

        supabase.table("transactions").insert({
            "type": "savings_allocation",
            "amount": amount,
            "category": pocket,
            "description": "[initial balance]",
        }).execute()

        results.append(f"{pocket.title()}: Rp {format_rupiah(amount)}")

    return "Initial balances set:\n" + "\n".join(f"  • {r}" for r in results)

async def handle_reset(supabase: Client, user_id: str, wamid: str, text: str) -> str:
    """Delete all transactions.  Used to wipe test data and start fresh."""
    supabase.table("transactions").delete().neq(
        "id", "00000000-0000-0000-0000-000000000000"
    ).execute()
    return "All records deleted. You are starting fresh."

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
    "menu":         None,   # special-cased in process_message
    "help":         None,
    "bantuan":      None,
    "init":         handle_init,
    "reset":        handle_reset,
    "hapus":        handle_reset,
}

async def process_message(supabase: Client, user_id: str, wamid: str, body: str) -> str:
    """Parse the first word as a command, then dispatch to the matching handler.
    Returns the reply text to send back to the user."""
    text = body.strip()
    if not text:
        return "Send a command. Type `menu` to see what I can do."

    parts = text.split(maxsplit=1)
    cmd_key = parts[0].lower()
    rest = parts[1] if len(parts) > 1 else ""

    if cmd_key in ("menu", "help", "bantuan"):
        return HELP_TEXT

    handler = COMMAND_MAP.get(cmd_key)
    if handler is None:
        return "Not sure what you mean. Type `menu` to see what I can do."

    return await handler(supabase, user_id, wamid, rest)
