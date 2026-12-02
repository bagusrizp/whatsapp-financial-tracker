"""Expense and income handlers."""
from app.ledger.store import Ledger
from app.parsing.amounts import extract_amount, format_rupiah
from app.parsing.matching import match_expense_category, match_income_category
from app.taxonomy.categories import EXPENSE_ALIASES, INCOME_ALIASES
from app.texts import commands as t


async def handle_expense(ledger: Ledger, wamid: str, text: str) -> str:
    """Log an expense: amount + category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return t.EXPENSE_NO_AMOUNT

    category, text = match_expense_category(text)
    if category is None:
        categories = ", ".join(EXPENSE_ALIASES.keys())
        return t.EXPENSE_BAD_CATEGORY.format(categories=categories)

    description = text.strip() or None
    ledger.add("expense", amount, category, wamid, description)

    suffix = t.LOGGED_SUFFIX.format(description=description) if description else ""
    return t.LOGGED.format(
        amount=format_rupiah(amount),
        category=category.title(),
        suffix=suffix,
    )


async def handle_income(ledger: Ledger, wamid: str, text: str) -> str:
    """Log income: amount + source category + optional description."""
    amount, text = extract_amount(text)
    if amount is None:
        return t.INCOME_NO_AMOUNT

    category, text = match_income_category(text)
    if category is None:
        categories = ", ".join(INCOME_ALIASES.keys())
        return t.INCOME_BAD_SOURCE.format(sources=categories)

    description = text.strip() or None
    ledger.add("income", amount, category, wamid, description)

    suffix = t.LOGGED_SUFFIX.format(description=description) if description else ""
    return t.LOGGED.format(
        amount=format_rupiah(amount),
        category=category.title(),
        suffix=suffix,
    )
