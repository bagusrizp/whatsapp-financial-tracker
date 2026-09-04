# Repository Guidelines

## Project Overview

Single-user WhatsApp cashflow tracker, built as a portfolio side project (see `MISSION.md`). A user messages the bot in English or Bahasa Indonesia — e.g. `expense 50rb food lunch` — and the bot records a categorized transaction in Supabase and replies with a confirmation or report. **WhatsApp is the only interface**: no web dashboard, no multi-user support, no CI/CD, no budgets/forecasting. Ledger is deliberately shared: `user_id` is threaded through handlers but never used, and no user column exists.

- Amounts are Indonesian rupiah, often in shorthand (`50rb` = 50,000; `1.5jt` = 1,500,000).
- Domain vocabulary and invariants live in `CONTEXT.md` (keep it in sync when touching domain logic): balances are **computed, never stored**; pockets (`personal`, `marriage`, `joint`) are mutable; months are report filters only (no rollover/transition).

## Architecture & Data Flow

Flat, package-less 6-module FastAPI app on Google Cloud Run backed by Supabase Postgres (single `transactions` table). `main.py → handlers.py → parser.py / config.py / db.py / whatsapp.py`.

Inbound message flow (per `FLOW.md`, `issues/0006`):

1. Meta POSTs signed JSON to `POST /webhook`.
2. `main.py` reads `await request.body()` **once**, then verifies `X-Hub-Signature-256` (HMAC-SHA256 over the raw bytes with `WHATSAPP_APP_SECRET`, via `hmac.compare_digest`); mismatch or empty header → 403.
3. Parses `entry[].changes[].value.messages[]` (iterate, never assume single-element; skip non-`text` messages and `value.statuses` receipts). Extracts `user_id = msg["from"]`, `wamid = msg["id"]`, `body = msg["text"]["body"]`.
4. Idempotency: any existing `transactions.wamid` row for this message id → skip silently.
5. `process_message` splits the first word, lowercases it, dispatches through `COMMAND_MAP` (`menu`/`help`/`bantuan` → `HELP_TEXT`; unknown → "Not sure what you mean…"). Handlers parse with `parser.py`, read/write Supabase via `db.py`, and return a reply **string**.
6. `main.py` sends the reply via `whatsapp.send_message` (httpx POST to `https://graph.facebook.com/v22.0/{WHATSAPP_PHONE_ID}/messages`) and returns 200. Real user replies are this separate outbound POST — HTTP status codes are only for Meta.

`GET /webhook` is the Meta verification handshake: returns raw `hub.challenge` as `text/plain` when `hub.mode == "subscribe"` and the token matches; else 403.

Async split: FastAPI routes and handlers are `async def`; `db.py` makes **synchronous** supabase-py calls inline (no executor offload). A fresh Supabase client is created per request via `get_supabase()`.

## Key Directories

- **Root `*.py` files** — the entire app; modules import each other by bare name (no package). Dockerfile does `COPY *.py ./`, so keep modules at root.
- **`assets/`** — `schema.sql` (authoritative DDL), `command-reference.md` (authoritative command spec), `style.css` (shared stylesheet for HTML docs).
- **`issues/`** — design-decision tickets `0000-map.md` through `0006-webhook-endpoint.md`. Authoritative design history; closed tickets record a Resolution + Decisions. `0000` is the architecture map.
- **`reference/`** (`whatsapp-webhook-flow.md`, `stack-reference.html`), **`lessons/`**, **`learning-records/`** — research/teaching material; **`reference/stack-reference.html` and `lessons/0001-architecture-overview.html` are STALE** (pre-`issues/0002` schema/grammar — see "Authoritative sources" below).
- **Root docs** — `CONTEXT.md` (domain glossary), `FLOW.md` (implemented flows), `DEPLOY.md` (runbook, gitignored), `MISSION.md`, `NOTES.md` (standing assistant conventions), `RESOURCES.md`. `.env.example` documents env vars; `.gitignore` excludes `.env`, `issues/`, `reference/`, `lessons/`, `learning-records/`, `DEPLOY.md`.

## Development Commands

