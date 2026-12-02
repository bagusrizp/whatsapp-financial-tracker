"""Owner removal command and the single deletion coordinator."""
from supabase import Client

from app.db import invites, sender_state, users
from app.ledger.store import Ledger
from app.texts import access as t

from .support import _plural
from .users import _admin_count, _find_by_number


def _invite_ids(supabase: Client, user_id: str) -> list[str]:
    """Return every invite id this user created or used."""
    created = invites.list_created(supabase, user_id)
    used = invites.list_used(supabase, user_id)
    return sorted(set(created) | set(used))


def _preview_counts(supabase: Client, user: dict) -> tuple[int, int, int]:
    """Return (transactions, pockets, invites) for a removal preview."""
    ledger = Ledger(supabase, user["id"])
    return (
        ledger.count_transactions(),
        len(ledger.pockets()),
        len(_invite_ids(supabase, user["id"])),
    )


def _erase_user(supabase: Client, user: dict) -> tuple[int, int, int]:
    """Delete a user and every child row. Return the deleted counts."""
    ledger = Ledger(supabase, user["id"])
    transactions = ledger.reset()
    pockets = ledger.delete_all_pockets()

    invite_ids = _invite_ids(supabase, user["id"])
    if invite_ids:
        invites.delete_many(supabase, invite_ids)

    sender_state.delete(supabase, user["whatsapp_number"])
    users.delete_user(supabase, user["id"])
    return transactions, pockets, len(invite_ids)


def remove_cmd(supabase: Client, user: dict, wamid: str, text: str) -> str:
    """Preview or perform a hard delete. The second word must be confirm."""
    parts = text.split()
    if not parts or len(parts) > 2:
        return t.REMOVE_USAGE

    confirm = len(parts) == 2 and parts[1].lower() == "confirm"
    if len(parts) == 2 and not confirm:
        return t.REMOVE_USAGE

    target, error = _find_by_number(supabase, parts[0])
    if error:
        return error
    assert target is not None

    if target["role"] == "admin" and _admin_count(supabase) == 1:
        return t.REMOVE_ADMIN

    if confirm:
        transactions, pockets, invite_count = _erase_user(supabase, target)
        return t.REMOVED.format(
            number=target["whatsapp_number"],
            transactions=_plural(transactions, "transaction"),
            pockets=_plural(pockets, "pocket"),
            invites=_plural(invite_count, "invite"),
        )

    transactions, pockets, invite_count = _preview_counts(supabase, target)
    return t.REMOVE_PREVIEW.format(
        number=target["whatsapp_number"],
        transactions=_plural(transactions, "transaction"),
        pockets=_plural(pockets, "pocket"),
        invites=_plural(invite_count, "invite"),
    )
