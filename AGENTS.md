# AGENTS.md

WhatsApp Financial Bot is a live personal finance service. It provides one private ledger per approved WhatsApp number through a single Cloud Run
webhook. 

## Owner context

- The owner already has mental spending categories. You may reference them
  without first defining the taxonomy.
- Prefer GCP Singapore (`asia-southeast1`) or Jakarta (`asia-southeast2`).
  Production currently uses Singapore.

## Project map

| Path | Role |
|---|---|
|`app/`|Legacy tree. Holds the live FastAPI entrypoint and packages until each one moves to `src/`.|
|`src/`|Target tree: `core/domain`, `core/ports`, `core/usecases`, `adapters/inbound`, `adapters/outbound`, `infra`, `dependencies`, `utils`, and `main.py`. See `docs/architecture.md` and ADR 0002.|
|`scripts/check_layers.py`|Dual-root layer and raw-query check (`app/` legacy, `src/` target). Exits 1 on a violation.|
| `supabase/` | Schema for new databases and local SQL migrations. |
| `assets/` | Command reference and stylesheet. |
| `docs/` | Architecture, backend rules, deployment policy, ADR, and the index. |
| `PRODUCT.md` | Product definition, roles, access model, capabilities, and constraints. |
| `GLOSSARY.md` | Canonical domain terms. |
| `issues/`, `.scratch/` | Local design history. Gitignored. Do not treat as durable docs. |
| `.github/workflows/docker-deploy.yml` | Generic CI template. Not wired to this service. |

## Stack

| Area | Choice |
|---|---|
| Language and runtime | Python 3.12. The image uses `python:3.12-slim`. |
| Web framework | FastAPI with uvicorn. Entrypoint `app.main:app`; target `src.main:app`. |
| Database | Supabase Postgres through `supabase-py`. No ORM and no migration tool. |
| Messaging | WhatsApp Cloud API v22.0 through `httpx`. Text only. No template, image, or attachment. |
| Hosting | Google Cloud Run in `asia-southeast1`. Cloud Scheduler runs the daily purge. |
| Validation | Today: FastAPI `Query`, `json.loads` for the signed Meta payload, and database `CHECK` constraints. Target: Pydantic at the inbound edge for transport shape, domain value objects for meaning, and `CHECK` as a backstop. Pydantic is not installed yet.|
| Tests and tooling | No pytest, lint, formatter, typecheck, Makefile, or `pyproject.toml` today. `scripts/check_layers.py` is the only automated check. The target adds `uv`, `pytest`, and `mypy`; do not claim them before they exist.|
| Deployment | Manual `gcloud builds submit` and `gcloud run deploy`. No staging, Secret Manager, or wired CI/CD. |

## Migration state

- `docs/architecture.md` and `docs/rules/backend.md` define the target. `app/`
  is the live legacy tree.
- Move one package at a time. Keep both roots green.
- New features go in `src/`. A fix to an unmigrated package stays in `app/`.
- ADR 0002 holds the module mapping, behavior changes, and migration debt.

## Implementation workflow

1. **Scope.** State the desired output, affected routes or jobs, and the
   change boundary before you edit. Ask the user if expected behavior, edge
   cases, or schema changes are unclear.
2. **Inspect.** Read `docs/architecture.md` and `docs/rules/backend.md`.
   Check the owning package in the target tree, the legacy `app/` code,
   callers, table owner, layer table, migrations, and relevant docs. Look for
   an existing helper before you add code.
3. **Execute.** Make the smallest complete change. Keep new code in the
   package that owns its reason to change. Update every caller. Remove code
   your change makes obsolete. Do not clean unrelated code.
4. **Review.** Audit the diff for a missing owner filter, a missing role
   check, a query in `src/core` or `app.access`, a raw log value, a
   non-idempotent write, a migration-order break, and a stale document.
5. **Verify.** Run the checks below. If a check fails, fix the cause and rerun
   that check. Do not claim completion if a check cannot run; state the exact
   blocker.
6. **Report.** Summarize the delivered output, changed files, schema or API
   impact, verification command and result, and blockers. Work is complete
   only when the requested behavior works end to end and the layer check
   passes.
7. **Governance.** Ask for explicit approval before a commit, a push, a live
   database migration, or a production deploy. Do not commit only to trigger a
   hook.

## Document ownership and conflicts

- `AGENTS.md` defines execution, verification, reporting, and Git approval.
- `docs/architecture.md` defines the service shape, runtime topology, layers,
  table ownership, migrations, and dependency boundaries.
- `docs/rules/backend.md` defines file placement, request flow, transaction
  boundaries, authentication, caching, logging, configuration, and
  verification.
- `docs/deployment.md` defines deployment policy. `DEPLOY.md` holds the
  executable runbook.
- `docs/decisions/` holds architecture decisions. Start with the migration
  overview in ADR 0002. Follow its links to the records that own each rule.
  ADR 0002 supersedes ADR 0001.
- `PRODUCT.md` defines product behavior and constraints. `GLOSSARY.md`
  defines terms. `FLOW.md` records implemented flows.
- `docs/README.md` is the documentation index and record format.
- Code, `supabase/schema.sql`, `supabase/migrations/`, and the route definitions
  are the source of truth for current behavior.

If code, an accepted decision, and a document disagree, name the exact files
and the conflict. Ask the user before you change disputed behavior, a rule, or
an ADR. Never overwrite an ADR silently. Update a document with the change
that makes it true, never before.

A gap between `app/` and the target documents is migration work. Record it in
ADR 0002 or a new ADR. Do not call `docs/architecture.md` or
`docs/rules/backend.md` stale.

## Always

- Read `docs/architecture.md` and `docs/rules/backend.md` before editing.
- Keep writes idempotent or repeatable. Use a conditional update or a
  compensating delete. Do not invent a database transaction.
- Keep logs safe. Never log a message body, a transaction row, a reply text,
  a secret, or a recipient number on an error line.
- Keep the seven environment variables explicit. Use `os.getenv` at the call
  site. Do not add defaults or a settings class.
- Keep migrations forward-only. Never edit an applied migration. Use
  expand-and-contract for a live table.
- Keep `src/core/domain` pure: arguments in, values or `DomainError` out. No
  I/O, clock, environment read, log, or reply text.
- Keep the layer check green in both roots. Do not delete the `app` table
  before `app/` is empty.
- Prefer simple, explicit code over an abstraction. Do not add a fallback,
  silent error swallowing, or a compatibility shim without a decision.
- Keep one convention. Do not add a second way beside an existing one.
- Read DESIGN_THINKING.md before this work. Draw the data flow as a call graph, then write code that IS the graph.
- Read GRAPH_PROTOCOL.md before delegation or implementation. The prompt is the delegated subgraph. The return is the implemented graph.
- Use ASD-STE100 Simplified Technical English.
- Inspect connected code for existing implementations before code changes.
- Keep code easy to change: give each piece one responsibility and avoid abstractions for possible future use.
- Reply start with my name!

<important if="you are writing service, server, firebase related opertion, or backend code that the interface cannot see">

- Read `DESIGN_THINKING.md` before this work. Draw the data flow as a call graph, then write code that IS the graph.

</important>

<important if="you are coordinating subagents or building as a subagent">

- Read `GRAPH_PROTOCOL.md` before delegation or implementation. The prompt is the delegated subgraph. The return is the implemented graph.

</important>
