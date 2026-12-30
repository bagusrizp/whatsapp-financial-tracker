# Port contracts

Status: accepted, 2026-12-28. Resolves issue #4. Amends ADR 0003.

## Context

ADR 0002 and ADR 0003 fix the target tree, the records, the use cases, and
the outbound ports. They do not fix the method contract of one port. Issue #4
asked for `src/core/ports/inbound.py` and `src/core/ports/outbound.py`.

Issue #4 also proposed a `Clock` port, a `MessageSender` port, separate
`TransactionRepository` and `PocketRepository` ports, an owner argument on
each ledger method, and `message_seen` on the transaction port. ADR 0002
revision and ADR 0003 reject each of these premises. This record follows the
ADRs.

## Decision

### Record types across a port

Every outbound port returns domain records: `User`, `Invite`, `SenderState`,
`Transaction`, and `Pocket`. No `dict`, no Supabase type, and no FastAPI type
crosses a port.

The adapter maps storage names to domain names:

- `transactions.created_at` to `Transaction.occurred_at`.
- `sender_state.banner_sent_at` to `SenderState.refusal_sent_at`.
- `transactions.type` to `Transaction.kind`.
- `transactions.origin` to `Transaction.origin`.

`Summary` is computed in `src/core/domain/report.py` from
`LedgerRepository.list_transactions()`. No port returns `Summary`.

`InviteRow` and `UserRow` are `Reply` payloads. The use case builds them from
`Invite` and `User`. They are not port records.

`UserId` and `InviteId` are `NewType` over `str`. They carry no runtime
wrapper and no validation. No rule reads them.

### Protocol style

All ports are `typing.Protocol` types with method signatures only.

- No `ABC`.
- No `@runtime_checkable`.
- No constructor in a protocol.
- All port methods are synchronous. The core stays synchronous. The inbound
  adapter may move a call to a thread later without a contract change.
- `src/core/ports` imports only `src.core.domain` and the standard library.

### Inbound port

`src/core/ports/inbound.py` holds `Message`, `Reply`, the 31 `Reply`
variants, `UsageKind`, `InviteRow`, `UserRow`, `PurgeReport`, `PurgeFailure`,
and `MessageHandler`.

```python
@dataclass(frozen=True)
class Message:
    number: WhatsAppNumber
    text: str
    source_id: str
    now: datetime  # aware, Asia/Jakarta


class MessageHandler(Protocol):
    def handle(self, message: Message) -> Reply: ...
```

- The inbound adapter reads the clock and supplies `now`.
- `Message` has four required fields. A text payload with no `wamid` is
  dropped with one safe `[WARN] inbound missing wamid` line. The adapter
  never calls `has_source("")`.
- One `MessageHandler` port. No protocol per use case and no protocol per
  family. The family use cases stay plain functions called by `dispatch`.
- `Reply` is a union of 31 frozen dataclasses: `Silent`, `StrangerRefusal`,
  `DisabledRefusal`, `AlreadyRegistered`, `UnknownCommand`, `Hint`, `Menu`,
  `Usage`, `Welcome`, `TransactionRecorded`, `PocketSaved`,
  `PocketWithdrawn`, `PocketsListed`, `PocketCreated`, `PocketRenamed`,
  `PocketRemoved`, `PocketInitialized`, `TransactionsReset`,
  `ReportKindTotal`, `ReportCategory`, `ReportPocket`,
  `ReportPocketMoney`, `ReportFull`, `InviteCreated`, `InviteRevoked`,
  `CodesListed`, `UsersListed`, `UserDisabled`, `UserEnabled`,
  `RemovalPreview`, `UserRemoved`. The variant class is the tag and its
  fields are the data. ADR 0003 §Outputs lists the fields. Collections in a
  variant are tuples.
- `UsageKind` is `EXPENSE`, `INCOME`, `SAVE`, `WITHDRAW`, `POCKET`,
  `POCKET_RENAME`, `POCKET_REMOVE`, `INIT`, `INVITE`, `REVOKE`, `REMOVE`.
  It lives beside `Reply`.
- `InviteRow` carries the `InviteState` that the use case derived with
  `now`. `UserRow` carries `UserState`.
- `PurgeReport` holds `erased: tuple[WhatsAppNumber, ...]` and
  `failures: tuple[PurgeFailure, ...]`. `PurgeFailure` holds `type_name` and
  `code`. `purge` returns `PurgeReport`; every chat use case returns `Reply`.
- `Summary` and `TimeRange` stay in `src/core/domain/report.py`.

### Outbound ports

`src/core/ports/outbound.py` holds six `Protocol` types and the `Ports`
value.

