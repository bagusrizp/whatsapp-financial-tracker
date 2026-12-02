"""Transaction storage. The global WAMID check lives here until the ledger move."""
from supabase import Client


def message_seen(supabase: Client, wamid: str) -> bool:
    """Return True when a transaction already stores this WAMID.

    Global by design: it runs before the sender is known.
    """
    rows = (
        supabase.table("transactions")
        .select("id")
        .eq("wamid", wamid)
        .limit(1)
        .execute()
    )
    return bool(rows.data)
