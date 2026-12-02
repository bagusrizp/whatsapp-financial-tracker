"""Report handler and its precedence chain."""
from datetime import datetime

from app.commands.shared import count_label, pocket_list
from app.ledger.store import Ledger
from app.parsing.amounts import format_rupiah
from app.parsing.matching import match_expense_category, match_income_category
from app.parsing.time import WATZ, parse_time_filter
from app.taxonomy.categories import EXPENSE_ALIASES, INCOME_ALIASES
from app.texts import commands as t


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
                return t.REPORT_UNKNOWN_INCOME.format(text=text, sources=sources)
            total, count = ledger.category_summary(category, "income", start, end)
            if count == 0:
                return t.REPORT_NO_INCOME.format(category=category, label=label)
            return t.REPORT_CATEGORY.format(
                category=category.title(),
                label=label,
                total=format_rupiah(total),
                count=count_label(count, "transaction"),
            )
        summary = ledger.all_category_summary("income", start, end)
        total = sum(value[0] for value in summary.values())
        count = sum(value[1] for value in summary.values())
        return t.REPORT_INCOME_TOTAL.format(
            label=label,
            total=format_rupiah(total),
            count=count_label(count, "transaction"),
        )

    if scope == "expense":
        if text:
            category, _ = match_expense_category(text)
            if category is None:
                categories = ", ".join(EXPENSE_ALIASES.keys())
                return t.REPORT_UNKNOWN_EXPENSE.format(
                    text=text, categories=categories
                )
            total, count = ledger.category_summary(category, "expense", start, end)
            if count == 0:
                return t.REPORT_NO_EXPENSE.format(category=category, label=label)
            return t.REPORT_CATEGORY.format(
                category=category.title(),
                label=label,
                total=format_rupiah(total),
                count=count_label(count, "transaction"),
            )
        summary = ledger.all_category_summary("expense", start, end)
        total = sum(value[0] for value in summary.values())
        count = sum(value[1] for value in summary.values())
        return t.REPORT_EXPENSE_TOTAL.format(
            label=label,
            total=format_rupiah(total),
            count=count_label(count, "transaction"),
        )

    # 3. Savings pocket.
    pocket, _ = ledger.match_pocket(text)
    if pocket:
        balance = ledger.pocket_balance(pocket)
        return t.REPORT_POCKET.format(
            pocket=pocket.title(), balance=format_rupiah(balance)
        )

    # 4. Pocket money.
    if text.lower() in ("pocket", "saku"):
        pocket_money = ledger.pocket_money(end)
        return t.REPORT_POCKET_MONEY.format(money=format_rupiah(pocket_money))

    # 5. Expense category, then 6. Income category.
    category, _ = match_expense_category(text)
    if category:
        total, count = ledger.category_summary(category, "expense", start, end)
        if count == 0:
            return t.REPORT_NO_EXPENSE.format(category=category, label=label)
        return t.REPORT_CATEGORY.format(
            category=category.title(),
            label=label,
            total=format_rupiah(total),
            count=count_label(count, "transaction"),
        )

    category, _ = match_income_category(text)
    if category:
        total, count = ledger.category_summary(category, "income", start, end)
        if count == 0:
            return t.REPORT_NO_INCOME.format(category=category, label=label)
        return t.REPORT_CATEGORY.format(
            category=category.title(),
            label=label,
            total=format_rupiah(total),
            count=count_label(count, "transaction"),
        )

    if text and len(text.split()) == 1:
        return t.REPORT_NO_SUCH_POCKET.format(
            text=text, pockets=pocket_list(ledger)
        )

    # 7. Full report.
    snapshot = ledger.summary(start, end)
    lines = [t.REPORT_TITLE.format(label=label), ""]

    total_income = sum(value[0] for value in snapshot.income.values())
    lines.append(t.REPORT_INCOME_HEAD.format(total=format_rupiah(total_income)))
    for category in sorted(snapshot.income):
        total, count = snapshot.income[category]
        lines.append(t.REPORT_CATEGORY_LINE.format(
            category=category.title(),
            total=format_rupiah(total),
            count=count,
        ))

    lines.append("")

    total_expense = sum(value[0] for value in snapshot.expense.values())
    lines.append(t.REPORT_EXPENSE_HEAD.format(total=format_rupiah(total_expense)))
    for category in sorted(snapshot.expense):
        total, count = snapshot.expense[category]
        lines.append(t.REPORT_CATEGORY_LINE.format(
            category=category.title(),
            total=format_rupiah(total),
            count=count,
        ))

    lines.append("")

    if snapshot.pockets:
        for name, balance in snapshot.pockets.items():
            lines.append(t.POCKET_BALANCE.format(
                name=name.title(), balance=format_rupiah(balance)
            ))
    else:
        lines.append(t.REPORT_NO_POCKETS)

    lines.append(t.REPORT_POCKET_MONEY_LINE.format(
        money=format_rupiah(snapshot.pocket_money)
    ))

    return "\n".join(lines)
