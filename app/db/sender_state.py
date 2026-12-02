"""Data access for the sender_state table.

Failure counts, windows, block duration, and the banner cap stay in access.
"""
from supabase import Client


def get(supabase: Client, number: str) -> dict | None:
    """Return the sender_state row for a number, or None."""
    rows = (
        supabase.table("sender_state")
        .select("*")
        .eq("whatsapp_number", number)
        .limit(1)
        .execute()
    )
    return rows.data[0] if rows.data else None


def insert(supabase: Client, values: dict) -> None:
    """Insert one sender_state row."""
    supabase.table("sender_state").insert(values).execute()


def update(supabase: Client, number: str, values: dict) -> None:
    """Update one sender_state row by number."""
    (
        supabase.table("sender_state")
        .update(values)
        .eq("whatsapp_number", number)
        .execute()
    )


def count_banner_since(supabase: Client, since_iso: str) -> int:
    """Count rows whose banner was sent at or after the ISO time."""
    rows = (
        supabase.table("sender_state")
        .select("whatsapp_number", count="exact")
        .gte("banner_sent_at", since_iso)
        .execute()
    )
    return rows.count if rows.count is not None else len(rows.data)


def delete(supabase: Client, number: str) -> None:
    """Delete the sender_state row for a number."""
    (
        supabase.table("sender_state")
        .delete()
        .eq("whatsapp_number", number)
        .execute()
    )