```python
class SourceRepository(Protocol):
    def has_source(self, source_id: str) -> bool: ...


class UserRepository(Protocol):
    def find(self, number: WhatsAppNumber) -> User | None: ...
    def create(
        self,
        number: WhatsAppNumber,
        display_name: DisplayName | None,
    ) -> User | AlreadyExists: ...
    def list_all(self) -> list[User]: ...
    def list_disabled_before(self, cutoff: datetime) -> list[User]: ...
    def disable(self, user_id: UserId, disabled_at: datetime) -> None: ...
    def enable(self, user_id: UserId) -> None: ...
    def delete(self, user_id: UserId) -> None: ...


class InviteRepository(Protocol):
    def create(
        self,
        code: str,
        label: str,
        created_by: UserId,
        expires_at: datetime | None,
    ) -> Invite: ...
    def find_by_code(self, code: str) -> Invite | None: ...
    def consume(
        self, invite_id: InviteId, user_id: UserId, used_at: datetime
    ) -> bool: ...
    def revoke(self, invite_id: InviteId, revoked_at: datetime) -> bool: ...
    def list_all(self) -> list[Invite]: ...
    def list_ids_for_user(self, user_id: UserId) -> list[InviteId]: ...
    def delete_many(self, invite_ids: Sequence[InviteId]) -> None: ...


class SenderStateRepository(Protocol):
    def get(self, number: WhatsAppNumber) -> SenderState | None: ...
    def save(self, state: SenderState) -> None: ...
    def count_refusals_since(self, since: datetime) -> int: ...
    def delete(self, number: WhatsAppNumber) -> None: ...


class LedgerFactory(Protocol):
    def open(self, owner: UserId) -> LedgerRepository: ...


class LedgerRepository(Protocol):
    def add(
        self, transaction: Transaction, source_id: str | None
    ) -> Added | DuplicateSource: ...
    def list_transactions(self) -> list[Transaction]: ...
    def has_initial_balance(self) -> bool: ...
    def count_transactions(self) -> int: ...
    def delete_transactions(self) -> int: ...
    def list_pockets(self) -> list[Pocket]: ...
    def create_pocket(self, pocket: Pocket) -> None: ...
    def rename_pocket(
        self, old: PocketName, new: PocketName
    ) -> int: ...
    def delete_pocket(self, name: PocketName) -> None: ...
    def delete_all_pockets(self) -> int: ...


@dataclass(frozen=True)
class Ports:
    sources: SourceRepository
    users: UserRepository
    invites: InviteRepository
    sender_states: SenderStateRepository
    ledgers: LedgerFactory
```

Rules:

- **Dedupe is the only unscoped read.** `SourceRepository.has_source` reads
  `transactions.wamid` globally, before the sender is known. It is a separate
  port, not a method on `LedgerRepository`.
- **The ledger port is scoped to one owner.** `LedgerFactory.open(owner)`
  returns a `LedgerRepository` bound to that owner. Every query in the
  adapter filters `user_id = owner`. `dispatch` opens for the actor.
  `remove` and `purge` open for the target with `open(target.id)`.
- **`add` takes a `Transaction` and a separate `source_id`.** `source_id` is
  `None` for initial balances and the adapter writes `wamid = NULL`. The use
  case sets `occurred_at` from `now`; the adapter writes it to `created_at`.
- **`add` returns `Added | DuplicateSource`.** A `23505` on
  `transactions.wamid` returns `DuplicateSource`. `record` and `savings` map
  it to `Reply.Silent`; `init` ignores it.
- **`list_transactions` returns all owner transactions.** The domain computes
  `pocket_balance`, `pocket_money`, category summaries, and `Summary` from
  the list. No aggregate query lives in the repository.
- **`has_initial_balance` is a separate read.** It checks
  `origin = initial_balance` after the `origin` migration.
- **Deletes return counts.** `delete_transactions` and `delete_all_pockets`
  delete with returning ids and count the rows in one statement.
  `delete_many` deletes by id list. `delete_pocket` returns `None`.
- **`rename_pocket` is the one multi-statement method.** It updates the
  pocket row, then the owner's savings rows, and returns the changed count.
  If the second update fails, it renames the pocket back and raises
  `InfrastructureError`.
- **`UserRepository.create` returns `User | AlreadyExists`.** A `23505` on
  `users.whatsapp_number` returns `AlreadyExists`.
- **No `find_by_id` and no `count_admins`.** Admin commands resolve by number
  through `find`. The user list and the last-admin guard count admins from
  `list_all()`.
- **`list_disabled_before(cutoff)` filters `disabled_at <= cutoff`.** The
  domain `purge_eligible(user, now)` applies the two-month rule.
- **`list_all()` on invites is newest first.** The `codes` reply uses that
  order. `list_ids_for_user` is the union of invites created by and used by
  one user.
- **Invite codes cross the port as plain text.** The adapter computes the
  SHA-256 hash. Code normalization stays in the domain.