All docs assume a bash-style shell; the runbook (`DEPLOY.md`) has no venv step — it goes straight to global pip:

```bash
pip install -r requirements.txt
cp .env.example .env        # then fill the 6 required vars
uvicorn main:app --port 8080
```

Smoke check: open `http://localhost:8080/docs` and confirm the `GET /webhook` route renders.

End-to-end (DEPLOY.md section D): keep uvicorn running, then `ngrok http 8080`; in the Meta dashboard set the webhook Callback URL to `https://<tunnel>/webhook` with `WHATSAPP_VERIFY_TOKEN`, click Verify and Save, and send `menu` from the test phone.

Deploy (DEPLOY.md section E; build context must be repo root):

```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/finance-bot
gcloud run deploy finance-bot \
  --image gcr.io/YOUR_PROJECT_ID/finance-bot \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --set-env-vars "WHATSAPP_VERIFY_TOKEN=..." \
  --set-env-vars "WHATSAPP_APP_SECRET=..." \
  --set-env-vars "WHATSAPP_PHONE_ID=..." \
  --set-env-vars "WHATSAPP_ACCESS_TOKEN=..." \
  --set-env-vars "SUPABASE_URL=..." \
  --set-env-vars "SUPABASE_KEY=..."
```

There are no lint, format, or test scripts; no Makefile, `pyproject.toml`, or CI config exists.

## Code Conventions & Common Patterns

- **Naming/style**: snake_case modules/functions/vars, UPPER_SNAKE constants, modern typing (PEP 604 `int | None`, builtin generics `list[str]`/`dict[str, tuple[int, int]]`, `re.Pattern` annotations), return types on every function, f-strings exclusively, docstrings on modules and functions, `# --- section ---` banner dividers (`main.py`, `handlers.py`).
- **Handlers** (`handlers.py`): one async function per command, signature `async def handle_x(supabase: Client, user_id: str, wamid: str, text: str) -> str`. Register in `COMMAND_MAP` with **bilingual keys** — `expense`/`pengeluaran`/`keluar`, `income`/`pemasukan`/`masuk`, `save`/`tabung`/`simpan`, `withdraw`/`ambil`/`tarik`, `report`/`laporan`/`ringkasan`, `reset`/`hapus`, plus `init`. `menu`/`help`/`bantuan` map to `HELP_TEXT` in `config.py`.
- **Error handling**: user-facing errors are ordinary reply strings with backticked suggestions (e.g. `"I couldn't find an amount. Try: \`expense food 50000 lunch\`"`, `"I don't recognize that category. Categories: …"`). Exceptions are only for Meta-facing failures: 403 (HMAC/token), 400 (bad JSON), 500 (handler crash — currently aborts the whole payload batch, so Meta retries). No `logging` module anywhere — the two failure points use `print("[ERROR] ...")`. `whatsapp.send_message` logs failures and never raises.
- **Parsing** (`parser.py`): amount patterns tried in fixed order — `rb`|`k` (×1000), `jt`|`m` (×1,000,000), then raw `\d+(\.\d{1,2})?`. `match_alias` matches exact-then-prefix (known quirk: short words over-match, e.g. `f` → freelance). Report time filters follow a fixed order (this/last week, this/last month, `all`, named month with optional year); report default = current month; time filters use end-exclusive `.lt` on `created_at`.
- **Taxonomy** (`config.py`): canonical → alias dicts (`EXPENSE_ALIASES`, `INCOME_ALIASES`, `POCKET_ALIASES`) with auto-built reverse maps; aliases are bilingual. **Change the taxonomy by editing `config.py` only**; replies echo canonical English names with `format_rupiah` dot formatting (`Rp 50.000`).
- **Data layer** (`db.py`): helpers take an explicit `supabase: Client` first arg (no globals). Balances are computed in Python client-side. `description == "[initial balance]"` is **load-bearing**: the `init` idempotency guard and `pocket_money()` both key off it — never remove or reuse that marker. `init` seeds pockets (`init personal:5jt marriage:3jt`); `reset` deletes every row (no confirmation).
- No config classes or pydantic-settings: plain `os.getenv` at call sites, no defaults and no validation — a missing key silently degrades (HMAC fails, URL becomes `…/None/messages`).

