# FLOW.md — Function Flow for Each Use Case

This document shows the flow between functions for each use case.
Use this document to understand how the system works.

## Modules

The system has 11 packages under `app/`, plus the entrypoint `app/main.py`.

| Module | Purpose |
|---|---|
| `app/main.py` | FastAPI app assembly. It is the entrypoint `app.main:app`. |
| `app/webhook/routes.py` | Webhook entry point, purge route, safe logs. It receives messages from Meta. |
| `app/conversation/` | Gate dispatch and menu routing. It finds the command for the first word. |
| `app/commands/` | Normal command handlers and the command table. They execute the commands. |
| `app/access/` | Access gate, invite codes, stranger limits, owner commands, purge. |
| `app/ledger/` | Owner-scoped transaction and pocket queries, and the global WAMID check. |
| `app/parsing/` | Text parsing. It extracts the amount, the category, and the time. |
| `app/db/` | Client factory, user lookups, and the invite and sender-state queries. |
| `app/transport/` | Message sending. It sends replies to WhatsApp. |
| `app/texts/` | Constants. It holds the reply text and the menu guides. |
| `app/taxonomy/` | Constants. It holds the categories and the aliases. |
| `app/pockets/` | Pocket and alias matching rules. It holds no client. |

## Use Case 1: Webhook Verification (GET)

Meta sends a GET request to verify the webhook URL.

Function flow:

1. Meta sends `GET /webhook` with three values: `hub.mode`, `hub.challenge`, and `hub.verify_token`.
2. `webhook_verify()` reads the three values.
3. `webhook_verify()` compares `hub.mode` to `"subscribe"`.
4. `webhook_verify()` compares `hub.verify_token` to `WHATSAPP_VERIFY_TOKEN`.
5. If the values match, `webhook_verify()` returns `hub.challenge` as plain text.
6. If the values do not match, `webhook_verify()` returns error 403.

## Use Case 2: Receive a Message (POST)

Meta sends a POST request when a user sends a message.

Function flow:

1. `webhook_post()` reads the raw body with `request.body()`.
2. `webhook_post()` calls `_verify_signature()`.
3. `_verify_signature()` computes the HMAC-SHA256 of the raw body.
4. `_verify_signature()` compares the value to `X-Hub-Signature-256` with `hmac.compare_digest()`.
5. If the values do not match, `webhook_post()` returns error 403.
6. `webhook_post()` parses the JSON with `json.loads()`.
7. `webhook_post()` calls `get_supabase()` once for the payload.
8. `webhook_post()` loops over `entry`, `changes`, and `messages`.
9. `webhook_post()` prints `[INFO] inbound type=<type>` for every message.
10. `webhook_post()` skips a message that is not text.
11. `webhook_post()` reads the sender number, the wamid, and the body.
12. `webhook_post()` calls `db.message_seen()`.
13. If the wamid exists, the message is a duplicate. The system skips it.
14. `webhook_post()` calls `process_message()`.
15. `process_message()` returns the reply text or `None`.
16. If the reply is not `None`, `webhook_post()` calls `send_message()`.
17. `send_message()` builds the headers and sends a POST to the WhatsApp Graph API.
18. If a step fails, `webhook_post()` prints one safe `[ERROR]` line and returns error 500.
19. `webhook_post()` returns status 200.

The `[ERROR]` line holds the command word, the wamid, the exception class, and the error code.
It never holds the exception text, a row, or a secret.

## Use Case 3: Gate a Sender

`process_message()` checks the sender before it dispatches a command.

Function flow:

1. `process_message()` strips the body and splits the first word.
2. `process_message()` calls `db.find_user()`.
3. If the user is unknown, `process_message()` checks the command word.
4. If the command is `join`, `gabung`, or `daftar`, it calls `access.join()`.
5. If the command is different, it calls `access.stranger_reply()`.
6. `stranger_reply()` checks `sender_state` for a block or an earlier banner.
7. A blocked number, or a number that already got a banner, receives nothing.
8. A new stranger gets one refusal line: `You need an invite code. Send: join <CODE>`.
9. `stranger_reply()` counts the refusal lines in the last 24 hours.
10. At 20 lines, it prints `[WARN] unknown-reply cap reached` and sends nothing.
11. If the user is disabled, `process_message()` prints `[INFO] disabled write number=<digits>`.
12. A disabled user gets the same refusal line as a stranger.
13. A registered number that sends `join` gets `You are already registered.`
14. A normal user that sends an owner word gets the unknown-command text.

