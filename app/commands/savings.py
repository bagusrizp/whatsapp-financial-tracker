"""Save and withdraw handlers."""
from app.commands.shared import pocket_list
from app.ledger.store import Ledger
from app.parsing.amounts import extract_amount, format_rupiah
from app.texts import commands as t


async def handle_save(ledger: Ledger, wamid: str, text: str) -> str:
    """Allocate money to a savings pocket."""
    amount, text = extract_amount(text)
    if amount is None:
        return t.SAVE_NO_AMOUNT

    pocket, text = ledger.match_pocket(text)
    if pocket is None:
        return t.WHICH_POCKET.format(pockets=pocket_list(ledger))

    description = text.strip() or None
    ledger.add("savings_allocation", amount, pocket, wamid, description)

    balance = ledger.pocket_balance(pocket)
    return t.SAVED.format(
        amount=format_rupiah(amount),
        pocket=pocket.title(),
        balance=format_rupiah(balance),
    )


async def handle_withdraw(ledger: Ledger, wamid: str, text: str) -> str:
    """Withdraw from a savings pocket. `withdraw all` empties it."""
    raw = text.strip()
    words = raw.split()
    take_all = bool(words) and words[0].lower() in ("all", "semua")

    if take_all:
        rest = " ".join(words[1:])
        pocket, rest = ledger.match_pocket(rest)
        if pocket is None:
            return t.WHICH_POCKET.format(pockets=pocket_list(ledger))
        amount = ledger.pocket_balance(pocket)
        if amount <= 0:
            return t.POCKET_EMPTY
        description = rest.strip() or None
    else:
        amount, rest = extract_amount(raw)
        if amount is None:
            return t.WITHDRAW_NO_AMOUNT
        pocket, rest = ledger.match_pocket(rest)
        if pocket is None:
            return t.WHICH_POCKET.format(pockets=pocket_list(ledger))
        description = rest.strip() or None

    ledger.add("savings_withdrawal", amount, pocket, wamid, description)

    balance = ledger.pocket_balance(pocket)
    return t.WITHDREW.format(
        amount=format_rupiah(amount),
        pocket=pocket.title(),
        balance=format_rupiah(balance),
    )
