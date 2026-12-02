"""
Owner-scoped ledger.

Every owner-scoped statement against the transactions and pockets tables
lives here. The one exception is message_seen, the global WAMID check, which
runs before the sender is known and carries no owner filter.
"""
from supabase import Client

from app.pockets import matching

from .models import Summary, parse_timestamp


class Ledger:
    """One user's transactions and savings pockets."""

    def __init__(self, supabase: Client, user_id: str) -> None:
        self._supabase = supabase
        self._user_id = user_id
        self._pockets: list[dict] | None = None

    # --- transactions -------------------------------------------------------

    def add(
        self,
        tx_type: str,
        amount: int,
        category: str,
        wamid: str,
        description: str | None = None,
    ) -> None:
        """Insert one transaction for this user."""
        self._supabase.table("transactions").insert({
            "user_id": self._user_id,
            "type": tx_type,
            "amount": amount,
            "category": category,
            "description": description,
            "wamid": wamid,
        }).execute()

    def add_initial_balance(self, pocket: str, amount: int) -> None:
        """Write one initial-balance transaction. It has no WAMID."""
        self._supabase.table("transactions").insert({
            "user_id": self._user_id,
            "type": "savings_allocation",
            "amount": amount,
            "category": pocket,
            "description": "[initial balance]",
        }).execute()

    def has_initial_balance(self) -> bool:
        """Return True when this user has any initial-balance row."""
        rows = (
            self._supabase.table("transactions")
            .select("id")
            .eq("user_id", self._user_id)
            .eq("description", "[initial balance]")
            .limit(1)
            .execute()
        )
        return bool(rows.data)

    def count_transactions(self) -> int:
        """Return the number of transactions this user owns."""
        rows = (
            self._supabase.table("transactions")
            .select("id", count="exact")
            .eq("user_id", self._user_id)
            .execute()
        )
        return rows.count if rows.count is not None else len(rows.data)

    def reset(self) -> int:
        """Delete every transaction of this user and return the count."""
        count = self.count_transactions()
        (
            self._supabase.table("transactions")
            .delete()
            .eq("user_id", self._user_id)
            .execute()
        )
        return count

    # --- balances and summaries --------------------------------------------

    def pocket_balance(self, pocket: str) -> int:
        """Compute the balance of one savings pocket for this user."""
        rows = (
            self._supabase.table("transactions")
            .select("type, amount")
            .eq("user_id", self._user_id)
            .eq("category", pocket)
            .in_("type", ["savings_allocation", "savings_withdrawal"])
            .execute()
        )
        balance = 0
        for row in rows.data:
            if row["type"] == "savings_allocation":
                balance += row["amount"]
            else:
                balance -= row["amount"]
        return int(balance)

    def pocket_money(self, end=None) -> int:
        """Compute cumulative pocket money as of `end` for this user.

        The balance is cumulative: leftover carries into later months.
        Initial-balance savings are historical and do not reduce pocket money.
        """
        query = (
            self._supabase.table("transactions")
            .select("type, amount, description")
            .eq("user_id", self._user_id)
        )
        if end:
            query = query.lt("created_at", end.isoformat())
        rows = query.execute()

        total = 0
        for row in rows.data:
            if row["description"] == "[initial balance]":
                continue
            tx_type, amount = row["type"], row["amount"]
            if tx_type == "income":
                total += amount
            elif tx_type in ("savings_allocation", "expense"):
                total -= amount
            elif tx_type == "savings_withdrawal":
                total += amount
        return int(total)

    def category_summary(
        self, category: str, tx_type: str, start=None, end=None
    ) -> tuple[int, int]:
        """Return (total, count) for one category and transaction type."""
        query = (
            self._supabase.table("transactions")
            .select("amount")
            .eq("user_id", self._user_id)
            .eq("category", category)
            .eq("type", tx_type)
        )
        if start:
            query = query.gte("created_at", start.isoformat())
        if end:
            query = query.lt("created_at", end.isoformat())
        rows = query.execute()
        total = sum(row["amount"] for row in rows.data)
        return int(total), len(rows.data)

    def all_category_summary(
        self, tx_type: str, start=None, end=None
    ) -> dict[str, tuple[int, int]]:
        """Return {category: (total, count)} for one transaction type."""
        query = (
            self._supabase.table("transactions")
            .select("category, amount")
            .eq("user_id", self._user_id)
            .eq("type", tx_type)
        )
        if start:
            query = query.gte("created_at", start.isoformat())
        if end:
            query = query.lt("created_at", end.isoformat())
        rows = query.execute()

        result: dict[str, tuple[int, int]] = {}
        for row in rows.data:
            category = row["category"]
            previous_total, previous_count = result.get(category, (0, 0))
            result[category] = (
                previous_total + row["amount"],
                previous_count + 1,
            )
        return result

    def summary(self, start=None, end=None) -> Summary:
        """Return one report snapshot in a single read.

        Category totals cover [start, end). Pocket balances cover all time.
        Pocket money is cumulative as of end. Pass both bounds or neither.
        """
        rows = (
            self._supabase.table("transactions")
            .select("type, amount, category, description, created_at")
            .eq("user_id", self._user_id)
            .execute()
        ).data

        income: dict[str, tuple[int, int]] = {}
        expense: dict[str, tuple[int, int]] = {}
        balances: dict[str, int] = {}
        pocket_money = 0

        for row in rows:
            tx_type = row["type"]
            amount = int(row["amount"])
            category = row["category"]

            if tx_type in ("savings_allocation", "savings_withdrawal"):
                delta = amount if tx_type == "savings_allocation" else -amount
                balances[category] = balances.get(category, 0) + delta

            created = None if end is None else parse_timestamp(row["created_at"])
            in_window = created is None or (
                (start is None or created >= start) and created < end
            )

            if in_window and tx_type in ("income", "expense"):
                bucket = income if tx_type == "income" else expense
                total, count = bucket.get(category, (0, 0))
                bucket[category] = (total + amount, count + 1)

            if (created is None or created < end) and (
                row["description"] != "[initial balance]"
            ):
                if tx_type == "income":
                    pocket_money += amount
                elif tx_type in ("savings_allocation", "expense"):
                    pocket_money -= amount
                elif tx_type == "savings_withdrawal":
                    pocket_money += amount

        pockets = {
            pocket["name"]: balances.get(pocket["name"], 0)
            for pocket in self.pockets()
        }
        return Summary(income, expense, pockets, pocket_money)

    # --- pockets ------------------------------------------------------------

    def pockets(self) -> list[dict]:
        """Return this user's pockets, loaded once per message."""
        if self._pockets is None:
            rows = (
                self._supabase.table("pockets")
                .select("id, name, aliases, created_at")
                .eq("user_id", self._user_id)
                .order("created_at")
                .execute()
            )
            self._pockets = rows.data
        return self._pockets

    def create_pocket(self, name: str, aliases: list[str]) -> None:
        """Insert one pocket for this user."""
        self._supabase.table("pockets").insert({
            "user_id": self._user_id,
            "name": name,
            "aliases": aliases,
        }).execute()
        self._pockets = None

    def rename_pocket(self, old: str, new: str) -> int:
        """Rename a pocket and rewrite this user's savings rows.

        Returns the number of savings transactions that changed.
        """
        rows = (
            self._supabase.table("transactions")
            .select("id", count="exact")
            .eq("user_id", self._user_id)
            .eq("category", old)
            .in_("type", ["savings_allocation", "savings_withdrawal"])
            .execute()
        )
        count = rows.count if rows.count is not None else len(rows.data)

        (
            self._supabase.table("pockets")
            .update({"name": new})
            .eq("user_id", self._user_id)
            .eq("name", old)
            .execute()
        )
        (
            self._supabase.table("transactions")
            .update({"category": new})
            .eq("user_id", self._user_id)
            .eq("category", old)
            .in_("type", ["savings_allocation", "savings_withdrawal"])
            .execute()
        )
        self._pockets = None
        return count

    def delete_pocket(self, name: str) -> int:
        """Delete one pocket row. Transactions stay."""
        rows = (
            self._supabase.table("pockets")
            .delete()
            .eq("user_id", self._user_id)
            .eq("name", name)
            .execute()
        )
        self._pockets = None
        return len(rows.data) if rows.data else 0

    def delete_all_pockets(self) -> int:
        """Delete every pocket row for this user and return the count."""
        rows = (
            self._supabase.table("pockets")
            .select("id", count="exact")
            .eq("user_id", self._user_id)
            .execute()
        )
        count = rows.count if rows.count is not None else len(rows.data)
        (
            self._supabase.table("pockets")
            .delete()
            .eq("user_id", self._user_id)
            .execute()
        )
        self._pockets = None
        return count

    def match_pocket(self, text: str) -> tuple[str | None, str]:
        """Match one of this user's pocket names or aliases."""
        return matching.match_pocket(self.pockets(), text)


# --- global dedupe -------------------------------------------------------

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
