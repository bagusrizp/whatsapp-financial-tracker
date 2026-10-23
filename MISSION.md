# Mission: Build a WhatsApp Financial Tracker Chatbot

## Why
To ship a complete, working side project that tracks personal cashflow via WhatsApp messages. The end result is both a usable personal tool and a portfolio piece demonstrating end-to-end product delivery — from WhatsApp integration to data persistence, on a serverless architecture I can explain to an interviewer.

The mission moved from a single-user portfolio piece to a small product candidate because friends and family want their own ledgers. Access is invite-only. Each approved person gets a private ledger.

## Success looks like
- I can send a WhatsApp message like "150 lunch at hawker" and it gets recorded as a categorized expense
- I can ask "how much did I spend on food this month?" and get a summary back
- A friend or family member can join with an invite code and use a fully isolated ledger
- The whole system runs on managed/serverless infra with zero server maintenance
- I understand every piece of the stack and can explain the architecture clearly

## Constraints
- **Simplicity over scale**: Invite-only multi-user access, no self-serve signup, no billing, no sophisticated auth. Each user has an isolated ledger.
- **Serverless / managed services**: No provisioning VPSes, no Docker orchestration, no database administration.
- **Python**: The language I know. I can write scripts and data pipelines but haven't built a web service before.
- **Southeast Asia**: WhatsApp Cloud API must be available and priced reasonably in the region.

## Out of scope
- Billing, payments, subscriptions, and plan quotas
- Marketing and self-serve signup at scale
- Terms of service, privacy policy, and data-protection compliance
- Receipt OCR / image recognition
- Bank integration or Plaid-style account linking
- Budget setting / alerts / forecasting (v1 — may revisit later)
- A web dashboard or mobile app (WhatsApp is the only interface)
