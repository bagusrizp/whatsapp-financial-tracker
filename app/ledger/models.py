"""Report snapshot types and timestamp parsing."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Summary:
    """One report snapshot: category totals, pocket balances, pocket money."""

    income: dict[str, tuple[int, int]]
    expense: dict[str, tuple[int, int]]
    pockets: dict[str, int]
    pocket_money: int


def parse_timestamp(value) -> datetime:
    """Parse a Supabase timestamp into an aware datetime."""
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
