# Product

## Platform

Messaging bot. WhatsApp Cloud API is the only interface. 

## Users

Two roles inside a private, invite-only group of friends and family who track personal cashflow:
- *User*: an approved WhatsApp number who privately logs transactions, manages up to 20 savings pockets, and views personal financial reports.
- *Admin* system owner who manages invite codes and user access while viewing profile details without access to private financial data.

Two gate states are not roles: a *stranger* (unknown number) gets one invite refusal line for ordinary messages, then silence, and gets one invalid-code line per failed join until the block; a *disabled user* gets a dedicated refusal line on every message while their data remains until the purge clock ends.

## Product Purpose

The WhatsApp Financial Bot reads each chat message, records the transaction in a private ledger, and sends a confirmation or report. Users record expenses, income, and savings with one message, and filter reports by time, category, pocket, or type.

Success means a user records a transaction in one message and gets accurate spending answers without another app or manual math. For the owner, user invites, removals, and data purges operate automatically without database or server maintenance.

## Positioning

Each user has one private ledger with automatic categorization, computed pocket balances, and personal reports. Unlike spreadsheets or budgeting apps, this service needs only a WhatsApp contact and an invite code.

## Operating Context

Users access the bot from any WhatsApp client with no separate interface. One chat handles entries, resets, reports, invite codes, and user management.

User lifecycle states: *stranger*, *active user*, *disabled*, *purged* (hard
deleted). Transaction kinds: *expense*, *income*, *savings allocation*,
*savings withdrawal*; reports are filters, not states. Months filter reports;
there is no rollover or month transition. Money is Indonesian rupiah (IDR) with
no currency setting, and the accounting clock is `Asia/Jakarta`.

## Capabilities and Constraints

- Use the canonical domain terms defined in `GLOSSARY.md` and avoid informal synonyms.
- Role-based access and owner filters are enforced in `app/conversation/dispatch.py`, `app/access/`, and `app/ledger/`.
- The bot supports 9 expense categories and 5 income sources with bilingual aliases. Savings
  pockets are user-owned database rows, capped at 20 per user.
- Expense: parses the amount, category, and description, records the expense, and sends a confirmation.
- Income: parses the amount and source, records the income, and sends a confirmation.
- Amount input accepts `50rb`/`50k`, `1.5jt`/`1.5m`, dotted thousands (`5.000.000`), and raw rupiah.
- Savings: `save`, `withdraw`, and `init` manage pocket balances, while `pocket` adds, renames,
  or removes pockets. `reset` deletes only the caller's transactions and keeps all pockets.
- Reports: filters match time, kind, pocket, pocket money, or category in fixed order, defaulting
  to the current month. Pocket money is cumulative through the report end date.
- Access: 10-character single-use invite codes are stored as SHA-256 hashes and expire by policy.
  Five failed joins in one hour trigger a 24-hour block; stranger refusals cap at 20 per 24 hours.
- Removal: `disable`/`enable` control the two-month timer, `remove ... confirm` deletes user data, and purge follows `GLOSSARY.md`.
- Open decisions: number changes and re-registration, per-user settings, abuse detection for active
  users, and full bilingual replies.
- Known limitations: no single-row edit, export, multi-currency, budget, OCR, web UI, billing, or
  tests. Secrets use environment variables, RLS relies on app scoping, and aliases prefix-match.
- Features today: bilingual user commands, admin commands, and three HTTP routes; see `assets/command-reference.md`.

## Brand Commitments

The product is "WhatsApp Financial Bot". It uses English replies, Bahasa Indonesia help and command aliases, title-cased labels, and `Rp 50.000` currency format.

The bot sends only plain WhatsApp text using ASD-STE100 English, basic formatting (`*bold*`, backticks, `📊`, `•`, `→`/`←`), and no images or templates.

## Evidence on Hand

Two active users use the bot today; the owner runs it as a personal tool and portfolio project.

No published metrics, revenue, or market research exist; do not fabricate data or claim more than two active users.

## Product Principles

- One message, one record: each chat message records one transaction with no forms or multi-step flows.
- Isolation by default: every ledger query is owner-scoped except the global WAMID dedupe check.
- Computed, never stored: pocket and report balances are calculated from transaction rows.
- Accept user words, store canonical data: bilingual aliases map to canonical English categories or user pocket names.
- Silence is a valid reply: unapproved or duplicate messages get silence or one refusal line, and logs never leak private data.
- Simplicity over scale: access is invite-only, services are managed, and deploys are manual.

## Accessibility & Inclusion

With no web UI, accessibility relies on text-only WhatsApp messages, low bandwidth, bilingual commands, and the client's screen reader.
