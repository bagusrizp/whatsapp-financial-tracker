# Documentation

This is the documentation index for WhatsApp Financial Bot. The service is a
live personal tool, not a prototype. Code, `supabase/schema.sql`,
`supabase/migrations/`, and the route definitions are the source of truth for
current behavior. These records define the target organization, the accepted
decisions, and the operating rules.

## Structure

```text
docs/
├── README.md
├── architecture.md
├── deployment.md
├── decisions/
│   ├── 0001-package-by-feature-restructure.md
│   ├── 0002-hexagonal-src-migration.md
│   ├── 0003-use-case-cut.md
│   ├── 0004-port-contracts.md
│   ├── 0005-adapters-and-wiring.md
│   ├── 0006-target-tree-and-module-map.md
│   ├── 0007-startup-settings.md
│   ├── 0008-inward-dependency-check.md
│   ├── 0009-cutover-characterization.md
│   └── 0010-migration-release-order.md
└── rules/
    └── backend.md
```

## Documents

| Document | Role |
|---|---|
| [Architecture](architecture.md) | Service shape, runtime topology, package layers, table ownership, migration policy, system invariants, and dependency boundaries. |
| [Backend rules](rules/backend.md) | File placement, request flow, transaction boundaries, authentication, caching, logging, configuration, and verification. |
| [Deployment convention](deployment.md) | Environments, secret handling, build and deploy, database order, Meta and Cloud Scheduler setup, release gates, and rollback. |
| [ADR 0001](decisions/0001-package-by-feature-restructure.md) | The legacy package-by-feature tree. Superseded by ADR 0002. |
| [ADR 0002](decisions/0002-hexagonal-src-migration.md) | Migration overview, domain model, approved behavior changes, and migration debt. |
| [ADR 0003](decisions/0003-use-case-cut.md) | The use case cut: modules, inputs, outputs, errors, gate order, write orders, and the five outbound ports. |
| [ADR 0004](decisions/0004-port-contracts.md) | The port contracts: inbound `Message`, `Reply`, `MessageHandler`; outbound protocols; error mapping; write boundaries. |
| [ADR 0005](decisions/0005-adapters-and-wiring.md) | Adapter ownership, request wiring, and the target webhook and purge flows. |
| [ADR 0006](decisions/0006-target-tree-and-module-map.md) | Exact target files, legacy file map, test fixtures, layer check, and cutover. |
| [ADR 0007](decisions/0007-startup-settings.md) | Startup validation, settings injection, and the local launch command. |
| [ADR 0008](decisions/0008-inward-dependency-check.md) | Allowed imports, Supabase query placement, and layer checks during migration. |
| [ADR 0009](decisions/0009-cutover-characterization.md) | Cutover corpus, disposable database, baseline comparison, and smoke checks. |
| [ADR 0010](decisions/0010-migration-release-order.md) | Package moves, the two production releases, and their verification and rollback steps. |

## Index by question

| Question | Read |
|---|---|
| How does a message reach a reply? | [FLOW.md](../FLOW.md) |
| Where does a new module go? | [Backend rules](rules/backend.md) |
| Why is the code split into packages? | [ADR 0002](decisions/0002-hexagonal-src-migration.md), then [ADR 0001](decisions/0001-package-by-feature-restructure.md) for the legacy record |
| How is a flow cut into a use case? | [ADR 0003](decisions/0003-use-case-cut.md) |
| What are the port contracts? | [ADR 0004](decisions/0004-port-contracts.md) |
| How do the adapters and request providers fit together? | [ADR 0005](decisions/0005-adapters-and-wiring.md) |
| Where does each legacy module move? | [ADR 0006](decisions/0006-target-tree-and-module-map.md) |
| How does the target app load configuration? | [ADR 0007](decisions/0007-startup-settings.md) |
| How does the checker enforce inward dependencies? | [ADR 0008](decisions/0008-inward-dependency-check.md) |
| How do we verify behavior through cutover? | [ADR 0009](decisions/0009-cutover-characterization.md) |
| When do we switch the entrypoint and deploy Settings? | [ADR 0010](decisions/0010-migration-release-order.md) |
| What are the layer and table boundaries? | [Architecture](architecture.md) |
| How do I build, migrate, deploy, and roll back? | [Deployment convention](deployment.md), then [DEPLOY.md](../DEPLOY.md) |
| What does the product do? | [PRODUCT.md](../PRODUCT.md) |
| What does a domain term mean? | [GLOSSARY.md](../GLOSSARY.md) |
| What commands and replies exist? | [Command reference](../assets/command-reference.md) |
| What is the database shape? | [Schema](../supabase/schema.sql) and [migrations](../supabase/migrations/) |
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
| [Schema](../supabase/schema.sql) | Schema for a new project. |
| [Migrations](../supabase/migrations/) | Local SQL files kept outside Git. Apply them manually in the Supabase SQL Editor. |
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

### Migration progress

