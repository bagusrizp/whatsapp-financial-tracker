# The use case cut

Status: accepted, 2026-12-11. Resolves issue #3. Amends ADR 0002.
Amended by [ADR 0004](0004-port-contracts.md).

## Context

ADR 0002 fixed the target tree, the domain records, the outbound ports, and
the `Reply` value. It did not fix the contract of one use case: its module,
its inputs, its result, its errors, and the ports it calls. The live code
still mixes parsing, rules, and reply text in `app/commands/` and
`app/access/`.

## Decision

### Modules

One module per family. One `kind` or `op` argument selects the operation. A
family module has one public entry.

| Module | Operation | Outbound ports |
|---|---|---|
| `dispatch.py` | `handle` | `SourceRepository`, `UserRepository`, `SenderStateRepository` |
| `record.py` | `kind = expense \| income` | `LedgerRepository` |
| `savings.py` | `op = save \| withdraw` | `LedgerRepository` |
| `pockets.py` | `op = list \| add \| rename \| remove` | `LedgerRepository` |
| `init.py` | none | `LedgerRepository` |
| `reset.py` | none | `LedgerRepository` |
| `report.py` | none | `LedgerRepository` |
| `join.py` | none | `UserRepository`, `InviteRepository`, `SenderStateRepository` |
| `invites.py` | `op = invite \| revoke \| codes` | `InviteRepository` |
| `admin_users.py` | `op = users \| disable \| enable` | `UserRepository` |
| `remove.py` | `op = preview \| confirm`; `erase_user` | `UserRepository`, `InviteRepository`, `SenderStateRepository`, `LedgerRepository` |
| `purge.py` | none | `UserRepository`, `InviteRepository`, `SenderStateRepository`, `LedgerRepository` |

`dispatch` calls one family module. The family module receives the ports it
needs. `purge` calls `erase_user` from `remove.py`.

### Inputs

Every chat use case receives raw trailing text. `src/core/domain` parses the
text. Pydantic validates only the transport envelope.

`dispatch.handle` receives a `Message`. The inbound adapter reads the clock.
`now` is an aware `datetime` in `Asia/Jakarta`. `source_id` is the adapter
idempotency key. No domain rule reads it.

| Use case | Signature |
|---|---|
| `dispatch` | `handle(message: Message, ports) -> Reply` |
| `record` | `record(actor: ActiveUser, kind: TransactionKind, text: str, now: datetime, source_id: str) -> Reply` |
| `savings` | `savings(actor: ActiveUser, op: SavingsOp, text: str, now: datetime, source_id: str) -> Reply` |
| `pockets` | `pockets(actor: ActiveUser, op: PocketOp, text: str) -> Reply` |
| `init` | `init(actor: ActiveUser, text: str, now: datetime) -> Reply` |
| `reset` | `reset(actor: ActiveUser) -> Reply` |
| `report` | `report(actor: ActiveUser, text: str, now: datetime) -> Reply` |
| `join` | `join(number: WhatsAppNumber, text: str, now: datetime) -> Reply` |
| `invites` | `invites(admin: AdminUser, op: InviteOp, text: str, now: datetime) -> Reply` |
| `admin_users` | `admin_users(admin: AdminUser, op: AdminUserOp, text: str, now: datetime) -> Reply` |
| `remove` | `remove(admin: AdminUser, op: RemoveOp, text: str) -> Reply` |
| `purge` | `purge(now: datetime) -> PurgeReport` |

`ActiveUser` and `AdminUser` wrap `User`. The gate builds them. They are not
a second record shape. `join` takes a plain number because the user does not
exist yet.

### Outputs

Every chat use case returns a `Reply`. `purge` returns a `PurgeReport` for
the scheduler route. The variants and their projections live in
`src/core/ports/inbound.py`.

`ports` is layer 2 and `usecases` is layer 3. A port file may not import a
use case. `UsageKind` therefore lives beside `Reply`, and `dispatch` imports
it from there.

