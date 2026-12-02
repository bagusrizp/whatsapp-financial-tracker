"""Owner command table. English words only."""
from .invites import codes_cmd, invite_cmd, revoke_cmd
from .remove import remove_cmd
from .users import disable_cmd, enable_cmd, users_cmd

ADMIN_COMMANDS = {
    "invite": invite_cmd,
    "revoke": revoke_cmd,
    "codes": codes_cmd,
    "users": users_cmd,
    "disable": disable_cmd,
    "enable": enable_cmd,
    "remove": remove_cmd,
}