## Use Case 4: Join with an Invite Code

A stranger redeems a single-use code.

Function flow:

1. `access.join()` reads the code and the optional name.
2. It normalizes the code: uppercase, no spaces, no hyphens.
3. It checks `sender_state` for a block. A blocked number gets nothing.
4. If there is no code, it calls `stranger_reply()`.
5. It hashes the code with SHA-256.
6. It reads the Invite by hash.
7. It rejects a missing, used, revoked, or expired code with `That code is not valid.`
8. It counts one failed attempt in `sender_state`.
9. Five failures inside one hour set `blocked_until` to 24 hours ahead.
10. On a valid code, `db.create_user()` inserts the User row.
11. `access.join()` consumes the Invite with one conditional UPDATE.
12. The UPDATE requires `used_by IS NULL` and `revoked_at IS NULL`.
13. If the UPDATE changes no row, it deletes the fresh User row and returns the same failure text.
14. On success, it deletes the `sender_state` row.
15. It returns a welcome line with the name or the last five digits, then `MENU_INDEX`.

## Use Case 5: Dispatch a Command

`process_message()` finds the correct handler for the first word.

Function flow:

1. `process_message()` removes empty spaces from the start and end of the text.
2. If the text is empty and the user exists, it asks the user to type `menu`.
3. It splits the text into the command word and the rest.
4. It sets the command word to lowercase.
5. If the command is `menu`, `help`, or `bantuan`, it calls `_menu_reply()`.
6. The command word sets the language. `menu` and `help` use English. `bantuan` uses Indonesian.
7. `_menu_reply()` reads the first word of the rest as the topic. The topic word can be English or Bahasa.
8. No topic returns the index. A known topic returns one guide.
9. An unknown topic lists the valid topic words.
10. The Admin index adds the `menu owner` line. A non-Admin gets the unknown-command text for it.
11. It checks `ADMIN_COMMANDS` before the normal map.
12. A non-Admin gets the unknown-command text for an owner word.
13. It looks up the command word in `COMMAND_MAP`.
14. If the command is unknown, it returns the unknown-command text.
15. It builds `Ledger(supabase, user["id"])`.
16. It calls the handler with the Ledger, the wamid, and the rest of the text.

## Use Case 6: Log an Expense

The user sends `expense 50rb food lunch`.

Function flow:

1. `handle_expense()` calls `extract_amount()`.
2. `extract_amount()` finds the number, the optional `rb`/`k`/`jt`/`m` suffix, and the dotted thousands groups.
3. If there is no amount, `handle_expense()` returns an error message.
4. `handle_expense()` calls `match_expense_category()`.
5. `match_expense_category()` calls `match_alias()` with `EXPENSE_MAP`.
6. If there is no category, `handle_expense()` returns the category list.
7. `handle_expense()` calls `ledger.add()` with type `expense`.
8. `ledger.add()` writes the row with the caller's `user_id` and the wamid.
9. `handle_expense()` returns the confirmation message.

## Use Case 7: Log Income

The user sends `income 10jt gaji`.

Function flow:

1. `handle_income()` calls `extract_amount()`.
2. If there is no amount, it returns an error message.
3. It calls `match_income_category()`.
4. If there is no source, it returns the source list.
5. It calls `ledger.add()` with type `income`.
6. It returns the confirmation message.

## Use Case 8: Manage Pockets

The user sends `pocket`, `pocket add`, `pocket rename`, or `pocket remove`.

Function flow:

1. `handle_pocket()` reads the subcommand.
2. If the subcommand is empty or `list`, it calls `pocket_balances()`.
3. `pocket_balances()` reads `ledger.pockets()`.
4. With no pockets, it returns `You have no pockets yet. Make one with: pocket add travel`.
5. With pockets, it returns one balance line for each pocket.
6. For `add`, `_pocket_add()` validates the name and aliases.
7. It checks the 20-pocket cap.
8. It checks alias conflicts against the caller's other pockets.
9. It calls `ledger.create_pocket()`.
10. For `rename`, `_pocket_rename()` resolves the old pocket.
11. It calls `ledger.rename_pocket()`.
12. `ledger.rename_pocket()` changes the pocket row and the caller's savings rows.
13. For `remove`, `_pocket_remove()` reads the pocket balance.
14. A non-zero balance is refused.
15. A zero balance lets `ledger.delete_pocket()` remove the pocket row.
16. The savings transactions stay, so pocket money does not change.

