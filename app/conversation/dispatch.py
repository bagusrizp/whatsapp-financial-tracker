"""Per-message gate and command dispatch."""
from supabase import Client

from app.access.admin import ADMIN_COMMANDS
from app.access.join import JOIN_WORDS, join
from app.access.strangers import stranger_reply
from app.commands.registry import COMMAND_MAP
from app.db import users
from app.ledger.store import Ledger
from app.texts import conversation as c
from app.texts.common import (
    ALREADY_REGISTERED_TEXT, REFUSAL_TEXT, UNKNOWN_COMMAND_TEXT,
)
from app.texts.menu import (
    ADMIN_HELP_TEXT, ADMIN_HELP_TEXT_ID, MENU_CHOICES, MENU_CHOICES_ID,
    MENU_INDEX, MENU_INDEX_ID, MENU_NO_GUIDE, MENU_NO_GUIDE_ID,
    MENU_OWNER_LINK, MENU_OWNER_LINK_ID, MENU_TOPIC_ALIASES, MENU_TOPICS,
)

_KNOWN_COMMANDS = (
    frozenset(COMMAND_MAP)
    | frozenset(ADMIN_COMMANDS)
    | JOIN_WORDS
)


def command_word(body: str) -> str:
    """Return a known command word, 'unknown', or '-' for an empty body.

    Safe to log: the result is a fixed word, never the message body.
    """
    text = body.strip()
    if not text:
        return "-"
    word = text.split(maxsplit=1)[0].lower()
    return word if word in _KNOWN_COMMANDS else "unknown"


def _menu_reply(rest: str, indonesian: bool, is_admin: bool) -> str:
    """Return the menu index or one guide. The owner guide is admin-only."""
    index = MENU_INDEX_ID if indonesian else MENU_INDEX
    if is_admin:
        link = MENU_OWNER_LINK_ID if indonesian else MENU_OWNER_LINK
        index = f"{index}\n\n{link}"

    words = rest.split(maxsplit=1)
    if not words:
        return index

    topic_raw = words[0].lower()
    topic = MENU_TOPIC_ALIASES.get(topic_raw)
    if topic is None:
        choices = MENU_CHOICES_ID if indonesian else MENU_CHOICES
        template = MENU_NO_GUIDE_ID if indonesian else MENU_NO_GUIDE
        return template.format(topic=topic_raw, choices=choices)

    if topic == "owner":
        if not is_admin:
            return UNKNOWN_COMMAND_TEXT
        return ADMIN_HELP_TEXT_ID if indonesian else ADMIN_HELP_TEXT

    english, bahasa = MENU_TOPICS[topic]
    return bahasa if indonesian else english


async def process_message(
    supabase: Client, whatsapp_number: str, wamid: str, body: str
) -> str | None:
    """Gate the sender, then dispatch the command. Return a reply or silence."""
    text = body.strip()
    parts = text.split(maxsplit=1)
    command = parts[0].lower() if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    user = users.find_user(supabase, whatsapp_number)

    if user is None:
        if command in JOIN_WORDS:
            return join(supabase, whatsapp_number, rest)
        return stranger_reply(supabase, whatsapp_number)

    if user.get("disabled_at"):
        print(f"[INFO] disabled write number={whatsapp_number}")
        return REFUSAL_TEXT

    if command in JOIN_WORDS:
        return ALREADY_REGISTERED_TEXT

    if command in ADMIN_COMMANDS:
        if user.get("role") != "admin":
            return UNKNOWN_COMMAND_TEXT
        return ADMIN_COMMANDS[command](supabase, user, wamid, rest)

    if command in ("menu", "help", "bantuan"):
        return _menu_reply(
            rest, command == "bantuan", user.get("role") == "admin"
        )

    if not text:
        return c.DISPATCH_HINT

    handler = COMMAND_MAP.get(command)
    if handler is None:
        return UNKNOWN_COMMAND_TEXT

    ledger = Ledger(supabase, user["id"])
    return await handler(ledger, wamid, rest)
