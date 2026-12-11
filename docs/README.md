# Documentation

This is the documentation index for WhatsApp Financial Bot. The service is a
live personal tool, not a prototype. Code, `assets/schema.sql`,
`assets/migrations/`, and the route definitions are the source of truth for
current behavior. These records define the target organization, the accepted
decisions, and the operating rules.

## Structure

```text
docs/
├── README.md
├── architecture.md
├── deployment.md
├── adr/
│   ├── 0001-package-by-feature-restructure.md
│   ├── 0002-domain-model-and-target-layout.md
│   └── 0003-use-case-cut.md
└── rules/
    └── backend.md
```

## Documents

| Document | Role |
|---|---|
| [Architecture](architecture.md) | Service shape, runtime topology, package layers, table ownership, migration policy, system invariants, and dependency boundaries. |
| [Backend rules](rules/backend.md) | File placement, request flow, transaction boundaries, authentication, caching, logging, configuration, and verification. |
| [Deployment convention](deployment.md) | Environments, secret handling, build and deploy, database order, Meta and Cloud Scheduler setup, release gates, and rollback. |
| [ADR 0001](adr/0001-package-by-feature-restructure.md) | The legacy package-by-feature tree. Superseded by ADR 0002. |
| [ADR 0002](adr/0002-domain-model-and-target-layout.md) | The domain model, the target `src/` tree, ports and use cases, the dual-root layer check, behavior changes, and migration debt. |
| [ADR 0003](adr/0003-use-case-cut.md) | The use case cut: modules, inputs, outputs, errors, gate order, write orders, and the five outbound ports. |

## Index by question

| Question | Read |
|---|---|
| How does a message reach a reply? | [FLOW.md](../FLOW.md) |
| Where does a new module go? | [Backend rules](rules/backend.md) |
| Why is the code split into packages? | [ADR 0002](adr/0002-domain-model-and-target-layout.md), then [ADR 0001](adr/0001-package-by-feature-restructure.md) for the legacy record |
| How is a flow cut into a use case? | [ADR 0003](adr/0003-use-case-cut.md) |
| What are the layer and table boundaries? | [Architecture](architecture.md) |
| How do I build, migrate, deploy, and roll back? | [Deployment convention](deployment.md), then [DEPLOY.md](../DEPLOY.md) |
| What does the product do? | [PRODUCT.md](../PRODUCT.md) |
| What does a domain term mean? | [GLOSSARY.md](../GLOSSARY.md) |
| What commands and replies exist? | [Command reference](../assets/command-reference.md) |
| What is the database shape? | [Schema](../assets/schema.sql) and [migrations](../assets/migrations/) |
| How do agents execute and report? | [AGENTS.md](../AGENTS.md) |

## Root documents

| Document | Role |
|---|---|
| [AGENTS.md](../AGENTS.md) | Execution workflow, verification, document ownership, conflict handling, and Git approval. |
| [PRODUCT.md](../PRODUCT.md) | Product definition, users and roles, access model, capabilities, constraints, and brand commitments. |
| [GLOSSARY.md](../GLOSSARY.md) | Canonical domain terms. Use these terms in code and docs. |
| [FLOW.md](../FLOW.md) | Implemented function flow for each use case. |
| [DEPLOY.md](../DEPLOY.md) | Executable local setup, migration, deploy, and manual QA runbook. |
| [Command reference](../assets/command-reference.md) | Authoritative command grammar, replies, and admin commands. |
| [Schema](../assets/schema.sql) | Target database DDL, not a migration script. |
| [Migrations](../assets/migrations/) | Forward-only live SQL, applied manually in the Supabase SQL Editor. |
| [RESOURCES.md](../RESOURCES.md) | External research and community links. Verify a link before you rely on it. |
| [DESIGN_THINKING.md](../DESIGN_THINKING.md) | General data-flow design method. Not a product requirement. |
| [DESIGN_GRAPH.md](../DESIGN_GRAPH.md) | General interface-graph design method. Not a product requirement. |
| [GRAPH_PROTOCOL.md](../GRAPH_PROTOCOL.md) | General delegation and orchestration method. Not a product requirement. |

## Documentation rules

- Write documentation, OpenAPI descriptions, and comments in ASD-STE100
  Simplified Technical English. Use short sentences and one topic per
  sentence.
- Describe behavior that exists. Update a document with the change that makes
  it true, never before.
- Keep links relative. A document in `docs/` links to `docs/rules/backend.md`
  as `rules/backend.md` and to the repository root as `../AGENTS.md`.
- Code, the schema, the migrations, and the routes are the source of truth.
  A document records the target organization or an accepted decision.
- If code, an accepted decision, and a document disagree, name the exact files
  and the conflict. Do not silently change disputed behavior or overwrite an
  ADR.
- Do not renumber an existing record. Do not reuse a removed number.
- Keep this index current when you add, rename, or remove a document.

## Decision records

Technical decisions use four-digit numbers and kebab-case names under
`docs/adr/`. Each record has one status:

- `accepted`: the decision applies to the application.
- `superseded`: another decision replaces it. Link to the replacement.
- `deprecated`: the decision no longer applies and has no replacement. State
  why.

Use this format:

```markdown
# Meaningful decision title

Status: accepted

State the decision and its reason. Add alternatives or consequences only when
needed.
```

Decision index:

- [0001: Package-by-feature app with enforced layers](adr/0001-package-by-feature-restructure.md) — accepted 2026-12-03, superseded by 0002.
- [0002: Domain model and target hexagonal layout](adr/0002-domain-model-and-target-layout.md) — accepted 2026-12-10.
- [0003: The use case cut](adr/0003-use-case-cut.md) — accepted 2026-12-11.

## Product records

There is no `docs/products/` directory yet. `PRODUCT.md` is the product
record. It holds the product definition, roles, behavior, and constraints.

If product records are split out later, use four-digit numbers and
kebab-case names under `docs/products/`. Number them independently from ADRs.
Use this format:

```markdown
# Meaningful product title

## Product decision

State the product behavior or rule.

## Notes

Record context, constraints, and links to related decisions.
```

## API and database records

- There is no checked-in `API.md` or `openapi.yaml`. FastAPI generates `/docs`
  from the route definitions. The route definitions in
  `app/webhook/routes.py` and `FLOW.md` are the contract.
- `assets/schema.sql` is the target DDL. It is not a script to run on the
  existing live project.
- `assets/migrations/` holds the forward-only live changes. Apply them in the
  order in `DEPLOY.md` section A2.
- `assets/command-reference.md` is the authoritative command specification.

## Stale and local records

Do not use these as current requirements:

- `../lessons/0001-architecture-overview.html` and
  `../reference/stack-reference.html` describe a pre-`issues/0002` design.
  Do not copy schema, environment, grammar, or pricing claims from them.
  `../lessons/` and `../learning-records/` are teaching material.
  `../reference/whatsapp-webhook-flow.md` is research material. Check all of
  them against the code before use.
- `../issues/0000`–`0013` and `../.scratch/multi-user-auth/` hold the local
  design history for tenancy, access, pockets, removal, logging, and docs.
  They are gitignored. Do not treat them as durable documentation.
- Also stale: single-user sharing, an unused `user_id`, conversation-based
  SEA pricing, a `/health` route, and a first-message welcome that predates
  the gate.
- `../assets/style.css` styles the local HTML lessons and reference pages.
  It is not application code.
- `.github/workflows/docker-deploy.yml` is a generic CI template. It is not
  wired to this service and uses placeholder values.