## Use Case 9: Save to a Pocket

The user sends `save 3jt travel`.

Function flow:

1. `handle_save()` calls `extract_amount()`.
2. If there is no amount, it returns an error message.
3. It calls `ledger.match_pocket()`.
4. `ledger.match_pocket()` reads the caller's pockets only.
5. It tries an exact phrase first, then the longest prefix.
6. If there is no pocket, it returns the caller's pocket list or the make-one hint.
7. It calls `ledger.add()` with type `savings_allocation`.
8. It calls `ledger.pocket_balance()`.
9. It returns the confirmation and the new balance.

## Use Case 10: Withdraw from a Pocket

The user sends `withdraw 500rb travel` or `withdraw all travel`.

Function flow:

1. `handle_withdraw()` checks the first word for `all` or `semua`.
2. For `all`, it matches the pocket and reads its balance.
3. A balance of zero or less returns `That pocket is already empty.`
4. It uses the balance as the amount.
5. For a normal amount, it calls `extract_amount()` and `ledger.match_pocket()`.
6. It calls `ledger.add()` with type `savings_withdrawal`.
7. It calls `ledger.pocket_balance()`.
8. It returns the confirmation and the new balance.

## Use Case 11: Report

The user sends `report`, `report food`, `report travel`, `report pocket`, or `report income gift`.

Function flow:

1. `handle_report()` reads the current time with `datetime.now(WATZ)`.
2. It calls `parse_time_filter()`.
3. `parse_time_filter()` checks `this week`, `last week`, `this month`, `last month`, `all`, and month names.
4. Month names match whole words. Full English and Bahasa names work.
5. `handle_report()` reads an explicit kind word first: `income` or `expense`.
6. With a kind word and no category, it calls `ledger.all_category_summary()` for the total.
7. With a kind word and a category, it calls `ledger.category_summary()` with that kind.
8. Without a kind word, it calls `ledger.match_pocket()`.
9. A pocket match returns the pocket balance.
10. `pocket` or `saku` returns `ledger.pocket_money()`.
11. An expense category calls `ledger.category_summary()` with type `expense`.
12. An income category calls `ledger.category_summary()` with type `income`.
13. A single unknown word returns `You have no pocket called <word>.` and the pocket list.
14. The full report calls `ledger.all_category_summary()` for income and expense.
15. It calls `ledger.pocket_balance()` for each pocket.
16. With no pockets, it prints the make-one hint.
17. It calls `ledger.pocket_money()` for the cumulative pocket money.
18. It uses the label from `parse_time_filter()` to name the time range.
19. It returns the report text.

The report order is fixed: time words, kind word, pocket, pocket money, expense category, income category, full report.

### Report sub-functions

`ledger.pocket_money()` computes the pocket money balance as of the report end.
It adds income and savings withdrawals.
It subtracts expenses and savings allocations.
It skips the rows with the description `[initial balance]`.
The balance is cumulative. Leftover money carries into later months.

`ledger.category_summary()` filters by the caller, the category, the kind, and the time range.

`ledger.all_category_summary()` returns a map of category to total and count for one kind.

## Use Case 12: Initialize Savings

The user sends `init travel:5jt`.

Function flow:

1. `handle_init()` splits the text into pairs.
2. If there are no pairs, it returns the usage and the caller's pockets.
3. It calls `ledger.has_initial_balance()`.
4. If true, it returns `Pockets already initialized. Use "save" to add more.`
5. For each pair, it splits the pocket name and the amount at `:`.
6. It calls `ledger.match_pocket()`.
7. If the pocket is missing, it validates the name and creates the pocket.
8. It checks the 20-pocket cap before it creates a pocket.
9. It calls `extract_amount()` for the amount.
10. It calls `ledger.add_initial_balance()`.
11. It returns the confirmation list.

## Use Case 13: Reset

The user sends `reset` or `hapus`.

Function flow:

1. `handle_reset()` calls `ledger.reset()`.
2. `ledger.reset()` counts the caller's transactions.
3. It deletes only the caller's transactions.
4. It returns the count.
5. `handle_reset()` replies with the count and says the pockets remain.

