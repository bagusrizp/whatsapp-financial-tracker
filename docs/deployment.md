# Deployment Convention

`DEPLOY.md` is the executable runbook. This file records the deployment
topology, release gates, and rollback rules. If the two differ, `DEPLOY.md`
holds the commands and this file holds the policy; report the conflict before
you deploy.

## Environments

The project has two runtime stages: local and production. There is no staging
stage, no preview environment, and no per-branch environment.

| Stage | Runtime | URL | Database | Image |
|---|---|---|---|---|
| Local | `uvicorn app.main:app --port 8080`, exposed to Meta through ngrok | ngrok HTTPS URL, path `/webhook` | The live Supabase project in `ap-southeast-1` | Source checkout |
| Production | Cloud Run service `finance-bot` in `asia-southeast1` | `https://finance-bot-<hash>.asia-southeast1.run.app`, path `/webhook` | The same live Supabase project in `ap-southeast-1` | `gcr.io/<GCP_PROJECT_ID>/finance-bot` |

- Local and production share one Supabase project. Local end-to-end tests
  write real rows. Use the owner number, keep the test small, and delete the
  test rows.
- [ADR 0009](decisions/0009-cutover-characterization.md) uses a disposable local
  Supabase database with synthetic data for the cutover harness. This
  database exists only for the automated run.
- Do not create a staging database, a staging Cloud Run service, or a second
  Supabase project without a new decision.
- Cloud Run allows unauthenticated invocations. Meta and Cloud Scheduler do
  not send an IAM token. The application authenticates Meta by HMAC and the
  purge route by `X-Purge-Token`.
- Production uses the default `*.run.app` URL. There is no custom domain, load
  balancer, or SSL configuration in the current deployment.
- The application listens on port `8080`. The Dockerfile hardcodes that port
  and the application does not read `PORT`. This matches the Cloud Run
  default.

## Environment files and secret management

The application reads seven environment variables:

```text
WHATSAPP_VERIFY_TOKEN
WHATSAPP_APP_SECRET
WHATSAPP_PHONE_ID
WHATSAPP_ACCESS_TOKEN
SUPABASE_URL
SUPABASE_KEY
PURGE_TOKEN
```

- `.env` is ignored by Git. `.env.example` holds placeholders only.
- Local setup installs dependencies with global `pip`. The runbook has no
  venv step.
- Local setup copies `.env.example` to `.env`, then fills the values.
- `python-dotenv` is declared but the application never calls
  `load_dotenv()`. The `cp .env.example .env` step alone does not load the
  variables. Export them in the shell, or add a loader as a separate change.
- Production passes the same seven values as plain Cloud Run environment
  variables with `--set-env-vars`. Secret Manager is not used.
- `PURGE_TOKEN` has a second operational copy in the Cloud Scheduler job
  header. Rotate the value in Cloud Run, the scheduler job, and the local
  `.env` together.
- `.dockerignore` excludes `.env`. The Dockerfile does not copy `.env` or any
  other secret file. The image holds `app/` and `requirements.txt` only.
- `SUPABASE_KEY` must be the `service_role` key. Never deploy the `anon` key.
  The `service_role` key bypasses RLS; RLS is enabled with no policies and
  `anon` and `authenticated` hold no table grants.
- Do not add startup validation, a `Settings` class, or
  `pydantic-settings`. The application reads `os.getenv` at the call site. A
  missing variable fails at first use.
- Never write a secret value to a log, a reply, a document, an issue, or a
  screenshot. Record names and roles only.

## Build

The image is built from the repository root:

```bash
python scripts/check_layers.py
python -c "import app.main"
gcloud builds submit --tag gcr.io/<GCP_PROJECT_ID>/finance-bot
```

- The Dockerfile uses `python:3.12-slim`, installs `requirements.txt`, copies
  `app/`, and starts `uvicorn app.main:app` on `0.0.0.0:8080`.
- The image excludes `scripts/`, `docs/`, `assets/`, `supabase/`, and `.env`.
  The layer check never runs in production.
- The runbook uses Container Registry (`gcr.io`), not Artifact Registry.
  Do not mix the two registries.
- The runbook uses the mutable tag `finance-bot`. Record the Cloud Run
  revision name after each deploy. The revision is the rollback unit.
- The deploy command does not set `--min-instances` or `--max-instances`.
  Cloud Run defaults apply.
- There is no CI build. Run the layer check and the import smoke before the
  build.

## Deploy

The production deploy is manual:

```bash
gcloud run deploy finance-bot \
  --image gcr.io/<GCP_PROJECT_ID>/finance-bot \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --set-env-vars "WHATSAPP_VERIFY_TOKEN=..." \
  --set-env-vars "WHATSAPP_APP_SECRET=..." \
  --set-env-vars "WHATSAPP_PHONE_ID=..." \
  --set-env-vars "WHATSAPP_ACCESS_TOKEN=..." \
  --set-env-vars "SUPABASE_URL=..." \
  --set-env-vars "SUPABASE_KEY=..." \
  --set-env-vars "PURGE_TOKEN=..."
```

