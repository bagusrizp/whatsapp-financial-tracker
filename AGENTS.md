# Repository Guidelines

## Project Overview

Invite-only multi-user WhatsApp cashflow tracker, built as a portfolio side project that friends and family now use (see `MISSION.md`). A user messages the bot in English or Bahasa Indonesia — e.g. `expense 50rb food lunch` — and the bot records a categorized transaction in Supabase and replies with a confirmation or report. **WhatsApp is the only interface**: no web dashboard, no self-serve signup, no CI/CD, no budgets/forecasting.

- Identity is the WhatsApp number (`msg["from"]`, digits only). Each approved number owns an isolated ledger.
- Access comes from a single-use invite code. The owner creates codes with `invite`; a stranger redeems one with `join <CODE>`.
- One user holds `role = 'admin'`: the owner. The owner sees names and numbers, never balances.
- Amounts are Indonesian rupiah, often in shorthand (`50rb` = 50,000; `1.5jt` = 1,500,000) or dotted groups (`5.000.000` = 5,000,000).
- Domain vocabulary and invariants live in `CONTEXT.md` (keep it in sync when touching domain logic): balances are **computed, never stored**; pockets are per-user data; months are report filters only (no rollover/transition).

## Architecture & Data Flow

Flat, package-less 8-module FastAPI app on Google Cloud Run backed by Supabase Postgres. Modules: `main.py → handlers.py → access.py / ledger.py / parser.py / config.py / db.py / whatsapp.py`.

Inbound message flow (per `FLOW.md` and `.scratch/multi-user-auth/`):

1. Meta POSTs signed JSON to `POST /webhook`.
2. `main.py` reads `await request.body()` **once**, verifies `X-Hub-Signature-256` (HMAC-SHA256 over the raw bytes with `WHATSAPP_APP_SECRET`, via `hmac.compare_digest`); mismatch or empty header → 403.
3. Parses `entry[].changes[].value.messages[]`; iterates all messages; logs `[INFO] inbound type=<type>`; skips non-`text` messages and `value.statuses` receipts.
4. Extracts `whatsapp_number = msg["from"]`, `wamid = msg["id"]`, `body = msg["text"]["body"]`.
5. Idempotency: `db.message_seen(supabase, wamid)` checks `transactions.wamid` globally. A duplicate is skipped silently. The WAMID is globally unique; it is not per user.
6. `process_message(supabase, whatsapp_number, wamid, body)`:
   - `db.find_user` first.
   - Unknown number: `access.join` for `join`/`gabung`/`daftar`, else `access.stranger_reply`. Both may return `None` (silence).
   - Disabled user: refusal line, `[INFO] disabled write number=...`.
   - Registered number sending `join`: `You are already registered.`
   - Admin words: only for `role == 'admin'`; a normal user gets the unknown-command text.
   - `menu`/`help` → English menu index; `bantuan` → Indonesian index. A second word selects one guide (`menu expense`, `bantuan pengeluaran`); an unknown topic lists the valid words. An Admin index adds `menu owner`; a normal user gets the unknown-command text for it.
   - Normal command → build `Ledger(supabase, user["id"])`; dispatch `COMMAND_MAP`; handlers take `(ledger, wamid, rest)`.
   - Returns `str | None`.
7. `main.py` sends the reply via `whatsapp.send_message` only when the reply is not `None`.
8. `POST /tasks/purge` is the daily Cloud Scheduler route. Header `X-Purge-Token` is compared with `PURGE_TOKEN` via `hmac.compare_digest`; bad or missing token → 403. It erases disabled non-admin users older than two months.

`GET /webhook` is the Meta verification handshake: returns raw `hub.challenge` as `text/plain` when `hub.mode == "subscribe"` and the token matches; else 403.

Async split: FastAPI routes and handlers are `async def`; `db.py`, `ledger.py`, and `access.py` make **synchronous** supabase-py calls inline (no executor offload). A fresh Supabase client is created per request via `get_supabase()`.

RLS is enabled on all five tables with no policies. The backend uses the `service_role` key, which bypasses RLS. `anon` and `authenticated` have no table grants. Application-level `user_id` scoping is the enforcement path; `Ledger` owns every `transactions` statement and adds the owner filter.