## Use Case 14: Owner Commands

The owner sends `invite`, `revoke`, `codes`, `users`, `disable`, `enable`, or `remove`.

Function flow:

1. `process_message()` checks `ADMIN_COMMANDS`.
2. It checks `user["role"] == "admin"`.
3. `invite` generates 10 Crockford-base32 characters.
4. It stores the SHA-256 hash, the label, the creator, and the expiry.
5. It replies with the plain code once.
6. `revoke` hashes the input and updates `revoked_at` for an unused code.
7. `codes` lists label, status, and end date. It never shows a plain code.
8. `users` lists display name, number, and state. It never shows a balance.
9. `disable` sets `disabled_at` and `disabled_reason = 'owner'`.
10. It replies with the deletion date two months ahead.
11. `enable` clears both fields.
12. `remove` without `confirm` counts transactions, pockets, and invites.
13. It replies with the counts and asks for `confirm`.
14. `remove` with `confirm` calls `_erase_user()`.
15. `_erase_user()` deletes transactions, then pockets, then invites created or used.
16. It deletes the `sender_state` row, then the User row.
17. The only Admin cannot be disabled or removed.

## Use Case 15: Daily Purge

Cloud Scheduler calls `POST /tasks/purge`.

Function flow:

1. `purge_task()` reads the `X-Purge-Token` header.
2. It compares the header to `PURGE_TOKEN` with `hmac.compare_digest()`.
3. A missing or wrong token returns error 403.
4. `purge()` computes the cutoff two calendar months ago.
5. `disabled_users_before()` reads the disabled users older than the cutoff.
6. An Admin row is skipped with `[INFO] purge skip=admin`.
7. Each other user goes through `_erase_user()`.
8. A failure prints one safe `[ERROR]` line and the loop continues.
9. `purge()` prints `[INFO] purge run=<n> purged=<n>`.
10. The route returns `{"purged": <n>, "numbers": ["+628..."]}`.

## Parser Functions

`extract_amount()` finds one number with an optional suffix.
A dot before exactly three digits is a thousands separator: `5.000.000` → 5000000.
Other dots stay decimal: `50000.00` → 50000.
The suffix `rb` or `k` multiplies by 1000. `jt` or `m` multiplies by 1,000,000.

`match_alias()` finds the first word that matches a category alias.
It checks exact matches first. Then it checks prefix matches.
It returns the canonical name and the remaining text.

`format_rupiah()` changes a number to a string with dots. For example, `1234567` becomes `1.234.567`.

`parse_time_filter()` finds a time range in the text.
It returns the start, the end, and the remaining text.

`parse_time_filter()` also returns a label that names the time range.

## Database Functions

`get_supabase()` creates the database client.

`find_user()` reads one User by WhatsApp number.

`create_user()` inserts one User.

`list_users()` reads every User for the owner listing.

`disabled_users_before()` reads disabled Users older than a cutoff.

`update_user()` changes one User row.

`delete_user()` deletes one User row after its children are gone.

## Ledger Functions

`Ledger.add()` inserts one transaction with the owner filter.

`Ledger.add_initial_balance()` writes the `[initial balance]` row.

`Ledger.has_initial_balance()` checks the caller's marker.

`Ledger.pocket_balance()` computes one pocket balance.

`Ledger.pocket_money()` computes cumulative pocket money.

`Ledger.category_summary()` returns one category total and count.

`Ledger.all_category_summary()` returns all category totals and counts.

`Ledger.pockets()` reads the caller's pockets once.

`Ledger.create_pocket()`, `Ledger.rename_pocket()`, `Ledger.delete_pocket()` manage pockets.

`Ledger.match_pocket()` matches the caller's names and aliases.

`Ledger.reset()` deletes the caller's transactions.

`message_seen()` checks the global WAMID. It lives next to the Ledger, in `app/ledger`.

## WhatsApp Functions

`_headers()` returns the authorization headers for the Graph API.

`send_message()` sends a text message to the user.
It does not raise errors.
It prints status, code, subcode, and fbtrace on failure.
It never prints the body or the recipient.

## Taxonomy Functions

`_build_reverse_map()` builds the alias-to-canonical map at import time.
It runs for the expense map and the income map.
Pockets are not constants.