| Group | Variants and data |
|---|---|
| Gate | `Silent`; `StrangerRefusal`; `DisabledRefusal`; `AlreadyRegistered`; `UnknownCommand`; `Hint`; `Menu(topic_text, language, is_admin)`; `Usage(kind, pockets)` |
| Join | `Welcome(user)` |
| Ledger | `TransactionRecorded(transaction)`; `PocketSaved(pocket, amount, balance)`; `PocketWithdrawn(pocket, amount, balance)` |
| Pockets | `PocketsListed(rows)`; `PocketCreated(name, aliases)`; `PocketRenamed(old, new, transaction_count)`; `PocketRemoved(name)` |
| Init/reset | `PocketInitialized(rows)`; `TransactionsReset(count)` |
| Report | `ReportKindTotal(window, kind, total, count)`; `ReportCategory(window, kind, category, total, count)`; `ReportPocket(window, pocket, balance)`; `ReportPocketMoney(window, amount)`; `ReportFull(window, summary)` |
| Invites | `InviteCreated(code, label, expires_at)`; `InviteRevoked`; `CodesListed(rows)` |
| Users | `UsersListed(rows)`; `UserDisabled(number, delete_after)`; `UserEnabled(number)` |
| Remove | `RemovalPreview(number, counts)`; `UserRemoved(number, counts)` |

`UsageKind` is `EXPENSE`, `INCOME`, `SAVE`, `WITHDRAW`, `POCKET`,
`POCKET_RENAME`, `POCKET_REMOVE`, `INIT`, `INVITE`, `REVOKE`, `REMOVE`.
`Usage.pockets` is populated only for `INIT`.

`Summary` and `TimeRange` stay in `src/core/domain/report.py`.
`InviteRow` carries the `InviteState` that the use case derived with `now`.
`UserRow` carries `UserState`. The adapter formats the purge date through
`purge_due(disabled_at)`.

`PurgeReport` holds `erased: list[WhatsAppNumber]` and
`failures: list[PurgeFailure]`. `PurgeFailure` holds a safe exception type
name and code. The route adds the `+` prefix and writes the log lines.

### Errors

A use case raises a `DomainError` subclass. The webhook adapter is the only
catcher. It maps a domain error to one reply line. It maps
`InfrastructureError` to a safe 500. The full list and its context fields
are in ADR 0002.

| Module | Errors |
|---|---|
| `record` | `Usage(EXPENSE \| INCOME)`, `InvalidAmount`, `UnknownCategory(kind, word, LOG)` |
| `savings` | `Usage(SAVE \| WITHDRAW)`, `InvalidAmount`, `PocketRequired(available)`, `PocketEmpty(pocket)` |
| `pockets` | `Usage(POCKET \| POCKET_RENAME \| POCKET_REMOVE)`, `InvalidPocketName`, `InvalidAlias`, `AliasConflict(reason, name)`, `PocketLimit`, `PocketNotFound(word, available)`, `PocketNotEmpty(pocket, balance)` |
| `init` | `Usage(INIT)`, `AlreadyInitialized`, `InvalidInitPair(pair)`, `InvalidPocketName`, `PocketLimit` |
| `report` | `PocketNotFound(word, available)`, `UnknownCategory(kind, word, REPORT)` |
| `join` | `InvalidInviteCode(state)`, `DisplayNameTooLong` |
| `invites` | `Usage(INVITE \| REVOKE)`, `InvalidInviteLabel(label)`, `InvalidInviteLife(word)`, `InvalidInviteCode(state)` |
| `admin_users` | `InvalidNumber`, `UnknownUser(number)`, `LastAdmin`, `AlreadyDisabled(disabled_at)`, `AlreadyActive` |
| `remove` | `Usage(REMOVE)`, `InvalidNumber`, `UnknownUser(number)`, `LastAdmin` |
| `dispatch`, `reset`, `purge` | none |

`AliasConflict.reason` is `EXISTS`, `NAME_TAKEN`, `ALIAS_TAKEN`, or
`RENAME_TAKEN`. `InvalidInviteCode.state` is `InviteState | None`. `None`
means no usable invite: missing, purged, or lost the conditional update.

