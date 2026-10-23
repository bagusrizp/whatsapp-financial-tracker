"""
Supabase client factory and identity lookups.

The users table and the global WAMID dedupe live here. Transaction queries
live in ledger.py.
"""
import os

from supabase import create_client, Client


def get_supabase() -> Client:
    """Create a Supabase client from environment variables."""
    return create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))


def find_user(supabase: Client, whatsapp_number: str) -> dict | None:
    """Return the user row for a digits-only WhatsApp number, or None."""
    rows = (
        supabase.table("users")
        .select("*")
        .eq("whatsapp_number", whatsapp_number)
        .limit(1)
        .execute()
    )
    return rows.data[0] if rows.data else None


def create_user(
    supabase: Client, whatsapp_number: str, display_name: str | None
) -> dict:
    """Insert a new user and return the row."""
    rows = (
        supabase.table("users")
        .insert({
            "whatsapp_number": whatsapp_number,
            "display_name": display_name,
        })
        .select("*")
        .execute()
    )
    return rows.data[0]


def list_users(supabase: Client) -> list[dict]:
    """Return every user, oldest first."""
    rows = (
        supabase.table("users")
        .select(
            "id, whatsapp_number, display_name, role, created_at, "
            "disabled_at, disabled_reason"
        )
        .order("created_at")
        .execute()
    )
    return rows.data


def disabled_users_before(supabase: Client, cutoff_iso: str) -> list[dict]:
    """Return users whose disable flag is older than the cutoff."""
    rows = (
        supabase.table("users")
        .select(
            "id, whatsapp_number, display_name, role, created_at, "
            "disabled_at, disabled_reason"
        )
        .lt("disabled_at", cutoff_iso)
        .execute()
    )
    return rows.data


def update_user(supabase: Client, user_id: str, values: dict) -> None:
    """Update one user row."""
    supabase.table("users").update(values).eq("id", user_id).execute()


def delete_user(supabase: Client, user_id: str) -> None:
    """Delete one user row. Callers delete child rows first."""
    supabase.table("users").delete().eq("id", user_id).execute()


def message_seen(supabase: Client, wamid: str) -> bool:
    """Return True when a transaction already stores this WAMID."""
    rows = (
        supabase.table("transactions")
        .select("id")
        .eq("wamid", wamid)
        .limit(1)
        .execute()
    )
    return bool(rows.data)
