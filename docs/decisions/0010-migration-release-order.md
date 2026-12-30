# Verify each package move and deploy Settings separately

Status: accepted, 2026-12-31. Records the decision for [issue #12](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/12).

Capture the behavior of the live entrypoint before moving code. Use two production releases so the owner can verify the new entrypoint before startup validation changes how the service starts.

## Prepare and move packages locally

1. Run the [ADR 0009 harness](0009-cutover-characterization.md) against the legacy app on disposable local Supabase. Save its replies and database results as the fixed baseline.
2. Set up `uv`, pytest, mypy, and the [dual-root layer check](0008-inward-dependency-check.md) before the first package move. Keep production on `app.main:app` throughout these steps.
3. Follow the [module map](0006-target-tree-and-module-map.md) from shared utilities and domain rules through ports, use cases, adapters, infrastructure, request wiring, and the entrypoint. Move one package per commit, with its caller updates and tests. Keep the active entrypoint runnable at every commit.
4. After each move, run `uv run pytest`, `uv run mypy`, and `uv run python scripts/check_layers.py`. Run the harness before and after each migration phase. Compare with the fixed baseline and the approved changes for that phase. A failed or incomplete run or an unexpected difference blocks the next phase.

## Release 1 — switch the entrypoint

In the cutover commit, switch the Docker image to `src.main:app`, remove `app/`, and update the checker and runbook. Require 55 modules in `src/`, zero violations, and zero legacy imports in source and tests. Run the three checks above and `uv run python -c "import src.main"`. Keep the seven environment reads at their call sites for this release.

Use the local route checks in ADR 0009. Verify the webhook challenge, reject an invalid signature with HTTP 403 and no write or send, and exercise the purge route. Post the same signed expense twice. Require two HTTP 200 responses, one stored transaction, and one captured reply.

Both releases use the existing database schema. The Supabase adapter continues to read and write the `[initial balance]` description marker. Check that an initial balance raises the savings pocket balance and leaves pocket money unchanged. A matching user description can still be mistaken for an initial balance. Defer the dedicated origin column and backfill to the separate migration in [ADR 0002](0002-hexagonal-src-migration.md).

## Release 2 — validate settings at startup

After release 1 passes its production checks, add [startup Settings](0007-startup-settings.md) in its own commit and deploy. The target tree now has 56 modules. Repeat the package, import, and phase checks. Start the app with all seven test settings. For missing or blank settings, verify that startup fails and reports only the invalid names. Update the operating docs with the change that makes each instruction true.

## Traffic, rollback, and completion

For each release, deploy the candidate to the existing Cloud Run service at 0% traffic. Confirm it starts. Record the candidate and the previous known-good revision before sending 100% of traffic to the candidate. If startup fails, keep traffic on the working revision.

After the switch, send `menu` from the owner phone and require a reply with the admin menu. Verify the three routes in `/docs`, the logs, the scheduler run, and 100% traffic to the intended revision. If a post-release check fails, restore 100% of traffic to the recorded known-good revision. The [release policy](../deployment.md) gives the rollback command.

Close the migration after the Settings revision serves production, both the harness and production checks pass, `app/` is gone, and the docs match the deployed service. Then remove the temporary harness and its baseline. Keep the permanent tests.
