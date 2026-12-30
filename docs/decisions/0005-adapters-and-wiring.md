# Adapters and request wiring

Status: accepted, 2026-12-30. Resolves the design in [issue #5](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/5).

This record defines the target adapters for the move from `app/` to `src/`.
It follows [ADR 0002](0002-hexagonal-src-migration.md),
[ADR 0003](0003-use-case-cut.md), and [ADR 0004](0004-port-contracts.md).

## Assembly

`src/main.py` builds the FastAPI app. It passes the request providers and
the WhatsApp send function to `src/adapters/inbound/router.py`. That router
mounts `src/adapters/inbound/whatsapp/router.py` and
`src/adapters/inbound/purge.py`. This keeps imports between layers in the
direction required by the layer checker.

- `src/infra/supabase.py` provides the Supabase client factory.
- `src/dependencies/` creates one client for each authenticated request that
  needs database work. All repositories for that request use that client.
  All text messages in one webhook POST use the same handler and repositories.
- The webhook provider builds `Ports` and a `MessageHandler` that calls
  `dispatch.handle(message, ports)`. FastAPI injects the handler. The purge
  provider supplies the repositories that the purge use case needs.
- Async routes run synchronous Supabase work in a worker thread. The webhook
  awaits each message handler before it proceeds to the next message.
- `src/adapters/outbound/whatsapp.py` sends replies to Graph API. The app
  supplies this function to the inbound adapter at assembly time.
- Keep the seven explicit environment reads with `os.getenv` at their call
  sites for this migration. This follows [AGENTS.md](../../AGENTS.md) and
  [the deployment policy](../deployment.md). A `Settings` class requires a
  separate decision.

## Request flows

### WhatsApp

```text
GET /webhook → check mode and verify token → return challenge or 403

POST /webhook → read raw body once → verify signature → decode JSON
  → validate envelope and select valid text messages in payload order
  → get request-scoped MessageHandler when there is work
  → for each valid message
      → build Message with the current time in Asia/Jakarta
      → run MessageHandler.handle in a worker thread
          → dispatch.handle → Source ID check → sender gate → use case
      → map result or domain error to WhatsApp text or silence
      → send the reply when there is text
  → return 200
```

- A bad signature returns 403 before JSON decoding and database work.
  Invalid JSON or a malformed webhook envelope returns 400.
- Skip status updates and non-text messages. Validate each text message
  separately. If it lacks a sender, Source ID, or text body, skip it and log
  one safe warning. Treat an empty Source ID as missing, as required by
  ADR 0004. A malformed text message does not prevent a valid message in the
  same delivery from running. An empty text string can reach the command hint.
- The inbound adapter validates the transport shape with Pydantic. The domain
  validates business inputs. Command dispatch and the verb table stay in
  `dispatch.py`. The domain owns argument parsing, category taxonomy, and
  pocket rules. The inbound WhatsApp adapter owns reply text and formatting.
- An infrastructure failure from command processing returns 500. A Graph API
  response other than 200 is logged, and processing continues. A network
  exception during send returns 500. A committed transaction can cause a
  redelivery with the same Source ID to skip the command and its reply.
  Recovery of a failed reply is outside the scope of this migration.

### Daily purge

```text
POST /tasks/purge → verify purge token → build request repositories
  → run purge in a worker thread → list candidates → check eligibility
  → erase each eligible user → collect successes and failures
  → log safe failure details → return the successful deletions
```

- An invalid purge token returns 403. If the job cannot start or list its
  candidates, return 500.
- Keep the `purged` and `numbers` response fields. If an eligible user's
  deletion fails, log the safe error type and code and continue. Return 200
  with the count and numbers of the users whose deletion succeeded.
- The use case calls the same `erase_user` operation as confirmed removal.
  Delete transactions, pockets, invites, sender state, and then the user.

## Supabase and domain ownership

| Legacy source | Target under `src/adapters/outbound/supabase/` | Responsibility |
|---|---|---|
| `app/db/users.py` | `users.py` | Queries on `users`. |
| `app/db/invites.py` | `invites.py` | Queries on `invites`, hashing codes, and conditional consume and revoke. |
| `app/db/sender_state.py` | `sender_state.py` | Queries on `sender_state`, including the global refusal count. |
| `app/ledger/store.py` | `ledger.py` | Queries on `transactions` and `pockets`. Implement the separate `SourceRepository` check and the ledger scoped to one Owner in this file. |

`ledger.py` owns the global Source ID lookup. Dispatch runs it before the
sender gate. The remaining ledger reads and writes are scoped to one Owner.
The domain computes balances and summaries from the rows that the ledger
returns. Keep row decoding and storage timestamp parsing in the Supabase
adapter.

The use cases coordinate the sender gate, join, invite commands, admin
commands, removal, and purge. The domain owns the refusal and block rules,
invite normalization and expiry, and purge eligibility. The invite use
case generates one code with Python's `secrets` module. The Supabase invite
adapter hashes it as specified in ADR 0004.

Use `src/utils/calendar.py` for the shared calendar-month calculation used
by invite expiry and purge eligibility. Keep reply formatting in the
WhatsApp adapter and storage conversion in the Supabase adapter.

Use this record as input to the full tree and module map in issue #6.
