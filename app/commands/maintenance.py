"""Init and reset handlers."""
from app.commands.shared import count_label, pocket_list
from app.ledger.store import Ledger
from app.parsing.amounts import extract_amount, format_rupiah
from app.pockets.rules import MAX_POCKETS, NAME_RE
from app.texts import commands as t


async def handle_init(ledger: Ledger, wamid: str, text: str) -> str:
    """Seed initial savings balances. `init travel:2jt darurat:1jt`."""
    pairs = text.strip().split()
    if not pairs:
        return t.INIT_USAGE.format(pockets=pocket_list(ledger))

    if ledger.has_initial_balance():
        return t.INIT_ALREADY

    results: list[str] = []
    for pair in pairs:
        if ":" not in pair:
            return t.INIT_BAD_PAIR.format(pair=pair)

        pocket_raw, amount_raw = pair.split(":", 1)
        pocket, _ = ledger.match_pocket(pocket_raw)
        if pocket is None:
            name = pocket_raw.strip().lower()
            if not NAME_RE.fullmatch(name):
                return t.INIT_UNKNOWN_POCKET.format(
                    pocket=pocket_raw, pockets=pocket_list(ledger)
                )
            if len(ledger.pockets()) >= MAX_POCKETS:
                return t.POCKET_LIMIT
            ledger.create_pocket(name, [])
            pocket = name

        amount, _ = extract_amount(amount_raw)
        if amount is None:
            return t.INIT_BAD_AMOUNT.format(pair=pair)

        ledger.add_initial_balance(pocket, amount)
        results.append(t.INIT_RESULT.format(
            pocket=pocket.title(), amount=format_rupiah(amount)
        ))

    lines = "\n".join(t.INIT_LINE.format(result=result) for result in results)
    return t.INIT_SET.format(lines=lines)


async def handle_reset(ledger: Ledger, wamid: str, text: str) -> str:
    """Delete this caller's transactions. Keep the pockets."""
    count = ledger.reset()
    return t.RESET_DONE.format(count=count_label(count, "transaction"))
