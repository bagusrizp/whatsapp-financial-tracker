# Target tree and module map

Status: accepted, 2026-12-30. Resolves the design in [issue #6](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/6).

This is the target for the WhatsApp webhook, the Supabase adapters, and the
daily purge. Use the map to order the migration. The runtime and write
contracts come from [ADR 0002](0002-hexagonal-src-migration.md),
[ADR 0003](0003-use-case-cut.md), [ADR 0004](0004-port-contracts.md), and
[ADR 0005](0005-adapters-and-wiring.md). This record adds the shared stranger
refusal flow to the use case tree in ADR 0003.

## Application files

Each directory in the table has an empty `__init__.py`. Import symbols from
the file where they are defined. The final tree has 41 implementation files
and 14 package markers.

| Directory | File | Responsibility |
|---|---|---|
| `src/` | `main.py` | Build the FastAPI app and supply its providers and WhatsApp sender. |
| `src/core/` | `__init__.py` only | Mark the core package. |
| `src/core/domain/` | `errors.py` | Define the domain and infrastructure error types. |
| `src/core/domain/` | `user.py` | Define user records, number and name validation, and admin and purge eligibility rules. |
| `src/core/domain/` | `invite.py` | Define invite records, code normalization, state, and expiry rules. |
| `src/core/domain/` | `sender.py` | Define sender state, failed join, block, and stranger refusal rules. |
| `src/core/domain/` | `transaction.py` | Define transactions, amount parsing, category names, and category aliases. |
| `src/core/domain/` | `pocket.py` | Define savings pockets, alias matching, limits, and balance rules. |
| `src/core/domain/` | `report.py` | Define report scope, parse time windows, and calculate summaries. |
| `src/core/ports/` | `inbound.py` | Define the ADR 0004 inbound message, reply and purge types, and handler protocol. |
| `src/core/ports/` | `outbound.py` | Define the six outbound protocols and the `Ports` value. |
| `src/core/usecases/` | `dispatch.py` | Check the Source ID, gate the sender, and select the command. |
| `src/core/usecases/` | `record.py` | Record an expense or income. |
| `src/core/usecases/` | `savings.py` | Record a savings allocation or withdrawal. |
| `src/core/usecases/` | `pockets.py` | List, add, rename, or remove savings pockets. |
| `src/core/usecases/` | `init.py` | Validate and set initial balances. |
| `src/core/usecases/` | `reset.py` | Delete the owner's transactions. |
| `src/core/usecases/` | `report.py` | Load owner data and build the selected report reply. |
| `src/core/usecases/` | `join.py` | Redeem an invite and update sender state. |
| `src/core/usecases/` | `invites.py` | Run create, revoke, and list invite commands. Generate codes here. |
| `src/core/usecases/` | `admin_users.py` | List, disable, or enable users and resolve admin command targets by number. |
| `src/core/usecases/` | `remove.py` | Preview or confirm removal. Supply the ordered erase operation used by purge. |
| `src/core/usecases/` | `purge.py` | Find eligible users and collect the results of erasing them. |
| `src/core/usecases/` | `stranger_refusal.py` | Apply the shared refusal flow and keep the once-per-process cap warning. |
| `src/adapters/` | `__init__.py` only | Mark the adapter package. |
| `src/adapters/inbound/` | `router.py` | Assemble the WhatsApp and purge routers. |
| `src/adapters/inbound/` | `purge.py` | Authenticate the scheduler request and return the purge response. |
| `src/adapters/inbound/whatsapp/` | `router.py` | Handle webhook verification and signed deliveries. Call the handler and send its rendered reply. |
| `src/adapters/inbound/whatsapp/` | `payload.py` | Decode and validate the Meta envelope and extract valid text messages in order. |
| `src/adapters/inbound/whatsapp/` | `render.py` | Turn replies and domain errors into formatted WhatsApp text or silence. |
| `src/adapters/inbound/whatsapp/texts/` | `access.py` | Hold invite and user management reply templates. |
| `src/adapters/inbound/whatsapp/texts/` | `commands.py` | Hold ledger command reply templates. |
| `src/adapters/inbound/whatsapp/texts/` | `common.py` | Hold short replies and hints used across commands. |
| `src/adapters/inbound/whatsapp/texts/` | `menu.py` | Hold menu guides, topic aliases, and menu text. |
| `src/adapters/outbound/` | `whatsapp.py` | Send text through the WhatsApp Graph API. |
| `src/adapters/outbound/supabase/` | `users.py` | Read and write user records. |
| `src/adapters/outbound/supabase/` | `invites.py` | Read and write invites and hash invite codes for storage and lookup. |
| `src/adapters/outbound/supabase/` | `sender_state.py` | Read and write sender state and count recent stranger refusals. |
| `src/adapters/outbound/supabase/` | `ledger.py` | Supply the owner-scoped ledger and the separate global Source ID lookup. |
| `src/adapters/outbound/supabase/` | `timestamps.py` | Decode Supabase timestamps into aware datetimes. |
| `src/infra/` | `supabase.py` | Create the Supabase client. |
| `src/dependencies/` | `requests.py` | Build the request-scoped repositories, webhook handler, and purge dependencies. |
| `src/utils/` | `calendar.py` | Add calendar months and limit the day to the last day of the target month. |

## Call flow

```text
src.main → inbound.router → WhatsApp routes and purge route
         → dependencies.requests → infra.supabase and Supabase repositories
         → outbound.whatsapp send function

GET /webhook → verify token and return challenge
POST /webhook → verify signature → payload.decode → request handler
  → dispatch → Source ID check → sender gate → selected use case
  → render reply or domain error → send text when present
POST /tasks/purge → verify token → request repositories → purge → erase_user
  → report successful deletions and log safe failures
```

The app supplies the request providers and send function to the inbound router.
The request providers create one client when an authenticated request needs
database work. They pass that client to all repositories for the request.
Read the clock at the inbound edge. Run the synchronous use cases in a worker
thread. Follow ADR 0005 for HTTP status codes, safe logs, and processing order.

`dispatch.py` handles an ordinary message from a stranger. `join.py` handles
an absent invite code. Both call `stranger_refusal.py`. That use case reads the
sender state and refusal count and calls the domain rule. If the cap is full,
it logs the existing safe warning once per process and returns `Silent`.

## Legacy file map

Move means the file has one primary successor. Merge puts its behavior in a
file that also takes behavior from another source. Split sends duties to
different files. Delete removes a package marker or an obsolete file after
its callers have moved.

| Current path | New path | Action | Reason |
|---|---|---|---|
| `app/__init__.py` | `src/__init__.py` | Move | Mark the application package. |
| `app/access/__init__.py` | `src/core/usecases/__init__.py` | Merge | Command and access flows share one use case package. |
| `app/access/admin.py` | `src/core/usecases/dispatch.py` | Merge | The dispatcher owns admin verbs and role checks. |
| `app/access/codes.py` | `src/core/domain/invite.py`, `src/core/usecases/invites.py`, `src/adapters/outbound/supabase/invites.py` | Split | Separate code rules, generation, and storage hashing. |
| `app/access/invites.py` | `src/core/usecases/invites.py`, `src/core/domain/invite.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate command flow, invite state, and reply formatting. Drop the old retry and `INVITE_FAILED` path per ADR 0002. |
| `app/access/join.py` | `src/core/usecases/join.py`, `src/core/usecases/dispatch.py`, `src/core/domain/user.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate redemption, verb aliases, name validation, and the welcome reply. |
| `app/access/purge.py` | `src/core/usecases/purge.py`, `src/core/domain/user.py` | Split | Separate the purge job from the eligibility rule. |
| `app/access/remove.py` | `src/core/usecases/remove.py`, `src/adapters/outbound/supabase/invites.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Keep ordered removal with its use case. Move the invite ID lookup and reply formatting to their adapters. |
| `app/access/strangers.py` | `src/core/usecases/stranger_refusal.py`, `src/core/usecases/join.py`, `src/core/domain/sender.py`, `src/adapters/outbound/supabase/sender_state.py` | Split | Separate refusal and join flows, sender rules, and state persistence. Keep the warning with the shared refusal flow. |
| `app/access/support.py` | `src/core/domain/user.py`, `src/utils/calendar.py`, `src/adapters/outbound/supabase/timestamps.py`, `src/adapters/inbound/whatsapp/router.py`, `src/adapters/inbound/purge.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate user rules, calendar calculation, storage conversion, clock reads, and display helpers. |
| `app/access/users.py` | `src/core/usecases/admin_users.py`, `src/core/domain/user.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate admin commands, target validation and guards, and reply formatting. |
| `app/commands/__init__.py` | `src/core/usecases/__init__.py` | Merge | Command and access flows share one use case package. |
| `app/commands/entries.py` | `src/core/usecases/record.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate recording income and expenses from formatting the result. |
| `app/commands/maintenance.py` | `src/core/usecases/init.py`, `src/core/usecases/reset.py`, `src/core/domain/pocket.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate initialization, reset, pocket validation, and reply formatting. |
| `app/commands/pockets.py` | `src/core/usecases/pockets.py`, `src/core/domain/pocket.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate pocket commands, pocket rules, and display. |
| `app/commands/registry.py` | `src/core/usecases/dispatch.py` | Merge | The dispatcher owns the verb table. |
| `app/commands/reports.py` | `src/core/usecases/report.py`, `src/core/domain/report.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate data reads, report selection and calculation, and display. |
| `app/commands/savings.py` | `src/core/usecases/savings.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate savings writes and reply formatting. |
| `app/commands/shared.py` | `src/core/usecases/pockets.py`, `src/core/usecases/savings.py`, `src/core/usecases/init.py`, `src/core/usecases/report.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Callers supply pocket data in their results. Format lists, balances, and counts in the renderer. |
| `app/conversation/__init__.py` | `src/core/usecases/__init__.py` | Merge | The dispatcher belongs with the use cases. |
| `app/conversation/dispatch.py` | `src/core/usecases/dispatch.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate gate and command selection from menu rendering. The gate supplies the admin bit. |
| `app/db/__init__.py` | `src/adapters/outbound/supabase/__init__.py`, `src/infra/__init__.py` | Split | Repository code and client creation have separate packages. |
| `app/db/client.py` | `src/infra/supabase.py` | Move | Keep client creation in infrastructure. |
| `app/db/invites.py` | `src/adapters/outbound/supabase/invites.py` | Move | The invite repository owns invite queries and conditional writes. |
| `app/db/sender_state.py` | `src/adapters/outbound/supabase/sender_state.py` | Move | The sender state repository owns state queries and the refusal count. |
| `app/db/users.py` | `src/adapters/outbound/supabase/users.py` | Move | The user repository owns user queries. |
| `app/ledger/__init__.py` | `src/adapters/outbound/supabase/__init__.py`, `src/core/domain/__init__.py` | Split | Storage and ledger rules belong to separate packages. |
| `app/ledger/models.py` | `src/core/domain/report.py`, `src/adapters/outbound/supabase/timestamps.py` | Split | Separate the report summary from storage timestamp parsing. |
| `app/ledger/store.py` | `src/adapters/outbound/supabase/ledger.py`, `src/core/domain/pocket.py`, `src/core/domain/report.py` | Split | Keep queries and Source ID lookup in the adapter. Move matching, balances, and summaries to the domain. |
| `app/main.py` | `src/main.py`, `src/adapters/inbound/router.py` | Split | Separate app construction from grouping the routes. |
| `app/parsing/__init__.py` | `src/core/domain/__init__.py`, `src/adapters/inbound/whatsapp/__init__.py` | Split | Business parsing and reply rendering belong to separate packages. |
| `app/parsing/amounts.py` | `src/core/domain/transaction.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate amount parsing from rupiah display. |
| `app/parsing/matching.py` | `src/core/domain/transaction.py` | Merge | Category matching uses the category names and aliases. |
| `app/parsing/time.py` | `src/core/domain/report.py`, `src/adapters/inbound/whatsapp/router.py`, `src/adapters/inbound/whatsapp/render.py` | Split | Separate report windows, the Jakarta clock read, and window labels. |
| `app/pockets/__init__.py` | `src/core/domain/__init__.py` | Merge | Pocket rules belong in the domain. |
| `app/pockets/matching.py` | `src/core/domain/pocket.py` | Merge | Match names and aliases beside the pocket rules. |
| `app/pockets/rules.py` | `src/core/domain/pocket.py` | Merge | Define pocket names and limits beside the pocket record. |
| `app/taxonomy/__init__.py` | `src/core/domain/__init__.py` | Merge | Category rules belong in the domain. |
| `app/taxonomy/categories.py` | `src/core/domain/transaction.py` | Merge | Transaction rules own the canonical categories and aliases. |
| `app/texts/__init__.py` | `src/adapters/inbound/whatsapp/texts/__init__.py` | Move | Mark the WhatsApp template package. |
| `app/texts/access.py` | `src/adapters/inbound/whatsapp/texts/access.py` | Move | Keep access templates together. Remove the obsolete `INVITE_FAILED` template. |
| `app/texts/commands.py` | `src/adapters/inbound/whatsapp/texts/commands.py` | Move | Keep ledger templates together. |
| `app/texts/common.py` | `src/adapters/inbound/whatsapp/texts/common.py` | Move | Keep short replies together. |
| `app/texts/conversation.py` | `src/adapters/inbound/whatsapp/texts/common.py` | Merge | Put the single dispatch hint with the other short replies. |
| `app/texts/menu.py` | `src/adapters/inbound/whatsapp/texts/menu.py` | Move | Keep guide text and menu topic aliases together. |
| `app/transport/__init__.py` | `src/adapters/outbound/__init__.py` | Move | Mark the outbound adapter package. |
| `app/transport/whatsapp.py` | `src/adapters/outbound/whatsapp.py` | Move | Keep Graph API sending in its adapter. |
| `app/webhook/__init__.py` | `src/adapters/inbound/__init__.py`, `src/adapters/inbound/whatsapp/__init__.py` | Split | The inbound package groups the scheduler route and the WhatsApp package. |
| `app/webhook/routes.py` | `src/adapters/inbound/whatsapp/router.py`, `src/adapters/inbound/whatsapp/payload.py`, `src/adapters/inbound/purge.py`, `src/dependencies/requests.py`, `src/core/usecases/dispatch.py` | Split | Separate transport, payload extraction, scheduler authentication, request wiring, and the Source ID gate. |

Define the new contracts in `src/core/ports/inbound.py` and
`src/core/ports/outbound.py` from ADR 0004. The typed errors in
`src/core/domain/errors.py` replace error conditions that the legacy modules
handled inline.

## Tests and fixtures

Create this tree during migration. Use pytest. The default suite uses no live
service credentials. Run the webhook and purge routes inside the test process.

| Test path | Responsibility |
|---|---|
| `tests/conftest.py` | Supply a fixed aware time, sample domain records, and fresh in-memory port implementations for the tests that share them. |
| `tests/domain/test_user_rules.py` | Check number and name validation, last-admin rules, and purge dates. |
| `tests/domain/test_invite_rules.py` | Check code normalization, invite state, and expiry. |
| `tests/domain/test_sender_rules.py` | Check failure windows, blocking, and the refusal cap. |
| `tests/domain/test_transaction_rules.py` | Check amount parsing and category aliases for each transaction kind. |
| `tests/domain/test_pocket_rules.py` | Check pocket limits, alias conflicts, and balances. |
| `tests/domain/test_report_rules.py` | Check scope precedence, time windows, and summaries. |
| `tests/utils/test_calendar.py` | Check calendar month boundaries, including shorter months. |
| `tests/usecases/test_dispatch.py` | Check Source ID, role checks, and routing order. |
| `tests/usecases/test_ledger_commands.py` | Check record, savings, initialization, and reset with owner-scoped ports. |
| `tests/usecases/test_pocket_commands.py` | Check pocket management outcomes and writes. |
| `tests/usecases/test_report_command.py` | Check report results from owner data. |
| `tests/usecases/test_access_commands.py` | Check join, invites, and admin user commands, including a lost invite consume. |
| `tests/usecases/test_stranger_refusal.py` | Check both entry paths, silence at the cap, and the once-per-process warning. |
| `tests/usecases/test_remove_and_purge.py` | Check shared erase order, eligibility, and per-user purge failures. |
| `tests/adapters/test_whatsapp_payload.py` | Check envelope validation, message filtering, and delivery order. |
| `tests/adapters/test_whatsapp_webhook.py` | Check authentication, replies, silence, and duplicate delivery through the webhook. |
| `tests/adapters/test_whatsapp_render.py` | Check reply text, error text, admin help, and silence. |
| `tests/adapters/test_purge_route.py` | Check the scheduler token, status codes, and response fields. |
| `tests/adapters/test_supabase_repositories.py` | Check record decoding, owner filters, conditional writes, and error mapping with a stub Supabase client. |
| `tests/adapters/test_whatsapp_send.py` | Check the outbound request and failed-send handling with a stub HTTP transport. |

Keep signed payload builders and stub HTTP responses in the test files that
use them. Each test gets fresh writable state. Clear the warning flag between
tests that exercise it. A stub checks what a repository asks Supabase to do.
Use the database and deployment checks for behavior that depends on the live
schema or providers.

## Layer check and cutover

| Layer | Package |
|---|---|
| 6 | `src.main` |
| 5 | `src.dependencies` |
| 4 | `src.infra`, `src.adapters.inbound`, `src.adapters.outbound` |
| 3 | `src.core.usecases` |
| 2 | `src.core.ports` |
| 1 | `src.core.domain` |
| 0 | `src.utils` |

Follow ADR 0002 for `src.infra` at layer 4. The current
`scripts/check_layers.py` assigns it layer 3. Change the checker during
migration so adapter code cannot import infrastructure directly. The
request wiring imports both. The inbound and outbound adapters also have
separate owners at layer 4. The app passes the send function between them.
Core code stays free of provider imports and raw queries.

Limit discovery to the application roots, `app/` and `src/`, while both exist.
Pytest discovers `tests/` separately. After the last legacy file moves, keep
only `src/` in discovery and remove the legacy layer rows and query exception.
Check the final source and test imports for `app` references. The module count
alone cannot detect a stale import. The final layer check must report
`Layering check - 55 modules (app 0, src 55)` and zero violations.

At the entrypoint cutover, ship `src/` in `Dockerfile` and start
`uvicorn src.main:app`. Update `DEPLOY.md` and `docs/deployment.md` in that
change. Verify `python -c "import src.main"`, run the layer check and pytest,
and check the WhatsApp and purge routes. Remove the last legacy files and
legacy imports in the cutover. Use this map as the source for the migration
order ticket.
