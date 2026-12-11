# Package-by-feature app with enforced layers

**Status**: superseded by [ADR 0002](0002-domain-model-and-target-layout.md), 2026-12-10

## Context

The application was eight flat modules at the repo root — `main`, `handlers`,
`access`, `ledger`, `parser`, `config`, `db`, `whatsapp` — imported by bare
name, so any module could import any other. A checker run on that layout
reported one violation, `handlers.py:12 handlers (L4) imports access (L5)`,
and 17 raw Supabase calls inside `access.py`, the module that also decided who
may run what.

The cost showed up as next-feature cost. `handlers.py` held dispatch, reply
text, and report precedence; `access.py` held both the access policy and the
SQL for two tables; `config.py` held aliases, copy, and the clock. Each change
crossed several of those reasons at once, so a diff could not be reviewed as
one decision.

The full design record — target tree, harness, table split, migration order —
was kept in a local tracker, `issues/0008`–`0013`. That tracker is gitignored
and is not part of this repository; this ADR is the durable summary.

## Decision

Adopt a package-by-feature layout under `app/`, with the import direction
enforced by a script instead of by review.

- 11 packages plus `app/main.py`: `texts`, `taxonomy`, `transport`,
  `pockets`, `db`, `parsing`, `ledger`, `commands`, `access`, `conversation`,
  `webhook`, and the entrypoint.
- Prose in `texts/`; category aliases in `taxonomy/`; per-user pocket rules in
  `pockets/` with no client; parsing pure in `parsing/`.
- One command family per module in `commands/`; the gate and owner commands in
  `access/`; dispatch and menu routing in `conversation/`; HTTP in
  `webhook/`; the Graph API send in `transport/`.
- A package imports only its own package or a package at a strictly lower
  layer. `scripts/check_layers.py` holds the table, prints a `module:line`
  violation, and exits 1.
- Every statement against `transactions` and `pockets` lives in `app.ledger`
  and carries the owner filter. Every statement against `users`, `invites`,
  and `sender_state` lives in `app.db`. `app.access` builds no query at all;
  the checker treats `.table(` there as a violation.
- The one deliberate exception to the owner rule is
  `app.ledger.store.message_seen(supabase, wamid)`: a global read of
  `transactions` by WAMID. It runs before the sender is known, so it cannot
  carry an owner filter. Do not add one — it would defeat the dedupe check.

### Layers

| Layer | Package | Role |
|---|---|---|
| 0 | `app` | the package itself |
| 0 | `app.texts` | every user-facing string, as data |
| 0 | `app.taxonomy` | categories, aliases, reverse maps |
| 0 | `app.transport` | Graph API send |
| 0 | `app.pockets` | pocket and alias matching rules, no client |
| 1 | `app.db` | `users`, `invites`, `sender_state` |
| 2 | `app.parsing` | amount, category, time, formatting |
| 3 | `app.ledger` | `transactions` and `pockets`, owner-scoped |
| 4 | `app.commands` | one module per command family |
| 5 | `app.access` | gate, join, stranger limits, owner commands, purge |
| 6 | `app.conversation` | gate dispatch and menu routing |
| 7 | `app.webhook` | routes, HMAC, payload walk, dedupe |
| 8 | `app.main` | `FastAPI` app assembly |

### Table ownership

| Table | Owner | Rule |
|---|---|---|
| `transactions` | `app.ledger` | owner-scoped; `message_seen` is the global exception |
| `pockets` | `app.ledger` | owner-scoped |
| `users` | `app.db` | keyed by the WhatsApp number or the UUID |
| `invites` | `app.db` | hashed code, conditional consume |
| `sender_state` | `app.db` | keyed by the WhatsApp number |

`app.access._erase_user` stays the single deletion coordinator: it calls
`ledger.reset`, `ledger.delete_all_pockets`, `db.invites.delete_many`,
`db.sender_state.delete`, and `db.users.delete` in foreign-key order. It owns
the order, not the SQL.

## What it cost

Measured on the move, `963cdb1^..HEAD`:

- 8 commits, 55 files, +1968/−1428 lines.
- The tree went from 8 flat modules to 11 packages under `app/` plus
  `app/main.py`: 49 modules (37 non-`__init__`), 2747 lines.
- Every import was rewritten; no compatibility shim was kept.
- `Dockerfile` now runs `COPY app ./app` and
  `CMD ["uvicorn", "app.main:app", ...]`; the image ships `app/` and
  `requirements.txt` only, so the checker stays on the developer machine.
- A throwaway characterization harness compared replies and database
  snapshots across the move, then was deleted with the tracker. There is
  still no permanent test suite.
- End state: `python scripts/check_layers.py` reports 49 modules, 0 layer
  violations, 0 raw queries.
- One Cloud Run deploy and the owner-phone smoke were run at cutover.

What it bought: a change now has one home, the import direction is checked
instead of reviewed, and the access package cannot quietly regain SQL.

What it still costs: the checker must be maintained, docs must name packages
rather than modules, and every future cross-package call needs a layer
argument.

## Consequences

- New code belongs in the package that owns its reason to change; a new
  package needs a layer in `scripts/check_layers.py`.
- A query in `app.access` fails the check. Route data access through
  `app.db` or `app.ledger`.
- `app.pockets` stays pure; it may not take a Supabase client.
- `AGENTS.md`, `FLOW.md`, and `DEPLOY.md` describe the tree, not the old
  module list.
