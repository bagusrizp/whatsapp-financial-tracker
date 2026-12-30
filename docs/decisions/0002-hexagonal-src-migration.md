# Hexagonal migration to src/

**Status**: accepted, 2026-12-10. Supersedes ADR 0001.
**Revised**: 2026-12-11 for issue #3. The [revision](#revision-2026-12-11-issue-3)
section overrides this record where they differ. ADR 0003 holds the use case
cut.

## Migration overview

Move the WhatsApp webhook and scheduled purge from `app/` to `src/` one
package at a time. Use the following decisions for implementation. Later
amendments govern the subjects they change.

| Subject | Decision and detail |
|---|---|
| Target tree | Put domain rules, ports, and use cases in `src/core/`. Use adapters for HTTP, WhatsApp, and Supabase. Wire them through dependencies and infrastructure. The [module map](0006-target-tree-and-module-map.md) assigns each legacy file a destination. |
| Layer rule | Dependencies point inward. Keep domain rules pure and direct Supabase table calls in the outbound Supabase adapters. Check both trees while packages move. See the [import and query rules](0008-inward-dependency-check.md). |
| Table ownership | The user, invite, and sender-state adapters each own their table. The ledger adapter owns `transactions` and `pockets`. It checks Source IDs globally and scopes other ledger operations to one owner. See [adapter ownership](0005-adapters-and-wiring.md#supabase-and-domain-ownership), [use cases](0003-use-case-cut.md), and [port contracts](0004-port-contracts.md). |
| Toolchain | Adopt `pyproject.toml` and a committed `uv.lock`. Run pytest, mypy, and the layer check locally. Build the runtime dependencies with `uv sync --locked --no-dev`. See the [toolchain decision](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/7). |
| Startup settings | Keep the seven environment reads at their call sites for the entrypoint switch. In the second release, validate all seven at startup and inject settings into the components that need them. See [startup settings](0007-startup-settings.md). |
| Migration cost | Capture the legacy replies and database effects on disposable local Supabase. Update callers and tests with each package move and repeat the comparison at each phase. Budget for two Cloud Run releases, each with its own checks and rollback point. See the [baseline procedure](0009-cutover-characterization.md) and [release order](0010-migration-release-order.md). |

## Context

Issue #2. The domain is spread across `app/ledger`, `app/pockets`,
`app/taxonomy`, `app/parsing`, and `app/access`. Rules live inside use-case
modules. The clock is ambient. Replies are built inside rules.

`docs/architecture.md` and `docs/rules/backend.md` define the target tree.
ADR 0001 records the legacy package-by-feature tree. The live code is still
under `app/`.

## Decision

Move the application to the target tree. Keep the live `app/` tree until each
package moves. Check both trees on every run.

```text
src/
├── main.py
├── core/
│   ├── domain/
│   ├── ports/
│   │   ├── inbound.py
│   │   └── outbound.py
│   └── usecases/
├── adapters/
│   ├── inbound/
│   └── outbound/
├── infra/
├── dependencies/
└── utils/
```

### Domain modules

One file per record. Each file owns its value objects and its rules.

| File | Contents |
|---|---|
| `errors.py` | `DomainError` hierarchy, `InfrastructureError` |
| `user.py` | `WhatsAppNumber`, `DisplayName`, `User`, `UserState`, purge eligibility, last-admin guard |
| `invite.py` | `Invite`, `InviteState` |
| `sender.py` | `SenderState`, failure window, block, banner cap, gate outcomes |
| `transaction.py` | `RupiahAmount`, `Category`, `TransactionKind`, `Origin`, `Transaction`, rupiah and alias parsing |
| `pocket.py` | `PocketName`, `Alias`, `Pocket`, `Pockets`, cap, conflicts, pocket balance and pocket money |
| `report.py` | `TimeRange`, `ReportScope`, `Summary`, report precedence, time-word parsing |

### Purity contract

`src/core/domain` is a functional core.

- Every function takes `now` and any aggregate count as an argument.
- Every function returns a value or raises a `DomainError`.
- No read, write, environment lookup, log, clock call, or reply text.
- No `Clock` port. The inbound adapter reads the wall clock and passes `now`.
- Gate outcomes are results, not exceptions: `Allowed`, `Disabled`,
  `Blocked`, `AlreadyBanner`, `RefusalCapReached`, `Silent`.

### Record fields

| Record | Domain fields | Storage only |
|---|---|---|
| User | `whatsapp_number`, `display_name`, `role` (`admin`\|`user`), state `Active` \| `Disabled(disabled_at, owner)` | `id`, `created_at`, `disabled_reason` |
| Invite | `label`, `expires_at`, `used_at`, `revoked_at` | `id`, `created_at`, `code_hash`, `used_by` |
| SenderState | `whatsapp_number`, `join_failures`, `window_start`, `blocked_until`, `banner_sent_at` | none |
| Transaction | `kind`, `amount`, `category`, `description`, `occurred_at`, `origin` | `id`, `wamid` |
| Pocket | `name`, `aliases` | `id`, `created_at` |

`occurred_at` and the `SenderState` timestamps are domain fields: the report
window, purge, and failure window read them. `users.created_at` only orders
the owner list. `invites.created_at` is unread.

`wamid` is adapter-only. No rule reads it. The idempotency key travels as a
use-case argument to the outbound port.

`disabled_reason` has a schema value `billing` that no code writes. Model
`Disabled(owner)` only. List `billing` as migration debt.

### Value objects

A constructor rejects bad input with a named error. Normalization is explicit
and documented: trim, collapse spaces, lowercase. No silent repair.

| Value object | Accepts | Rejects |
|---|---|---|
| `WhatsAppNumber` | 8–15 digits, first digit 1–9 | empty, non-digit, leading 0, wrong length |
| `DisplayName` | collapsed, 1–60 characters | empty, over 60 |
| `RupiahAmount` | integer rupiah, above 0, at most 9,999,999,999 | 0, negative, over the `NUMERIC(12,2)` bound |
| `Category` | one of 9 expense or 5 income canonical names, kind matches | unknown word, right word with wrong kind |
| `PocketName` | `^[a-z0-9_]{1,20}$` after lowercase | bad characters, wrong length |
| `TimeRange` | `start < end`, end exclusive, both optional | inverted or zero-length window |

Pydantic validates transport shape at the inbound edge only. The value object
owns meaning. The database `CHECK` stays a backstop.

### Variants

- `TransactionKind`: `expense`, `income`, `savings_allocation`,
  `savings_withdrawal`. Closed set.
- `Origin`: `recorded`, `initial_balance`. Initial balance is an origin, not
  a fifth kind. An initial balance is an allocation into a pocket. It raises
  the pocket balance and never counts as pocket money.
- `UserState`: `Active` or `Disabled(disabled_at, owner)`. Purged means the
  row is absent. It is not a variant.
- `InviteState`: `Unused`, `Used(used_at)`, `Revoked(revoked_at)`,
  `Expired(expires_at)`. State is derived by a pure `state(now)` with
  precedence revoked, used, expired, unused. `expires_at = NULL` never
  expires. No stored status column.

### Errors

One `DomainError` base. Frozen subclasses carry context fields. They hold no
reply text.

`InvalidAmount`, `UnknownCategory`, `PocketNotFound`, `PocketLimit`,
`AliasConflict`, `PocketNotEmpty`, `AlreadyInitialized`, `InvalidInviteCode`,
`LastAdmin`, `DisplayNameTooLong`, `InvalidNumber`, `UnknownUser`,
`AlreadyDisabled`, `AlreadyActive`.

`InfrastructureError` is a separate hierarchy. A database failure never maps
to a domain line.

A blocked sender and the 20-banner cap produce `Silent`. Nothing failed.

### Rules

| Rule | Home | Signature |
|---|---|---|
| 20-pocket cap | `pocket.py` | `Pockets.add(name, aliases)` raises `PocketLimit` at 20 |
| Alias conflict | `pocket.py` | name and aliases are case-insensitively unique across the user's pockets; an alias cannot equal its own pocket name |
| Pocket balance | `pocket.py` | `pocket_balance(transactions, name)` = allocations − withdrawals |
| Pocket money | `pocket.py` | `pocket_money(transactions, end)` = income − allocations − expenses + withdrawals, excludes `origin = initial_balance` |
| Report precedence | `report.py` | `report_scope(words, pockets, categories)` → kind, then pocket, then pocket money, then expense category, then income category, then the full report |
| Failure window and block | `sender.py` | `next_failure(state, now)`: five failures within one hour set a 24-hour block; the window resets after one hour |
| Refusal cap | `sender.py` | `banner_allowed(state, banners_24h)`: 20 banners per 24 hours across all numbers |
| Purge eligibility | `user.py` | `purge_eligible(user, now)`: non-admin and `now` at or after `disabled_at + 2 months` |
| Last-admin guard | `user.py` | `guard_last_admin(target, admin_count)` raises `LastAdmin` when the target is the only admin |

A conditional UPDATE owns invite consumption and revocation at the database.
The use case checks `InviteState` first. It deletes the fresh user when the
UPDATE loses.

### Text and rendering

Domain results and errors are channel-free. Every reply string, template,
menu, and currency rendering lives in the inbound WhatsApp adapter. Silence is
an explicit `Silent` result.

A disabled user gets a dedicated refusal line on every message. The stranger
gate sends one banner, then silence.

### Ports and use cases

`src/core/ports/outbound.py` declares four Protocols: `UserRepository`,
`InviteRepository`, `SenderStateRepository`, `LedgerRepository`.

Owner-scoped reads return rows. The domain computes every balance and
summary. `LedgerRepository.has_source(source_id)` is the only unscoped read:
dedupe runs before the sender is known.

`src/core/ports/inbound.py` declares one port: `handle(Message) -> Reply`.
`Reply` is a channel-free result value with a tag and data. It holds no text.

```text
src/core/usecases/
├── dispatch.py     gate order + verb table
├── record.py       expense + income
├── savings.py      save + withdraw
├── pockets.py      list / add / rename / remove
├── init.py
├── reset.py
├── report.py
├── join.py
├── invites.py      invite / revoke / codes
├── admin_users.py  users / disable / enable
├── remove.py
└── purge.py
```

No `Messenger` port. The dispatcher returns a `Reply`. The webhook adapter
sends it.

### Layer check

`scripts/check_layers.py` checks both roots.

| Package | Layer |
|---|---|
| `src.utils` | 0 |
| `src.core.domain` | 1 |
| `src.core.ports` | 2 |
| `src.core.usecases` | 3 |
| `src.infra` | 4 |
| `src.adapters` | 4 |
| `src.dependencies` | 5 |
| `src.main` | 6 |

Extra rules from `docs/architecture.md`:

- `src.infra` and `src.utils` do not import `src.core` or `src.adapters`.
- `src.core` does not import `fastapi` or `supabase`.
- `src.core` is query-free.

The `app` table stays until `app/` is empty. Remove it, and the legacy
exceptions, in the same change that deletes the last legacy module.

### Package mapping

| Today | Target |
|---|---|
| `app.main` | `src/main.py` |
| `app.webhook.routes` | `src/adapters/inbound/whatsapp/router.py` |
| `app.transport.whatsapp` | `src/adapters/outbound/whatsapp.py` |
| `app.db.client` | `src/infra/supabase.py` |
| `app.db.users`, `app.db.invites`, `app.db.sender_state` | `src/adapters/outbound/supabase/` |
| `app.ledger.store` | `src/adapters/outbound/supabase/ledger.py` |
| `app.ledger.models` | `src/core/domain/report.py`, adapter timestamp parse |
| `app.access.*` | `src/core/usecases/`, domain modules |
| `app.commands.*` | `src/core/usecases/` |
| `app.conversation.dispatch` | `src/core/usecases/dispatch.py` |
| `app.texts.*` | `src/adapters/inbound/whatsapp/texts/` |
| `app.taxonomy` | canonical names and aliases in `src/core/domain/transaction.py` |
| `app.parsing.amounts` | rupiah parse in `transaction.py`; `format_rupiah` in the adapter |
| `app.parsing.matching` | `transaction.py` |
| `app.parsing.time` | window parse in `report.py`; labels in the adapter |
| `app.pockets.rules`, `app.pockets.matching` | `pocket.py` |

## Behavior changes

1. A zero amount is rejected. The live code accepts `expense 0 food`.
2. A display name over 60 characters is rejected. The live code truncates it.
3. A disabled user gets a dedicated refusal line on every message. The live
   code gives the stranger invite line, which is not actionable for them.

## Migration state and debt

- Add `transactions.origin` in one expand-only migration:
  `origin TEXT NOT NULL DEFAULT 'recorded' CHECK (origin IN ('recorded','initial_balance'))`.
  Backfill rows whose description is `[initial balance]`. Stop writing the
  sentinel. The sentinel is reachable user text and corrupts pocket money.
- Drop the unused `disabled_reason` value `billing`, or record it as schema
  debt.
- Move `assets/migrations/` to `supabase/migrations/` per
  `docs/architecture.md`. Keep the applied order.
- Update `DEPLOY.md` and `docs/deployment.md` from `app.main:app` to
  `src.main:app` in the change that moves the entrypoint.
- Delete `app.commands.registry` when `dispatch.py` owns the verb table.
- Delete the `app` layer table when `app/` is empty.

## Consequences

- New code goes in `src/`. A fix to an unmigrated package stays in `app/`
  until that package moves.
- Domain tests need no database, no clock, and no reply text.
- Every migration step keeps both roots green.
- The only unscoped read is `has_source(source_id)`.

## Revision 2026-12-11 (issue #3)

This section overrides the body where they disagree. ADR 0003 records the use
case cut.

### Ports

- `src/core/ports/outbound.py` declares five Protocols: `SourceRepository`,
  `UserRepository`, `InviteRepository`, `SenderStateRepository`, and
  `LedgerRepository`.
- `SourceRepository.has_source(source_id) -> bool` is the dedupe read. It is
  the only unscoped ledger read.
- `SenderStateRepository.count_refusals_since(since) -> int` reads all
  numbers. The refusal cap is global by rule.
- `UserRepository.list_all` and `list_disabled_before` read all users. They
  are global by role.
- `InviteRepository` takes a plain code at `create` and `find_by_code`. The
  Supabase adapter hashes it. `code_hash` stays storage only.
- `LedgerRepository` is built for one `ActiveUser`. `add(transaction,
  source_id)` returns `Added | DuplicateSource`. `delete_transactions`
  returns the deleted count.
- `User` and `Invite` carry an opaque `UserId` and `InviteId`. No rule reads
  them. "Storage only" means "no rule reads it", not "absent".

### Gate and results

- The gate outcomes are `Allowed`, `Blocked`, `AlreadyRefused`,
  `RefusalCapReached`, and `Disabled`. `Silent` is a `Reply` variant only.
- `dispatch.handle` builds `ActiveUser` or `AdminUser` from `User`. The
  command use cases receive the gated value. They do not read `users`.
- Every chat use case returns `Reply`. `purge` returns `PurgeReport`.

### Records and value objects

- `WhatsAppNumber.from_meta(text)` accepts digits only.
  `WhatsAppNumber.from_owner_text(text)` requires a `+`. Both apply the same
  8–15 digit rule.
- `TimeRange` carries `kind: WindowKind`, not a rendered label. The adapter
  renders the label.
- `SenderState` carries `refusal_sent_at`. The database column stays
  `sender_state.banner_sent_at`.
- The gate result is `AlreadyRefused`. The rule is `refusal_allowed(state,
  refusals_24h)`. The cap counts stranger refusals only.
- `InvalidInviteCode(state)` takes `InviteState | None`. `None` means no
  usable invite.
- `purge_due(disabled_at)` returns the two-month date. `purge_eligible` uses
  it.

### Errors

- New errors: `PocketRequired(available)`, `PocketEmpty(pocket)`,
  `InvalidPocketName(name)`, `InvalidAlias(alias)`, `InvalidInitPair(pair)`,
  `InvalidInviteLabel(label)`, and `InvalidInviteLife(word)`.
- New context fields: `PocketNotFound(word, available)`,
  `PocketNotEmpty(pocket, balance)`, `AlreadyDisabled(disabled_at)`,
  `AliasConflict(reason, name)`, `UnknownCategory(kind, word, context)`,
  `InvalidInviteCode(state)`.
- `AlreadyRegistered` is not an error. `UserRepository.create` returns
  `User | AlreadyExists`, and `join` returns `Reply.AlreadyRegistered`.
- `DuplicateSource` is an `add` result, not an error.
- A missing argument returns `Reply.Usage(kind, pockets)`. A value object
  rejects a bad value with a named error.
- `purge` catches `InfrastructureError` for one user and collects the
  failure. It is the only use case that catches.

### Rules

- `report_scope` raises `PocketNotFound(word, available)` for one unknown
  word. Several unknown words fall through to the full report.
- The refusal cap counts stranger refusals only. Disabled-user refusals do
  not count.
- `purge_eligible` uses `purge_due`.

### Behavior changes

4. `init` validates and plans every pair before it writes. A malformed pair
   writes nothing.
5. `invite` makes one insert. A `code_hash` collision is an
   `InfrastructureError`. The five-attempt retry and `INVITE_FAILED` are
   deleted.

### Debt

- Dedupe sees only transaction-writing messages. A re-delivered `invite`,
  `remove`, `disable`, or `report` is processed again.
- `rename_pocket` compensates a failed second update. The compensation can
  fail. A Postgres function is the atomic fix.
- `init` can be partial if an infrastructure failure occurs during the write
  pass.
- `join` has no database transaction.
- The column `sender_state.banner_sent_at` keeps the old name.
