"""Invite code generation, normalization, and expiry."""
import hashlib
import secrets
from datetime import datetime, timedelta

from .support import _add_months, _now

CODE_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH = 10


def _normalize_code(raw: str) -> str:
    """Uppercase a code and remove spaces and hyphens."""
    return raw.upper().replace(" ", "").replace("-", "")


def _hash_code(code: str) -> str:
    """Return the SHA-256 hash stored in invites.code_hash."""
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _generate_code() -> str:
    """Return a 10-character Crockford-base32 code."""
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def _expiry(life: str) -> datetime | None:
    """Return the expiry for 30d, 1m, 1y, or forever. Raise on bad input."""
    now = _now()
    if life == "30d":
        return now + timedelta(days=30)
    if life == "1m":
        return _add_months(now, 1)
    if life == "1y":
        return _add_months(now, 12)
    if life in ("forever", "selamanya"):
        return None
    raise ValueError("bad life")
