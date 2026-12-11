# Backend Rules (FastAPI - Hexagonal Architecture)

These rules apply to the FastAPI application under `src/`.

The structure below is the target layout. Do not reorganize unrelated existing code to match it during feature work.

## Core and adapters

Separate business logic (`core/`) from external interfaces (`adapters/`). Inbound adapters receive external requests (such as HTTP webhooks from WhatsApp or Telegram) and call core use cases. Outbound adapters implement core port contracts to connect to external databases or services (such as Supabase or Google Sheets).

Put feature code under `src/core/` and external implementations under `src/adapters/`:

```
src/
├── main.py
├── core/
│   ├── domain/
│   │   └── <entity>.py
│   ├── ports/
│   │   ├── inbound.py
│   │   └── outbound.py
│   └── usecases/
│       └── <usecase_name>.py
├── adapters/
│   ├── inbound/
│   │   ├── router.py
│   │   └── <channel_webhook>.py
│   └── outbound/
│       └── <provider_repo>.py
├── infra/
├── dependencies/
└── utils/

```

* `core/domain/` contains pure business entities, value objects, state transitions, and domain rules.

* `core/ports/` contains Python `Protocol` or `ABC` interfaces that define inbound use case contracts and outbound repository/service contracts.

* `core/usecases/` contains application workflows that orchestrate domain entities and call outbound port interfaces.

* `adapters/inbound/` contains FastAPI `APIRouter` modules, webhook parsers, request/response DTOs, and HTTP status codes. Aggregate routes in `src/adapters/inbound/router.py` before mounting in `src/main.py`.

* `adapters/outbound/` contains concrete implementations of outbound ports, such as database queries, ORM models, storage uploads, and external API calls.

* `src/infra/` contains shared database engines/sessions, third-party SDK clients (such as Supabase or Google Sheets clients), and configuration (`Settings`). Initialize external clients in one shared place.

* `src/dependencies/` contains FastAPI `Depends` providers that wire concrete outbound adapters into core use cases based on configuration.

* Use `src/utils/` for shared helpers only when more than one component needs them. Do not create empty directories or helpers for future use.

## Dependency direction

* Dependencies must point inward: `adapters/` and `dependencies/` can import `core/`, but `core/` must never import `adapters/`, `infra/`, `dependencies/`, or FastAPI primitives (`Request`, `Response`, `HTTPException`, `Depends`).

* Inbound adapters validate external payloads via Pydantic schemas, extract primitive or domain inputs, invoke a core use case, and map domain results to channel-specific responses.

* Outbound adapters implement `core/ports/` interfaces and handle database-specific errors, mapping them to domain exceptions when necessary.

* Shared infrastructure (`infra/`, `utils/`) must not import `core/` or `adapters/`. Avoid circular dependencies.

## Import convention

Do not add re-export logic in `__init__.py` barrel files; keep `__init__.py` empty when needed for package resolution. Import application code directly from its defining module file (e.g., `from src.core.usecases.<usecase_name> import ...`).