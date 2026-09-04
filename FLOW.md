# FLOW.md — Function Flow for Each Use Case

This document shows the flow between functions for each use case.
Use this document to understand how the system works.

## Modules

The system has 6 modules.

| Module | Purpose |
|---|---|
| `main.py` | Webhook entry point. It receives messages from Meta. |
| `handlers.py` | Command handlers. They execute the commands. |
| `parser.py` | Text parsing. It extracts the amount, the category, and the time. |
| `db.py` | Database queries. They read and write the transactions. |
| `whatsapp.py` | Message sending. It sends replies to WhatsApp. |
| `config.py` | Constants. It holds the categories, the aliases, and the help text. |

## Use Case 1: Webhook Verification (GET)

Meta sends a GET request to verify the webhook URL.
The system verifies the request and returns the challenge.

Function flow:

1. Meta sends `GET /webhook` with three values: `hub.mode`, `hub.challenge`, and `hub.verify_token`.
2. `webhook_verify()` reads the three values.
3. `webhook_verify()` compares `hub.mode` to the value `"subscribe"`.
4. `webhook_verify()` compares `hub.verify_token` to `WHATSAPP_VERIFY_TOKEN`.
5. If the two values match, `webhook_verify()` returns `hub.challenge` as plain text.
6. If the two values do not match, `webhook_verify()` returns error 403.

## Use Case 2: Receive a Message (POST)

Meta sends a POST request when the user sends a message.
The system verifies the signature, finds the command, and sends a reply.

Function flow:

1. `webhook_post()` reads the raw body with `request.body()`.
2. `webhook_post()` calls `_verify_signature()`.
3. `_verify_signature()` computes the HMAC-SHA256 of the raw body.
4. `_verify_signature()` compares the computed value to `X-Hub-Signature-256` with `hmac.compare_digest()`.
5. If the values do not match, `_verify_signature()` returns `False`. Then `webhook_post()` returns error 403.
6. `webhook_post()` parses the JSON with `json.loads()`.
7. `webhook_post()` calls `get_supabase()` to get the database client.
8. `get_supabase()` calls `create_client()` with `SUPABASE_URL` and `SUPABASE_KEY`.
9. `webhook_post()` loops over `entry`, `changes`, and `messages` in the payload.
10. `webhook_post()` checks the `wamid` in the database. If the row exists, the message is a duplicate. The system skips it.
11. `webhook_post()` calls `process_message()` with the user id, the wamid, and the message text.
12. `process_message()` returns the reply text.
13. `webhook_post()` calls `send_message()` with the user id and the reply text.
14. `send_message()` calls `_headers()` to build the authorization headers.
15. `send_message()` sends a POST to the WhatsApp Graph API.
16. `webhook_post()` returns status 200.

## Use Case 3: Dispatch a Command

`process_message()` finds the correct handler for the first word of the message.

Function flow:

1. `process_message()` removes empty spaces from the start and the end of the text.
2. If the text is empty, `process_message()` returns a message that asks the user to type `menu`.
3. `process_message()` splits the text into the command word and the rest.
4. `process_message()` sets the command word to lowercase.
5. If the command word is `menu`, `help`, or `bantuan`, `process_message()` returns `HELP_TEXT`.
6. `process_message()` looks up the command word in `COMMAND_MAP`.
7. If the command word is not in `COMMAND_MAP`, `process_message()` returns a message that asks the user to type `menu`.
8. `process_message()` calls the handler with the database client, the user id, the wamid, and the rest of the text.

## Use Case 4: Log an Expense

The user sends `expense 50rb food lunch`.

Function flow:

1. `handle_expense()` calls `extract_amount()`.
2. `extract_amount()` tries the amount patterns in order: `rb`/`k`, then `jt`/`m`, then a raw number.
3. `extract_amount()` returns the amount and the remaining text.
4. If there is no amount, `handle_expense()` returns an error message.
5. `handle_expense()` calls `match_expense_category()`.
6. `match_expense_category()` calls `match_alias()` with `EXPENSE_MAP`.
7. `match_alias()` finds the first word that matches an alias. It returns the canonical name and the remaining text.
8. If there is no category, `handle_expense()` returns a list of the categories.
9. `handle_expense()` writes a row to the `transactions` table with type `expense`.
10. `handle_expense()` calls `format_rupiah()` to format the amount.
11. `handle_expense()` returns the confirmation message.

## Use Case 5: Log Income

The user sends `income 10jt gaji`.

Function flow:

1. `handle_income()` calls `extract_amount()`.
2. If there is no amount, `handle_income()` returns an error message.
3. `handle_income()` calls `match_income_category()`.
4. `match_income_category()` calls `match_alias()` with `INCOME_MAP`.
5. If there is no category, `handle_income()` returns a list of the sources.
6. `handle_income()` writes a row to the `transactions` table with type `income`.
7. `handle_income()` calls `format_rupiah()` to format the amount.
8. `handle_income()` returns the confirmation message.

## Use Case 6: Save to a Pocket

The user sends `save 3jt personal`.

Function flow:

