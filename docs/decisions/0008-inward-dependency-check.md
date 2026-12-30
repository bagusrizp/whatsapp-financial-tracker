# Enforce inward dependencies with one checker

Status: accepted, 2026-12-30. Resolves the design in [issue #9](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/9).

Extend `scripts/check_layers.py` to check imports and Supabase query
placement. Its Python syntax tree scan can check both rules in one command
without starting the app or installing an import checker. Use mypy for type
checking.

## Target imports

A module can import from its own layer owner and the project owners in its
row. The layer numbers follow [ADR 0006](0006-target-tree-and-module-map.md).
The permitted edges follow the table.

| Layer | Owner | Other allowed project imports |
|---|---|---|
| 0 | `src.utils` | None |
| 1 | `src.core.domain` | `src.utils` |
| 2 | `src.core.ports` | `src.core.domain` |
| 3 | `src.core.usecases` | `src.core.domain`, `src.core.ports`, `src.utils` |
| 4 | `src.adapters.inbound` | `src.core`, `src.utils` |
| 4 | `src.adapters.outbound` | `src.core`, `src.utils` |
| 4 | `src.infra` | None |
| 5 | `src.dependencies` | `src.core`, both adapter owners, `src.infra`, `src.utils` |
| 6 | `src.main` | Both adapter owners, `src.dependencies`, `src.infra` |

Request wiring imports the client factory and the repositories. It passes
the client to each repository. This keeps the two adapter owners and
infrastructure independent. The domain can use the shared calendar helper
for invite expiry and purge eligibility.

Core and shared utilities can import the Python standard library and the
project packages listed above. A third-party import in either area needs an
explicit decision and a checker update. This rule also covers FastAPI
imports such as `Request`, `Response`, `HTTPException`, and `Depends`.

Check absolute and relative Python import statements. Resolve the imported
module in forms such as `from src import infra` so the same rule applies
as for `import src.infra`. Review imports built at runtime in code review.

## Supabase queries

Allow direct `.table(...)` calls in `src/adapters/outbound/supabase/`.
Report them everywhere else in `src/`. Keep the existing restriction on
`app/access/` until cutover. The scan checks the call syntax. Review other
query forms in code review and extend the checker in the change that
introduces a new query form.

## Migration and verification

Scan Python files under `app/` and `src/` during migration. Keep the
legacy layer rules for imports within `app/`. Allow legacy callers to
import migrated modules from `src/`. Reject imports from `src/` into
`app/`.

At cutover, remove the legacy rules and scan only `src/` for layer and
query violations. Also check source and test imports for references to
`app`. Pytest discovers `tests/` separately. Expect zero violations and
an inventory of 55 Python modules in `src/` at the entrypoint switch and 56
in the Settings release, including package markers. [ADR 0010](0010-migration-release-order.md)
sets the release order.
[ADR 0007](0007-startup-settings.md) adds `src/infra/settings.py` to the
55 modules in ADR 0006. The count is a cutover check. The regular checker
reports counts and returns exit code 1 for violations.

Run `python scripts/check_layers.py` from the repository root. After
`uv` adoption, use `uv run python scripts/check_layers.py`. Use that
command in CI when the project has an active workflow. This decision adds
no pre-commit hook.
