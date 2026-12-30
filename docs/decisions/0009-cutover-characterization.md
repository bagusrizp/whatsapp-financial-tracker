# Characterize behavior before cutover

Status: accepted

Use a temporary characterization harness for [issue #11](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/11). Record the legacy results before the first migration phase. Run the same cases before and after each phase to detect changes to replies and stored data. The purge scans across users, so the harness uses a disposable local Supabase database with synthetic data. This is the test exception in [the deployment policy](../deployment.md#environments).

## Run the cases

```text
Run corpus
  -> start local Supabase and apply the schema for the phase
  -> seed synthetic identities and set the clock
  -> send each command through the phase's conversation entry point
     or call the purge job for a purge case
  -> capture each reply and read the tables after each case that changes data
  -> compare the results with the baseline and approved expectations
  -> destroy the disposable database on success or failure
```

Set the clock to `2026-01-15T10:00:00+07:00` in Jakarta. Seed December and January transactions. Control the timestamps that reports and access rules read, including timestamps set by database defaults. Repeat each run from clean data.

Use four synthetic identities. Start with an admin, two active users with separate ledgers, and a stranger who joins with an invite. Use the new user for disable, enable, and removal cases. Start purge with fresh fixtures. Include a user disabled past the cutoff and a disabled admin. Check that purge removes the eligible user's data and keeps the admin. Check the exact cutoff against the legacy result and the inclusive target rule in [ADR 0004](0004-port-contracts.md).

Cover menu, expense, income, pocket list/add/rename/remove, save, withdraw, report variants, init, and reset. Include stranger refusal and silence, join, disabled-user refusal, and all admin commands: invite, revoke, codes, users, disable, enable, and remove. Check removal preview and confirmation. Check that a non-admin gets the unknown-command reply for an admin command. Give both active users a pocket with the same name. Check that reset removes only the sender's transactions and keeps both pockets. Include duplicate transaction delivery and purge in the corpus.

## Compare results

Compare reply text, including silence, and take a database snapshot after each case that changes data. Capture results before a later reset, removal, or purge can erase them. Read these fields:

| Table | Fields to compare |
|---|---|
| `transactions` | Owner, kind, amount, category or pocket, description, timestamp, Source ID, and origin when the column exists. |
| `pockets` | Owner, name, and aliases. |
| `users` | Synthetic number, display name, role, disabled time, and disabled reason. |
| `invites` | Label, creator, expiry, user who redeemed the invite, time of redemption, and time of revocation. |
| `sender_state` | Synthetic number, failed joins, start of the failure window, block expiry, and time of the last refusal. |

Sort rows in a stable order and use fixture names for generated IDs. Replace a generated invite code in the reply with a fixed placeholder. Verify that it works once. Keep plaintext codes and code hashes out of the saved results.

Keep the legacy baseline fixed. For each approved change, record the case, the phase that introduces the change, its accepted ADR, and the exact new reply and database result. Use those expectations from that phase onward. For example, [ADR 0002](0002-hexagonal-src-migration.md#behavior-changes) requires a rejection and zero transaction writes for `expense 0 food`. A failed case, an unexpected difference, or a run that cannot finish blocks the phase. Fix the cause and rerun before proceeding.

## Check cutover

Before cutover, check the local webhook verification handshake and submit a request with an invalid signature. Verify that the handshake returns the challenge and the invalid signature returns HTTP 403 with no write or send. Use a test secret and a stub WhatsApp sender. Post a signed expense to `POST /webhook`, then replay the identical request with the same Source ID. Require two HTTP 200 responses, one stored transaction, and one captured reply. Exercise `POST /tasks/purge` against the disposable database for the scheduler check.

After deployment, send `menu` from the owner phone and require a reply with the admin menu. This is the production WhatsApp smoke check for this cutover. Use the [release policy](../deployment.md#post-release-checks) for the other post-release checks.

Track the runner and its synthetic baseline under `scripts/` until the migration cutover is complete, then remove both. Issue #11 tracks the design decision. Keep the permanent tests specified in [ADR 0006](0006-target-tree-and-module-map.md).
