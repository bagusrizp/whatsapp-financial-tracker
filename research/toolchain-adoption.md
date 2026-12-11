# Toolchain adoption: uv, pytest, mypy, and the Cloud Run image

Research for issue #7, `wayfinder:research`. This file supplies the facts
the toolchain phase needs. It changes no application code and makes no
commit. Paths use the target `src/` tree from `docs/architecture.md`.

Current baseline in this repository:

- `requirements.txt` holds six runtime packages. There is no `pyproject.toml`,
  no lockfile, no test suite, and no type checker.
- `Dockerfile` runs `pip install -r requirements.txt`, copies `app/`, and
  starts `uvicorn app.main:app`.
- `python scripts/check_layers.py` scans every `.py` file outside `SKIP_DIRS`,
  maps modules through a hard-coded `LAYERS` table for `app`, and exits `1`
  on a layer violation or a raw `.table()` call in `app.access`.
- 78 of 101 functions are fully annotated today. The unannotated ones are
  concentrated in `app/ledger/store.py` (17), `app/webhook/routes.py` (3), and
  two helpers.

## Decisions

1. `pyproject.toml` plus `uv.lock` are the only dependency source. Delete
   `requirements.txt`; the image installs from `uv.lock` with
   `uv sync --locked`.
2. Tests live in `tests/` outside `src/`, run in `importlib` mode, and do not
   use an asyncio mode at first. Fake the Supabase boundary with in-memory
   ports for unit tests and with an injected `httpx.MockTransport` for adapter
   tests. No live Supabase project and no second project are needed.
3. Use a moderate-plus mypy level: `disallow_untyped_defs` across `src` and a
   stricter set for `src/core`. Do not claim `--strict`. No plugin is
   mandatory; add `pydantic.mypy` only if `Settings` is Pydantic-based.
4. Use `uv sync --locked --no-dev` into `/app/.venv`. Do not use
   `uv pip install --system` and do not point `UV_PROJECT_ENVIRONMENT` at
   `/usr/local`.
5. The image ships `src/` only. Generated types, if adopted, live under
   `src/generated/` and therefore ship inside `src/`. `supabase/` never enters
   the image.
6. Run the layer check with `uv run python scripts/check_layers.py` during
   local verification and as the pre-build gate. Do not run it in the image
   build. Do not add a pre-commit hook in this phase.
7. Use the exact commands in the last section for `AGENTS.md` and `DEPLOY.md`.

## 1. `pyproject.toml` and `uv.lock` replace `requirements.txt`

**Decision: replace, do not coexist.** Commit `pyproject.toml`, `uv.lock`,
and `.python-version`. Delete `requirements.txt`. The image consumes
`uv.lock`; `pyproject.toml` is present only so `--locked` can prove the lock
matches the declared dependencies.

Facts:

- uv requires a `pyproject.toml` to identify the project root. The lockfile
  records the exact resolved versions across platforms and must be committed.
  It is created and updated by `uv lock`, `uv sync`, and `uv run`.
  ([uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/))
- `uv sync --locked` fails if the lockfile is stale instead of rewriting it.
  `--frozen` skips the freshness check. Use `--locked` in verification and in
  the image; use plain `uv lock` when a dependency changes.
  ([uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/))
