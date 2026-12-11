# Architecture Convention

## Backend & Service Convention

**Financial Chatbot** is a modular backend service built with **Python and FastAPI**. **Supabase (PostgreSQL) and Google Sheets** provide persistence, while **WhatsApp Cloud API and Telegram Bot API** provide messaging interfaces. Run all `uv` CLI, lint, type-check, and `pytest` commands from the repository root.

The service follows a **Hexagonal Architecture (Ports & Adapters)** under `src/`. Keep transport and entry-point handlers thin—they must only validate input, invoke core use cases, and map domain results or errors to channel responses.

* **Inbound Adapters (Transport / Webhooks):** Belong in `src/adapters/inbound/` (FastAPI `APIRouter` modules, WhatsApp/Telegram webhook parsers, request/response DTOs, and HTTP status codes). Aggregate routes in `src/adapters/inbound/router.py` before mounting in `src/main.py`.
* **Core Domain & Use Cases:** Belong in `src/core/domain/` (pure business entities, value objects, state transitions, and domain rules) and `src/core/usecases/` (application workflows that orchestrate domain entities and call outbound ports).
* **Port Contracts (Interfaces):** Belong in `src/core/ports/` (`inbound.py` and `outbound.py` using Python `Protocol` or `ABC` interfaces).
* **Outbound Adapters (Repositories & External Clients):** Belong in `src/adapters/outbound/` (concrete implementations of outbound ports for Supabase queries, Google Sheets operations, storage uploads, and external API calls).
* **Shared Infrastructure & Client Initialization:** Database engines/sessions, third-party SDK clients (Supabase, Google Sheets), and `Settings` configuration belong in `src/infra/`. Initialize external clients in one shared place.
* **Dependency Injection & Shared Utilities:** FastAPI `Depends` providers that wire concrete outbound adapters into core use cases belong in `src/dependencies/`. Stateless helpers used by multiple components belong in `src/utils/`.

> **Migration Policy:** This is the target structure, not a claim that all existing files conform to it. Defer unrelated cleanup to a dedicated session. Move or refactor existing modules only when required by the active task, and update all callers, mocks, and integration tests together.

### Schemas, Migrations & Invariants

* **Database Migrations:** Stored in `supabase/migrations/` (or `migrations/`). Never modify an already-applied migration; always append a new forward migration.
* **Generated Artifacts:** Generated database types or OpenAPI client schemas (if used) belong in `src/generated/` from Supabase schemas or OpenAPI specs. Commit generated files so CI and strict type-checking (`mypy`) succeed without running codegen first.
* **System Invariants:** Preserve WhatsApp and Telegram webhook payload formats, idempotency guarantees for incoming message IDs, user authorization/sender mapping, and backward-compatible database/spreadsheet schemas whenever adapters or use cases change.

## Dependency & Boundary Convention

* **Inward Dependency Flow:** Dependencies flow strictly inward: `src/adapters/` and `src/dependencies/` can import `src/core/`, but `src/core/` must never import `src/adapters/`, `src/infra/`, `src/dependencies/`, or FastAPI primitives (`Request`, `Response`, `HTTPException`, `Depends`). Shared infrastructure (`src/infra/`, `src/utils/`) must not import `src/core/` or `src/adapters/`.
* **Package & Barrel Policy:** Avoid circular imports across modules. Do not add re-export logic in `__init__.py` barrel files; keep `__init__.py` empty when needed for package resolution. Import application code directly from its defining module file (e.g., `from src.core.usecases.<usecase_name> import ...`).

## Rules and Records

* Follow [Backend Rules (FastAPI - Hexagonal Architecture)](financial_chatbot\docs\rules\backend.md) for module boundaries, dependency direction, and import conventions.
* Review relevant Architecture Decision Records (ADRs) under `docs/decisions/` and API/domain specs under `docs/specs/` before altering schemas, port contracts, or webhook interfaces.
* Code and tests describe current behavior; these conventions define the target organization. See `AGENTS.md` (or `CONTRIBUTING.md`) for document ownership and conflict handling.
* **Conflict Protocol:** If a proposed change conflicts with an accepted decision record or port/API contract, flag the conflict and confirm with the user before proceeding. Update decision records only after explicit approval—never overwrite them silently.