1. `handle_save()` calls `extract_amount()`.
2. If there is no amount, `handle_save()` returns an error message.
3. `handle_save()` calls `match_pocket()`.
4. `match_pocket()` calls `match_alias()` with `POCKET_MAP`.
5. If there is no pocket, `handle_save()` returns a list of the pockets.
6. `handle_save()` writes a row to the `transactions` table with type `savings_allocation`.
7. `handle_save()` calls `pocket_balance()` to compute the new balance.
8. `pocket_balance()` selects the rows with the pocket name and the two savings types.
9. `pocket_balance()` adds the allocations and subtracts the withdrawals.
10. `handle_save()` calls `format_rupiah()` for the amount and the balance.
11. `handle_save()` returns the confirmation message.

## Use Case 7: Withdraw from a Pocket

The user sends `withdraw 500rb personal`.

Function flow:

1. `handle_withdraw()` calls `extract_amount()`.
2. If there is no amount, `handle_withdraw()` returns an error message.
3. `handle_withdraw()` calls `match_pocket()`.
4. If there is no pocket, `handle_withdraw()` returns a list of the pockets.
5. `handle_withdraw()` writes a row to the `transactions` table with type `savings_withdrawal`.
6. `handle_withdraw()` calls `pocket_balance()` to compute the new balance.
7. `handle_withdraw()` calls `format_rupiah()` for the amount and the balance.
8. `handle_withdraw()` returns the confirmation message.

## Use Case 8: Report

The user sends `report`. The system shows the balances and the totals.

Function flow:

1. `handle_report()` reads the current time with `datetime.now(WATZ)`.
2. `handle_report()` calls `parse_time_filter()` to find the time range.
3. `parse_time_filter()` checks the time words in order: `this week`, `last week`, `this month`, `last month`, `all`, and the month names.
4. `parse_time_filter()` returns the start, the end, and the remaining text.
5. `handle_report()` calls `match_pocket()`. If a pocket matches, `handle_report()` calls `pocket_balance()` and returns the balance.
6. If the text is `pocket` or `saku`, `handle_report()` calls `pocket_money()` and returns the pocket money.
7. `handle_report()` calls `match_expense_category()`. If a category matches, `handle_report()` calls `category_summary()` and returns the total and the count.
8. `handle_report()` calls `match_income_category()`. If a category matches, `handle_report()` calls `category_summary()` and returns the total and the count.
9. If there is no scope, `handle_report()` builds the full report.
10. `handle_report()` calls `all_category_summary()` for the income and for the expense.
11. `handle_report()` calls `pocket_balance()` for each pocket.
12. `handle_report()` calls `pocket_money()` for the pocket money.
13. `handle_report()` calls `time_label()` to name the time range.
14. `handle_report()` returns the report text.

### Report sub-functions

`pocket_money()` computes the pocket money balance as of the report end.
It adds the income and the savings withdrawals.
It subtracts the expenses and the savings allocations.
It skips the rows with the description `[initial balance]`.
The balance is cumulative. Leftover money carries into later months.

`category_summary()` returns the total amount and the count for one category.

`all_category_summary()` returns a map of category to total and count for one type.

## Use Case 9: Initialize Savings

The user sends `init personal:5jt marriage:3jt`.

Function flow:

1. `handle_init()` splits the text into pairs.
2. If there are no pairs, `handle_init()` returns the usage and the pocket names.
3. `handle_init()` checks the database for rows with the description `[initial balance]`.
4. If such rows exist, `handle_init()` returns a message that says the pockets are set.
5. For each pair, `handle_init()` splits the pocket name and the amount at the `:`.
6. `handle_init()` calls `match_pocket()` to find the pocket.
7. If there is no pocket, `handle_init()` returns a list of the pockets.
8. `handle_init()` calls `extract_amount()` to find the amount.
9. `handle_init()` writes a row with type `savings_allocation` and description `[initial balance]`.
10. `handle_init()` calls `format_rupiah()` for each amount.
11. `handle_init()` returns the confirmation message.

## Use Case 10: Reset

The user sends `reset`.

Function flow:

1. `handle_reset()` deletes all rows from the `transactions` table.
2. `handle_reset()` returns a message that says the records are deleted.

## Parser Functions

`extract_amount()` tries three amount patterns in order.
The first pattern finds `rb` and `k` (thousands).
The second pattern finds `jt` and `m` (millions).
The third pattern finds a raw number.

`match_alias()` finds the first word that matches an alias.
It checks exact matches first. Then it checks prefix matches.
It returns the canonical name and the remaining text.

`format_rupiah()` changes a number to a string with dots. For example, `1234567` becomes `1.234.567`.

`parse_time_filter()` finds a time range in the text.
It returns the start, the end, and the remaining text.

`time_label()` makes a human-readable name for a time range.

## Database Functions

`get_supabase()` creates the database client.

`pocket_balance()` computes the balance of one pocket.

`pocket_money()` computes the pocket money balance as of an end date.

`category_summary()` computes the total and the count for one category.

`all_category_summary()` computes the totals and the counts for all categories of one type.

## WhatsApp Functions

`_headers()` returns the authorization headers for the Graph API.

`send_message()` sends a text message to the user.
It does not raise errors. It prints the error if the send fails.

## Config Functions

`_build_reverse_map()` builds the alias-to-canonical map at import time.
It runs for the expense map, the income map, and the pocket map.