- uv explicitly recommends against keeping both a `uv.lock` and a
  `requirements.txt`: the lockfile is more powerful and the two drift.
  `uv export --format requirements.txt` exists for external consumers, but its
  output should be generated on demand, not committed.
  ([uv export](https://docs.astral.sh/uv/concepts/projects/export/))
- This is an application, not a distributable package. With no
  `[build-system]`, uv installs only the dependencies, not the project. Set
  `[tool.uv] package = false` to make that explicit and to ignore any future
  build-system table.
  ([uv project configuration](https://docs.astral.sh/uv/concepts/projects/config/))
- Pin the interpreter to the production version. `requires-python` controls
  resolution; `.python-version` selects the interpreter. Use
  `requires-python = ">=3.12,<3.13"` and `.python-version` containing `3.12`.
  ([uv Python versions](https://docs.astral.sh/uv/concepts/python-versions/))

Proposed `pyproject.toml`:

```toml
[project]
name = "whatsapp-financial-tracker"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = [
    "fastapi>=0.110.0",
    "uvicorn[standard]>=0.29.0",
    "httpx>=0.27.0",
    "supabase>=2.34,<3",
    "python-dotenv>=1.0.0",
    "tzdata>=2024.1",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "mypy>=1.10",
]

[tool.uv]
package = false
```

Notes:

- `supabase>=2.34,<3` is the verified floor for the test seam in section 2 and
  for the bundled `py.typed` marker. The lockfile pins the exact patch anyway.
- `python-dotenv` is declared but never imported in `app/`; `DEPLOY.md` says
  the same. Keep it only if the `Settings` phase adds a loader; otherwise drop
  it in the same dependency move.
- `tzdata` is required: `app/parsing/time.py` uses
  `ZoneInfo("Asia/Jakarta")`, and the slim image does not guarantee a system
  timezone database.
- Development dependencies use PEP 735 `[dependency-groups]`, which uv reads;
  the `dev` group is synced by default and excluded with `--no-dev`.
  ([PEP 735](https://peps.python.org/pep-0735/))

`.python-version`:

```text
3.12
```

## 2. pytest layout, asyncio mode, and faking Supabase

**Decision: `tests/` outside `src/`, `importlib` import mode, no asyncio mode
at first, and two fake layers.**

Layout:

```text
tests/
  conftest.py
  unit/
    test_amount_parsing.py
    test_report_precedence.py
  adapters/
    test_supabase_ledger.py
  inbound/
    test_webhook.py
```

Do not add `__init__.py` under `tests/`. pytest's recommended new-project
layout puts tests outside the application, and pytest recommends
`importlib` mode for new projects. A `src` layout is especially recommended
with the default `prepend` mode; `importlib` plus an explicit `pythonpath`
avoids the duplicate-module-name traps.
([pytest good practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html))

```toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
pythonpath = ["."]
addopts = ["--import-mode=importlib", "-ra"]
```

`pythonpath = ["."]` is the pytest setting that makes `import src...` work
without installing the project or setting `PYTHONPATH` by hand.
([pytest reference: pythonpath](https://docs.pytest.org/en/stable/reference/reference.html#confval-pythonpath))

**Asyncio mode: leave it unset.** pytest-asyncio defaults to `strict` when no
mode is configured. The service's synchronous Supabase calls mean the core use
cases stay synchronous. The async surface is only the FastAPI route and the
WhatsApp sender. `fastapi.testclient.TestClient` drives async routes from a
normal synchronous test, so route tests do not need an event loop plugin.
([pytest-asyncio configuration](https://pytest-asyncio.readthedocs.io/en/latest/reference/configuration.html),
[FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/))

If a test must `await` directly later, then and only then add `pytest-asyncio`
to the dev group and set:

```toml
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
```

Do not add the plugin pre-emptively. It adds a second test style for no
current need.

**Faking Supabase without a live project.** The code calls the synchronous
client inline, so the fake must be synchronous too. Use two seams:

1. **Unit tests of use cases: fake the outbound port.** Define the port in
   `src/core/ports/outbound.py` as a `Protocol`, implement it in
   `src/adapters/outbound/`, and inject a small in-memory fake in the test.

   ```python
   class FakeLedger:
       def __init__(self) -> None:
           self.rows: list[dict[str, object]] = []

       def add(self, amount: int, category: str, wamid: str) -> None:
           self.rows.append(
               {"amount": amount, "category": category, "wamid": wamid}
           )
   ```

   Tests assert the returned reply and the fake's rows. This is the default
   for domain and use-case tests and needs no Supabase import.

2. **Adapter tests: fake PostgREST at the HTTP layer.** `supabase-py` accepts
   an injected `httpx.Client` through `ClientOptions(httpx_client=...)`.
   Verified in `supabase` 2.34.1: `SyncClientOptions.httpx_client` is passed
   to the PostgREST client on first use. The public `ClientOptions` alias is
   exported from `supabase`.
   ([supabase `client_options.py`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/lib/client_options.py),
   [supabase `_sync/client.py`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/_sync/client.py),
   [supabase initializing](https://supabase.com/docs/reference/python/initializing))

   ```python
   import httpx
   from supabase import ClientOptions, create_client

   def handler(request: httpx.Request) -> httpx.Response:
       assert request.url.path == "/rest/v1/users"
       assert request.url.params["whatsapp_number"] == "eq.6281234567890"
       return httpx.Response(200, json=[{"id": "u1", "role": "owner"}])

   client = create_client(
       "https://example.supabase.co",
       "test-key",
       options=ClientOptions(
           httpx_client=httpx.Client(transport=httpx.MockTransport(handler))
       ),
   )
   ```

   This exercises the real query builder and the emitted PostgREST request
   without DNS, TLS, credentials, or a project. The URL only has to satisfy
   `create_client`'s shape check; the key only has to be non-empty.
   ([httpx mock transports](https://www.python-httpx.org/advanced/transports/))

   Prefer this over `unittest.mock.Mock` chains. A mock chain asserts how the
   builder was called, not what SQL/HTTP the adapter produced, and it silently
   accepts wrong table names.

**Webhook tests.** Put the Supabase provider behind a FastAPI dependency in
`src/dependencies/`, then use `app.dependency_overrides[get_supabase]` to
return the fake. This is the documented FastAPI seam for external services.
([FastAPI dependency overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/))

The current `app/webhook/routes.py` calls `get_supabase()` inside the handler,
not through `Depends`. The structure phase must move it to the dependency seam
before this test style works; do not monkeypatch module globals in new tests.

## 3. Realistic mypy strictness and plugins

**Decision: moderate-plus, not `--strict`.** Enforce annotations on new code
and on the whole `src` tree, but defer the flags that fight the dynamic
Supabase row types. This is a small codebase: only 23 functions lack complete
annotations today.

Day-one configuration:

```toml
[tool.mypy]
python_version = "3.12"
files = ["src"]
check_untyped_defs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
no_implicit_optional = true
strict_equality = true
warn_unused_configs = true
warn_unused_ignores = true
warn_redundant_casts = true

# Deferred until the adapter boundary returns concrete types:
# warn_return_any, disallow_any_generics, disallow_untyped_calls,
# disallow_subclassing_any, disallow_untyped_decorators,
# no_implicit_reexport, extra_checks

[[tool.mypy.overrides]]
module = ["src.core.*"]
disallow_any_generics = true
disallow_untyped_calls = true
warn_return_any = true
```

Why this level:

- `check_untyped_defs` type-checks function bodies even where an annotation is
  missing, so existing mistakes surface immediately.
- `disallow_untyped_defs` is realistic because the gap is 23 functions, all
  short. It stops new untyped code. mypy's own guidance for existing code is
  to start with a subset, turn on `check_untyped_defs` early, and enable
  `disallow_untyped_defs` on modules that are complete.
  ([mypy existing code](https://mypy.readthedocs.io/en/stable/existing_code.html))
- Full `--strict` is not realistic yet. `supabase-py` returns `APIResponse`
  whose `.data` is effectively `Any`, and the code uses bare `dict` in many
  signatures. `warn_return_any` and `disallow_any_generics` would create noise
  at the adapter boundary before the port types exist. Enable them per module
  (`src.core`) now and globally after the adapters map rows to typed values.
  The `--strict` flag is a bundle of these checks; subtract, do not pretend.
  ([mypy config: strict](https://mypy.readthedocs.io/en/stable/config_file.html))

**Plugins.**

- **None are mandatory.** FastAPI needs no mypy plugin; its decorators and
  `Depends` are typed. `supabase` 2.34.1 ships `py.typed`, and so does
  `postgrest`, so do not add `ignore_missing_imports` for them.
  ([supabase `py.typed`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/py.typed))
- **Only if `Settings` is a Pydantic model**, add the Pydantic plugin:

  ```toml
  [tool.mypy]
  plugins = ["pydantic.mypy"]

  [tool.pydantic-mypy]
  init_typed = true
  init_forbid_extra = true
  warn_required_dynamic_aliases = true
  ```

  ([Pydantic mypy plugin](https://docs.pydantic.dev/latest/integrations/mypy/))
- A Pydantic `BaseSettings` still loads required fields from the environment
  at runtime, while mypy sees them as required constructor arguments. Expect
  one `# type: ignore[call-arg]` on `Settings()` unless every field has a
  default. This is a known limitation, not a configuration mistake.
  ([Pydantic's own mypy fixture](https://github.com/pydantic/pydantic/blob/main/tests/mypy/outputs/pyproject-default_toml/pydantic_settings.py))

If `Settings` is a plain frozen dataclass that reads `os.environ` and raises on
a missing name, none of this applies and there are zero plugins.

## 4. `uv sync` in `python:3.12-slim`

**Decision: `uv sync --locked --no-dev` into `/app/.venv`; put
`/app/.venv/bin` on `PATH`.** Do not use `uv pip install --system`.

Facts:

- uv's Docker guide installs a project with `uv sync --locked`, uses
  `ENV PATH="/app/.venv/bin:$PATH"`, and recommends `--no-install-project` for
  a dependency-only cache layer.
  ([uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/))
- `uv sync --no-dev` excludes the `dev` group; `UV_NO_DEV=1` does the same by
  environment. The lockfile is still the source of truth.
- `uv pip install --system` belongs to the pip interface. It installs into
  system Python and does not apply project/lock semantics unless you export a
  requirements file first, which reintroduces the second dependency source.
- Pointing `UV_PROJECT_ENVIRONMENT` at `/usr/local` does work, but uv warns
  that sync removes extraneous packages and can leave the system Python
  broken. The venv path is one `ENV` line and avoids that class of failure.
  ([uv project environment path](https://docs.astral.sh/uv/concepts/projects/config/))

Proposed multi-stage `Dockerfile` (the uv version matches the local
`uv 0.13.13`; pin the tag or a digest, never `latest`):

```dockerfile
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM python:3.12-slim

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY src ./src

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8080
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

Why these details:

- The builder syncs with only `pyproject.toml` and `uv.lock`, so dependency
  changes do not invalidate a source layer. `package = false` means the
  missing `src/` does not matter.
- `UV_PYTHON_DOWNLOADS=0` forces the base image's 3.12 interpreter; uv will
  not download a different Python at build time.
- `UV_COMPILE_BYTECODE=1` trades a little build time for faster cold start.
- No BuildKit cache mount. Cloud Build's Dockerfile path does not guarantee
  BuildKit, and this dependency set is small. Avoiding `RUN --mount` keeps the
  build portable. ([Cloud Build: build with a Dockerfile](https://cloud.google.com/build/docs/building/build-containers))
- The final stage contains no uv binary, no uv cache, and no compiler.
- Cloud Run injects `PORT` and defaults it to `8080`. The deploy command does
  not pass `--port`, so the hard-coded `8080` preserves current behavior. If
  the service ever changes its port, update both the deploy and the `CMD`.
  ([Cloud Run container configuration](https://cloud.google.com/run/docs/configuring/containers))

`.dockerignore` must add `.venv` (mandatory; a local venv is platform-specific
and must never enter the context), plus `.pytest_cache`, `.mypy_cache`,
`tests`, and `supabase`:

```text
.git
.env
.venv
.pytest_cache
.mypy_cache
**/__pycache__
**/*.pyc
tests
supabase
issues
learning-records
.scratch
```

## 5. Image payload

**Decision: only `src/`.** Generated types, if adopted, are committed under
`src/generated/` and therefore already travel inside `src/`. `supabase/`
never enters the image.

Facts:

- `supabase/migrations/` is the Supabase CLI's migration directory. Migrations
  are applied by the CLI or SQL editor, not by the application at startup.
  Nothing in the runtime reads that directory, so it has no business in the
  image. ([Supabase database migrations](https://supabase.com/docs/guides/deployment/database-migrations))
- The Python type generator writes Pydantic models and `TypedDict` insert or
  update shapes, for example `PublicMovies`, `PublicMoviesInsert`, and
  `PublicMoviesUpdate`. You validate selected rows yourself; `supabase-py`'s
  `.table(name)` is not generic over a schema. Generated types therefore do
  not make the query builder type-safe the way `supabase-js` does.
  ([Supabase Python types](https://supabase.com/docs/guides/api/rest/generating-python-types),
  [supabase `_sync/client.py` `table()`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/_sync/client.py))
- Consequence: do not adopt codegen in the toolchain phase. Hand-write the
  small row shapes at the adapter boundary. If codegen is adopted later, its
  output belongs in `src/generated/`, is committed, and ships automatically
  with `COPY src ./src`. Add `pydantic` as a direct dependency at that point.
- `supabase/` stays out of both the image and `.dockerignore`'s copy set.
  `scripts/`, `tests/`, `docs/`, `assets/`, and `.env` stay out too.

## 6. Where the layer check runs

**Decision: one invocation path, `uv run python scripts/check_layers.py`, at
the local verification gate and before `gcloud builds submit`. Never in the
image build. No pre-commit hook in this phase.**

Facts and consequences:

- The checker needs the source tree and `ast`; it is not runtime code. The
  image build copies only `src/`, so it cannot run there without adding
  `scripts/` to the image, which violates section 5.
- There is no CI in this repository. The release gate is manual: run the check
  after `uv sync --locked` and before the build. A future CI step would call
  the same command before the build, not inside the Dockerfile.
- A `repo: local` pre-commit hook is possible and can call the same command,
  but pre-commit is a new tool that charting did not adopt, and commits here
  require explicit approval. Adding a hook now creates a second invocation
  path for no benefit. If hooks are adopted later, use
  `entry: uv run python scripts/check_layers.py` with
  `pass_filenames: false` and `always_run: true`.
  ([pre-commit local hooks](https://pre-commit.com/#repository-local-hooks))
- `uv run` auto-syncs, so the gate should start with `uv sync --locked`; that
  also proves the lock is current. For a pure lock check, `uv lock --check` is
  equivalent to `--locked`.
  ([uv lock check](https://docs.astral.sh/uv/concepts/projects/sync/#checking-the-lockfile))

**Required script change before uv lands.** `scripts/check_layers.py` walks
`ROOT.rglob("*.py")` and only skips names in `SKIP_DIRS`. After `uv sync`
creates `.venv`, every file under it has no `LAYERS` entry and the checker
reports a violation per file. Before enabling uv, add at least:

```python
SKIP_DIRS = {
    ...,
    ".venv",
    "tests",
    "supabase",
    "research",
}
```

and replace the `app` layer table with the `src` table. Without the
`SKIP_DIRS` change the gate fails on a clean checkout the first time it runs
after `uv sync`.

Keep the checker hand-written. `import-linter` can encode import direction but
cannot check the raw `.table()` rule in `app.access`, and a mypy plugin cannot
see string table names. The current AST script already implements both rules
and has a zero-violation baseline. This closes the map's open question in
favor of the script for `src/`.

## 7. Exact commands for `AGENTS.md` and `DEPLOY.md`

### `AGENTS.md`

Replace the "Tests and tooling" row with:

| Area | Choice |
|---|---|
| Tests and tooling | `uv` project (`pyproject.toml`, `uv.lock`), `pytest` in `tests/`, `mypy` on `src`, `scripts/check_layers.py`. No formatter or Makefile. |

Add or replace the verification step with:

```bash
uv sync --locked
uv run python scripts/check_layers.py
uv run mypy src
uv run pytest
uv run python -c "import src.main"
```

Add to the implementation workflow:

```bash
uv add <package>            # runtime dependency
uv add --dev <package>      # test/type-check dependency
uv lock                     # after editing pyproject.toml by hand
uv lock --upgrade-package <package>
```

Local start:

```bash
uv run uvicorn src.main:app --port 8080
```

Do not tell contributors to activate `.venv`; `uv run` is the interface. Do
not keep a `pip install -r requirements.txt` line anywhere.

### `DEPLOY.md`

Section C3 becomes:

```bash
uv python install 3.12
uv sync --locked
```

Section C4 becomes:

```bash
uv run uvicorn src.main:app --port 8080
```

Section E2 becomes:

```bash
cd ~/Documents/personal_projects/financial_chatbot
uv sync --locked
uv run python scripts/check_layers.py
uv run mypy src
uv run pytest
uv run python -c "import src.main"
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/finance-bot
```

Section E3 is unchanged. The image `CMD` is authoritative; do not add
`--command` or `--args` to `gcloud run deploy`. Cloud Run still supplies the
same seven environment variables.

## Repo changes the toolchain phase must make

- Add `pyproject.toml`, `uv.lock`, `.python-version`.
- Delete `requirements.txt`.
- Add `tests/` and its configuration.
- Replace the `Dockerfile` as in section 4; update `.dockerignore`.
- Update `scripts/check_layers.py`: `src` layer table and the extra
  `SKIP_DIRS` entries.
- Update `AGENTS.md` and `DEPLOY.md` with the commands above.
- Update `docs/deployment.md` where it says the image holds `app/` and
  `requirements.txt`, and where it says local setup uses global `pip`.
- Do not add `supabase/` or generated types to the image.

## Sources

- uv: [project layout](https://docs.astral.sh/uv/concepts/projects/layout/),
  [locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/),
  [project configuration](https://docs.astral.sh/uv/concepts/projects/config/),
  [export](https://docs.astral.sh/uv/concepts/projects/export/),
  [Python versions](https://docs.astral.sh/uv/concepts/python-versions/),
  [Docker](https://docs.astral.sh/uv/guides/integration/docker/),
  [pre-commit](https://docs.astral.sh/uv/guides/integration/pre-commit/).
- pytest: [good practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html),
  [pythonpath](https://docs.pytest.org/en/stable/reference/reference.html#confval-pythonpath),
  [pytest-asyncio configuration](https://pytest-asyncio.readthedocs.io/en/latest/reference/configuration.html).
- mypy: [configuration](https://mypy.readthedocs.io/en/stable/config_file.html),
  [existing code](https://mypy.readthedocs.io/en/stable/existing_code.html).
- Pydantic: [mypy plugin](https://docs.pydantic.dev/latest/integrations/mypy/).
- Supabase: [initializing](https://supabase.com/docs/reference/python/initializing),
  [Python types](https://supabase.com/docs/guides/api/rest/generating-python-types),
  [migrations](https://supabase.com/docs/guides/deployment/database-migrations),
  [`client_options.py`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/lib/client_options.py),
  [`_sync/client.py`](https://github.com/supabase/supabase-py/blob/v2.34.1/src/supabase/src/supabase/_sync/client.py).
- FastAPI: [testing](https://fastapi.tiangolo.com/tutorial/testing/),
  [dependency overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/).
- httpx: [mock transports](https://www.python-httpx.org/advanced/transports/).
- Google Cloud: [Cloud Run containers](https://cloud.google.com/run/docs/configuring/containers),
  [Cloud Build containers](https://cloud.google.com/build/docs/building/build-containers).
- Python packaging: [pyproject.toml guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/),
  [PEP 735 dependency groups](https://peps.python.org/pep-0735/).
