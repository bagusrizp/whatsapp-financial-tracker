"""Pure pocket matching. The caller supplies the pocket rows."""
from __future__ import annotations


def match_pocket(
    pockets: list[dict], text: str
) -> tuple[str | None, str]:
    """Match one pocket name or alias in text.

    An exact phrase wins first. Then the longest prefix wins.
    Returns (canonical_name, text_with_match_removed).
    """
    if not pockets:
        return None, text

    alias_to_name: dict[str, str] = {}
    for pocket in pockets:
        alias_to_name[pocket["name"].lower()] = pocket["name"]
        for alias in pocket.get("aliases") or []:
            alias_to_name[str(alias).lower()] = pocket["name"]

    words = text.split()
    if not words:
        return None, text
    lowered = [word.lower().rstrip(",.!?") for word in words]

    best: tuple[str, int, int, int] | None = None

    # Exact phrase match. Longest phrase wins.
    for alias, name in alias_to_name.items():
        alias_words = alias.split()
        for index in range(len(lowered) - len(alias_words) + 1):
            if lowered[index:index + len(alias_words)] == alias_words:
                if best is None or len(alias_words) > best[3]:
                    best = (name, index, index + len(alias_words), len(alias_words))

    # Prefix match on the first alias word. Longest prefix wins.
    if best is None:
        for index, word in enumerate(lowered):
            if not word:
                continue
            for alias, name in alias_to_name.items():
                first = alias.split()[0]
                if first.startswith(word) or word.startswith(first):
                    if best is None or len(first) > best[3]:
                        best = (name, index, index + 1, len(first))

    if best is None:
        return None, text

    name, start, end, _ = best
    return name, " ".join(words[:start] + words[end:])
