"""Access gate replies.

Data only: named placeholders, no branches, no loops, no queries.
"""

# --- Join ---
JOIN_WELCOME = "Welcome, {display}.\n\n{menu}"

# --- Owner: lookup ---
E164_USAGE = "Use E.164: `+6281234567890`"
NO_SUCH_USER = "No such User."

# --- Owner: invite ---
INVITE_USAGE = "Usage: `invite <label> [30d|1m|1y|forever]`"
INVITE_BAD_LABEL = "The label must be 1 to 60 characters."
INVITE_BAD_LIFE = "Use 30d, 1m, 1y, or forever."
INVITE_FAILED = "Could not create a code. Try again."
INVITE_CREATED = "Code: {code}\nLabel: {label}\nExpires: {ends}\nSingle use."
INVITE_NEVER = "never"

# --- Owner: revoke ---
REVOKE_USAGE = "Usage: `revoke <CODE>`"
CODE_USED = "That code is already used."
CODE_REVOKED = "Code revoked."

# --- Owner: codes ---
NO_CODES = "No invite codes."
CODE_LINE = "{label} — {status} — ends {ends}"
STATUS_REVOKED = "revoked"
STATUS_USED = "used"
STATUS_EXPIRED = "expired"
STATUS_ACTIVE = "active"

# --- Owner: users ---
NO_USERS = "No users."
USER_ROW = "{name}  +{number}  {state}"
USER_ACTIVE = "active"
USER_DISABLED = "disabled {date}, deletes {delete_date}"

# --- Owner: disable and enable ---
DISABLE_ADMIN = "That is the owner account. It cannot be disabled."
DISABLED_ALREADY = "Already disabled since {date}."
DISABLED_DONE = (
    "+{number} is disabled. Their data will be deleted on {date} "
    "unless you enable them."
)
ENABLE_NOOP = "That user is already active."
ENABLED_DONE = "+{number} is enabled again."

# --- Owner: remove ---
REMOVE_ADMIN = "That is the owner account. It cannot be removed."
REMOVE_USAGE = "Usage: `remove <+E164> [confirm]`"
REMOVE_PREVIEW = (
    "This deletes {transactions}, {pockets}, and {invites} for +{number}. "
    "Send `remove +{number} confirm` to continue."
)
REMOVED = (
    "Removed +{number}. {transactions}, {pockets}, and {invites} deleted."
)
