"""Data access for the invites table.

Expiry, status, single-use policy, and reply text stay with the access layer.
"""
from supabase import Client


def find_by_hash(supabase: Client, code_hash: str) -> dict | None:
    """Return the invite row with this code hash, or None."""
    rows = (
        supabase.table("invites")
        .select("*")
        .eq("code_hash", code_hash)
        .limit(1)
        .execute()
    )
    return rows.data[0] if rows.data else None


def create(
    supabase: Client,
    code_hash: str,
    label: str,
    created_by: str,
    expires_at: str | None,
) -> dict:
    """Insert one invite. A duplicate hash raises 23505 to the caller."""
    rows = (
        supabase.table("invites")
        .insert({
            "code_hash": code_hash,
            "label": label,
            "created_by": created_by,
            "expires_at": expires_at,
        })
        .select("*")
        .execute()
    )
    return rows.data[0]


def consume(supabase: Client, invite_id: str, user_id: str, used_at: str) -> int:
    """Mark an unused, unrevoked invite as used. Return the affected count."""
    rows = (
        supabase.table("invites")
        .update({"used_by": user_id, "used_at": used_at})
        .eq("id", invite_id)
        .is_("used_by", "null")
        .is_("revoked_at", "null")
        .select("id")
        .execute()
    )
    return len(rows.data)


def revoke(supabase: Client, invite_id: str, revoked_at: str) -> int:
    """Revoke an unused, unrevoked invite. Return the affected count."""
    rows = (
        supabase.table("invites")
        .update({"revoked_at": revoked_at})
        .eq("id", invite_id)
        .is_("used_by", "null")
        .is_("revoked_at", "null")
        .select("id")
        .execute()
    )
    return len(rows.data)


def list_all(supabase: Client) -> list[dict]:
    """Return every invite, newest first, without the code hash."""
    rows = (
        supabase.table("invites")
        .select("label, expires_at, used_by, revoked_at")
        .order("created_at", desc=True)
        .execute()
    )
    return rows.data


def list_created(supabase: Client, user_id: str) -> list[str]:
    """Return the ids of invites this user created."""
    rows = (
        supabase.table("invites")
        .select("id")
        .eq("created_by", user_id)
        .execute()
    )
    return [row["id"] for row in rows.data]


def list_used(supabase: Client, user_id: str) -> list[str]:
    """Return the ids of invites this user redeemed."""
    rows = (
        supabase.table("invites")
        .select("id")
        .eq("used_by", user_id)
        .execute()
    )
    return [row["id"] for row in rows.data]


def delete_many(supabase: Client, invite_ids: list[str]) -> None:
    """Delete the given invite ids."""
    supabase.table("invites").delete().in_("id", invite_ids).execute()