## Important Files

| File | Role |
|---|---|
| `main.py` | FastAPI `app`; `GET|POST /webhook`; HMAC verify (`_verify_signature`); WAMID dedupe; entry is `main:app` (no `__main__` block) |
| `handlers.py` | `COMMAND_MAP` dispatch + per-command handlers — "the bot's behavior lives here" (DEPLOY.md) |
| `parser.py` | Pure text parsing: `extract_amount`, `match_alias`, category/pocket matching, `parse_time_filter`, `format_rupiah` |
| `config.py` | Constant alias maps, `MONTH_NAMES` (Bahasa full + English 3-letter), Asia/Jakarta `WATZ`, `HELP_TEXT` |
| `db.py` | `get_supabase()` factory + query helpers: `pocket_balance`, `pocket_money`, `category_summary`, `all_category_summary` |
| `whatsapp.py` | Outbound Graph API v22.0 text sends via httpx |
| `assets/schema.sql` | Authoritative `transactions` DDL (UUID PK, `type` TEXT+CHECK, `amount NUMERIC(12,2)`, `wamid` UNIQUE, `created_at`) |
| `.env.example` | The 6 required env vars: `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_PHONE_ID`, `WHATSAPP_ACCESS_TOKEN`, `SUPABASE_URL`, `SUPABASE_KEY` (service_role) |

**Authoritative sources**: code, `issues/0000`–`0006`, `CONTEXT.md`, `FLOW.md`, `DEPLOY.md`, `assets/command-reference.md`, `assets/schema.sql`. **Stale sources — do not copy schema/env/grammar from them**: `lessons/0001-architecture-overview.html` and `reference/stack-reference.html` describe a pre-`issues/0002` design (old env names `WHATSAPP_TOKEN`/anon `SUPABASE_KEY`, `INTEGER` amounts, `message_id`/`note` columns, prefix-less grammar). Doc-only claims absent from code: a first-message welcome reply, "Pocket money left:" wording (code says "Pocket money:"), and a `/health` route (never built).

## Runtime/Tooling Preferences

- **Python 3.12** (Dockerfile `python:3.12-slim`; `__pycache__/db.cpython-312.pyc`). Runtime deps only, floor-pinned: `fastapi>=0.110.0`, `uvicorn[standard]>=0.29.0`, `httpx>=0.27.0`, `supabase>=2.3.0`, `python-dotenv>=1.0.0`. No lockfile; installs float to latest.
- **`python-dotenv` is declared but never imported** — nothing calls `load_dotenv()`, so the `.env` copy is not auto-loaded at runtime. When running locally, export the vars or add a loader; the runbook's `cp .env.example .env` step alone does not feed the app.
- Hosting: Google Cloud Run (region `asia-southeast1`), port 8080 (matches Cloud Run's `$PORT`); DB: Supabase Postgres (region `ap-southeast-1`), schema applied in the SQL Editor, service_role key. Local E2E uses ngrok.
- Standing conventions (`NOTES.md`): replies in ASD-STE100 Simplified Technical English (short sentences, one topic each); simplicity over engineering ("one table, one handler, one user"); no CI/CD pipelines (`MISSION.md`); WhatsApp Cloud API conversation-based pricing in SEA (~$0.023/conversation, 1,000 free/mo).

## Testing & QA

- **No automated tests exist** — no test framework, no dev dependencies, no CI (a deliberate MISSION.md constraint). Do not assume pytest is available.
- QA is manual end-to-end, documented as the DEPLOY.md runbook: local smoke (uvicorn + `/docs`), ngrok + Meta dashboard verification, `menu` from the test phone, then a final post-deploy test from Cloud Run.
- `reset`/`hapus` wipes all transactions (`handle_reset` — "used to wipe test data and start fresh"); use it between manual trials.
- If tests are ever added, the natural seams are `parser.py` (pure functions over `config.py` constants) and the db query helpers; pytest would be net-new territory to declare.
- Natural seams for manual verification of parser behavior: `assets/command-reference.md`'s error-reply table and example messages (watch for the two doc/code wording divergences listed above).
