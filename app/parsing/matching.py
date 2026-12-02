"""Category alias matching, exact then prefix."""
from app.taxonomy.categories import EXPENSE_MAP, INCOME_MAP


def match_alias(text: str, alias_map: dict[str, str]) -> tuple[str | None, str]:
    """Find the first word in text that matches an alias (exact or prefix).
    Returns (canonical_name, text_with_word_removed)."""
    words = text.split()
    for index, word in enumerate(words):
        lowered = word.lower().rstrip(",.!?")
        if lowered in alias_map:
            rest = " ".join(words[:index] + words[index + 1:])
            return alias_map[lowered], rest
        # prefix match: "makan" ↔ "makanan"
        for alias, canonical in alias_map.items():
            if alias.startswith(lowered) or lowered.startswith(alias):
                rest = " ".join(words[:index] + words[index + 1:])
                return canonical, rest
    return None, text


def match_expense_category(text: str) -> tuple[str | None, str]:
    """Match an expense category alias in text."""
    return match_alias(text, EXPENSE_MAP)


def match_income_category(text: str) -> tuple[str | None, str]:
    """Match an income source alias in text."""
    return match_alias(text, INCOME_MAP)