- **`consume` and `revoke` are conditional updates.** They update only when
  `used_by IS NULL AND revoked_at IS NULL`. One changed row is `True`; zero
  rows is `False`.
- **`SenderStateRepository.save` is an upsert on `whatsapp_number`.** The
  domain computes the full `SenderState`. The adapter writes it in one
  statement.
- **`count_refusals_since` is global.** It counts rows with
  `refusal_sent_at >= since` across all numbers. Disabled-user refusals do
  not write `refusal_sent_at` and do not count.

### Wiring

`src/dependencies/` builds the `Ports` value from the Supabase client and
builds a small object whose `handle(message)` calls
`dispatch.handle(message, ports)`. FastAPI injects that object as
`MessageHandler`.

`dispatch.handle(message, ports)` reads the gate ports directly and passes
only the ports a family use case needs. A family use case does not receive
the whole `Ports` value.

### Error mapping

Every provider exception is caught inside the adapter. No provider exception
crosses a port. The adapter returns a typed result, raises a domain error, or
raises `InfrastructureError`.

| Port method | Database outcome | Result |
|---|---|---|
| `UserRepository.create` | `23505` on `users.whatsapp_number` | `AlreadyExists` |
| `InviteRepository.create` | `23505` on `invites.code_hash` | `InfrastructureError` |
| `LedgerRepository.add` | `23505` on `transactions.wamid` | `DuplicateSource` |
| `LedgerRepository.create_pocket` | `23505` on `(user_id, name)` | `AliasConflict(EXISTS, name)` |
| `LedgerRepository.rename_pocket` | `23505` on `(user_id, name)` | `AliasConflict(RENAME_TAKEN, new)` |
| `InviteRepository.consume` / `revoke` | update changes 0 rows | `False` |
| Any `find*` / `get` | no row | `None` |
| Any `delete*` / `count*` | 0 rows | `0` or `None` |
| Any other provider error | foreign key `23503`, check `23514`, not-null `23502`, PostgREST, network, HTTP 5xx, bad credentials | `InfrastructureError` |

- `InfrastructureError` carries `type_name: str` and `code: str | None`. It
  never carries the message, a row, a secret, or a payload. The original
  exception may stay as `__cause__`; no log line prints it.
- A foreign-key violation and a check violation are infrastructure failures,
  not domain replies. A check violation means a value object let bad data
  reach the database backstop.
- `InviteRepository.create` does not retry on a hash collision.
- `AliasConflict` is the one domain error raised by an adapter. It covers a
  race after the domain check.
- `purge` catches `InfrastructureError` for one user, records a
  `PurgeFailure`, and continues. No other use case catches it.

### Write boundaries

No port method opens a database transaction. No Postgres function or RPC is
added.

| Operation | Sequence | Atomic? |
|---|---|---|
| `add` | one insert; `23505` on `wamid` returns `DuplicateSource` | one statement |
| `consume` / `revoke` | one conditional update; 0 rows returns `False` | one statement |
| `delete_transactions` / `delete_all_pockets` | one delete with returning ids; count from rows | one statement |
| `delete_many` | one delete with `id IN (...)` | one statement |
| `save` sender state | one upsert on `whatsapp_number` | one statement |
| `rename_pocket` | update pocket, then savings rows; compensate on failure | compensation |
| `join` | create user, consume invite, delete fresh user on lost consume, delete sender state on success | sequence |
| `init` | `has_initial_balance`, validate and plan every pair, create missing pockets, add initial balances | sequence |
| `erase_user` | delete transactions, pockets, invites, sender state, user | sequence |
| `reset` | `delete_transactions`; pockets stay | one statement |

- A read does not precede a write to compute the same value. `reset` and
  `erase_user` take the count from the delete result.
- Conditional updates own invite consumption and revocation. The database
  condition is the final check.
- `erase_user` follows the foreign-key order. The foreign keys are
  `ON DELETE RESTRICT`; transactions, pockets, invites, and sender state go
  before the user.
- The known debts stay: a partial `join`, `init`, or `erase_user`; a failed
  `rename_pocket` compensation; dedupe for transaction writes only.

## Consequences

- Issue #4 is resolved by this record. The two port files use these
  signatures.
- ADR 0003's count of five outbound protocols becomes six with
  `LedgerFactory`. `Ports` is a value, not a protocol.
- ADR 0002's "owner-scoped reads return rows" means domain records.
- ADR 0003's "`Reply` with a tag and data" means one frozen dataclass per
  variant; the class is the tag.
- No `Clock` port and no `MessageSender` port. The inbound adapter reads the
  clock and sends the rendered reply.
- No `TransactionRepository` or `PocketRepository`. `LedgerRepository` owns
  both tables for one owner.
- `GLOSSARY.md` defines `Owner` and `Source ID`.
- The port files land after the domain modules they import.
