"""Reply assembly shared by the command handlers."""
from app.ledger.store import Ledger
from app.parsing.amounts import format_rupiah
from app.texts import commands as t


def count_label(count: int, word: str) -> str:
    """Return '1 transaction' or '2 transactions'."""
    template = t.COUNT if count == 1 else t.COUNT_MANY
    return template.format(count=count, word=word)


def pocket_list(ledger: Ledger) -> str:
    """Return the caller's pocket names, or the make-one hint."""
    pockets = ledger.pockets()
    if not pockets:
        return t.NO_POCKETS
    return t.POCKETS.format(names=", ".join(p["name"] for p in pockets))


def pocket_balances(ledger: Ledger) -> str:
    """Return one balance line per pocket, or the make-one hint."""
    pockets = ledger.pockets()
    if not pockets:
        return t.NO_POCKETS
    lines = []
    for pocket in pockets:
        balance = ledger.pocket_balance(pocket["name"])
        lines.append(t.POCKET_BALANCE.format(
            name=pocket["name"].title(),
            balance=format_rupiah(balance),
        ))
    return "\n".join(lines)