## Key Directories

- **Root `*.py` files** — the entire app; modules import each other by bare name (no package). Dockerfile does `COPY *.py ./`, so keep modules at root.
- **`assets/`** — `schema.sql` (target DDL), `migrations/0001`–`0004` (live SQL), `command-reference.md` (authoritative command spec), `style.css`.
- **`issues/`** — original design tickets `0000-map.md` through `0007`. Authoritative early history.
- **`.scratch/multi-user-auth/`** — the multi-user map and 12 resolved tickets. This is the design record for tenancy, access, pockets, removal, logging, and docs. It is gitignored.
- **`reference/`** (`whatsapp-webhook-flow.md`, `stack-reference.html`), **`lessons/`**, **`learning-records/`** — research/teaching material; **`reference/stack-reference.html` and `lessons/0001-architecture-overview.html` are STALE** (pre-`issues/0002` schema/grammar). Do not copy schema/env/grammar from them.
- **Root docs** — `CONTEXT.md` (domain glossary), `FLOW.md` (implemented flows), `DEPLOY.md` (runbook, gitignored), `MISSION.md`, `NOTES.md` (standing assistant conventions), `RESOURCES.md`.
- `.env.example` documents the 7 env vars; `.gitignore` excludes `.env`, `issues/`, `reference/`, `lessons/`, `learning-records/`, `DEPLOY.md`, `.scratch/`.

## Development Commands

All docs assume a bash-style shell. The runbook (`DEPLOY.md`) has no venv step — it goes straight to global pip:

```bash
pip install -r requirements.txt
cp .env.example .env        # then fill the 7 vars
uvicorn app.main:app --port 8080
```

On Windows, `tzdata` is installed by `requirements.txt` so `ZoneInfo("Asia/Jakarta")` resolves.

Smoke check: open `http://localhost:8080/docs` and confirm `GET /webhook`, `POST /webhook`, and `POST /tasks/purge` render.

Local end-to-end (DEPLOY.md section D): keep uvicorn running, then `ngrok http 8080`; set the Meta webhook Callback URL to `https://<tunnel>/webhook` with `WHATSAPP_VERIFY_TOKEN`, click Verify and Save, then send `menu` from an approved phone. An unknown phone gets the invite refusal; create a code with `invite` from the owner and send `join <CODE>`.

Database changes are manual SQL in the Supabase SQL Editor. Apply in this order:

