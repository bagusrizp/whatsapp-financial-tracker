"""Pure pocket rules: names, aliases, and the pocket cap. No client access."""
import re

NAME_RE = re.compile(r"^[a-z0-9_]{1,20}$")
MAX_POCKETS = 20