- Pass all seven variables. The exact command is in `DEPLOY.md` section E3.
- The runbook uses `gcloud builds submit` and `gcloud run deploy`, not a
  GitHub Actions workflow and not a local `docker push`.
- `--allow-unauthenticated` is required for the Meta webhook and the Cloud
  Scheduler call. Do not rely on Cloud Run IAM for either caller.
- The deploy prints the service URL. Copy it for the Meta webhook and the
  scheduler job.
- Record the new revision name and the previous known-good revision before
  you shift traffic.
- After the deploy, update the Meta webhook only if the URL changed. Then run
  the post-release checks.

## Database deployment

Database changes do not run from the application image. Run them manually in
the Supabase SQL Editor in the order in `DEPLOY.md` section A2.

For the existing live project:

1. Record the transaction count, the `[initial balance]` count, and the
   `report all` reply.
2. Run `supabase/migrations/0001-users-and-ownership.sql` **STEP 1**. Type the
   owner number in the SQL Editor. Never save it in a tracked file.
3. Run `0002-access-gate.sql`.
4. Run `0003-owner-pockets.sql`.
5. Run `0004-user-flag.sql`.
6. Deploy the new code.
7. After the deploy serves for some minutes, run `0001` **STEP 3**.
8. Run the verification checks in `DEPLOY.md` section A2.

For a new project, run `supabase/schema.sql` once, then insert the owner row
manually. Do not run `supabase/schema.sql` on the existing live project.

- `supabase/schema.sql` creates the tables for a new project.
- `supabase/migrations/` is excluded from Git. Keep the SQL files on the
  deployment machine.
- Never edit an applied migration. Append the next number.
- Use expand-and-contract for a live table: add a nullable column, backfill,
  deploy code that writes it, then set `NOT NULL`.
- Do not add an ORM, a migration runner, a seed script, or a stored procedure
  without a decision.
- A code rollback does not revert a database change. Use the migration
  rollback steps.

Verification after `0001` **STEP 3**:

```sql
select count(*) from transactions where user_id is null;          -- must be 0
select count(distinct user_id) from transactions;                 -- compare with users
select count(*) from users;                                       -- compare with the user list
select relrowsecurity from pg_class
where relname in ('users', 'transactions', 'invites', 'sender_state', 'pockets');
```

At the `0001` cutover, the user count and the distinct owner count were both
1. Use the current baseline when the database already has more users.

The `report all` reply must match the baseline. The access check must show
`relrowsecurity = true` for all five tables and no grants for `anon` or
`authenticated`.

## Meta webhook

- Local: set the Meta callback URL to the current ngrok HTTPS URL plus
  `/webhook`. The ngrok URL changes between sessions, so update Meta each
  time.
- Production: set the callback URL to the Cloud Run URL plus `/webhook`.
- Use the same `WHATSAPP_VERIFY_TOKEN` in Meta and the Cloud Run revision.
- Subscribe to the `messages` field.
- `GET /webhook` answers the verification challenge. `POST /webhook`
  verifies `X-Hub-Signature-256` over the raw body.
- The bot sends no template, image, or attachment. Do not add a Meta template
  for this product.

## Scheduled purge

Cloud Scheduler owns the daily purge. The job is:

```bash
gcloud scheduler jobs create http finance-bot-purge \
  --location=asia-southeast1 \
  --schedule="0 3 * * *" \
  --time-zone="Asia/Jakarta" \
  --uri="https://finance-bot-<hash>.asia-southeast1.run.app/tasks/purge" \
  --http-method=POST \
  --headers="X-Purge-Token=<PURGE_TOKEN>"
```

- The job calls `POST /tasks/purge` once a day at 03:00 `Asia/Jakarta`.
- The route returns `{"purged": <n>, "numbers": [...]}`.
- A missing or wrong token returns `403`.
- The purge skips every `admin` row and is safe to repeat. A missed day loses
  nothing; the next run finds the same users.
- Run the job once after creation and confirm `{"purged": 0, "numbers": []}`
  when no user is due.
- Pause the job while you investigate a purge fault:
  `gcloud scheduler jobs pause finance-bot-purge --location=asia-southeast1`.

## CI/CD and promotion

There is no wired CI/CD pipeline. The deployment is manual.

`.github/workflows/docker-deploy.yml` is a generic template. It declares:

- Branches `staging` and `main`.
- Service name `my-service`.
- Region `asia-southeast2`.
- Artifact Registry repository `app-images`.
- Staging and production Cloud Run services.
- An `APP_STAGE` variable that the application does not read.
- A placeholder test step that runs `echo`.

None of those values apply to this product. The file carries no application
secrets. Do not rely on it to build, test, or deploy this service.

The current promotion path is:

1. Run the local checks and the ngrok end-to-end flow.
2. Apply the database migrations in the live order.
3. Build and deploy manually.
4. Run the post-release checks.

- There is no automated test suite. `scripts/check_layers.py` is the only
  automated check.
- Commits and pushes need explicit user approval. Do not commit only to
  trigger a hook or a deploy.
- The current deployment path does not depend on branch protection,
  pull-request checks, or a release branch.