1. `assets/migrations/0001-users-and-ownership.sql` STEP 1 (the owner's digits replace `<owner digits>` at run time; never commit the number).
2. `assets/migrations/0002-access-gate.sql`.
3. `assets/migrations/0003-owner-pockets.sql`.
4. `assets/migrations/0004-user-flag.sql`.
5. Deploy the new code (step 2 of 0001).
6. `0001` STEP 3 (`user_id` backfill and `NOT NULL`).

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
  --set-env-vars "SUPABASE_KEY=..." \
  --set-env-vars "PURGE_TOKEN=..."
```

Create one Cloud Scheduler HTTP job, daily at 03:00 Asia/Jakarta, `POST` to `https://<service-url>/tasks/purge` with header `X-Purge-Token: <PURGE_TOKEN>`. There are no lint, format, or test scripts; no Makefile, `pyproject.toml`, or CI config exists.

## Code Conventions & Common Patterns

- **Naming/style**: snake_case modules/functions/vars, UPPER_SNAKE constants, modern typing (PEP 604 `int | None`, builtin generics `list[str]`/`dict[str, tuple[int, int]]`, `re.Pattern` annotations), return types on every function, f-strings exclusively, docstrings on modules and functions, `# --- section ---` banner dividers.
- **Handlers** (`handlers.py`): one async function per normal command, signature `async def handle_x(ledger: Ledger, wamid: str, text: str) -> str`. Register in `COMMAND_MAP` with **bilingual keys** — `expense`/`pengeluaran`/`keluar`, `income`/`pemasukan`/`masuk`, `save`/`tabung`/`simpan`, `withdraw`/`ambil`/`tarik`, `report`/`laporan`/`ringkasan`, `pocket`/`kantong`, `reset`/`hapus`, plus `init`. `menu`/`help`/`bantuan` are special-cased in `process_message`.
- **Owner handlers** (`access.py`): sync functions shaped `(supabase, user, wamid, text) -> str`. `ADMIN_COMMANDS` maps `invite`, `revoke`, `codes`, `users`, `disable`, `enable`, `remove`. Owner words are English only.
- **Ledger** (`ledger.py`): one object per message. It holds the Supabase client and the caller's UUID. Every `transactions` statement carries `.eq("user_id", self._user_id)`. A handler holds no client, so it cannot query without the owner filter. Pockets are also owner-scoped; `pockets()` caches once per message.
- **Access** (`access.py`): owns `invites`, `sender_state`, the `join` flow, and the owner commands. `db.py` owns `users` and the WAMID check. `ledger.py` owns `transactions` and `pockets`.
- **Error handling**: user-facing errors are ordinary reply strings with backticked suggestions. The gate returns `REFUSAL_TEXT`; normal users see `UNKNOWN_COMMAND_TEXT` for owner words. Exceptions are only for Meta-facing failures: 403 (HMAC/token), 400 (bad JSON), 500 (handler crash — Meta retries). `whatsapp.send_message` logs failures and never raises.
- **Logging**: no `logging` module. `main.py` prints `[INFO] inbound type=<type>`, `[INFO] disabled write number=<digits>`, `[ERROR] cmd=<known|unknown> wamid=<id> type=<Class> code=<code|->`. `access.purge` prints `[INFO] purge run=<n> purged=<n>` and `[INFO] purge skip=admin`. `whatsapp.py` prints status, Meta code, subcode, and fbtrace only. **Never log a message body, a sender number in an error line, a transaction row, or a secret.**
- **Parsing** (`parser.py`): one amount regex — optional suffix `rb`|`k` (×1000) or `jt`|`m` (×1,000,000); a dot before exactly three digits is a thousands separator (`5.000.000` → 5,000,000), other dots stay decimal (`50000.00` → 50,000). `match_alias` matches exact-then-prefix (known quirk: short words over-match, e.g. `f` → freelance). Report time filters: this/last week, this/last month, `all`, named month with optional year; default = current month; end-exclusive `.lt` on `created_at`. Month matching is whole-word and accepts full English names.
- **Pockets**: names match `^[a-z0-9_]{1,20}$`; aliases are single lowercase words in the command grammar; the owner migration also carries multi-word aliases. Matching is exact phrase first, then longest prefix, against the caller's rows only. Cap is 20. `rename` rewrites the caller's savings transactions; `remove` requires a zero balance; `reset` keeps pockets; `init` creates a missing pocket and writes `[initial balance]`.
- **Report precedence**: time words → explicit kind word (`income`/`expense` and Bahasa twins) → savings pocket → pocket money → expense category → income category → full report. An explicit kind word outranks a pocket. Pocket money is cumulative as of the report end.
- **Taxonomy** (`config.py`): canonical → alias dicts (`EXPENSE_ALIASES`, `INCOME_ALIASES`) with auto-built reverse maps; aliases are bilingual. **Change categories by editing `config.py` only**; pockets are database rows, not constants. Replies echo canonical English names with `format_rupiah` dot formatting (`Rp 50.000`).
- **Data layer** (`db.py`): helpers take an explicit `supabase: Client` first arg (no globals). `description == "[initial balance]"` is **load-bearing** and **per user**: `Ledger.has_initial_balance` and `Ledger.pocket_money` both key off it — never remove or reuse that marker. `reset` deletes only the caller's rows and reports the count.
- **Access gate**: 10-character Crockford-base32 codes, stored as SHA-256. Single use. `expires_at IS NULL` means forever; default 30 days. Unknown, used, revoked, and expired codes share one reply. Five failed joins in one hour set a 24-hour block; one refusal line per stranger then silence; 20 refusal lines per 24 hours across all strangers.
- **Removal**: `disable` sets `disabled_at`/`disabled_reason`; `enable` clears them. `remove … confirm` deletes in order: transactions, pockets, invites created or used, `sender_state`, then the user. The daily purge skips admins. The only admin cannot be disabled or removed.
- No config classes or pydantic-settings: plain `os.getenv` at call sites, no defaults and no validation — a missing key silently degrades.

## Important Files

|File|Role|
|---|---|
|`main.py`|FastAPI `app`; `GET|POST /webhook`; `POST /tasks/purge`; HMAC verify; WAMID dedupe; safe logs; entry is `main:app` (no `__main__` block)|
|`handlers.py`|`COMMAND_MAP`, normal handlers, report precedence, `process_message` gate and dispatch|
|`access.py`|`invites` and `sender_state`; `join`; stranger limits; owner commands; purge|
|`ledger.py`|`Ledger`: every owner-scoped `transactions` and `pockets` statement|
|`parser.py`|Pure text parsing: `extract_amount`, `match_alias`, category matching, `parse_time_filter`, `format_rupiah`|
|`config.py`|Category alias maps, `MONTH_NAMES`, Asia/Jakarta `WATZ`, fixed replies, English and Indonesian menu guides, owner help block|
|`db.py`|`get_supabase()` factory; `find_user`, `create_user`, `list_users`, `disabled_users_before`, `update_user`, `delete_user`, `message_seen`|
|`whatsapp.py`|Outbound Graph API v22.0 text sends via httpx; safe failure log|
|`assets/schema.sql`|Target DDL: `users`, `transactions`, `invites`, `sender_state`, `pockets`; RLS; revokes|
|`assets/migrations/`|`0001` users/ownership, `0002` access gate, `0003` owner pockets, `0004` user flag|
|`.env.example`|The 7 env vars: six `WHATSAPP_*`/Supabase vars plus `PURGE_TOKEN`|

**Authoritative sources**: code, `.scratch/multi-user-auth/map.md` and its resolved tickets, `issues/0000`–`0007`, `CONTEXT.md`, `FLOW.md`, `DEPLOY.md`, `assets/command-reference.md`, `assets/schema.sql`, `assets/migrations/`. **Stale sources — do not copy schema/env/grammar from them**: `lessons/0001-architecture-overview.html` and `reference/stack-reference.html` describe a pre-`issues/0002` design. Also stale: any claim of single-user sharing, `user_id` being unused, conversation-based SEA pricing, a `/health` route, or a first-message welcome that predates the gate.

## Runtime/Tooling Preferences

- **Python 3.12** (`Dockerfile python:3.12-slim`). Runtime deps only, floor-pinned: `fastapi>=0.110.0`, `uvicorn[standard]>=0.29.0`, `httpx>=0.27.0`, `supabase>=2.3.0`, `python-dotenv>=1.0.0`, `tzdata>=2024.1`.
- **`python-dotenv` is declared but never imported** — nothing calls `load_dotenv()`, so the `.env` copy is not auto-loaded at runtime. Export the vars or add a loader; the runbook's `cp .env.example .env` step alone does not feed the app.
- Hosting: Google Cloud Run (region `asia-southeast1`), port 8080; DB: Supabase Postgres (region `ap-southeast-1`), schema applied in the SQL Editor, `service_role` key. Local E2E uses ngrok.
- WhatsApp Cloud API bills per delivered template message since 1 July 2025. Inbound messages and free-form replies inside the 24-hour customer service window are free. The bot never sends a template, so user count does not add message fees.
- Standing conventions (`NOTES.md`): replies in ASD-STE100 Simplified Technical English; simplicity over engineering; no CI/CD pipelines; no web dashboard.

## Testing & QA

- **No automated tests exist** — no test framework, no dev dependencies, no CI (a deliberate `MISSION.md` constraint). Do not assume pytest is available.
- QA is manual end-to-end, documented in `DEPLOY.md`: local smoke (`uvicorn` + `/docs`), ngrok + Meta verification, `menu` from the owner phone, `invite` + `join` from a second phone when available.
- The design record asks for throwaway scripts against the real database for isolation, gate, pockets, and removal. Create temporary users and rows, assert, then delete in FK order (transactions, pockets, invites, sender_state, users). Delete the script after the run; do not add a permanent suite.
- Manual seams: parser functions over `config.py` maps; `Ledger` methods; the gate replies; the report precedence chain. `reset` wipes only the caller's transactions; use it between manual trials.
- Before a live cutover, record the row count and `report all` reply; after step 1, `report all` must match; after deploy, one small write must carry the owner's `user_id`; after step 3, no `user_id` is null.
