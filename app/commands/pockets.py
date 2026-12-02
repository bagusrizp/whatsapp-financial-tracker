"""Pocket management handlers."""
from app.commands.shared import count_label, pocket_balances, pocket_list
from app.ledger.store import Ledger
from app.pockets.rules import MAX_POCKETS, NAME_RE
from app.parsing.amounts import format_rupiah
from app.texts import commands as t


async def handle_pocket(ledger: Ledger, wamid: str, text: str) -> str:
    """List, add, rename, or remove the caller's savings pockets."""
    parts = text.split(maxsplit=1)
    subcommand = parts[0].lower() if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    if subcommand in ("", "list"):
        return pocket_balances(ledger)
    if subcommand == "add":
        return _pocket_add(ledger, rest)
    if subcommand == "rename":
        return _pocket_rename(ledger, rest)
    if subcommand == "remove":
        return _pocket_remove(ledger, rest)
    return t.POCKET_USAGE


def _pocket_add(ledger: Ledger, rest: str) -> str:
    """Handle `pocket add <name> [alias, alias]`."""
    parts = rest.split(maxsplit=1)
    if not parts:
        return t.POCKET_USAGE

    name = parts[0].lower()
    if not NAME_RE.fullmatch(name):
        return t.POCKET_BAD_NAME

    aliases: list[str] = []
    if len(parts) > 1:
        for raw_alias in parts[1].split(","):
            alias = raw_alias.strip().lower()
            if not alias:
                continue
            if not NAME_RE.fullmatch(alias):
                return t.POCKET_BAD_ALIAS
            if alias not in aliases:
                aliases.append(alias)

    pockets = ledger.pockets()
    if any(pocket["name"] == name for pocket in pockets):
        return t.POCKET_EXISTS.format(name=name)
    if len(pockets) >= MAX_POCKETS:
        return t.POCKET_LIMIT

    taken: set[str] = set()
    for pocket in pockets:
        taken.add(pocket["name"].lower())
        for alias in pocket.get("aliases") or []:
            taken.add(str(alias).lower())
    if name in taken:
        return t.POCKET_NAME_TAKEN
    if any(alias in taken for alias in aliases):
        return t.POCKET_ALIAS_TAKEN

    ledger.create_pocket(name, aliases)
    reply = t.POCKET_ADDED.format(name=name)
    if aliases:
        reply += "\n" + t.POCKET_ALIASES.format(aliases=", ".join(aliases))
    return reply


def _pocket_rename(ledger: Ledger, rest: str) -> str:
    """Handle `pocket rename <old> <new>`."""
    parts = rest.split()
    if len(parts) != 2:
        return t.POCKET_RENAME_USAGE

    old_raw, new = parts[0], parts[1].lower()
    if not NAME_RE.fullmatch(new):
        return t.POCKET_BAD_NAME

    old, _ = ledger.match_pocket(old_raw)
    if old is None:
        return t.POCKET_NO_SUCH.format(
            name=old_raw, pockets=pocket_list(ledger)
        )
    if old == new:
        return t.POCKET_EXISTS.format(name=new)

    taken: set[str] = set()
    for pocket in ledger.pockets():
        if pocket["name"] == old:
            continue
        taken.add(pocket["name"].lower())
        for alias in pocket.get("aliases") or []:
            taken.add(str(alias).lower())
    if new in taken:
        return t.POCKET_RENAME_TAKEN

    count = ledger.rename_pocket(old, new)
    return t.POCKET_RENAMED.format(
        old=old, new=new, count=count_label(count, "Transaction")
    )


def _pocket_remove(ledger: Ledger, rest: str) -> str:
    """Handle `pocket remove <name>`. The balance must be zero."""
    parts = rest.split()
    if len(parts) != 1:
        return t.POCKET_REMOVE_USAGE

    pocket, _ = ledger.match_pocket(parts[0])
    if pocket is None:
        return t.POCKET_NO_SUCH.format(
            name=parts[0], pockets=pocket_list(ledger)
        )

    balance = ledger.pocket_balance(pocket)
    if balance != 0:
        return t.POCKET_HAS_BALANCE.format(balance=format_rupiah(balance))

    ledger.delete_pocket(pocket)
    return t.POCKET_REMOVED.format(pocket=pocket)
