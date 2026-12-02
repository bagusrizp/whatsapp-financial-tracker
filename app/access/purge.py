"""Daily purge of disabled users."""
from supabase import Client

from app.db import users

from .remove import _erase_user
from .support import PURGE_AGE_MONTHS, _add_months, _now


def purge(supabase: Client) -> list[str]:
    """Erase every disabled non-admin user older than two months."""
    cutoff = _add_months(_now(), -PURGE_AGE_MONTHS)
    people = users.disabled_users_before(supabase, cutoff.isoformat())
    purged: list[str] = []

    for person in people:
        if person["role"] == "admin":
            print("[INFO] purge skip=admin")
            continue
        try:
            _erase_user(supabase, person)
        except Exception as exc:
            print(
                f"[ERROR] purge type={type(exc).__name__} "
                f"code={getattr(exc, 'code', '-')}"
            )
            continue
        purged.append(f"+{person['whatsapp_number']}")

    print(f"[INFO] purge run={int(_now().timestamp())} purged={len(purged)}")
    return purged
