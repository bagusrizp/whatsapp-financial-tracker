# Deployment Guide — WhatsApp Financial Tracker

Follow this document from top to bottom. Each section must be completed in order.

---

## A. Supabase (database)

### A1. Create project

1. Go to [supabase.com](https://supabase.com) and sign in.
2. Click **New project**.
3. Fill in:
   - **Name**: `finance-tracker`
   - **Database Password**: generate one and save it
   - **Region**: `ap-southeast-1` (Singapore)
4. Click **Create project**. Wait ~2 minutes.

### A2. Create the tables (existing project)

This project is already live. Do not run `supabase/schema.sql`; that file creates the tables for a new project.

Run these files in the Supabase **SQL Editor**, in order:

1. `supabase/migrations/0001-users-and-ownership.sql` **STEP 1** — replace `<owner digits>` with the owner's WhatsApp number in digits-only form (for example `6281234567890`). Never save the number in a file.
2. `supabase/migrations/0002-access-gate.sql`.
3. `supabase/migrations/0003-owner-pockets.sql`.
4. `supabase/migrations/0004-user-flag.sql`.

Record the baseline immediately before step 1:

```sql
select count(*) from transactions;
select count(*) from transactions where description = '[initial balance]';
```

Save the `report all` reply on your machine. After step 1, `report all` must match it.

Then deploy the new code (section E). After the deploy has served for some minutes, run `0001` **STEP 3**:

```sql
update transactions
set user_id = (select id from users where role = 'admin' order by created_at limit 1)
where user_id is null;

alter table transactions alter column user_id set not null;
```

For a brand-new project, run `supabase/schema.sql` once, then insert the owner row yourself. The owner number never enters a tracked file.

Verify:

```sql
select count(*) from transactions where user_id is null;          -- 0
select count(distinct user_id) from transactions;                 -- 1
select count(*) from users;                                       -- 1
select relrowsecurity from pg_class
where relname in ('users', 'transactions', 'invites', 'sender_state', 'pockets');
```

### A3. Get credentials

1. Go to **Settings** → **API** (in the left sidebar).
2. Copy these two values — you will need them in section C:
   - **Project URL** (e.g. `https://xxxxxxxxxxxx.supabase.co`)
   - **service_role key** (starts with `eyJ...` — use the **service_role** one, NOT the anon key)

---

## B. Meta / WhatsApp (messaging)

### B1. Create a Meta App

1. Go to [developers.facebook.com](https://developers.facebook.com).
2. Click **My Apps** → **Create App**.
3. Choose **Business** as the app type.
4. Fill in:
   - **App Name**: `Finance Tracker`
   - **Contact Email**: your email
5. Click **Create App**.

### B2. Add WhatsApp product

1. In your app dashboard, scroll to **Add Product**.
2. Click **Set up** under **WhatsApp**.
3. You will see the **WhatsApp** section in the left sidebar.

### B3. Get a test phone number

1. In the left sidebar, go to **WhatsApp** → **API Setup**.
2. Under **Step 1: Select a phone number**, you will see a test phone number (e.g. `+1 555 123 4567`).
3. This is the number people send messages TO.
4. Under **Step 2: Add a recipient number**, add your own WhatsApp number and verify it.
5. Under **Step 3: Send a test message**, send yourself a template message to confirm it works.

### B4. Get a permanent access token

The default token expires in 24 hours. You need a permanent one.

1. Go to [business.facebook.com/settings](https://business.facebook.com/settings).
2. In the left sidebar, go to **Users** → **System Users**.
3. Click **Add** → fill in a name (e.g. `finance-bot`) → **Create**.
4. Click **Add Assets** on the new user → **Apps** → select your Finance Tracker app → give **Admin** access.
5. Click **Generate new token** → select your app → check all permissions → **Generate**.
6. **Copy the token immediately** — it is shown only once.

### B5. Collect all Meta credentials

You need these four values for section C:

| Value | Where to find it |
|---|---|
| **Phone Number ID** | WhatsApp → API Setup → Phone Number ID (numbers only, e.g. `123456789012345`) |
| **Access Token** | From step B4 above |
| **App Secret** | App Settings → Basic → App Secret (32 hex characters) |
| **Verify Token** | Make up your own random string (e.g. `my-secret-verify-123`) |

---

## C. Local machine (development)

### C1. Clone and set up

```bash
cd ~/Documents/personal_projects/financial_chatbot
```

### C2. Create .env file

Copy the example and fill in the real values from sections A and B:

```bash
cp .env.example .env
```

Edit `.env` with your text editor. The file should look like this:

```
WHATSAPP_VERIFY_TOKEN=my-secret-verify-123
WHATSAPP_APP_SECRET=a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
WHATSAPP_PHONE_ID=123456789012345
WHATSAPP_ACCESS_TOKEN=EAA...your-long-token...

SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJ...your-service-role-key...

PURGE_TOKEN=your-long-random-purge-token
```

### C3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### C4. Verify it starts

```bash
uvicorn app.main:app --port 8080
```

Open `http://localhost:8080/docs` in your browser. You should see the FastAPI docs page with three routes: `GET /webhook`, `POST /webhook`, and `POST /tasks/purge`. Stop the server (Ctrl+C).

---

## D. Local test with ngrok (end-to-end)

### D1. Install ngrok

1. Sign up at [ngrok.com](https://ngrok.com) (free tier is enough).
2. Download ngrok for Windows.
3. Follow the "Connect your account" step — it gives you an authtoken.
4. Run: `ngrok config add-authtoken YOUR_TOKEN`

### D2. Start the bot

Terminal 1:
```bash
cd ~/Documents/personal_projects/financial_chatbot
uvicorn app.main:app --port 8080
```

### D3. Start ngrok

Terminal 2:
```bash
ngrok http 8080
```

You will see output like:
```
Forwarding  https://abc123.ngrok-free.app -> http://localhost:8080
```

Copy the **HTTPS URL** (the `abc123` part will be different).

### D4. Configure Meta webhook

1. Go to your Meta App → **WhatsApp** → **Configuration**.
2. Under **Webhook**, click **Edit**.
3. Set **Callback URL** to `https://abc123.ngrok-free.app/webhook`
4. Set **Verify Token** to the value in your `.env` (`WHATSAPP_VERIFY_TOKEN`).
5. Click **Verify and Save**. You should see a green checkmark.
6. Under **Webhook Fields**, click **Manage** and subscribe to `messages`.

### D5. Send a test message

1. Open WhatsApp on your phone.
2. Send a message to the test phone number (from step B3):
   ```
   menu
   ```
3. An unregistered number gets the invite refusal. From the owner number, create a code:
   ```
   invite owner 30d
   ```
4. From the second number, redeem the code:
   ```
   join <CODE> Owner
   ```
5. The bot should reply with the welcome line and the menu index.
6. Try logging an expense:
   ```
   expense 50rb food lunch at hawker
   ```
7. Check the report:
   ```
   report
   ```
8. Create a pocket and save to it:
   ```
   pocket add travel liburan
   save 3jt travel
   report travel
   ```

### D6. Troubleshooting

| Problem | Check |
|---|---|
| Meta doesn't verify webhook | Is ngrok running? Is the ngrok URL exactly right (including `/webhook`)? Is the verify token the same in `.env` and Meta dashboard? |
| Bot doesn't reply | Look at the uvicorn terminal for errors. Is `.env` filled in? Are all 7 env vars present? |
| Supabase errors | Check the service_role key (not anon key). Did all four migrations run (step A2)? |
| WhatsApp send fails | Is the access token still valid (dev tokens expire in 24h)? Is the phone number ID correct? |

---

## E. Deploy to Cloud Run (production)

### E1. Prerequisites

1. Install the [gcloud CLI](https://cloud.google.com/sdk/docs/install).
2. Run `gcloud init` and select your project.
3. Enable required services:
   ```bash
   gcloud services enable run.googleapis.com containerregistry.googleapis.com cloudscheduler.googleapis.com
   ```

### E2. Build and push the Docker image

```bash
cd ~/Documents/personal_projects/financial_chatbot
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/finance-bot
```

Replace `YOUR_PROJECT_ID` with your GCP project ID.

### E3. Deploy to Cloud Run

```bash
gcloud run deploy finance-bot \
  --image gcr.io/YOUR_PROJECT_ID/finance-bot \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --set-env-vars "WHATSAPP_VERIFY_TOKEN=my-secret-verify-123" \
  --set-env-vars "WHATSAPP_APP_SECRET=a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6" \
  --set-env-vars "WHATSAPP_PHONE_ID=123456789012345" \
  --set-env-vars "WHATSAPP_ACCESS_TOKEN=EAA...token..." \
  --set-env-vars "SUPABASE_URL=https://xxxxxxxxxxxx.supabase.co" \
  --set-env-vars "SUPABASE_KEY=eyJ...key..." \
  --set-env-vars "PURGE_TOKEN=your-long-random-purge-token"
```

> **Tip**: For better security, use Secret Manager instead of `--set-env-vars`. But for a first deploy, env vars are simpler.

After deploy, Cloud Run prints a URL like:
```
https://finance-bot-xxxxxxxxx.asia-southeast1.run.app
```

### E4. Point Meta webhook at Cloud Run

1. Go to your Meta App → **WhatsApp** → **Configuration** → **Webhook**.
2. Change the **Callback URL** from the ngrok URL to:
   ```
   https://finance-bot-xxxxxxxxx.asia-southeast1.run.app/webhook
   ```
3. Keep the same **Verify Token**.
4. Click **Verify and Save**.

### E5. Create the daily purge job

> Purge policy moved to `PRODUCT.md` (`Removal`) and `GLOSSARY.md` (`Purge`).

1. Generate a long random token and set the same value in Cloud Run and `.env`.
2. Create one Cloud Scheduler HTTP job:

```bash
gcloud scheduler jobs create http finance-bot-purge \
  --location=asia-southeast1 \
  --schedule="0 3 * * *" \
  --time-zone="Asia/Jakarta" \
  --uri="https://finance-bot-xxxxxxxxx.asia-southeast1.run.app/tasks/purge" \
  --http-method=POST \
  --headers="X-Purge-Token=your-long-random-purge-token"
```

3. Run it once and check the reply:

```bash
gcloud scheduler jobs run finance-bot-purge --location=asia-southeast1
```

The route returns `{"purged": 0, "numbers": []}` when no user is due.

### E6. Final test

1. Stop ngrok and the local uvicorn server.
2. Send `menu` to the WhatsApp number.
3. The bot replies from Cloud Run.
4. Send `invite test 30d`, then `join <CODE>` from a second approved phone.
5. Send `report` from the second phone. The owner's totals must not appear.

---

## F. Optional improvements (not required for v1)

- **Secret Manager**: Move credentials out of `--set-env-vars` into Google Secret Manager.
- **Health check endpoint**: Add a `GET /health` route returning 200 so Cloud Run can monitor uptime.
- **Logging**: Set up Cloud Logging to see errors without SSH.
- **Domain**: Map a custom domain to Cloud Run instead of the `.run.app` URL.

---

## File map

See `docs/architecture.md` (Package layout) and `AGENTS.md` (Project map).

The image copies only `app/` and `requirements.txt`. `scripts/`, `docs/`, `assets/`, and `supabase/` stay outside the image, so the layer check never runs in production.