- If CI/CD is added, it needs a new decision, real checks, a deploy identity,
  and an update to this file. Do not repurpose the generic workflow as-is.

## Release gates

For the [ADR 0009 cutover](decisions/0009-cutover-characterization.md), pass the
characterization harness at each migration phase and pass the local route
checks before deployment.

Before a production deploy, confirm:

- `python scripts/check_layers.py` exits 0. The current baseline is 49
  modules, 0 layer violations, and 0 raw queries.
- `python -c "import app.main"` succeeds.
- The local server starts and `/docs` shows `GET /webhook`, `POST /webhook`,
  and `POST /tasks/purge`.
- The local ngrok flow passes: menu, expense, report, pocket save and
  withdraw, owner invite, second-user join, and isolation.
- The database migrations are applied in the order in section A2, and the
  verification queries pass.
- The Cloud Run revision has all seven variables. `SUPABASE_KEY` is the
  `service_role` key.
- The Meta webhook is verified and subscribed to `messages`.
- The scheduler job exists, uses `Asia/Jakarta`, and has the current
  `PURGE_TOKEN`.
- The previous known-good Cloud Run revision is recorded.
- No secret is in the diff, the image, or the build output.

The runbook records the migration baseline before step 1: transaction count,
`[initial balance]` count, and the `report all` reply. Use that baseline, not
an old number.

## Post-release checks

For the [ADR 0009 cutover](decisions/0009-cutover-characterization.md), send `menu`
from the owner phone and confirm the admin menu. For this cutover, that
fulfills the WhatsApp checks below. Use the remaining post-release checks
for the deployed service.

- Open the Cloud Run URL plus `/docs`. Confirm the three routes.
- Send `menu` from the owner phone. The Cloud Run revision must answer.
- Send one expense and one `report`. The report must include the new row.
- Confirm the new transaction carries the owner's `user_id`.
- Ask a second approved user for `report`. The owner's totals must not
  appear.
- Read Cloud Logging. Confirm `[INFO] inbound type=text` lines and no
  `[ERROR]` lines.
- Run the scheduler job once. Confirm the JSON reply and the
  `[INFO] purge run=...` line.
- Confirm the Cloud Run revision serves 100 percent of traffic.
- Do not check for a `/health` route. The service has none. Use `/docs`, the
  logs, and a real message.

## Rollback

### Application rollback

Cloud Run revisions are the rollback unit. Record the current revision before
every deploy.

```bash
gcloud run revisions list --service=finance-bot --region=asia-southeast1
gcloud run services update-traffic finance-bot \
  --region=asia-southeast1 \
  --to-revisions=<previous-revision>=100
```

- A traffic shift restores the container image and the environment variables
  of that revision.
- If a new environment variable is missing from the previous revision, the
  application fails at first use. Update the variable or deploy a fixed
  revision.
- A code rollback does not revert database rows, schema changes, or the
  Cloud Scheduler job.
- Do not delete data to roll back code.

### Database rollback

The database rollback follows the migration that changed it.

- `0001` after **STEP 1**: drop the `user_id` column and the `users` table,
  or leave them. The old application ignores both.
- `0001` after **STEP 3**: run
  `alter table transactions alter column user_id drop not null;` before you
  shift traffic to code that does not write `user_id`.
- `0002`, `0003`, and `0004`: a code rollback does not need a schema rollback.
  The old code ignores the new tables and columns. Do not drop live data
  without a backup and a new migration.
- Both `0001` backfills are idempotent. A wrong owner value is corrected by
  one more `update`.
- Never edit an applied migration. Add a forward migration.

### Scheduler and Meta rollback

- Pause the scheduler job while you investigate a purge fault. Resume it after
  the fix.
- If the production webhook fails, point Meta back to the previous Cloud Run
  URL or to ngrok for a local test. Do not leave the production webhook on a
  temporary ngrok URL.
- Rotate `PURGE_TOKEN` in Cloud Run, the scheduler header, and the local
  `.env` together. A mismatch returns `403`; the route does not fall back.

## Operations

- Cloud Logging is the only runtime log surface. There is no SSH, APM,
  configured alerting, or audit log.
- The application uses `print` lines, not the `logging` module. Keep the safe
  formats in `docs/rules/backend.md`.
- Do not log a message body, a transaction row, a reply text, a secret, or a
  recipient number on an error line.
- There is no `/health` route, custom domain, Secret Manager, or staging
  environment. Those are optional future work in `DEPLOY.md` section F. Do
  not describe them as current.
- The image copies only `app/` and `requirements.txt`. The layer check and the
  design records stay on the developer machine.
- Keep `.env.example` in sync with the seven variables.
- Do not run `supabase/schema.sql` on the existing project.

## Sources

- `DEPLOY.md` for the executable setup, migration, deploy, and QA commands.
- `docs/architecture.md` for the service topology and package boundaries.
- `docs/rules/backend.md` for runtime, logging, and configuration rules.
- `PRODUCT.md` for the deployment constraints and the two-stage runtime.
- `docs/decisions/0001-package-by-feature-restructure.md` for the image and layer
  decisions.

The documentation index is `docs/README.md`.
