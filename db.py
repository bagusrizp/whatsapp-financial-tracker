"""
Supabase database operations: client factory, balance queries, summaries.
"""
import os
from supabase import create_client, Client


def get_supabase() -> Client:
    """Create a Supabase client from environment variables."""
    return create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))


def pocket_balance(supabase: Client, pocket: str) -> int:
    """Compute the current balance of one savings pocket."""
    rows = (
        supabase.table("transactions")
        .select("type, amount")
        .eq("category", pocket)
        .in_("type", ["savings_allocation", "savings_withdrawal"])
        .execute()
    )
    bal = 0
    for r in rows.data:
        if r["type"] == "savings_allocation":
            bal += r["amount"]
        else:
            bal -= r["amount"]
    return bal


def pocket_money(supabase: Client, start=None, end=None) -> int:
    """Compute pocket money: income − savings_alloc − expenses + savings_withdrawals.
    Initial-balance savings are historical and do not reduce pocket money."""
    q = supabase.table("transactions").select("type, amount, description")
    if start:
        q = q.gte("created_at", start.isoformat())
    if end:
        q = q.lt("created_at", end.isoformat())
    rows = q.execute()

    total = 0
    for r in rows.data:
        t, a = r["type"], r["amount"]
        if r["description"] == "[initial balance]":
            continue
        if t == "income":
            total += a
        elif t in ("savings_allocation", "expense"):
            total -= a
        elif t == "savings_withdrawal":
            total += a
    return total


def category_summary(
    supabase: Client, category: str, start=None, end=None
) -> tuple[int, int]:
    """Return (total_amount, transaction_count) for one category."""
    q = supabase.table("transactions").select("amount").eq("category", category)
    if start:
        q = q.gte("created_at", start.isoformat())
    if end:
        q = q.lt("created_at", end.isoformat())
    rows = q.execute()
    total = sum(r["amount"] for r in rows.data)
    return total, len(rows.data)


def all_category_summary(
    supabase: Client, tx_type: str, start=None, end=None
) -> dict[str, tuple[int, int]]:
    """Return {category: (total, count)} for all categories of a given type."""
    q = (
        supabase.table("transactions")
        .select("category, amount")
        .eq("type", tx_type)
    )
    if start:
        q = q.gte("created_at", start.isoformat())
    if end:
        q = q.lt("created_at", end.isoformat())
    rows = q.execute()

    result: dict[str, tuple[int, int]] = {}
    for r in rows.data:
        cat = r["category"]
        prev_total, prev_count = result.get(cat, (0, 0))
        result[cat] = (prev_total + r["amount"], prev_count + 1)
    return result
