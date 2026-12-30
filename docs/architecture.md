# Architecture Convention

## Backend & Service Convention

The financial chatbot uses Python and FastAPI. It stores ledger data in Supabase Postgres and sends and receives messages through the WhatsApp Cloud API.

The live entrypoint is `app.main:app`. The target layout under `src/` uses ports and adapters. Transport handlers validate input, call core use cases, and map results or errors to responses.

* **Inbound adapters** in `src/adapters/inbound/` handle FastAPI routes, WhatsApp webhook payloads, and HTTP responses. Collect the routes in `src/adapters/inbound/router.py` before mounting them in `src/main.py`.
* **Core Domain & Use Cases:** Belong in `src/core/domain/` (pure business entities, value objects, state transitions, and domain rules) and `src/core/usecases/` (application workflows that orchestrate domain entities and call outbound ports).
* **Port Contracts (Interfaces):** Belong in `src/core/ports/` (`inbound.py` and `outbound.py` using Python `Protocol` or `ABC` interfaces).
* **Outbound adapters** in `src/adapters/outbound/` run Supabase queries and send replies through the WhatsApp Cloud API.
* **Shared infrastructure** in `src/infra/` initializes external clients. The target startup configuration is described in [ADR 0007](decisions/0007-startup-settings.md).
* **Dependency Injection & Shared Utilities:** FastAPI `Depends` providers that wire concrete outbound adapters into core use cases belong in `src/dependencies/`. Stateless helpers used by multiple components belong in `src/utils/`.

> **Migration Policy:** This is the target structure, not a claim that all existing files conform to it. Defer unrelated cleanup to a dedicated session. Move or refactor existing modules only when required by the active task, and update all callers, mocks, and integration tests together.

### Schemas, Migrations & Invariants

* **Database migrations:** Keep local SQL files under `supabase/migrations/`.
  Use `supabase/schema.sql` to create the tables in a new project.
  Add a new file for each change. Never edit an applied migration.
* **Generated Artifacts:** Generated database types or OpenAPI client schemas (if used) belong in `src/generated/` from Supabase schemas or OpenAPI specs. Commit generated files so CI and strict type-checking (`mypy`) succeed without running codegen first. The project currently uses no Supabase
  type generation.
* **System invariants** include the WhatsApp webhook payload format, duplicate detection for transaction writes, sender authorization, and ledger ownership. Keep the database schema compatible during each package move.

## Dependency & Boundary Convention

* **Inward Dependency Flow:** Dependencies flow strictly inward: `src/adapters/` and `src/dependencies/` can import `src/core/`, but `src/core/` must never import `src/adapters/`, `src/infra/`, `src/dependencies/`, or FastAPI primitives (`Request`, `Response`, `HTTPException`, `Depends`). Shared infrastructure (`src/infra/`, `src/utils/`) must not import `src/core/` or `src/adapters/`.
* **Package & Barrel Policy:** Avoid circular imports across modules. Do not add re-export logic in `__init__.py` barrel files; keep `__init__.py` empty when needed for package resolution. Import application code directly from its defining module file (e.g., `from src.core.usecases.<usecase_name> import ...`).

## Rules and Records

* Follow the [backend rules](rules/backend.md) for module boundaries, dependency direction, and import conventions.
* Review the [decision index](README.md#decision-records) before changing schemas, port contracts, or webhook interfaces.
* Code and tests describe current behavior; these conventions define the target organization. See `AGENTS.md` (or `CONTRIBUTING.md`) for document ownership and conflict handling.
* **Conflict Protocol:** If a proposed change conflicts with an accepted decision record or port/API contract, flag the conflict and confirm with the user before proceeding. Update decision records only after explicit approval—never overwrite them silently.
