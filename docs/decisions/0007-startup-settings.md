# Load application settings at startup

Status: accepted, 2026-12-30. Resolves the design in [issue #8](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/8).

Adopt startup validation in the release after production moves to
`src.main:app`. [ADR 0010](0010-migration-release-order.md) amends the original
decision to ship both changes together. This replaces the call-site environment reads for the target
app in [ADR 0005](0005-adapters-and-wiring.md) and adds `src/infra/settings.py`
to the target tree in [ADR 0006](0006-target-tree-and-module-map.md).

## Load and validate

Use a frozen dataclass with an explicit loader. The app needs seven required
strings from one source. The dataclass needs no settings library and lets the
loader control the error text.

- `WHATSAPP_VERIFY_TOKEN`
- `WHATSAPP_APP_SECRET`
- `WHATSAPP_PHONE_ID`
- `WHATSAPP_ACCESS_TOKEN`
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `PURGE_TOKEN`

FastAPI loads the process environment once during lifespan startup, before
it accepts requests. Importing `src.main` requires no environment values.
There are no defaults. Reject missing, empty, and whitespace-only values.
Report all invalid variable names in one startup error. Exclude field values
from the dataclass representation and keep them out of logs and errors.

The deployment must supply the project's Supabase `service_role` key. Startup
checks that `SUPABASE_KEY` is present and nonblank. A local role claim cannot
prove that the key works for the configured project. Startup makes no request
to Supabase, so an outage there does not prevent startup.

## Supply settings to requests

```text
FastAPI startup → load Settings → store Settings on the app instance
Request → provider in src/dependencies/ → read the app's Settings
  → GET /webhook uses the verify token
  → POST /webhook uses the app secret before decoding the payload
  → POST /tasks/purge uses the purge token before database work
  → Supabase factory uses the URL and key for authenticated database work
  → WhatsApp sender uses the phone ID and access token to send replies
```

Pass only the required fields to each consumer. Keep the request-scoped
Supabase client and authentication order from ADR 0005. Core use cases and
ports have no dependency on `Settings`.

## Local run and tests

Cloud Run supplies the seven process variables. For a local run, use
`uv run uvicorn src.main:app --port 8080 --env-file .env`. Uvicorn loads the
file. The settings loader reads the process environment in both cases.

Production uses `create_app()`. Route tests use
`create_app(settings=test_settings)` with `TestClient` and fake values. Test
the loader with a supplied mapping. This covers missing and blank values
without changing the process environment. Test that startup reports only
the invalid variable names and that the object representation hides values.

Update the entrypoint instructions at cutover. Update the settings instructions
in `AGENTS.md`, `DEPLOY.md`, and `docs/deployment.md` with the Settings release. The decision changes startup behavior
and preserves the HTTP contracts and database schema.