Snapshot from 2026-12-31. The design map is closed. The ten decision
records are in the working tree. The image still starts `app.main:app`.

```mermaid
flowchart TD
    now["NOW · Design complete<br/>49 modules in app/ · 0 in src/"]
    baseline["NEXT · Capture current behavior<br/>Save replies and database results on disposable local Supabase"]
    tools["Prepare the toolchain<br/>Set up uv, pytest, mypy, and the dual-root layer check"]
    move["Move one package with its callers and tests<br/>Start with shared utilities and domain rules"]
    check{"Tests, types, and layers pass?<br/>At phase boundaries, does behavior match expectations?"}
    fix["Fix the difference and rerun the checks"]
    more{"Ready to switch the entrypoint?"}
    first["Release 1 · Switch to src.main:app<br/>55 modules in src/ · remove app/ and legacy imports"]
    second["Release 2 · Validate all seven settings at startup<br/>56 modules in src/"]
    done["FINISHED · Settings revision serves all traffic<br/>Checks pass and docs match production"]

    now --> baseline --> tools --> move --> check
    check -->|No| fix --> check
    check -->|Yes| more
    more -->|More packages to move| move
    more -->|Ready| first
    first -->|Production checks pass| second
    second -->|Production checks pass| done

    classDef current fill:#dbf3e4,stroke:#22603a,color:#123a23
    classDef next fill:#fff0ca,stroke:#8a620b,color:#4d3506
    class now current
    class baseline next
```

Capture the baseline with synthetic users and a fixed clock. Compare each
phase against that baseline and its approved changes. See the
[baseline procedure](decisions/0009-cutover-characterization.md).

For each release, start the candidate at 0% traffic. After startup succeeds,
send it 100% of traffic. Check the owner menu, routes, logs, and scheduler.
If a production check fails, restore the previous working revision. After
release 2 passes, remove the temporary runner and baseline. Keep the
permanent tests. See the [release order](decisions/0010-migration-release-order.md).

### Migration documentation plan

Each implementation change carries its own documentation, as agreed in
[issue #13](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/13).

| Trigger | Documentation change |
|---|---|
| The first API or domain spec lands | Create `docs/specs/` with that spec and link to it from this index. |
| The toolchain commands work from the repository root | Update the stack and commands in `AGENTS.md`, the checks in `DEPLOY.md`, and the release gates in `docs/deployment.md` for `uv`, `pytest`, and `mypy`. |
| A package moves | Update its project map entry in `AGENTS.md` and its implemented call paths in `FLOW.md` with its callers. |
| Release 1 switches the image to `src.main:app` | Update the image, startup command, and checks in `DEPLOY.md` and `docs/deployment.md`. Check that the migration paths and order match the SQL files. List the `app/` tree as history once it is removed. |
| Release 2 adds startup validation | Update the settings rule in `AGENTS.md` and the startup checks in the runbook and release policy. Follow the [release order](decisions/0010-migration-release-order.md). |

### Record format and index

Technical decisions use four-digit numbers and kebab-case names under
`docs/decisions/`. Each record has one status:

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

- [0001: Package-by-feature app with enforced layers](decisions/0001-package-by-feature-restructure.md) — accepted 2026-12-03, superseded by 0002.
- [0002: Hexagonal migration to src/](decisions/0002-hexagonal-src-migration.md) — accepted 2026-12-10.
- [0003: The use case cut](decisions/0003-use-case-cut.md) — accepted 2026-12-11.
- [0004: Port contracts](decisions/0004-port-contracts.md) — accepted 2026-12-28, amends 0003.
- [0005: Adapters and request wiring](decisions/0005-adapters-and-wiring.md) — accepted 2026-12-30.
- [0006: Target tree and module map](decisions/0006-target-tree-and-module-map.md) — accepted 2026-12-30.
- [0007: Startup settings](decisions/0007-startup-settings.md) — accepted 2026-12-30, amends 0005 and 0006.
- [0008: Inward dependency check](decisions/0008-inward-dependency-check.md) — accepted 2026-12-30, extends the layer rules in 0002 and 0006 and updates the cutover count.
- [0009: Characterize behavior before cutover](decisions/0009-cutover-characterization.md) — accepted 2026-12-30.
- [0010: Migration release order](decisions/0010-migration-release-order.md) — accepted 2026-12-31, amends the release timing in 0007 and 0008.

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
- `supabase/schema.sql` is the target DDL. It is not a script to run on the
  existing live project.
- `supabase/migrations/` holds the forward-only live changes. Apply them in the
  order in `DEPLOY.md` section A2.
- `assets/command-reference.md` is the authoritative command specification.

## Stale and local records

Do not use these as current requirements:

- The [GitHub migration map](https://github.com/bagusrizp/whatsapp-financial-tracker/issues/1)
  records the design discussion. Start implementation from the
  [migration overview](decisions/0002-hexagonal-src-migration.md#migration-overview)
  and follow the [release order](decisions/0010-migration-release-order.md).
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