`InvalidInitPair(pair)` covers a missing colon and an unparseable amount.
The two live lines `INIT_BAD_PAIR` and `INIT_BAD_AMOUNT` become one line
that keeps the pair text.

### Gate order

`dispatch.handle` runs these steps in order.

1. `has_source(source_id)` is true: return `Silent`.
2. `find(number)`.
3. Unknown number: a join word calls `join`; any other word uses the
   stranger policy.
4. Disabled user: return `DisabledRefusal`.
5. Join word: return `AlreadyRegistered`.
6. Admin verb: return `UnknownCommand` unless the role is admin, then build
   `AdminUser`.
7. Menu word: return `Menu`.
8. Empty body: return `Hint`.
9. Unknown verb: return `UnknownCommand`.
10. Known verb: call the family module with `ActiveUser`.

The stranger policy reads the sender state. A blocked number, a number with
`refusal_sent_at`, or a full refusal cap returns `Silent`. Otherwise it
saves `refusal_sent_at` and returns `StrangerRefusal`.

### Write orders

These orders are invariants.

- **join**: blocked returns `Silent`. An absent code uses the stranger
  policy. An invalid, used, revoked, or expired invite records one failure
  and raises `InvalidInviteCode(state)`. `create` returns `AlreadyExists`
  as `Reply.AlreadyRegistered`. Consume with the conditional update. A lost
  update deletes the fresh user, records one failure, and raises
  `InvalidInviteCode(None)`. Success deletes the sender state and returns
  `Welcome`.
- **init**: `has_initial_balance` first. Validate and plan every pair.
  Write the new pockets. Write the initial balances. A second `init` returns
  `AlreadyInitialized`.
- **rename**: the adapter updates the pocket row, then the savings rows. A
  failed second update renames the pocket row back and re-raises
  `InfrastructureError`.
- **reset**: delete the caller's transactions and return the count. The
  pockets stay.
- **erase_user**: delete transactions, pockets, invites, sender state, then
  the user. The foreign keys are `ON DELETE RESTRICT`, so this order is
  mandatory.
- **add**: one insert. A `wamid` unique violation returns
  `DuplicateSource`. `record`, `savings`, and `withdraw` map it to
  `Reply.Silent`. `init` passes `source_id = None` and ignores the result.
- **invite**: one insert. A `code_hash` unique violation is an
  `InfrastructureError`. There is no retry.

`remove` preview computes the same three counts as `erase_user`. `purge`
skips admins, checks `purge_eligible`, and catches `InfrastructureError`
for one user, collects the failure, and continues.

## Consequences

- `app.commands.registry` is deleted. `dispatch` owns the verb table.
- The `menu`/`help`/`bantuan` entries with a `None` handler are deleted, not
  migrated.
- `INVITE_FAILED` and the five-attempt retry are deleted.
- `ports/inbound.py` is the single inbound contract file. It holds
  `Message`, `Reply`, the 31 variants, and the projections.
- `FLOW.md` changes with the migration, not before it.

### Debt

- Dedupe sees only messages that write a transaction. A re-delivered
  `invite`, `remove`, `disable`, or `report` is processed again.
- The `rename` compensation can fail. A Postgres function is the atomic fix.
- `init` can still be partial if an infrastructure failure occurs during
  the write pass.
- `join` has no database transaction. It creates, consumes, and deletes.
- `sender_state.banner_sent_at` keeps the old column name.

## Rejected options

- One module per flow (21 modules). It copies the gate and the port wiring.
- Three entity modules (`access`, `ledger`, `report`). They rebuild the
  feature buckets that ADR 0002 deletes.
- Seven admin modules, or one admin module with a seven-way variant. Three
  families match the existing boundaries.
- A menu use case. It would only select copy.
- One use case per report kind. It would repeat the window parse five times.
- SQL aggregates in the ledger repository. ADR 0002 requires rows, and the
  service has two users.
- One error class per reply line. Closed context fields carry the same
  information with less surface.
