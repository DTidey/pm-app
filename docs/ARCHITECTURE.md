# Project and Portfolio Management Service — Architecture

| | |
|---|---|
| **Document** | ARCHITECTURE.md — part of the Project and Portfolio Management Service document set (number 05 in the document map) |
| **Status** | Draft v0.8 — for review (revised for decisions DEC-15–DEC-31, the independent review and its re-check) |
| **Date** | 2026-12-02 |
| **Owner role** | Technical lead |
| **Changes** | Refer to section 19 (change log) and section 20 (changes from specification v1.11) |
| **Scope** | Technical architecture, technology choices and the engineering contracts ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, SES-01 (implementation), CSP-01, LOCAL-01 and LOCAL-02. Functional and policy requirements live in the requirement documents `requirements/00`–`07`. This document refers to their IDs and does not restate them. |

**Requirement status in this document.** C, P and O have the meanings defined in 00-overview. Technical design in this document is **P** (proposed for review) unless it is marked C. C items come from confirmed specification rules or from decisions DEC-01–DEC-31 (07-decision-register). DEC-31.1 selected DEC-01–DEC-14. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "C items come from confirmed specification rules or from decisions DEC-15–DEC-31 (07-decision-register)."

Version 0.5 applies the independent review as triaged (findings R-001–R-055, section 19). Version 0.6 applies the re-check of that review as triaged (findings N-001–N-022) and decision DEC-29 (section 19). Version 0.7 applies decision DEC-30: PostgreSQL `LISTEN/NOTIFY` is the live-event fan-out, and more High findings join GATE-I2 (section 19). Version 0.8 applies decision DEC-31.5: the service uses an existing, centrally managed PostgreSQL 17 instance (section 19). Version 0.8 also applies the C / P markers of DEC-31.2 and DEC-31.4 (marker part 7 of 7, 07-decision-register section 5.10). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "This version changes no other C / P marker." It adds no requirement IDs. It refers to the IDs that the requirement documents own.

---

## 1. Context and goals

We build an internal web service for one organisation. The service captures projects, manages project and operational tasks on Kanban boards and reports on the portfolio. The requirements are in the document set that was split from the Requirements and Functional Specification v1.11 (refer to 00-overview).

C (DEC-25): no migration from Monday.com or any other tool is required. 01-work-management SC-01 ("no existing tool to migrate from") stands.

> History. Architecture v0.2 said that the service replaces Monday.com. Architecture v0.3 recorded the difference from SC-01 as open item OI-01. DEC-25 closed OI-01.

### First-release scope (C, DEC-18)

- Kanban: project boards and team boards with the fixed four workflow states To Do, In Progress, Blocked and Done (01-work-management, SC-02, SC-04, KB-01–KB-03).
- Portfolio reporting: three dashboards, four reports, Summary and Detailed PDFs and CSV downloads (02-reporting).
- Configurable custom fields on projects, tasks and risks/issues (DEC-16, 01-work-management CF-01–CF-14, 02-reporting RCF-01–RCF-06).
- Real-time updates within about 1 second (DEC-17, 01-work-management RT-01–RT-07).
- Manual card order per board and a temporary board Sort by, including custom fields (DEC-23, DEC-24, 01-work-management KX-04, KX-10, KX-11, CF-15).
- A manual RAG rating on projects, shown, filtered and exported in portfolio reporting (DEC-22, 01-work-management PR-05, 02-reporting M-09).
- Readable display IDs such as `T-1042` (DEC-26, 01-work-management KX-02, FND-01).

Not in the first release (DEC-18):

- calendar, timeline/Gantt and other view types
- automations
- formula and relation fields
- task dependencies
- file attachments
- recurring items
- time tracking
- forms
- email notifications
- a PWA
- saved personal views
- Monday.com import.

External API access is deferred (DEC-19, section 11).

### Constraints

| Constraint | Value |
|---|---|
| Users | C: about 50 contributors and 200–300 portfolio readers, with 20–30 active users combined (04-non-functional-and-operations) |
| Design workload | C (FIX-02, DEC-14, selected by DEC-31.1): 350 accounts, 30 mixed active users, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board (04-non-functional-and-operations, 06-delivery-and-acceptance FIX-02). This is a test workload, not a business limit. P: the definition of an active user for the workload measurement (00-overview, glossary). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". |
| Identity | C: Okta sign-in (04-non-functional-and-operations, AU-01) |
| Hosting | C: Linux with Docker Compose. Access only from the organisational network or VPN |
| Languages | C: Python and PostgreSQL. TypeScript for the web client (DEC-15) |
| Team | C: The internal development team builds the service with AI tools and operates it (DEC-15 retains this) |

### Quality goals (in priority order)

1. **Feels instant.** The UI shows the result of a user action at once (optimistic update) and does not wait for the server. Local feedback appears in under 100 ms. The server targets for saved acknowledgement and page loads are in 04-non-functional-and-operations.
2. **Collaborative.** Changes made by one user appear for other users who view the same board, task or project within about 1 second (C, DEC-17, RT-01).
3. **Secure by default.** C (AU-01, POL-01, DEC-07, AC-27): Okta sign-in only. One server policy boundary for every request, response field and live event (POL-01, 03-access-control AC-27). P: Auditable changes. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
4. **Recoverable.** C: recovery point objective (RPO) 24 hours and recovery time objective (RTO) 4 business hours (04-non-functional-and-operations). The central database service provides backups, point-in-time recovery and restore (C, DEC-31.5). Evidence that it meets these targets is open item OI-11 (section 12.5). (revised 2026-12-02, DEC-31)
5. **Simple to operate.** A small team can run the service on one VM with Docker Compose.
6. **Easy to extend.** New custom field types need no database schema change. C (DEC-19): One documented API serves the UI now and other programs later (DEC-19). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.

### Non-goals (for now)

- Multi-tenant SaaS. The service is for one organisation.
- C (DEC-18, SC-08): Native mobile apps and a PWA (DEC-18). The web UI is responsive (04-non-functional-and-operations). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- Offline editing.
- C (DEC-19): Access for other programs (DEC-19). Section 11 keeps the design for later. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

### Build vs buy

C (DEC-20): build the service. There is no build-vs-buy evaluation. ADR-0000 is **Accepted: build**. Its evaluation plan is withdrawn. It stays only as history. This document is the plan of record for the build.

---

## 2. Architecture at a glance

```mermaid
flowchart LR
    subgraph Client
        B[Browser<br/>React SPA]
    end

    subgraph "Linux VM (Docker Compose)"
        RP[Reverse proxy<br/>organisation proxy or Nginx<br/>TLS termination]
        API[API service<br/>FastAPI + Uvicorn<br/>REST + WebSocket]
        WK[Worker<br/>Procrastinate jobs, periodic tasks,<br/>outbox relay]
        EW[Export worker<br/>same image, exports queue,<br/>one render at a time]
        RS[Render container<br/>no network,<br/>no secrets]
    end

    subgraph "Central database service"
        PG[(PostgreSQL 17<br/>data, sessions, jobs, outbox,<br/>temporary export files,<br/>live-event LISTEN/NOTIFY)]
    end

    OKTA[Okta<br/>org authorization server]

    B -- HTTPS --> RP
    RP -- /api/v1 and /auth --> API
    RP -- /api/v1/live WebSocket --> API
    RP -- static assets --> B
    API <-- TLS --> PG
    WK <-- TLS --> PG
    EW <-- TLS --> PG
    EW -- input over a pipe or socket --> RS
    API <-- OIDC code flow --> OKTA
    WK -. OPS-02 automation option, not adopted .-> OKTA
```

**Shape:** a **modular monolith**. There is one Python codebase and one deployable image. It runs as three kinds of process:

- C (DEC-28.6, section 6.7): the API, which also serves the WebSocket endpoint (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- the worker, which also runs periodic tasks and the outbox relay
- C (JOB-01, DEC-08): the export worker, which renders PDFs and CSVs one at a time (JOB-01). C (DEC-34.2): It sends each PDF render to a separate render container with no network and no secrets (section 7.6). C (DEC-29.2): Finished files are stored in PostgreSQL (section 7.5). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. (revised 2026-12-02, R-015, R-018) (revised 2026-12-02, DEC-29) (revised 2026-12-05, DEC-34) Superseded by DEC-34: "P (the fallback of section 7.6): It starts each PDF render in a sandboxed subprocess (section 7.6)."

At this scale, microservices add operating cost and no benefit. Internal modules have clear boundaries.

C (DEC-18): There is no object storage, no virus scanner and no SMTP relay. Attachments and email notifications are out of scope (DEC-18). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.

C (DEC-30.2): Live events use PostgreSQL `LISTEN/NOTIFY`. There is no separate message service (section 6.2). (added 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-30.2)" followed the first sentence only.

C (DEC-31.5): The database is an existing, centrally managed PostgreSQL 17 instance outside the application VM. The service runs no database container. The application connects to the instance with TLS (section 12.1). (added 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-31.5)" followed the first sentence only.

---

## 3. Technology stack

### 3.1 Stack decision (C, DEC-15)

C: Use **FastAPI + React**. Retained from the specification: Python, Tailwind CSS, PostgreSQL, Docker Compose on Linux, one application with shared business rules, built and maintained by the internal team with AI tools.

> **Superseded by DEC-15.** Specification v1.11 section 13 (C): "Adopt Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose on Linux. Keep one application with shared business rules." The decision table in specification section 18 recorded the same stack.
>
> DEC-15 replaces Django, Django templates, HTMX and Gunicorn. The other items stay.

Accepted cost (DEC-15): the team must build the administration screens, because there is no Django admin. The team maintains a TypeScript front end and its build toolchain.

### 3.2 Backend

| Concern | Choice | Why |
|---|---|---|
| Language | **Python 3.14** (P) | Team preference, mature ecosystem |
| Web framework | **FastAPI** | Async, typed with Pydantic, generates OpenAPI, native WebSockets |
| ASGI server | **Uvicorn** (standalone workers, or under Gunicorn as a process manager) | Production-proven. Gunicorn is optional after DEC-15 |
| WebSocket library | C (DEC-45.2): **websockets**, pinned exactly as `websockets==17.4`. New (packet 027) | Uvicorn needs it for WebSocket support at `/api/v1/live`. Uvicorn selects it first. It has no dependencies of its own. It is a new runtime dependency (DEC-11). Dependabot covers it (revised 2026-12-08, DEC-45) |
| ORM / SQL | **SQLAlchemy 2.1** (async) | Mature and explicit. Works well with PostgreSQL features such as JSONB. Packet 004 moved from the 2.0 line to the 2.1 line (decision by David, 2026-12-03) (revised 2026-12-04, packet 004) Superseded by packet 004: "**SQLAlchemy 2.0** (async)" |
| Settings | **pydantic-settings** | Reads the `PM_` environment variables into typed settings (section 12.3) (added 2026-12-04, packet 002) |
| Migrations | **Alembic** | Standard partner to SQLAlchemy |
| Validation | **Pydantic v2** | Request and response schemas, per-field-type validation of custom field values |
| OIDC client | **Authlib** | Maintained OIDC library. ID-01 adds the identity rules (section 4.2) |
| HTTP client for OIDC | **httpx2** | Authlib 1.9 builds its httpx integration on httpx2. The API reads the discovery document and the key set and exchanges the code with it (added 2026-12-04, packet 007) |
| JOSE library | **joserfc** | Validates the signature and the claims of the ID token. Authlib also depends on it (added 2026-12-04, packet 007) |
| Background jobs | **Procrastinate** (PostgreSQL-backed, async). C (DEC-52.2): pinned exactly as `procrastinate==3.12.0` | Implements JOB-01–JOB-04 with durable jobs in the main database and no broker. Refer to ADR-0008. C (DEC-52.1, DEC-52.2): ADR-0008 is Accepted. Increment 3 adds Procrastinate as a runtime dependency. It is a new runtime dependency (DEC-11). P (spec 065, DEC-52.16): Its first job is the CF-10 job. P (spec 065, DEC-52.16): Dependabot covers it (added 2026-12-20, DEC-52) |
| PostgreSQL driver | **psycopg 3** (async) | Required by Procrastinate. One driver for the application and the job queue |
| PDF rendering | **WeasyPrint** (pinned, patched release) | Under JOB-05 (section 7.6) |
| Templates for PDF | **Jinja2** with autoescape | Trusted application templates only (JOB-05) |
| Packaging | **uv** | Reproducible, locked dependencies |
| Lint / format / types | **Ruff**, **mypy** (or pyright), **import-linter** | import-linter enforces the policy boundary (POL-02) |
| Tests | **pytest**, **pytest-asyncio**, **testcontainers** (real PostgreSQL 17, the production version, DEC-31.5) | C (DEC-31.5): automated tests use PostgreSQL 17 in testcontainers. (revised 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |

### 3.3 Frontend

| Concern | Choice | Why |
|---|---|---|
| Language | **TypeScript 6.0.x** (strict) | Type-safe end to end with the generated API client. TypeScript stays on 6 until typescript-eslint supports TypeScript 7 (decision by David, 2026-12-03, packet 003) (revised 2026-12-04, packet 003) Superseded by packet 003: "**TypeScript** (strict)" |
| Framework | **React 19** | Largest ecosystem for rich interactive UIs |
| Build | **Vite** | Fast development server. Production build has no `eval` (CSP-01) |
| React support in Vite | **@vitejs/plugin-react** | The Vite plugin for React (added 2026-12-04, packet 002) |
| Package manager | **npm** with `web/package-lock.json`. Node 22 (`web/.nvmrc`) | Exact versions in `web/package.json`. One lock file for the frontend (added 2026-12-04, packet 002) |
| Routing | **TanStack Router** | Type-safe routes. P: The board filters, except the title or ID text term, live in the URL, so Return to board restores them (01-work-management, KX-07). C (DEC-44.3): The text term stays in page memory only. The return from the task page restores it. URLs and return state hold IDs only, never names or values (C, DEC-29.5, section 6.6). These are not saved personal views (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-08, packet 024, DEC-44) Superseded by packet 024 and DEC-44: "Board filters live in the URL, so Return to board restores them (01-work-management, KX-07)." |
| Server state | **TanStack Query** | Caching, optimistic updates, refetch after live events (revised 2026-12-02, DEC-29) |
| Client state | **Zustand** | Small UI-only state (selection, panels, drag state) |
| Styling | **Tailwind CSS v4** (C) | Consistent, easy to theme, static CSS output |
| Components | **shadcn/ui** (on Base UI primitives) | Accessible and owned by us, so it can have its own visual identity. shadcn/ui made Base UI its default in July 2026. David chose Base UI on 2026-12-18. P: Packet 064 brought shadcn/ui in. The components are in `web/src/components/ui/` (revised 2026-12-18, packet 064) Superseded by packet 064: "**shadcn/ui** (on Radix primitives)" |
| Tables | **TanStack Table + TanStack Virtual** | Report tables, lists and administration screens |
| Drag and drop | **dnd-kit** | Kanban card moves. Always paired with a Move to control (01-work-management, KX-08) |
| Animation | **Motion** | Small transitions. Respects `prefers-reduced-motion` |
| Charts | **Recharts** or **ECharts** | Dashboards. The chosen library must operate under CSP-01 |
| Dates | **date-fns** with time zone support | Display in Europe/London by default (04-non-functional-and-operations) |
| API client | **Generated from OpenAPI** (`openapi-typescript` + `openapi-fetch`, or Orval) | Backend and frontend contracts cannot drift |
| Tests | **Vitest**, **Testing Library**, **Playwright**, **axe** | C (DEC-38): Playwright (`@playwright/test`) is the browser test tool. It is a test tool only. It is not a runtime dependency, and it is not in an application image. Its version is pinned exactly, on the 1.65 line (section 3.5). The scope now is local smoke tests of the sign-in, the demo slice and the browser state after sign-out, with Chromium only. C (DEC-39): the `E2E` workflow runs the Playwright smoke test in CI on push to `main` and on manual start. It is not a required check. Dependabot watches `e2e/` (npm and docker). Playwright gets patch updates only. Other browsers are open item OI-16. Vitest, Testing Library and axe stay P. (revised 2026-12-06, DEC-38) Superseded by DEC-38: the row had no marker, and Playwright was P under the rule of this document. (revised 2026-12-06, DEC-39) Superseded by DEC-39: "A CI job and other browsers are open item OI-16." |
| Test DOM | **jsdom** (test only) | The browser DOM for Vitest and Testing Library. It is not in the production build (added 2026-12-04, packet 002) |
| Lint | **ESLint** with **typescript-eslint** | Lint rules for TypeScript and React code. The typed rule sets are a later step (added 2026-12-04, packets 002 and 003) |

Rich text is not used. Comments, descriptions and long-text custom fields are plain text (01-work-management, CO-01 P part and CF-11).

P: The demo screens of packet 013 do not use the routing, server-state and styling choices of the table yet. (added 2026-12-06, packet 013)

- Routing: the browser History API.
- Server state: plain `fetch` calls.
- Styling: one plain stylesheet, `web/src/styles.css`.

P: TanStack Router and TanStack Query come with the first full screen packet of Increment 2. Tailwind CSS v4 (C, DEC-15) came with packet 064, together with shadcn/ui on Base UI. (added 2026-12-06, packet 013) (revised 2026-12-18, packet 064) Superseded by packet 064: "Tailwind CSS v4 (C, DEC-15) comes with the same packet."

### 3.4 Data and infrastructure

| Concern | Choice |
|---|---|
| Database | **PostgreSQL 17** (C: PostgreSQL. C, DEC-31.5: an existing, centrally managed PostgreSQL 17 instance for development and production). C (DEC-31.5): The service runs no database container. The application connects to the instance with TLS. C (DEC-15, the confirmed PostgreSQL rule): It holds the business data. C (SES-01 implementation item 1, DEC-09): It holds the sessions. C (JOB-01, DEC-08): It holds the jobs and the export job state. C (DEC-29.2): It holds the temporary export files. P (section 6.2, no DEC adopts the outbox): It holds the outbox. The roles, permissions, extensions and connections that the service needs are open items OI-12 and OI-13 (section 12.1) (revised 2026-12-02, DEC-31) Superseded by DEC-31: “PostgreSQL 18 (C: PostgreSQL. P: version 18)”. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: Holds business data, sessions, jobs, the outbox, export job state and temporary export files." |
| Real-time fan-out | C (DEC-30.2): **PostgreSQL `LISTEN/NOTIFY`**. There is no separate message service. The relay and the live hub use the database that they already use (section 6.2) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) |
| Temporary export files | C (DEC-29.2): stored in **PostgreSQL**, in the `export_file` table. Expiry is a `DELETE`. There is no export volume (JOB-03, section 7.5) (revised 2026-12-02, R-018) (revised 2026-12-02, N-007, N-008, DEC-29) |
| Reverse proxy | The organisation's HTTPS proxy where available, otherwise **Nginx** (TLS, static files, WebSocket upgrade). The Nginx image is `nginxinc/nginx-unprivileged`, pinned by version and digest in the `Dockerfile`. It runs as a non-root user (added 2026-12-04, packet 003) |
| Containers | **Docker** images. **Docker Compose** for deployment (C) |
| Development identity provider | C (LOCAL-01, DEC-06): **Dex**, development profile only (LOCAL-01). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. P: Dex version 2.46.1, pinned by version and digest in `deploy/compose/compose.yaml` (added 2026-12-04, packet 003) |

### 3.5 Version and maintenance policy (C / P)

(revised 2026-12-04, DEC-31) Superseded by DEC-31: the heading marker was "(P)", and the first four bullets had no marker of their own.

- C (DEC-11, selected by DEC-31.1): Pin supported patch releases and lock all Python and npm dependencies. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the heading marker "(P)".
- P: Name an upgrade owner. Review published support dates of Python, PostgreSQL, FastAPI, React, Procrastinate, WeasyPrint and the base image at least quarterly. Upgrade before support ends.
- P: FastAPI uses 0.x version numbers and has no long-term-support line. Review its release notes at each monthly dependency review.
- C (DEC-11, selected by DEC-31.1): Confirm the complete version set before use (DEC-11). Each component is pinned when that component is introduced. P: Python 3.14 until the backend component is built (07-decision-register, section 5.10). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the heading marker "(P)".
- C (DEC-31.5): PostgreSQL is version 17. The central database service owns PostgreSQL upgrades. The upgrade policy from version 17 to later versions is open item OI-14. (added 2026-12-02, DEC-31)
- C (DEC-38): Playwright (`@playwright/test`) is pinned exactly, on the 1.65 line. A move to another minor or major line needs a spec packet, as for the other DEC-11 version lines. (added 2026-12-06, DEC-38)
- P: Packet 015 pins `@playwright/test` 1.65.2 in `e2e/package.json`, with its own `e2e/package-lock.json`. `e2e/` is a separate npm package, not a part of `web/` (section 15.1). Dependabot covers `e2e/` (DEC-39, next bullet). (added 2026-12-06, packet 015) (revised 2026-12-06, DEC-39) Superseded by DEC-39: "Dependabot does not cover `e2e/` yet. Open item OI-16 holds this question."
- C (DEC-39): Dependabot watches `e2e/`: npm in `/e2e` and the docker base image of `e2e/Dockerfile`. `@playwright/test` gets patch updates only, on the 1.65 line (DEC-38). Node stays on major 22. (added 2026-12-06, DEC-39)
- P: Dependabot proposes the dependency and image updates (`.github/dependabot.yml`). It ignores these updates, because a decision by David keeps the line: (added 2026-12-04, packets 003 and 005)
  - TypeScript major versions. TypeScript stays on 6 until typescript-eslint supports TypeScript 7 (packet 003).
  - Python minor and major versions of the base image. Python stays on 3.14. Patch updates still arrive (packet 005).
  - Node major versions of the base image. Node stays on 22. Minor and patch updates still arrive (packet 006). (added 2026-12-04, packet 006)

### 3.6 Alternatives considered

| Option | Decision |
|---|---|
| Django + Django templates + HTMX (specification v1.11 stack) | Superseded by DEC-15. It suits forms and CRUD. It makes drag and drop, optimistic updates and live updates harder. It does not give one documented API that the UI and later integrations share |
| Django + DRF / Django Ninja with a React client | Viable. Not chosen because async WebSockets are simpler in FastAPI and its typed OpenAPI output is cleaner |
| Python UI frameworks (Reflex, NiceGUI, Streamlit) | Not suitable for a polished, interactive collaborative app |
| Next.js | Server rendering is not needed behind sign-in. A static SPA is simpler on-prem |
| arq | Original choice in v0.1. Rejected: maintenance-only since October 2025 (ADR-0008) |
| Celery | Needs a broker. JOB-01 allows no additional broker (C, DEC-08). Rejected (ADR-0008) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "JOB-01 proposes no broker." |
| Redis pub/sub for the live fan-out (the choice up to v0.6) | Dropped by DEC-30.2 (C). PostgreSQL `LISTEN/NOTIFY` is the fan-out. It is already used to wake the relay and the job workers, and to signal access changes to the live hub (section 6.4). The first release has one API replica (C, DEC-28.6), and live events are invalidation-only (C, DEC-29.1). Redis is therefore not necessary, and one service fewer runs. OI-10 is closed (section 17, question 9) (revised 2026-12-02, R-043, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) |
| Adopting an existing product (Plane, OpenProject, ...) | C (DEC-20): Not evaluated. DEC-20 decided to build. Refer to ADR-0000 (evaluation plan withdrawn, kept as history) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |

---

## 4. Identity, sessions and authorisation

The identity and session **policy** is in 04-non-functional-and-operations (AU-01–AU-03, Okta settings, session and offboarding policy, SES-01 policy, OPS-02). The permission model is the AC catalogue in 03-access-control. This section describes the implementation.

### 4.1 Okta sign-in — backend-for-frontend (BFF) pattern

The **backend** is the OIDC client. The browser never holds Okta tokens. It holds only `HttpOnly`, `Secure`, `SameSite=Lax` cookies with the `__Host-` prefix. These are the session cookie `__Host-session` and, during sign-in, the login cookie `__Host-login`. (revised 2026-12-04, packet 007) Superseded by packet 007: "It holds only an `HttpOnly`, `Secure`, `SameSite=Lax` session cookie with the `__Host-` prefix."

```mermaid
sequenceDiagram
    participant U as Browser
    participant A as API (FastAPI + Authlib)
    participant O as Okta (org authorization server)
    participant P as PostgreSQL

    U->>A: GET /auth/login
    A->>U: 302 to Okta /authorize (code + PKCE, state, nonce)
    U->>O: Authenticate (MFA per Okta policy)
    O->>U: 302 to /auth/callback?code=...
    U->>A: GET /auth/callback?code=...
    A->>O: Exchange code for tokens (back channel)
    O-->>A: id_token
    A->>A: Validate signature, issuer, audience, expiry, nonce, state
    A->>P: Find or create profile by (issuer, subject) only (ID-01)
    A->>P: Reject if suspended. Create session row (SES-01)
    A->>U: Set-Cookie: __Host-session; HttpOnly; Secure; SameSite=Lax
    U->>A: API calls and WebSocket with cookie
```

**Details (P)**

- **Okta app type:** OIDC *Web Application* (confidential client), Authorization Code flow with PKCE.
- **Issuer:** the Okta **org authorization server**. The exact issuer comes from IT. Do not assume `/oauth2/default`.
- **Scopes:** `openid profile email`. No `groups` scope and no groups claim. No `offline_access`, so the service stores no refresh token.
- **Login request:** `GET /auth/login` stores the state, the nonce and the PKCE verifier in a `login_request` row (section 5.1). The `__Host-login` cookie holds only a random handle for that row. The callback deletes the row, so each request works once. A request is valid for 10 minutes. (added 2026-12-04, packet 007)
- **Tokens:** the API discards all Okta tokens after validation. While Okta sign-out is not required, it also discards the ID token. If the organisation requires Okta sign-out, the API must keep the ID token, because Okta needs it as `id_token_hint`. The API then stores the ID token in the session row and never sends it to the browser. (revised 2026-12-04, packet 007) Superseded by packet 007: "the API discards Okta tokens after validation. It keeps the ID token only if the organisation requires Okta sign-out, because Okta needs it as `id_token_hint`. The API stores the ID token in the session row and never sends it to the browser."
- **Roles (C, SC-06, AC-01, AC-16):** the API never derives roles or teams from Okta. Roles, teams and memberships are local (03-access-control, AC-01 and AC-16). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet was P under "Details (P)".
- **Sign-out:** `POST /auth/logout` deletes the session row, clears the session cookie and returns `204`. The client then shows the signed-out page, `GET /auth/signed-out`. The broader Okta session stays unchanged unless policy requires otherwise (04-non-functional-and-operations). The client clears browser state before it renders anything (C, DEC-29.5, section 6.6). (revised 2026-12-02, N-017, DEC-29) (revised 2026-12-04, packet 007) Superseded by packet 007: "deletes the session row and shows a signed-out page."
- **CSRF:** `SameSite=Lax` cookie and a session-bound CSRF token in the `X-PM-CSRF-Token` header on every API request, reads included. Every state-changing request also gets an `Origin` check. The token is a hash of the session token with its own prefix, so it needs no key and no column. `GET /api/v1/me` gives the token to the client. (revised 2026-12-04, packet 007) Superseded by packet 007: "a session-bound CSRF token in a request header on every state-changing request". (revised 2026-12-14, DEC-48) Superseded by DEC-48: "a session-bound CSRF token in the `X-PM-CSRF-Token` header on every state-changing request, and an `Origin` check".
  - P: Reads (DEC-48): a safe-method request under `/api/v1` needs exactly one `X-PM-CSRF-Token` equal to the token of the session cookie. Otherwise the answer is `401 session_changed`. The check comes after the session check, so no cookie and an expired session stay `401 unauthenticated`. A refused read does not clear the cookie and is not user activity. The client then reads `GET /api/v1/me` again. A `/me` answer of another user runs the account-change purge (DEC-29.5). (added 2026-12-14, DEC-48)
  - P: Exempt (DEC-48): `GET /api/v1/me`, because it gives the token to the client. The `/auth/*` routes, the health routes and the live WebSocket are outside the check. The live WebSocket has its own token check in the `hello` message (section 6.1). (added 2026-12-14, DEC-48)
  - P: Writes keep the CSRF middleware. A wrong token or `Origin` gives `403 csrf_rejected` before any route runs. (added 2026-12-14, DEC-48)
  - P: The check is part of the check on every protected request of SES-01 (implementation), item 2, in section 4.3. The C text of section 4.3 does not change. (added 2026-12-14, DEC-48)
- **WebSockets:** the upgrade request must carry the session cookie and an allowed `Origin`.
- **Routes and origin (P).** The service runs on one origin, `https://<service-host>`. The proxy sends `/auth/*`, `/api/v1` and `/api/v1/live` to the API. The sign-in routes are `GET /auth/login`, `GET /auth/callback` (the registered redirect URI, `https://<service-host>/auth/callback`), `POST /auth/logout` (with the CSRF token) and `GET /auth/signed-out` (the signed-out page). The API trusts `X-Forwarded-Proto` and `X-Forwarded-For` only from the proxy address (Uvicorn `--forwarded-allow-ips`). Local development uses the same routes (section 12.8). (added 2026-12-02, R-037) (revised 2026-12-04, packet 007) Superseded by packet 007: "`POST /auth/logout` (with the CSRF token) and the signed-out page."

### 4.2 Identity key — ID-01

**ID-01  C / P.** C (DEC-06, selected by DEC-31.1): Find or create a profile exclusively by the exact validated (issuer, subject) pair, protected by a database uniqueness constraint and transaction-safe creation. Email, display name and username are mutable attributes. They are never lookup, fallback, linking or recovery keys. Different subjects with the same reused email remain different people with no transferred roles or history. Authlib validates tokens but does not look up or create users. The application code owns lookup and creation, and must not add an email-based path. Review the Authlib integration's validation and add explicit checks for any of signature, issuer, audience, expiry and nonce that it does not enforce. If the service calls UserInfo, validate that the UserInfo subject equals the ID-token subject. P (DEC-06, DEC-31.2): the OIDC library Authlib. DEC-31.1 adopts the provider-independent rule, not the proposed library. (revised 2026-12-02, DEC-15) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Implementation notes (C / P): (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Implementation notes (P):"

- C (ID-01, DEC-06): The profile table has a unique constraint on the (issuer, subject) pair. P: The table is `user`, with the columns `okta_issuer` and `okta_subject`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "`user` has a unique constraint on `(okta_issuer, okta_subject)`." was P under "Implementation notes (P)".
- P: Creation uses `INSERT ... ON CONFLICT (okta_issuer, okta_subject) DO UPDATE SET name = ..., email = ..., updated_at = ... RETURNING id, role, suspended`. C (ID-01, DEC-06): Concurrent first sign-ins therefore resolve to one profile (03-access-control, AT-21). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Implementation notes (P):". (revised 2026-12-04, packet 007) Superseded by packet 007: the statement was "`INSERT ... ON CONFLICT (okta_issuer, okta_subject) DO UPDATE SET name = ..., email = ... RETURNING id`".
- C (AC-01): A new profile gets the Portfolio viewer role and nothing else (03-access-control, AC-01). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Implementation notes (P):".
- C (ID-01, DEC-06, AC-16): An operator command creates the initial service administrator. P: The command is `admin-bootstrap --issuer ... --subject ...` through the entry point of the application image (section 12.8). (revised 2026-12-04, packet 007) Superseded by packet 007: "P: The command can be `pm admin bootstrap --issuer ... --subject ...`." C (ID-01, DEC-06, AC-16): The first person to sign in never becomes an administrator (04-non-functional-and-operations). The command is an operator-only exception to Viewer-first admission. It writes an administrator audit entry. It changes nothing when an operator runs it again for an existing administrator. The same command recovers from the loss or suspension of the last effective administrator. The rules are in 03-access-control, AC-16. (revised 2026-12-02, R-036) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet was P under "Implementation notes (P)", and the first sentence said "An operator command creates the initial service administrator, for example `pm admin bootstrap --issuer ... --subject ...`."

### 4.3 Sessions — SES-01 implementation

The SES-01 policy (two clocks, 30 minutes idle and 8 hours absolute (C, DEC-09), which requests count as user activity) is in 04-non-functional-and-operations. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "proposed 30 minutes idle and 8 hours absolute". The implementation is as follows.

**SES-01 (implementation)  C.** C (DEC-09, selected by DEC-31.1): the ten items that follow. (revised 2026-12-02, DEC-15, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

1. **Storage.** Sessions are rows in PostgreSQL table `session`: `id`, hash of the session token, `user_id`, `authenticated_at`, `last_user_activity_at`, `absolute_expires_at`, `revoked_at`, `created_at`. The cookie carries only the random token. The database stores only its hash. (revised 2026-12-02, DEC-30: the sentence on sessions outside PostgreSQL is removed) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
2. **Check on every protected request.** The API rejects the request when the idle deadline or the absolute deadline is past. It also rejects the request when the session is revoked or the user is suspended. It uses database server time. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
3. **Client marker.** In a single-page application, the server cannot tell a user action from a background request. The client must therefore mark requests that come directly from a user action with the header `X-PM-Interaction: user`. These are navigation to a view, explicit filter or search actions and interactive form submissions. TanStack Query refetches, polling, live-update recovery, export-status checks and prefetches must not send the marker. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
4. **Server classification.** Each endpoint declares an activity class: `interactive` or `background`. The default is `background`. A request refreshes `last_user_activity_at` only when it has the marker, the endpoint is `interactive` and the request succeeds. The notification poll, export-status, heartbeat and WebSocket endpoints are always `background`, even with the marker. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P." C (DEC-45.11): The notification routes are under `/api/v1/me/notifications`. The list route is `interactive` and the count route is `background`. A user who opens the inbox then counts as active. A poll sends no marker. P (spec 025, section f): The count route `GET /api/v1/me/notifications/unread-count` is the notification poll endpoint of this item. New (packet 031). (revised 2026-12-08, DEC-45)
5. **No backwards movement.** The update is `SET last_user_activity_at = greatest(last_user_activity_at, now())`. No request resets the absolute clock. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
6. **Write rate and tolerance.** The API writes `last_user_activity_at` at most once every 30 seconds per session. The idle deadline is therefore `last_user_activity_at` plus the idle limit plus 30 seconds. A session never expires before one full idle period after the last interaction. It expires at most 30 seconds after the end of that period. The approved tolerance is in 04-non-functional-and-operations, SES-01. (revised 2026-12-02, R-035) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
7. **Live connections.** WebSocket messages, received events and heartbeats are never user activity (01-work-management, RT-05). The live hub closes a connection when its session reaches either deadline, is revoked, or its user is suspended (03-access-control, AC-27). Before the hub closes a connection at the idle deadline, it re-reads the session from the database. HTTP activity in another tab can extend that deadline. The absolute deadline never moves later (item 5). So the hub closes a connection at the absolute deadline from the value of the handshake admission read, without a new database read (DEC-49). All tabs of a browser share one session row. Concurrent requests use `greatest(...)` (item 5), so their order of arrival does not matter. (revised 2026-12-02, R-035) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P." C (DEC-45.8): Sign-out sends `NOTIFY session_ended`. A 5-second reconciliation and a re-examination after each `LISTEN` reconnect cover a lost notification. A timer for each connection and a delivery guard stop delivery at the idle deadline, with its 30-second tolerance. They also stop it at the absolute deadline, with no tolerance. The hand-off locks the session row (section 6.3). P (spec 025, sections d2 and g): The timer fires at the earlier deadline. At the idle deadline it re-reads the session first, with database time. At the absolute deadline it closes the connection without a read, never before the deadline (DEC-49). The details are in sections 6.3 and 6.4. New (packet 027). (revised 2026-12-08, DEC-45) (revised 2026-12-17, DEC-49) Superseded by DEC-49: "The hub re-reads the session deadlines from the database before it closes a connection, because HTTP activity in another tab can extend the idle deadline." and "The timer fires at the earlier deadline and re-reads the session first, with database time."
8. **Suspension and sign-out.** When a user is suspended, the same transaction revokes all of the user's sessions and publishes an access-change event (section 6.4). The next protected request fails. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
9. **Restore.** After a database restore, all session rows are deleted before the service reopens. Every user must sign in again (04-non-functional-and-operations OPS-03, section 12.5). (revised 2026-12-02, R-012, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."
10. **Logging.** Never log session tokens, CSRF tokens or Okta tokens. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "SES-01 (implementation)  P."

The marker is not a security control, and it does not prove that a person is present. It marks first-party UI interaction, as opposed to the client's background traffic. A user's own script can send it, but only with that user's valid session. It exists so that the client's background traffic does not extend the idle clock. (revised 2026-12-02, R-035)

### 4.4 Leavers (OPS-02)

C (OPS-02, DEC-09, DEC-31.3): The OPS-02 manual process stays the plan of record (04-non-functional-and-operations): Okta unassignment plus local suspension. Local suspension revokes sessions at once (section 4.3). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the rule of this document.

**Automation option (Not adopted, DEC-31.3).** DEC-31.3 does not adopt this option. There is no Okta API service app. The text that follows is kept as history. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Automation option (P, not approved)."

If the manual process cannot meet the approved revocation window, an hourly worker job can do two separate checks:

- the user status from the Okta Users API, including deprovisioned users
- the effective assignment to this application (direct or through a group) from the Okta Apps API.

The job suspends a user who is deactivated, deprovisioned or no longer assigned. A failed run raises an alert. An hourly job cannot guarantee a revocation window shorter than its interval plus any delay. It needs an Okta API service app on the org authorization server with `private_key_jwt` client authentication and read-only scopes (`okta.users.read`, `okta.apps.read`). (revised 2026-12-02, R-013) DEC-31.3 closed open item **OI-04**: there is no Okta API service app. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Whether this app is allowed is open item **OI-04**." SCIM provisioning is not proposed for the first release.

### 4.5 Authorisation — POL-01, POL-02, POL-03

C (POL-01, DEC-07): The AC catalogue in 03-access-control is the only permission model. That includes AC-23–AC-26 for custom fields and AC-27 for live events. Architecture v0.2's workspace and board roles and its Okta-group-to-role mapping are removed. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.

**POL-01  C.** C (DEC-07, selected by DEC-31.1): One explicit-actor application policy module implements the permission catalogue (03-access-control, AC-01–AC-27). Protected selectors return only authorised records and fields. Every API endpoint, list, count, search, autocomplete, board, My tasks, notification, report, export, live event and worker uses those selectors before aggregation, pagination or serialisation. Responses contain only the fields that the actor can read. This includes custom field values (01-work-management, CF-07), hidden comment bodies and retained revisions. Missing actor or unsupported action denies access. Do not rely on browser controls, or on thread-local or context-variable identity. Entry points must not query protected models without the policy boundary. Document and review narrow migration and operator exceptions. (revised 2026-12-02, DEC-15, DEC-16, DEC-17) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

**POL-02  C.** C (DEC-07, selected by DEC-31.1): Mutations retrieve authorised current state, do a check of the specific action and commit atomically. Visibility does not imply project-field, project-link or lifecycle authority. Recheck scope under concurrency. Do not add generic administration tools that bypass the service's intended boundary (for example a database-backed administration site), unless they are subject to the explicit administrator policy. Do negative tests of direct requests across every protected surface, including nested labels, filter choices, output metadata, counts and live events. The architecture review must include a check for unscoped ORM use. (revised 2026-12-02, DEC-15) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

**POL-03  C.** C (DEC-07, selected by DEC-31.1): Start with direct indexed PostgreSQL report queries and a consistent current-data read. Do not implement an application report-result cache initially. Do a load test before you state that the target is met. Add caching only after a measured need and a reviewed permission/withdrawal invalidation design. Reader-dependent team totals are intentional and labelled Work you can access. No count of inaccessible records is exposed. Custom field filters and groupings use the same selectors and the same rules. (revised 2026-12-02, DEC-16) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Implementation (P):

- An `Actor` object (user ID, role, enabled state, team IDs, current disclosure revision) is built once per request. A FastAPI dependency builds it. It is passed explicitly to every service and selector call. Reads use it as built. A write re-reads the actor's state inside its transaction ("Authority inside the write transaction", below). (revised 2026-12-02, R-009) P: The team IDs are the memberships of teams that are not retired (DEC-32.1). `load_actor()` reads the role, the suspension, the memberships and the disclosure revision in one statement. (added 2026-12-04, packet 008) C (DEC-46.5): For search, the server access check on every request is the control for access loss. P: A read route reads the access of the user before its read snapshot starts. C (DEC-46.5): A later packet moves this access read for all read routes together. (added 2026-12-09, DEC-46) P (spec 147, DEC-62.18): Increment 4 adds before-state fields to `Actor`. They hold the grants, the visibility and the owner that an access change replaced. They work as `restored_team_ids` does for a team retirement. `project_visible()`, `scope_visible()` and `_task_visible()` in `policy/selectors.py` honour these fields. The undo branches of the grant, visibility and owner changes set them (I4-09a). (added 2026-12-29, DEC-62)
- Selectors return SQLAlchemy `Select` objects, for example `visible_projects(actor)`, `visible_tasks(actor)`, `team_board_tasks(actor, team_id)`, `readable_fields(actor, record_type, project_id)`. Services add filters, ordering and pagination to them. Counts are computed from the same selectors before pagination. P: Packet 008 built `visible_projects(actor)`, `visible_teams(actor)` and `project_grants(actor, project_id)`. Packet 009 opened `visible_teams(actor)` to Portfolio viewers. The other selectors come with later packets. (added 2026-12-04, packets 008 and 009) P: Packet 012 built `visible_tasks(actor)` and `counted_project_tasks(actor)`. `visible_tasks(actor)` returns no task to a Portfolio viewer (AC-02). `counted_project_tasks(actor)` gives the project and the status of each task that the project task counts include (PR-03). (added 2026-12-06, packet 012) P: Packet 019 built `eligible_assignees(project_id, team_id)`. It returns the users who can become a new assignee of a task now. Each user is an enabled Contributor or administrator. For a project task, the user can read the project. For an operational task, the user is a member of the responsible team, and the team is not retired (TK-03.P, AC-17). (added 2026-12-07, packet 019) P: Packet 024 built `eligible_project_people(project_id)`. It returns the enabled Contributors and administrators who can read the project now. `eligible_assignees()` uses it for a project task. The project board assignment filter offers and accepts only these people (KX-03). (added 2026-12-08, packet 024) P: Packet 037 search uses `visible_projects(actor)` and `visible_tasks(actor)` with no action check, as the project list does. Every signed-in role can search. C (POL-01, FND-01, DEC-07, DEC-03): The selectors decide visibility before matching, counting and paging. C (FND-01, DEC-03): A Portfolio viewer gets projects only. P: `visible_tasks()` returns no task to a viewer (AC-02). (added 2026-12-09, packet 037) C (DEC-62.10): The responsible person of a risk/issue can be every unsuspended user who can read the project, Portfolio viewers included. P (spec 147, DEC-62.18): Increment 4 adds the selector `responsible_candidates(project_id)` for these users. (added 2026-12-29, DEC-62)
- Action checks are explicit functions, for example `authorize(actor, "task.move", task)`. Unknown actions deny.
- **Action names (P).** (added 2026-12-04, packets 008 and 009) The policy module defines these actions:
  - `project.read`, `project.create`, `project.update`, `project.manage_access`, `project.archive`, `project.restore` and `project.board.read`
  - `team.list`, `team.read`, `team.manage`, `team.membership.manage` and `team.board.read`
  - `user.manage`
  - `task.create` and `task.move` (added 2026-12-06, packet 012)
  - `task.update`, `task.assign` and `task.unassign` (added 2026-12-07, packet 019)
  - `my_tasks.read` (added 2026-12-08, packet 024).

  P: The demo slice routes use `project.create`, `project.board.read`, `task.create` and `task.move` (section 10.2). `task.create` allows a Contributor or an administrator. The responsible team must not be retired. A new project task needs a project that is not archived and is Planned, Active or On Hold (LIF-01, LIF-02). A new operational task needs membership of the team, or the administrator role (AC-17). `task.move` allows a Contributor or an administrator (AC-08). The task must not be archived. A project task needs a project that is not archived and is Planned, Active or On Hold (LIF-01, LIF-02). An operational task needs membership of its team, or the administrator role (AC-17). `task.move` does not check whether the team is retired. (added 2026-12-06, packet 012) P: The task detail routes of packet 019 use `task.update`, `task.assign` and `task.unassign` (section 10.2). The three actions use the `task.move` rule. The record of `task.update` is `TaskUpdateRecord`: the task and the destination team, or none. A team change of an operational task also needs membership of the destination team, or the administrator role (AC-17). Like `task.move`, the three actions do not check whether the current team is retired. (added 2026-12-07, packet 019) C (DEC-43): The service refuses to move a task out of Done while its responsible team is retired, with `409 team_retired`. A reorder inside Done stays allowed. P: Packet 023 builds this check. (added 2026-12-07, DEC-43) P: The My tasks routes of packet 024 use `my_tasks.read` (section 10.2). It allows an enabled Contributor or administrator and takes no record. A Portfolio viewer gets `403` (AC-21). (added 2026-12-08, packet 024)

  C (DEC-32.2): A Portfolio viewer can list teams and read the teams that are not retired. P: `team.list` allows every enabled actor. `team.read` allows a team that is not retired. An administrator can also read a retired team. P: `authorize()` denies by default. A missing or disabled actor, an action without a rule and a record of the wrong type deny. The selectors decide visibility in SQL. `authorize()` decides only the role, ownership and lifecycle parts.

  P: Later packets add these actions: (added 2026-12-24, packets 077, 084 and 094)
  - `comment.add`, `comment.edit` and `comment.hide` (added 2026-12-24, packet 077)
  - `field.read`, `field.manage`, `field.promote` and `audit.read` (added 2026-12-24, packet 084)
  - `field.people.read` (added 2026-12-24, packet 094)

  P: The comment routes of packet 077 use the comment actions (section 10.2). `comment.add` uses the `task.move` rule. `comment.edit` uses the same rule and also needs the author of the comment. `comment.hide` allows an administrator in every project state. (added 2026-12-24, packet 077)

  P: The field routes of packet 084 use the field actions (section 10.2). `field.read` allows a Contributor or an administrator. Only the defining authority reads a retired definition. `field.manage` needs an administrator for an organisation field. For a project custom field, it needs the project owner with the Contributor role, or an administrator. It refuses a change on an archived project. `field.promote` allows an administrator, for a project custom field of a project that is not archived. `audit.read` allows an administrator and takes no record. (added 2026-12-24, packet 084)

  P: The people search of packet 094 uses `field.people.read` (AC-26 rule 8). For an existing task, it uses the `task.move` rule. For a new project task, it needs a Contributor and a project that is not archived and is Planned, Active or On Hold. Packet 102 adds the form for a new operational task. It needs a Contributor who is a member of a team that is not retired, or an administrator. (added 2026-12-24, packets 094 and 102)

- **Authority inside the write transaction (AC-28, 03-access-control).** (added 2026-12-02, R-009, R-026) An ordinary protected write transaction starts with `SELECT value FROM disclosure_revision FOR SHARE`. An access change starts with `SELECT value FROM disclosure_revision FOR UPDATE` instead. It takes no `FOR SHARE` on the row before it. A transaction that acts for a user then re-reads the actor's role, enabled state, memberships and grants. The packet 038 operator commands have no actor, so they re-read no actor (section 7.5). Then it locks the parent project row and the target rows in the lock order (next item). Then it does the check of the action. The check includes the action-by-state rules of LIF-03 (01-work-management). Then it writes. Every access change therefore holds the `disclosure_revision` row exclusively from its first statement (JOB-04). It increments the revision later in the same transaction. A lifecycle change updates the project row, which protected writes on that project hold `FOR SHARE`. A protected write and a concurrent access or lifecycle change are therefore ordered. Either the write commits first under the old authority, or it waits and is then checked under the new authority. The result never depends on timing. A bulk action (BK-02) is one transaction under the same rule. A worker job that acts for a user obeys the same rule. Locks obey the single lock order (next item). (revised 2026-12-02, N-002, DEC-29) Trade-off: an access change waits for in-flight writes (milliseconds) and briefly holds new writes. This is acceptable at this scale. C (DEC-37.15): The design stays. The live workload test (R-038, section 16.1) measures this wait at the real workload before the Increment 2 live-update acceptance. A long wait there starts a review, as for the outbox lock wait in section 6.2. (added 2026-12-06, DEC-37) (revised 2026-12-09, packet 036) Superseded by packet 036: "Every access change starts with `UPDATE disclosure_revision` (JOB-04), which takes the same row exclusively." (revised 2026-12-09, packet 036, packet 038) Superseded by packet 036 and packet 038: "Every protected write transaction starts with `SELECT value FROM disclosure_revision FOR SHARE`." and "It then re-reads the actor's role, enabled state, memberships and grants."
- **Lock order (C, DEC-29.4).** (added 2026-12-02, N-002, DEC-29) This is the only lock order in the application. Sections 5.3, 6.2, 6.3 and 7.5 refer to it. They do not define another order. A transaction takes locks in these steps. It can skip a step, but it never goes back to an earlier step.
  1. The `disclosure_revision` row. An ordinary protected write and the live check before send (section 6.3) take it in a shared mode. An access change takes it exclusively (JOB-04). P (DEC-37.5): The shared mode is `FOR SHARE`. An ordinary protected write takes the row `FOR SHARE`. The access change takes the row `FOR UPDATE` as its first lock. C (DEC-29.4): An access change takes no shared lock on the row first, so there is no lock upgrade. P (DEC-37.5): It increments the row with `UPDATE` later in the same transaction. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The `disclosure_revision` row. A protected write and the live check before send (section 6.3) take it `FOR SHARE`. An access change takes it exclusively with `UPDATE` (JOB-04)." (revised 2026-12-09, packet 036) Superseded by packet 036: "A protected write and the live check before send (section 6.3) take it in a shared mode." and "The access change takes the row with `UPDATE`."
  2. Project rows, in ID order.
  3. Board column locks: transaction-level advisory locks keyed by `(board, scope ID, workflow state)`, in key order. A move takes the locks of every column it touches, on both boards, here (section 5.3).
  4. Task rows, in ID order.
  5. Other rows, for example comments, risks/issues and `export_job`, in ID order within each table.
  6. The outbox lock, as the last step before commit (section 6.2).

  P (spec 065, DEC-52.16): Custom field definition rows come between steps 2 and 3. A custom field value write locks the named `field_definition` rows `FOR SHARE` there. The CF-10 job locks its `field_definition` row `FOR UPDATE` there (section 7.2). Thus a value edit never stores an option that a committed mapping removed. For its fencing check, the CF-10 job then locks its `field_change` row `FOR UPDATE`. This lock comes after the `field_definition` row and before the task rows of step 4. Step 4 locks the affected task rows in ID order (spec 065, section g, steps 6 and 7). (added 2026-12-20, DEC-52)

  P: Packet 086 builds the value lock of the note above. A task write with `custom_values` locks the named `field_definition` rows `FOR SHARE` there. A definition change of packet 084 locks the project row of a project custom field at step 2. A create, a restore and a promotion then take a transaction-level advisory lock of the field set. The definition row follows, `FOR NO KEY UPDATE`. The advisory lock makes the CF-11 limit count of one set run one at a time. The CF-10 locks of the note are not built. (added 2026-12-24, packets 084 and 086)

  P: The bulk write of packet 087 sets `lock_timeout` to 2 seconds and `statement_timeout` to 30 seconds before its first lock. A bulk team change takes every column of the old and the new team boards at step 3, in key order, as one list. (added 2026-12-24, packet 087)

  C (DEC-62.15): Increment 4 adds `Timeouts(lock="2s", statement="10s")` for every access-change write, the bulk archive included. A holder statement that runs past 10 seconds fails its whole write. A write behind a long shared holder gets `503` after 4 lock timeouts and fails safe. P (spec 147, DEC-62.18): The `503` is retryable. Nothing commits, and access stays as it was. `run_protected_write()` takes these `Timeouts`. The bulk archive does not use `BULK_TIMEOUTS`. Ordinary protected writes get no default `lock_timeout`. (added 2026-12-29, DEC-62)

  C (DEC-62.13): A project restore is one access-change transaction with these `Timeouts`. The exclusive hold grows with the project size. P (spec 147, DEC-62.18): The restore takes the column locks of both boards in key order, then the returning task rows in ID order. DEC-29.4 gives the general lock order. C (DEC-62.16): I4-17 measures the hold. The targets are a p95 hold of at most 200 ms for a project archive, a task archive, a 100-task bulk archive and a correction. The restore of a 5,000-task project has a target of at most 3 seconds, hold included. A miss starts the DEC-37.15 review. The targets are not refusals. (added 2026-12-29, DEC-62)

  C (DEC-29.4): No lock upgrades. A transaction locks each row once, in the strongest mode that it needs. It never takes a shared lock first and a stronger lock later. If a deadlock or lock timeout still occurs, the server retries the transaction a limited number of times, then returns a retryable error. P (DEC-37.5): A transaction that will change a row takes `FOR UPDATE` (or `FOR NO KEY UPDATE`) the first time. The shared lock is `FOR SHARE`. The server retries up to 3 times, then returns a retryable `503`. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "No lock upgrades. A transaction locks each row once, in the strongest mode that it needs. If it will change the row, it takes `FOR UPDATE` (or `FOR NO KEY UPDATE`) the first time. It never takes `FOR SHARE` first and a stronger lock later. If a deadlock or lock timeout still occurs, the server retries the transaction up to 3 times, then returns a retryable `503`."
- **Write helper (P).** (added 2026-12-04, packet 008) `run_protected_write()` in `policy/write.py` runs a protected write in one transaction. It takes the `disclosure_revision` row as its first lock: `FOR SHARE` for an ordinary protected write, and `FOR UPDATE` with `access_change=True`. It then re-reads the actor and locks the named project rows in ID order. The caller then calls `authorize()` and writes. A missing or disabled actor, or a project that the fresh actor cannot see, gives `404`. The helper retries a deadlock (SQLSTATE `40P01`) or a lock timeout (SQLSTATE `55P03`) up to 3 times. Then the API returns `503` with the fixed body `{"type": "write_conflict_retry", "title": "Try the request again.", "status": 503}` and the header `Retry-After: 1`. P: The demo slice write routes of packet 012 use the helper: project create, task create and the task move (section 10.2). `lock_projects()` locks project rows in ID order. A write calls it directly when it finds its project only after it reads a row with the fresh actor. Task create and the task move lock the project row `FOR SHARE`. (revised 2026-12-06, packet 012) Superseded by packet 012: "No endpoint uses the helper yet. Increment 2 adds the write endpoints." C (DEC-37.9): In Increment 2, every protected write goes through this protected-write helper. An inventory test fails when a protected write does not use the helper. (added 2026-12-06, DEC-37) P: The writes of packet 019 use the helper: the task update and the assignee add and remove (section 10.2). They lock the project row `FOR SHARE` and the task row `FOR NO KEY UPDATE`, and check `authorize()` after the task row lock. A team change also takes the column locks of all four columns of the new team board, in key order, before the task row lock. The task row lock makes the assignee changes of one task run one at a time. (added 2026-12-07, packet 019) C (DEC-45.16, AC-25 rule 20): A task update with another responsible team is an access change. It increments the disclosure revision in its own transaction. P: Packet 036 builds the team change with the access-change mode of the helper. The update first runs in the shared mode. When the body names another team, this attempt rolls back before any other lock and writes nothing. The update then restarts once with `access_change=True`. C (DEC-29.4): There is no lock upgrade. P: When the team still changes, the update calls `bump_disclosure_revision()` after the write, in the same transaction. A body without `team_id`, or with the current team, keeps the `FOR SHARE` path and increments nothing. (added 2026-12-09, packet 036) P: `lock_disclosure_revision()` takes this first lock. The packet 038 operator commands have no actor. They call it directly with `exclusive=True` (section 7.5). (added 2026-12-09, packet 038) (revised 2026-12-09, packet 036, packet 038) Superseded by packet 036 and packet 038: "It takes the `disclosure_revision` row `FOR SHARE`, re-reads the actor and locks the named project rows in ID order."
- **Runtime privileges for row locks (P).** (added 2026-12-04, packet 008) PostgreSQL needs the `UPDATE` privilege for `SELECT ... FOR SHARE`. The runtime role therefore has `UPDATE` on `project` and `disclosure_revision` (OI-12). The other access tables are `SELECT` only until Increment 2 adds the write privileges. P: Migration revision `0004` (packet 012) grants the runtime role these privileges. No grant of revision `0004` includes `DELETE`, because business records are never deleted (section 5.4). (added 2026-12-06, packet 012) (revised 2026-12-07, packet 019) Superseded by packet 019: "No grant includes `DELETE`, because business records are never deleted (section 5.4)."
  - `INSERT` on `project`
  - `SELECT`, `INSERT` and `UPDATE` on `task`
  - `SELECT` and `INSERT` on `activity`, so the table stays append-only
  - `USAGE` on `project_display_number_seq` and `task_display_number_seq`.

  P: Migration revision `0006` (packet 019) grants the runtime role these privileges. (added 2026-12-07, packet 019)
  - `SELECT`, `INSERT` and `DELETE` on `task_assignment`
  - `SELECT` and `INSERT` on `notification`.

  P: The `DELETE` grant on `task_assignment` is an exception to the `0004` rule. The removal of an assignee deletes the assignment row. The activity keeps the history of every assignee change (ACT-01). Revision `0005` (packet 018) also grants `DELETE`, on `team_membership`. (added 2026-12-07, packet 019)

  P: Migration revision `0011` (packet 077) grants the runtime role `SELECT`, `INSERT` and `UPDATE` on `task_comment`. There is no `DELETE`, because comments are hidden, not deleted (section 5.4). (added 2026-12-24, packet 077)

  P: Migration revision `0012` (packet 084) grants the runtime role `SELECT`, `INSERT` and `UPDATE` on `field_definition`, with no `DELETE` (CF-09). It also grants `SELECT` on `admin_audit` for the administrator audit route. Revision `0013` (packet 087) grants nothing. (added 2026-12-24, packets 084 and 087)
- **Increment 4 actions (P, spec 147, DEC-62.18).** (added 2026-12-29, DEC-62) Increment 4 adds the actions `task.archive` and `task.restore`. The build packets add them to the policy module. The action list above names built actions only.
  - P (spec 147, DEC-62.18): The rule of `task.archive` and `task.restore`: a Contributor or administrator who can read the task. AC-17 applies to an operational task. There is no lifecycle check, because LIF-03 allows the row in every state. The project edit `PATCH /api/v1/projects/{project_id}` uses `project.update`. Grant changes, the visibility change and the owner transfer use `project.manage_access`, which allows a manager in every project state. Project archive and restore use `project.archive` and `project.restore`. (added 2026-12-29, DEC-62)
  - P (spec 147, DEC-62.18): Spec 147 names no action for the RAG, progress update, risk/issue and project history routes. Their build packets name them. The rules: (added 2026-12-29, DEC-62)
    - C (AC-10 notes 2 to 5, PR-05, DEC-27): only the owner and service administrators set the RAG rating. The owner needs the enabled Contributor/administrator role. An archived project refuses a change.
    - C (DEC-61.1): a RAG change never grants or removes access. P: It runs in the shared mode of `run_protected_write()` and writes no `access.changed`.
    - C (AC-10, AC-11, PUB-01): the owner and administrators publish, correct and withdraw progress updates, and manage risks/issues. C (AC-20): only administrators restore withdrawn text and read revisions.
    - C (DEC-62.12, AC-10 note 6, DEC-27(3)): the project history is for the current owner and administrators. The server checks the audience at each request.
    - C (AC-25 rule 20): a correction, a withdrawal and a restoration of published text bump the disclosure revision. C (DEC-62.2): a change of risk/issue text is a PUB-01 correction. P (spec 147, DEC-62.18): These three writes run in the access-change mode. A managed risk/issue edit is not an access change.
- **Field-level response filtering.** Response models are chosen per audience. C (AC-02): For example, a Portfolio viewer receives a viewer project schema without task fields. P (the `readable_fields(...)` mechanism): Custom field values pass through `readable_fields(...)`, which removes fields marked "Contributors only" for viewers and all task fields for viewers (CF-07). C (DEC-22, DEC-27(3)): The viewer project schema includes the RAG rating and its reason (DEC-22, 03-access-control AC-10 and AC-02). P: The same serialiser is used for REST responses, report datasets and exports. C (DEC-29.1): Live events carry no field values (section 6). (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet was P under "Implementation (P)".
  - P: `ProjectView` is the project schema for every audience, including the viewer project schema. It has no task field. `ProjectManagerView` adds the revision and the grant list for the owner and administrators (AC-12). The RAG rating and its reason come with a later packet. (added 2026-12-04, packet 008) P: Packet 012 adds `description`, `start_date`, `target_date`, `priority` and `task_counts` to `ProjectView`. `task_counts` holds only the number of tasks in each workflow column (PR-03, 03-access-control D-03.C). It holds no task record. (added 2026-12-06, packet 012)
  - C (DEC-32.2): A Portfolio viewer sees the team name and status only. The viewer sees no members, memberships or grants. P: The viewer team schema `TeamViewerView` has `id`, `name` and `retired`. `TeamView` adds `description` for Contributors and administrators. The service picks the schema from the role. Every actor that is not an enabled Contributor or administrator gets `TeamViewerView`. (added 2026-12-04, packet 009)
- **Boundary enforcement.** import-linter contracts forbid direct imports of ORM models in route modules, the live hub and job code. Only `policy/` and module `service.py` files can build queries on protected tables. CI fails on a violation.
  P: `pyproject.toml` holds four contracts. (added 2026-12-04, packet 008) (revised 2026-12-06, packet 010) Superseded by packet 010: "`pyproject.toml` holds three contracts."
  1. The route modules `pm.modules.*.router` import no table module (`pm.modules.*.models`, `pm.policy.models` and `pm.auth.models`) and no SQLAlchemy.
  2. `pm.auth`, `pm.common`, `pm.config`, `pm.db`, `pm.health`, `pm.main`, `pm.operator` and the module `router`, `schemas` and `enums` files import no `pm.modules.*.models` and no `pm.policy.models`. The reviewed exceptions are the development fixture `pm.operator.access_fixture` and the migration table registry `pm.db.tables`.
  3. `pm.policy` imports no module service, no route module and no `pm.main`.
  4. `pm` imports no spike code (`spike0008` and `spikes`). Packet 010 added this contract. (added 2026-12-06, packet 010)

  P: Packet 012 adds the development demo fixture `pm.operator.demo_fixture` as a reviewed exception to contract 2. (added 2026-12-06, packet 012)

  The live hub and the job code do not exist yet. `pm.live` and `pm.worker` join the contracts when they exist. `pm.auth.router` and `pm.health` still run SQL. A later packet moves this SQL into a service and adds both modules to contract 1.
- Denials of records that are not visible to the actor return `404`, so responses do not confirm that a record exists. Denials of visible records that the actor must not change return `403`.

---

## 5. Domain and data model

### 5.1 Core entities

The conceptual model and its integrity rules are in 01-work-management. The physical model that follows implements them.

```mermaid
erDiagram
    USER ||--o{ TEAM_MEMBERSHIP : ""
    TEAM ||--o{ TEAM_MEMBERSHIP : ""
    USER ||--o{ PROJECT : owns
    PROJECT ||--o{ PROJECT_ACCESS_GRANT : ""
    PROJECT ||--o{ TASK : contains
    TEAM ||--o{ TASK : "responsible for"
    TASK ||--o{ TASK_ASSIGNMENT : ""
    TASK ||--o{ TASK_COMMENT : ""
    PROJECT ||--o{ PROGRESS_UPDATE : ""
    PROGRESS_UPDATE ||--o{ PROGRESS_UPDATE_REVISION : "protected"
    PROJECT ||--o{ RISK_ISSUE : ""
    RISK_ISSUE ||--o{ RISK_ISSUE_REVISION : "protected"
    PROJECT ||--o{ FIELD_DEFINITION : "project custom fields"
    USER ||--o{ NOTIFICATION : ""
    USER ||--o{ EXPORT_JOB : ""
    EXPORT_JOB ||--o| EXPORT_FILE : "published file"
    USER ||--o{ SESSION : ""
```

| Entity | Notes |
|---|---|
| `user` | C (ID-01, DEC-06): Unique (issuer, subject) pair (ID-01). P: The columns are `okta_issuer` and `okta_subject`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Unique `(okta_issuer, okta_subject)` (ID-01)." had no marker and was P under the rule of this document. P: Name, email, role (Portfolio viewer, Contributor, Service administrator) and enabled/suspended state. Never deleted, so historical references stay. P: The `suspended` column (boolean, default `false`) holds the suspended state (added 2026-12-04, packet 007) |
| `team` | Name, optional description, retired flag. Retired rather than deleted. P: The columns are `id`, `name`, `description`, `retired`, `created_at`, `created_by`, `updated_at` and `updated_by`. A check constraint keeps the name nonblank and at most 100 characters (added 2026-12-04, packet 008). C (DEC-32.1): A retired team gives no access through a grant or a membership. Retiring a team removes this access at once (added 2026-12-04, DEC-32) C (DEC-33): Retiring a team is an access change. It increments the disclosure revision (JOB-04) and publishes `access.changed` (section 6.4) (added 2026-12-04, DEC-33) C (DEC-53.1): Only some tasks block the retirement of a team. Such a task has that responsible team and is not archived or Done. It has no project, or its project is not archived and is Planned, Active or On Hold. P: `blocks_retirement()` in the teams service builds this rule for the retirement and the outstanding-tasks list (added 2026-12-24, packets 089 and 093) |
| `team_membership` | Unique (user, team) pair. Maintained locally. P: The columns are `team_id` and `user_id` (together the primary key), `created_at` and `created_by`. An index on `user_id` serves the actor lookup (added 2026-12-04, packet 008) |
| `project` | Name, description, owner, start and target dates (date only), priority, lifecycle status, visibility, archive flag, revision and actor/time metadata, display number, `custom_values JSONB`, `card_field_keys` (CF-06). RAG rating (DEC-22, PR-05): `rag` (enum `red`, `amber`, `green`, nullable, where null means Not rated), `rag_reason`, `rag_set_at`, `rag_set_by`. These columns hold the current entry. C (PR-05, DEC-27(3)): Each RAG change also writes a project history entry. P: The entry is in `activity`, in the same transaction. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Each RAG change also writes an `activity` entry (project history) in the same transaction" had no marker and was P under the rule of this document. P: Packet 008 built the columns `id`, `display_number`, `name`, `owner_id`, `visibility`, `lifecycle_status`, `archived` and `revision`. It also built `created_at`, `created_by`, `updated_at` and `updated_by`. `display_number` comes from the sequence `project_display_number_seq`. `visibility` is `organisation` or `restricted`. `lifecycle_status` is `planned`, `active`, `on_hold`, `completed` or `cancelled`. The other columns come with later packets (added 2026-12-04, packet 008). P: Migration revision `0004` (packet 012) adds the columns `description`, `start_date`, `target_date` and `priority`. `priority` is `low`, `medium` or `high`, with the default `medium`. The check constraints are `ck_project_description` (at most 20,000 characters), `ck_project_dates` (the target date is not before the start date) and `ck_project_priority`. The planned columns `custom_values` and the `rag` columns do not exist yet (added 2026-12-06, packet 012) P: Migration revision `0012` (packet 084) adds `card_field_keys` (`text[]`, not null, default empty). `PUT /api/v1/projects/{project_id}/card-fields` sets it (section 10.2) (revised 2026-12-24, packet 084) Superseded by packet 084: "The planned columns `custom_values`, `card_field_keys` and the `rag` columns do not exist yet" C (DEC-62.11): A new project is Not rated. The RAG reason has at most 500 characters. P (spec 147, DEC-62.18): Increment 4 adds the four RAG columns with the checks `ck_project_rag`, `ck_project_rag_reason` (nonblank, at most 500) and `ck_project_rag_entry` (migration `0017`). `ck_project_rag_entry` keeps `rag_reason`, `rag_set_at` and `rag_set_by` all null or all set. A project returned to Not rated keeps a null `rag` with the reason, the time and the actor. Migration `0023` adds `custom_values` (`JSONB`, not null, default `{}`) with the GIN index `ix_project_custom_values` (added 2026-12-29, DEC-62) |
| `project_access_grant` | Project plus exactly one grantee: user or team. A check constraint enforces exactly one. Partial unique indexes prevent duplicate grants. P: The columns are `id`, `project_id`, `user_id`, `team_id`, `created_at` and `created_by`. The check constraint is `num_nonnulls(user_id, team_id) = 1`. The partial unique indexes are on (`project_id`, `user_id`) and on (`project_id`, `team_id`) (added 2026-12-04, packet 008) P (spec 147, DEC-62.18): Increment 4 grants the runtime role `INSERT` and `DELETE` on the table (migration `0020`). A grant removal deletes the row, and the administrator audit keeps the history (added 2026-12-29, DEC-62) |
| `task` | Title, description, responsible team (required), project (optional), workflow state, archive flag, `detail_revision`, `workflow_revision`, `scope_revision` (CON-01), `state_entered_at`, display number, `custom_values JSONB`, C (DEC-31.4, the rank design of section 5.3): `project_board_rank` and `team_board_rank` (manual order, DEC-23, section 5.3). Ranks are server-only and never returned (revised 2026-12-02, R-005) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the rank columns had no marker and were P under the rule of this document. P: Migration revision `0004` (packet 012) creates the table. Its columns are `id`, `display_number`, `title`, `description`, `team_id`, `project_id`, `workflow_state`, `archived`, `detail_revision`, `workflow_revision`, `scope_revision`, `state_entered_at`, `project_board_rank`, `team_board_rank`, `created_at`, `created_by`, `updated_at` and `updated_by`. `display_number` comes from the sequence `task_display_number_seq`, which the column owns. `workflow_state` is `todo`, `in_progress`, `blocked` or `done`. The three revisions start at 1. Both rank columns are `text COLLATE "C"`. `team_board_rank` is not null. The check constraint `ck_task_project_rank` makes `project_board_rank` null exactly when `project_id` is null. The other check constraints are `ck_task_title` (not blank, at most 250 characters), `ck_task_description` (at most 20,000 characters) and `ck_task_workflow_state`. The board indexes are `ix_task_project_board` and `ix_task_team_board` (section 5.3) (added 2026-12-06, packet 012) C (DEC-45.9): The task gets a counter `change_revision`. Every change of the task raises it under the task row lock. `TaskDetail` adds it and `updated_by`. P (spec 025, section e): The column is a `bigint`, not null, with the default 1. Packet 030 adds it in the next free migration revision. New (packet 030) (revised 2026-12-08, DEC-45) P: Migration revision `0011` (packet 077) adds `discussion_revision` (`bigint`, not null, default 1). Revision `0012` (packet 084) adds `custom_values` (`JSONB`, not null, default `{}`) with the GIN index `ix_task_custom_values` (`jsonb_path_ops`) (revised 2026-12-24, packets 077 and 084) Superseded by packet 084: "The planned column `custom_values` does not exist yet" |
| `task_assignment` | Unique (task, user) pair. No lead flag. P: Migration revision `0006` (packet 019) creates the table. The columns are `task_id` and `user_id` (together the primary key, which is the unique pair), `created_at` and `created_by`. The index `ix_task_assignment_user` is on `user_id`. The removal of an assignee deletes the row, and the activity keeps the history (added 2026-12-07, packet 019) |
| `task_comment` | Plain-text body, author, revision, created and edited times, hidden flag, moderation actor and time C (DEC-52.3): The author edits without a time limit, and an edit keeps no old body. There is no delete. Administrators hide and unhide. P (spec 065, DEC-52.16): Increment 3 creates the table with the columns `id`, `task_id`, `body`, `revision`, `created_at`, `created_by`, `edited_at`, `hidden`, `hidden_at`, `hidden_by`, `updated_at` and `updated_by`. The check `ck_task_comment_body` keeps the body nonblank and at most 10,000 characters (DEC-52.13). The index `ix_task_comment_task` is on (`task_id`, `created_at`, `id`). The runtime role gets `SELECT`, `INSERT` and `UPDATE`, and no `DELETE`. A comment add, edit, hide or unhide raises `task.discussion_revision` and `task.change_revision`. Hide and unhide write an `admin_audit` row with the comment and task IDs (added 2026-12-20, DEC-52) P: Migration revision `0011` (packet 077) creates the table, its check, its index and its grants as described. `PM_COMMENTS_ENABLED` turns the comment routes on (section 12.3). The `admin_audit` actions are `comment.hidden` and `comment.unhidden` (added 2026-12-24, packet 077) |
| `progress_update` | Project, author, immutable `progress_published_at`, current text, `edited_at`, withdrawn state. C (PUB-02, DEC-02): Revisions are readable by administrators only (01-work-management, PUB-01–PUB-03). P: They are in `progress_update_revision`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Revisions in `progress_update_revision`, readable by administrators only (01-work-management, PUB-01–PUB-03)" had no marker and was P under the rule of this document. P (spec 147, DEC-62.18): Migration `0018` creates the table. Its columns are `id`, `project_id`, `author_id`, `progress_published_at`, `body` and `edited_at`. The other columns are `withdrawn`, `withdrawn_at`, `withdrawn_by`, `revision`, `updated_at` and `updated_by`. The check `ck_progress_update_body` keeps the body nonblank. C (DEC-62.11): The body has at most 10,000 characters. P: The index `ix_progress_update_project` is on (`project_id`, `progress_published_at`, `id`). `progress_update_revision` has `id`, `progress_update_id`, `kind` (`published`, `corrected`, `withdrawn` or `restored`), `body`, `reason`, `actor_id` and `occurred_at`. It is append-only. The runtime role gets `SELECT`, `INSERT` and `UPDATE` on `progress_update`, and `SELECT` and `INSERT` on `progress_update_revision`. C (DEC-62.11): A PUB-01 reason has at most 500 characters. P: A restoration also needs a reason. The reason is nonblank (added 2026-12-29, DEC-62) |
| `risk_issue` | Project (immutable), kind, title, description, optional responsible person, status, action notes, metadata, withdrawn state, display number, `custom_values JSONB`. Revisions in `risk_issue_revision` P (spec 147, DEC-62.18): Migration `0019` creates the table. Its columns are `id`, `project_id`, `display_number`, `kind`, `title`, `description`, `responsible_person_id`, `status` and `action_notes`. The other columns are `withdrawn`, `withdrawn_at`, `withdrawn_by`, `edited_at` and `revision`, and the four metadata columns. `display_number` comes from the sequence `risk_issue_display_number_seq`. The index `ix_risk_issue_project` is on (`project_id`, `withdrawn`, `status`). `risk_issue_revision` has the form of `progress_update_revision`, with `title`, `description` and `action_notes` instead of `body`. The grants are those of `progress_update`, plus `USAGE` on the sequence. Migration `0023` adds `custom_values` with the GIN index `ix_risk_issue_custom_values`. C (DEC-62.11): The title has at most 250 characters, the description 20,000 and the action notes 10,000. C (DEC-62.2): A change of the title, the description or the action notes is a PUB-01 correction with a reason. The old text goes to the administrator-only revisions. P: These are in `risk_issue_revision`. C (DEC-62.2): A change of the status, the kind, the responsible person or a custom value is a managed edit without a reason (added 2026-12-29, DEC-62) |
| `field_definition` | Custom field definitions (section 5.2) P (spec 065, DEC-52.16): Increment 3 creates the table, for task fields only. Its index is on (`tier`, `record_type`, `project_id`, `state`, `display_order`). The runtime role gets `SELECT`, `INSERT` and `UPDATE` (added 2026-12-20, DEC-52) P: Migration revision `0012` (packet 084) creates the table with the columns of section 5.2. The checks are `ck_field_definition_tier`, `ck_field_definition_record_type`, `ck_field_definition_project`, `ck_field_definition_type`, `ck_field_definition_state`, `ck_field_definition_key`, `ck_field_definition_label`, `ck_field_definition_help_text` and `ck_field_definition_settings`. The unique constraint `uq_field_definition_key` is on `key`. The index is `ix_field_definition_set` (added 2026-12-24, packet 084) |
| `field_change` | P (spec 065, DEC-52.16): One CF-10 change request and its state (sections 5.2 and 7.2). The columns are `id`, `field_id`, `kind`, `request` (`JSONB`), `state`, `runs`, `job_attempt`, `procrastinate_job_id`, `actor_id`, `created_at`, `finished_at` and `error`. `runs` and `job_attempt` are integers, default 0. The partial unique index `uq_field_change_active` is on `field_id` where `state` is `pending_dispatch`, `dispatched` or `running`. The runtime role gets `SELECT`, `INSERT` and `UPDATE` (added 2026-12-20, DEC-52) |
| `activity` | Append-only task activity (01-work-management, ACT-01), project history entries for RAG changes (PR-05) and administrator audit entries. An audience column holds one of: task readers, project readers, project owner and administrators, or administrators only. C (DEC-27(3)): RAG history entries use the project owner and administrators audience (DEC-27(3)). C (DEC-27(3), 03-access-control section 2.6 note 6, AT-103): That audience is evaluated against the current owner when the entry is read, so a former owner loses it. P: Entries are never changed. Monthly partitioning is deferred until measurement shows a need (section 5.5) (revised 2026-12-02, R-004, R-043) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. Superseded by DEC-31 (round 2): "P: That audience is evaluated against the current owner when the entry is read, so a former owner loses it." P: Migration revision `0004` (packet 012) creates the table with the columns `id`, `occurred_at`, `actor_id`, `action`, `audience`, `task_id`, `project_id` and `details` (`JSONB`). The audience values are `task_readers`, `project_readers`, `project_owner_and_administrators` and `administrators_only`. In revision `0004`, the check constraint `ck_activity_action` allows only `task.created` and `task.workflow_changed`. A task action needs a `task_id`. The index `ix_activity_task` is on (`task_id`, `occurred_at`, `id`). The runtime role has `SELECT` and `INSERT` only (section 4.5). C (DEC-36): The demo slice writes one ACT-01 event for task creation and one for each status change, in the same transaction as the task change. P: Each event uses the audience `task_readers`. `details` holds safe identifiers only: the team, the project and the first state, or the old and the new state. Packet 012 has no route that reads activity (added 2026-12-06, packet 012) (revised 2026-12-07, packet 019) Superseded by packet 019: "The check constraint `ck_activity_action` allows only `task.created` and `task.workflow_changed` so far." and "There is no route that reads activity yet (Increment 2)". P: Migration revision `0006` (packet 019) adds the actions `task.edited`, `task.team_changed`, `task.assignee_added` and `task.assignee_removed` to `ck_activity_action`. Its downgrade restores the old check as `NOT VALID`, so a downgrade deletes no history. Each new event uses the audience `task_readers`. `details` holds identifiers only. An edit holds the names of the changed fields (`title`, `description`), never their text. A team change holds the old and the new team. An assignee change holds the user. `GET /api/v1/tasks/{task_id}/activity` reads the `task_readers` events of a task that the reader can read now, newest first (section 10.2). It resolves team and project names when it reads. A team or a project that the reader cannot read now shows as null fields (ACT-01, AC-22) (added 2026-12-07, packet 019) P (spec 065, DEC-52.16): Increment 3 adds the task actions `task.comment_added`, `task.custom_values_changed`, `task.custom_values_removed` and `task.assignee_replaced` to `ck_activity_action`. A comment edit, hide or unhide writes no activity entry (added 2026-12-20, DEC-52) P: Revision `0011` (packet 077) adds `task.comment_added`. Revision `0012` (packet 084) adds `task.custom_values_changed` and `task.custom_values_removed`. Revision `0013` (packet 087) adds `task.assignee_replaced`. Each downgrade restores the old check as `NOT VALID` (added 2026-12-24, packets 077, 084 and 087) C (DEC-62.12): The project history holds RAG changes, custom value changes, standard field edits, archive and restore, and owner, grant and visibility changes. Every entry uses the audience of the owner and administrators. P (spec 147, DEC-62.18): The audience value is `project_owner_and_administrators`. Increment 4 adds the check `ck_activity_project`: a `project.*` action needs a `project_id`. The index `ix_activity_project` is on (`project_id`, `audience`, `occurred_at`, `id`) (migration `0016`). Migration `0019` adds the column `activity.risk_issue_id` with `ck_activity_risk_issue` and the index `ix_activity_risk_issue`. Risk/issue history entries use this column. The new actions in `ck_activity_action` are `project.edited` and `project.lifecycle_changed` (`0016`), and `project.rag_changed` (`0017`). Then the `risk_issue.*` actions created, edited, corrected, withdrawn and restored (`0019`). Then `project.grant_added`, `project.grant_removed`, `project.visibility_changed` and `project.owner_changed` (`0020`), and `task.archived` and `task.restored` (`0021`). Then `project.archived` and `project.restored` (`0022`), and `project.custom_values_changed` and `risk_issue.custom_values_changed` (`0023`). `GET /api/v1/projects/{project_id}/history` reads the `project.*` entries of this audience, newest first, in pages of 50 (added 2026-12-29, DEC-62) |
| `outbox` | Events written in the same transaction as each change. Each event has a stable event ID and an internal position `pos` that is allocated just before commit (section 6.2). Relay progress per consumer is in `outbox_relay_progress`. Rows are kept for 24 hours after publication for the hub's gap reads and for diagnosis. There is no client replay. P (spec 065, DEC-52.16): The API process runs the purge, also after the worker exists. When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor. `purge_outbox()` then reads that cursor (section 5.5) (revised 2026-12-02, R-010, R-017) (revised 2026-12-02, N-009, DEC-29) (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "The purge deletes only rows that both relay consumers passed (section 5.5)" |
| `outbox_relay_progress` | P (spec 065, DEC-52.16): The persisted cursor of the relay jobs consumer (section 6.2, DEC-52.1). The columns are `consumer` (primary key) and `last_pos`. The runtime role gets `SELECT`, `INSERT` and `UPDATE` (added 2026-12-20, DEC-52) |
| `outbox_job_effect` | P (spec 065, DEC-52.16): One row for each job that the jobs consumer creates from an event. The columns are `event_id` and `job_kind`, unique together. The runtime role gets `SELECT` and `INSERT` (added 2026-12-20, DEC-52) |
| `notification` | Per-user in-app inbox entries. C (NT-02, DEC-03): Unique (recipient, event) pair (01-work-management, NT-02) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. P: Migration revision `0006` (packet 019) creates the table. The columns are `id`, `recipient_id`, `task_id`, `activity_id`, `created_at` and `read_at` (nullable). The event of a notification is its activity row. The unique constraint `uq_notification_recipient_event` is on (`recipient_id`, `activity_id`). The index `ix_notification_recipient` is on (`recipient_id`, `created_at`, `id`). Packet 019 writes one row for each newly added assignee who is not the actor, in the same transaction as the assignment. A row holds identifiers and times only. No route reads notifications yet (added 2026-12-07, packet 019) P: Packet 088 also notifies the current eligible assignees other than the actor, on a workflow-state change and on a new comment (NT-01, DEC-42.3). The inbox takes the kind `assignment`, `status` or `comment` from the activity action. A `status` item adds `to_state`. Packet 087 maps `task.assignee_replaced` to `assignment` (added 2026-12-24, packets 087 and 088) |
| `export_job` | Export request and state: actor, report, mode, filters, state, current attempt, disclosure revision at request and at snapshot, publication time, safe error (JOB-01–JOB-04). Procrastinate owns retries and the lease (section 7.3) (revised 2026-12-02, R-006, R-019) (revised 2026-12-02, DEC-29) |
| `export_file` | C (DEC-29.2): the published export file, with the file content in a `bytea` column. P: The other columns are `export_job_id` (primary key), attempt, content type, size and `published_at`. P: Unlogged table. C (JOB-03, DEC-08): Backups hold no file data. C (DEC-29.2): Rows are deleted 60 minutes after publication (JOB-03, section 7.5) (added 2026-12-02, N-007, N-008, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had one marker "C (DEC-29.2)", and the text said "`export_job_id` (primary key), attempt, content type, size, `published_at` and the file content as `bytea`. Unlogged table, so backups hold no file data." DEC-29.2 selects the table and its `bytea` column only. |
| `disclosure_revision` | C (JOB-04, DEC-08): Single-row organisation-wide counter (JOB-04). C (AC-28, DEC-37.3): Its row lock also orders protected writes against access changes (AC-28, section 4.5) (revised 2026-12-02, R-009) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "Its row lock also orders protected writes against access changes" was "P (AC-28)". P: The columns are `id` and `value`. A check constraint keeps `id` at 1. `value` is a `bigint` that starts at 0 (added 2026-12-04, packet 008) |
| `session` | C (SES-01, DEC-09): Server-side sessions (SES-01, section 4.3) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| `login_request` | P: One row for each sign-in in progress: the hash of the login handle, the state, the nonce, the PKCE verifier and the creation time. The callback deletes the row (section 4.1) (added 2026-12-04, packet 007) |
| `admin_audit` | P: The administrator audit entries that the operator commands write: time, action, operator account, target user and details. It holds these entries until the `activity` table exists. Then the entries move into `activity` (added 2026-12-04, packet 007). P: Packet 012 creates `activity` for task events only. The administrator audit entries stay in `admin_audit` until a later packet moves them (added 2026-12-06, packet 012) P (spec 065, DEC-52.16): Increment 3 also writes here the comment hide and unhide, the field definition changes and the values that CF-17 removes. The runtime role gets `SELECT`. Only the administrator route `GET /api/v1/admin/audit` reads the rows. The log line of a CF-17 removal holds no removed value (added 2026-12-20, DEC-52) P: Packet 077 writes `comment.hidden` and `comment.unhidden`. Packet 084 writes the field definition changes and builds `GET /api/v1/admin/audit`. Packet 086 writes `task.custom_values_removed` for a CF-17 removal. Revision `0012` grants the runtime role `SELECT` (added 2026-12-24, packets 077, 084 and 086) |

Removed from v0.2: `workspace`, `board`, `group`, `view`, `automation`, `attachment`, `item_dependency`, subitems and the generic `item`. A board is not a table. A project board and a team board are queries over `task` (01-work-management, D-01).

### 5.2 Custom fields

The rules are in 01-work-management (CF-01–CF-14), 02-reporting (RCF-01–RCF-06) and 03-access-control (AC-23–AC-26). This section describes only the storage and processing design.

**Definitions.** `field_definition` has:

- `id` (UUIDv7) and `key`. C (CF-04, CF-14, DEC-31.4): The key is generated, immutable and unique across both tiers, so promotion of a project custom field to an organisation field (CF-14) keeps it. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
- `tier` (organisation or project), `record_type` (project, task or risk_issue) and `project_id`. A check constraint requires `project_id` for project custom fields, forbids it for organisation fields, and allows project custom fields only on tasks and risks/issues (CF-02).
- `label`, `help_text`, `type`, `settings JSONB`, `display_order`, `state` (active or retired) and `revision`.
- Flags: `required_on_create`, `show_on_cards`, `contributors_only`, `show_in_summary`.

Select options in `settings` have stable option IDs, so renaming an option changes no stored values.

P (spec 065, DEC-52.16): The key form is `f_` and 6 lower-case base-32 characters, for example `f_7k2m9q`. A key collision retries the generation. Option colours come from a fixed palette of theme tokens. The API accepts a palette name only, never free CSS (CSP-01). (added 2026-12-20, DEC-52)

C (DEC-28.3): Each person field has a single or multiple setting, with at most 20 people (01-work-management CF-16, DEC-28.3). P: The setting is stored as `settings.cardinality`, with the values `single` and `multiple`. (added 2026-12-02, R-030, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. It said "Person fields have `settings.cardinality`: `single` or `multiple`, with at most 20 people (01-work-management CF-16, DEC-28.3)."

**Values.** `project`, `task` and `risk_issue` each have `custom_values JSONB NOT NULL DEFAULT '{}'`, keyed by field key:

```json
{
  "f_7k2m9q": "opt_3",
  "f_x81bc4": ["opt_1", "opt_4"],
  "f_p02hd7": ["0193d6e2-...-user-uuid"],
  "f_d55wz1": "2027-01-15",
  "f_n9a3tt": 42.5,
  "f_c0ffe1": true
}
```

Encoding:

- Text, long text and URL as strings.
- Number as a JSON number (PostgreSQL stores JSONB numbers as exact `numeric`).
- Date as `YYYY-MM-DD`.
- Single-select as one option ID.
- Multi-select as an array of option IDs.
- Person as an array of distinct user IDs: one for a single-person field, at most 20 for a multiple-person field (CF-16).
- Checkbox as a boolean.

An absent key means empty.

P (spec 065, DEC-52.16): `project.card_field_keys` (CF-06) has the type `text[]`, not null, default empty. (added 2026-12-20, DEC-52)

**No system behaviour (C, DEC-21).** Custom date, single-select and multi-select fields can hold task dates, priority, labels and similar data. No job, query or notification treats them as due dates, priorities or labels. They create no attention flags, reminders or notifications (02-reporting RCF-05, 06-delivery-and-acceptance AT-99).

**Field type registry.** Each field type is a Python class with:

- a Pydantic value schema and the limits of CF-11
- normalisation
- a sort-key SQL expression for board Sort by (CF-15, section 5.3) and range filters
- filter operators (CF-13)
- a CSV formatter (RCF-03)
- a PDF formatter
- a display-text function.

The frontend has a matching folder per type with card display, editor and filter components. A new type needs a backend class and frontend components, but no database migration.

**Writing values.**

- C (D-05, CON-01, DEC-05): Edits are detail edits. They carry the expected detail revision and obey the conflict rule of 01-work-management, D-05 and CON-01. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- A save sends only the changed keys. The SQL updates only those keys: `custom_values = custom_values || :patch` or `jsonb_set(...)`. Code never reads the whole object into Python, changes it and writes it back. A code-review rule and a concurrency test in CI enforce this.
- C (CF-07, CF-09, DEC-31.4): The server validates every value against the current definition. It rejects values for retired fields, unknown keys and fields that the actor must not edit (CF-07). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **People picker (C / P).** P: `GET /api/v1/people` returns 20 enabled users for each page that match `q`. It needs `field_id`, and `task_id` or `record_type` with an optional `project_id` (section 10.2). C (CF-08, DEC-31.4): The picker lists only enabled users. C (CF-16, DEC-37.3): Each result has only the user ID, display name and team names. C (DEC-28.3): It never returns email or other directory attributes (CF-16, DEC-28.3). C (CF-16, DEC-37.3): Only users who can edit a person field can call it. C (CF-08): Stored inactive people show as inactive (CF-08). (added 2026-12-02, R-030, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "People picker (P)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "Each result has only the user ID, display name and team names." was "P (CF-16, a scope-note ID of DEC-31.4)". The marker of "Only users who can edit a person field can call it." was "P (CF-16)". (revised 2026-12-24, packets 094 and 102) Superseded by packets 094 and 102: "P: `GET /api/v1/people?q=` returns enabled users that match the query, 20 per page."
- **Project move (C, DEC-28.1).** When a task moves to another project, the move transaction removes the keys of the old project's custom fields from the task's custom field values. P (DEC-37.5): The removal uses the expression `custom_values - :keys` on the task's `custom_values` column. C (DEC-28.1): It writes the removed values to the administrator audit only. They are never shown in the new project, also after a field promotion (CF-14), because they no longer exist on the task (01-work-management CF-17). (added 2026-12-02, R-007, DEC-28) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "When a task moves to another project, the move transaction removes the keys of the old project's custom fields from the task's `custom_values` (`custom_values - :keys`)."

**Definition changes.**

- C (CF-09, JOB-04, AC-25 rule 20): If a field is retired or restored, only its state changes (CF-09). These changes increment the disclosure revision (JOB-04). P: The state is the `state` column of `field_definition`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. The first sentence said "only its `state` changes (CF-09)".
- C (JOB-04, AC-25 rule 20): A change to the "Contributors only" flag increments the disclosure revision. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (CF-14, JOB-04, AC-25 rule 20): If a project custom field is promoted to an organisation field (CF-14), the change increments the disclosure revision (JOB-04). (added 2026-12-02, R-006) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (CF-10, DEC-31.4): Safe type conversions and option removal (CF-10) run in **one transaction**. P: They run as one worker job. The transaction changes the definition and updates the affected key with one SQL `UPDATE`. It also increments the `detail_revision` of each changed record. C (CF-10, CF-12): It writes one activity event per changed record (CF-12). A reader receives either the old state or the new state, never a mix. P: Open editors receive a conflict and do not overwrite the converted value. C (CF-10, CF-07): The job does a check of the requesting actor's authority inside its transaction. C (AC-28, LIF-03, DEC-37.3): The job also does a check of the lifecycle rules there (AC-28, LIF-03). P: At 50,000 tasks this takes seconds. C (CF-10): Batching is added only if measurement shows a need. (revised 2026-12-02, R-027) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker, and the sentences said "Safe type conversions and option removal (CF-10) run as one worker job in **one transaction**." and "The job does a check of the requesting actor's authority and the lifecycle rules inside its transaction (AC-28, LIF-03)." and "It also increments the `detail_revision` of each changed record and writes one activity event per changed record (CF-12)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "The job also does a check of the lifecycle rules there" was "P (AC-28, LIF-03)".
- P (spec 065, DEC-52.16): A `field_change` row (section 5.1) tracks each CF-10 change. Its `state` is `pending_dispatch`, `dispatched`, `running`, `done` or `failed`. One row for each field can be in `pending_dispatch`, `dispatched` or `running`. A second request gets `409 field_change_pending`. Section 7.2 gives the job. (added 2026-12-20, DEC-52)
- C (CF-12, DEC-31.4): Definition changes write administrator audit entries (CF-12). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

**Indexes and queries.**

- A GIN index (`jsonb_path_ops`) on each `custom_values` column serves equality and containment filters (select, multi-select, person, checkbox).
- Range filters on number and date fields use the type's sort-key expression. Add expression indexes for measured hot paths only.
- C (POL-03, DEC-07): Report filters and groupings (RCF-01, RCF-02) use the same expressions inside the POL-01 selectors. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-24): Sorting by custom fields applies only to boards (section 5.3). Report tables, dashboards, My tasks and search keep their existing sort rules (02-reporting DB-01, RP-01). (revised in v0.4, DEC-24: v0.3 proposed report-table sorting by custom fields and no board sorting) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-24, section 5.3)" followed the first sentence only.
- C (CF-06, DEC-31.4, the sort design of section 5.3): Board queries return only the fields that are shown on cards for that board (CF-06). Task detail loads all readable fields. The server does the sort by a field that is not shown on cards, so the client never needs that field's value (section 5.3). (revised 2026-12-02, R-023) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (CF-13, DEC-31.4): Search does not index custom field text (CF-13). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

**Built in Increment 3.** (added 2026-12-24, packets 084, 086, 094 and 102)

- P: Packet 084 builds the definitions, for task fields only. Another record type gets `422 record_type_not_available`. The key form, the option IDs and the palette names follow this section. The field routes of section 10.2 write the definitions.
- P: A `contributors_only` change, a retirement, a restoration and a promotion increment the disclosure revision and write `access.changed` (AC-25 rule 20). Every definition change writes an administrator audit entry (CF-12).
- P: A set has at most 50 active organisation fields for each record type and 30 active project custom fields for each project (CF-11). A select field has at most 100 options. A create, a restore or a promotion at the limit gets `409 field_limit_reached`.
- P: Packet 086 builds the values on tasks. `POST /api/v1/tasks` and `PATCH /api/v1/tasks/{task_id}` take `custom_values`, with at most 80 keys. The task detail returns `custom_fields`. The SQL changes only the named keys.
- P: A value that does not fit its field gives `422 field_value_not_valid`. An unknown key, a retired field and a key of another project give one `422 field_key_not_available` answer (AC-25 rule 17). One invalid value rejects the whole update.
- P: A project-link change removes the keys of the old project's fields (CF-17). The project-link options name these fields in `removed_fields`. The removed values go to the administrator audit only.
- P: Packet 094 builds person values. A new selection names an enabled user. A stored person stays valid after a suspension. The task detail gives each person as `id`, `name` and `active`.
- P: Packet 102 adds `card_fields` to the four board reads and `card_values` to each card. `card_fields` holds the fields shown on the cards of that board. Each `card_values` item holds `key`, `value` and `people`. The move and reorder answers keep the task card without `card_values`.

**Increment 4 additions.** (added 2026-12-29, DEC-62)

- P (spec 147, DEC-62.18): Increment 4 opens the definitions and the values to the record types `project` and `risk_issue`. The type registry of `api/src/pm/modules/fields/registry.py` and the value checks serve all three record types. Only the record adapter differs. CF-02: no project custom field targets the project record.
- P (spec 147, DEC-62.18): The task-only gates of Increment 3 open for the two record types, for example `require_task()` and `readable_row()`. `active_project_keys()` stays task-only, because only task fields go on cards (CF-06). `show_on_cards` stays refused for project and risk/issue fields.
- C (CF-05): an organisation field on projects or risks/issues can be "required when created". C (DEC-62.14): the CF-05 "next edit" rule never blocks the RAG route. P: `_check_flags()` gains a `record_type` argument for these rules.
- C (DEC-62.9): the 30 active project custom fields of a project count the fields on tasks and on risks/issues together. C (CF-11): The 50 organisation fields count for each record type. P: In `set_lock_key()`, the limit set of a project custom field becomes (`project`, `project_id`). The organisation set stays one set for each record type.
- C (DEC-62.17): the risk/issue value response embeds the label, the type and the option labels of each readable value. Viewers read no project custom field definition (AC-24 rule 4). P: `readable_fields()` becomes one function in `api/src/pm/modules/fields/reading.py`. It removes "Contributors only" fields for a Portfolio viewer from every project and risk/issue response.
- P (spec 147, DEC-62.18): Project value changes write project history entries, and risk/issue value changes write entries with `activity.risk_issue_id` (CF-12). The CF-10 job handles project and risk/issue fields.

### 5.3 Card order and board sorting

The behaviour is in 01-work-management: KX-04 (revised, DEC-23), KX-10 (manual reorder), KX-11 (board Sort by, DEC-24) and CF-15 (sortable field types). The authority rule is 03-access-control AC-08. C (DEC-31.4): this section is the architecture's rank and sort design. These parts stay P, as 07-decision-register lists in section 5.10: (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

- P: the 64-character key length that starts a rank repair
- P: the ICU root collation.

C (AC-28, LIF-03, DEC-37.3): The authority check inside the write transaction (AC-28) and the lifecycle check (LIF-03) are C. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the list above also held "P (AC-28, LIF-03): the authority check inside the write transaction (AC-28) and the lifecycle check (LIF-03)".

(revised in v0.4, DEC-23, DEC-24. Revised 2026-12-02, R-005, R-021–R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "This section describes the design (P)."

> History. v0.3 implemented the earlier KX-04 rule: each column ordered by `(state_entered_at, id)`, with no manual ranking. Fractional indexing was kept only as a conditional note for open item OI-03. DEC-23 closed OI-03 and reinstates fractional indexing.

#### Manual order (DEC-23)

**Rank columns.** `task` has two rank columns. Each board has its own order, so a reorder on one board never changes the other. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

| Column | Present on | Scope of the order (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
|---|---|---|
| `project_board_rank` | Project tasks only. Null for operational tasks | `(project_id, workflow_state)` (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| `team_board_rank` | All tasks | `(team_id, workflow_state)` (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |

- Ranks are fractional-indexing keys: sortable strings. A reorder normally writes one row. When the server repairs equal keys, it writes a bounded run of rows in the same column (refer to Reorder endpoint). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Both columns are declared `COLLATE "C"`, so PostgreSQL compares keys byte by byte, as the rank library does. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Every ordered query sorts by `(rank, id)`. The `id` tie-break gives one stable order when concurrent writes produce equal keys. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Board indexes: `(project_id, workflow_state, project_board_rank, id)` and `(team_id, workflow_state, team_board_rank, id)`. The pagination cursor is opaque to the client (refer to Pagination, later in this section). (revised 2026-12-02, R-005) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- `state_entered_at` stays. It feeds the "time entered the current column" sort option (KX-11) and reporting. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

**Server-only ranks.** The server computes and stores every rank with one pinned Python fractional-indexing library. There is no npm rank library and no shared cross-language fixture. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

The client shows an optimistic reorder as a visual move only. It never computes a rank. Ranks and rank changes never leave the server: no API response, cursor or live event contains them (03-access-control, AC-08 notes). (revised 2026-12-02, R-005, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

**When a rank is set.** (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

| Event | New rank on the affected board (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
|---|---|
| Task created | Bottom of To Do on every board where the task appears (KX-04) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| Drag within a column (reorder) | Between the drop neighbours (KX-10) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| Drag to another column | At the drop position on the board where the drag happened (KX-04). On the other board, the bottom of the destination column (DEC-27(6)). While a Sort by is active on the board where the drag happened, the bottom of the destination column on both boards (KX-11) (revised 2026-12-02, R-024) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| **Move to** control (non-drag path) | Bottom of the destination column on both boards (KX-04) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| Task enters a board again (team change, project-link change, restore) | Bottom of its column on that board (KX-04) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |
| Comment, detail edit, assignee change | No change (KX-04) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." |

"Bottom" is a key after the current last key of the column, computed in the same transaction as the change. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

**Built in the demo slice (packet 012).** (added 2026-12-06, packet 012)

- C (DEC-36, KX-04): A new task goes to the bottom of To Do on every board where it appears. A status change places the card at the bottom of the destination column.
- P: The status change is the move route of section 10.2. It places the card at the bottom of the destination column on every board where the task appears. An operational task appears only on its team board. A move to the current state changes no rank.
- P: The server computes "bottom" from the last key of the whole column, under the column lock. The whole column includes archived tasks and tasks that the actor cannot read.
- P: The rank library is `fractional-indexing` 0.1.3, pinned in `pyproject.toml`.
- P: The advisory lock key of a column is a signed 64-bit hash (BLAKE2b) of the board, the scope ID and the workflow state. The key never comes from caller text.
- P: The project board reads each column in `(project_board_rank, id)` order. No response holds a rank.
- C (DEC-36): Manual reorder (KX-10), with drag and the non-drag reorder actions, stays Increment 2 work behind GATE-I2. P: The reorder endpoint, drag drop positions and Load more for each column (KX-04) also come in Increment 2.

**Built in packet 019.** (added 2026-12-07, packet 019)

- C (DEC-42.4, KX-04): A responsible team change puts the card at the bottom of its current column on the new team board. It is not the bottom of To Do.
- P: The team change keeps `project_board_rank`, because the task stays on its project board. It computes the new `team_board_rank` under the column locks of the new team board (section 4.5).
- P: A detail edit and an assignee change keep both ranks (KX-04).

**Built in Increment 3 (packets 075 and 079).** (added 2026-12-24, packets 075 and 079)

- P: Packet 075 builds the team board read (section 10.2). Each column reads in `(team_board_rank, id)` order. The column cursor also binds the board kind.
- P: Packet 079 builds drag and the non-drag reorder actions on the team board. The client sends `board: "team"` to the reorder route and in `drop` of the move route. The routes need no change.

**Reorder endpoint.** `POST /api/v1/tasks/{id}/reorder` with body `{board: project|team, column, before_id?, after_id?}`. Move to top and Move to bottom (KX-10) use `{board, column, to: top|bottom}`. `column` is the workflow state in which the user saw the card. (revised 2026-12-02, R-021) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

- Authority is the same as a card move (AC-08). C (AC-28, LIF-03, DEC-37.3): The server does this check inside the write transaction (AC-28, section 4.5), including the lifecycle rules of LIF-03 (01-work-management). (revised 2026-12-02, R-009, R-026) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (AC-28, LIF-03)".
- If the task is no longer on that board or in the named column, the server returns `409`. The response gives the task's current position in the actor's view. The server never applies the reorder in another column or on another board. (added 2026-12-02, R-021) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- It is a narrow operation. It changes only that board's rank. It does not do a check of `detail_revision`, `workflow_revision` or `scope_revision` (CON-01), and it does not change them. Thus a concurrent detail edit never conflicts with it. A concurrent workflow or scope move that takes the task out of the named column makes the reorder fail with `409` (previous item). (revised 2026-12-02, R-021) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Last write wins for rank within a column. Two concurrent reorders in the same column both succeed. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- **Lock order.** Column locks obey the single lock order of section 4.5: project, then board column, then task. The column lock is a transaction-level advisory lock for `(board, scope ID, workflow state)`. A move takes the locks of every column it touches, on both boards, in key order. The server then locks the task row `FOR UPDATE` and reads the neighbour keys. One lock per column serialises rank writes in that column, so opposing reorders cannot deadlock. Deadlock and lock-timeout retry: section 4.5. With filters active, the client sends its visible neighbours (KX-10). (revised 2026-12-02, R-025) (revised 2026-12-02, N-002, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- If a neighbour has left the column, the server places the card relative to the remaining neighbour. If neither neighbour is still in the column, it returns `409` with the current column, and the client reloads that column. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- If the neighbour keys are equal, the server respaces that run of equal keys before it places the card. It does this under the column lock in the same transaction. The column lock makes equal keys rare. (revised 2026-12-02, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Move to top and Move to bottom compute the key on the server from the first or last key of the **whole column**. This includes cards that are not loaded and cards that the actor cannot read. The order is therefore the same for every reader. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- The API never returns rank keys, of any task. (revised 2026-12-02, R-005) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- A reorder writes no activity entry (KX-10). It writes an outbox event with the old and the new rank. The rank values stay in the outbox. They never reach an internal live message or a client (revised 2026-12-02, DEC-30). The hub sends `column.changed {board, column, change: order}` only to subscribers of that board who are entitled to read the task (section 6.3, AC-27, 03-access-control AT-92). The event carries no rank and no position. The client refetches the loaded window of the column. Other viewers see the new order live (RT-01). (revised 2026-12-02, R-005) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

**Rank repair.** The server repairs equal keys when it writes them (refer to Reorder endpoint). A nightly worker job (section 7.2, ADR-0008) rewrites the keys of a column only when its longest key exceeds a configured length (P: 64 characters). It processes one column per transaction, under the column lock, in the current `(rank, id)` order. The visible order does not change. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

The job changes no revisions, writes no activity and sends no live event, because ranks are never visible. A benchmark of server-only ranking with the FIX-02 board decides whether the job is needed at all. (revised 2026-12-02, R-005, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."

#### Board Sort by (DEC-24)

- The sort is a request parameter on the board column endpoints: `sort` (field or built-in option) and `dir` (`asc` or `desc`). The server stores nothing. The client keeps the choice in the page address and in the KX-07 return-to-board state (KX-11). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Options: (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - manual order (default) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - task ID (display number) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - title (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - time entered the current column (`state_entered_at`) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - last updated (`updated_at`) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
  - the active custom fields of a sortable type available on that board: organisation task fields, plus the project's custom fields on its project board (KX-11). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- The server offers and accepts only fields that the actor can read on that board (POL-01). It ignores a retired or unreadable field in the address and returns the manual order with a notice. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Sort keys come from the field type registry (section 5.2). Text, URL and person display names use one collation, defined once in the registry (P: an ICU root collation, case-insensitive). The client never compares sort keys. (revised 2026-12-02, R-023) Number, date and checkbox use their typed values. Single-select sorts by the option's current position in the field definition, not by label. Person sorts by current display name. When a person field holds several people, the key is the first of their display names in alphabetical order (C, DEC-27(5)). (revised 2026-12-02, R-045) Long text and multi-select are not sortable (CF-15). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Empty values come last in both directions. Ties break on `id`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- **Pagination.** Pagination is per column and keyset-based. The keyset holds `(sort key, id)` or `(rank, id)`, and the keyset predicate handles empty values explicitly, because they come last in both directions. The cursor is opaque to the client: it is encrypted and authenticated, and it binds the board, column, filters, sort, direction and actor. A cursor sent with another context receives `400`, and the client reloads the column. For unchanged data, paging returns every matching card exactly once. When a live event affects a column with loaded pages, the client refetches the loaded window of that column from the first page. The refetch is debounced by 300 ms. The refetch fills a vacant slot and brings in the next eligible card. (revised 2026-12-02, R-005, R-022) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)." P: Packet 024 binds the filters as a SHA-256 digest of the canonical filter. The canonical filter holds the trimmed text, the assignment mode, and the sorted, unique people and teams. A blank text is no filter. Equivalent filters therefore share one digest and one cursor context. The digest has a fixed length, so a long text term does not make the cursor longer. A cursor sent with another filter gives `400 invalid_cursor`. (added 2026-12-08, packet 024)
- P: With a filter, the column change check of DEC-40 (`409 column_changed`) works on the filtered column. The fingerprint covers the filtered loaded range and the filtered column total. A card that starts or stops matching the filter inside the loaded range changes the fingerprint. A change only to cards that do not match the filter keeps the fingerprint, so the next page continues without `409`. (added 2026-12-08, packet 024)
- No expression indexes are created up front. Add them only for hot paths after measurement with the scale fixture (06-delivery-and-acceptance FIX-02). (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- While a sort is active, the client disables drag-to-reorder within a column and the four non-drag reorder actions (Move up, Move down, Move to top, Move to bottom). It shows the notice of KX-11. The client does not call the reorder endpoint. Moves to another column stay available. After a drag or Move to, the moved card goes to the bottom of the destination column in the manual order on both boards (KX-11). (revised 2026-12-02, R-024) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- Live events while sorted: the client never places cards by sort key. The server returns the sorted slice: the client refetches the loaded window of each affected column (refer to Pagination). This also covers sortable fields that are not shown on cards, changed option order and renamed people. (revised 2026-12-02, R-023) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "This section describes the design (P)."
- P: Packet 097 builds the custom field filters and the custom field sort on the four board reads. `cf.<key>` takes values. `cf.<key>.from` and `cf.<key>.to` take the bounds of a range. `sort=cf.<key>` sorts by the field. (added 2026-12-24, packet 097)
- P: A request takes at most 10 field filters, each with at most 100 values. The filter digest of the cursor covers them. An unknown option gives `422 invalid_reference`. (added 2026-12-24, packet 097)
- P: A retired field, or a field that the actor cannot read on that board, is ignored in a filter as in a sort. The answer then has `field_notice`. Its `sort_reset` is true when the sort fell back to the manual order. My tasks and search refuse `cf.` parameters with `422`. (added 2026-12-24, packet 097)

### 5.4 Conventions

- **Primary keys:** C (DEC-31.5): UUIDv7, generated in Python (DEC-31.5). PostgreSQL 17 has no built-in UUIDv7 function. (revised 2026-12-02, DEC-31) The client can supply the ID of a new task, so the optimistic UI can refer to it at once. The server makes sure that the ID is a valid UUIDv7. P: The timestamp of the ID must be close to the current time. The server returns `409 Conflict` if the ID exists. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker, and the sentence said "The server makes sure that the ID is a valid UUIDv7 with a timestamp close to the current time. It returns `409 Conflict` if the ID exists."
- **Display numbers (C for tasks, DEC-26. C for projects and risks/issues, DEC-27(7)):** the stable task ID shown on cards and found by search (01-work-management, KX-02 and FND-01) is a short number from a PostgreSQL sequence. It is shown with the prefix `T-`, for example `T-1042`. Projects use their own sequence with the prefix `P-`, and risks/issues use their own sequence with the prefix `RI-`. Each table stores the number in a unique column. P (DEC-37.5): The column type is `bigint`. C (DEC-26): The prefix is added for display. Lookup rules are in FND-01 (section 8). A number is never reused or changed, also after archive or withdrawal. Every hour, the current value of each display-ID sequence is written to the off-host security log as a high-water mark. After a database restore, each sequence is set to the last logged mark plus 1,000 before the service reopens. Thus a number that users already saw is not issued again (C, DEC-29.6, 04-non-functional-and-operations OPS-03, section 12.5). Sequence gaps (for example after a rolled-back transaction) are allowed. Sequential numbers let a user infer how many records were created elsewhere. This is accepted risk AR-01 (07-decision-register, DEC-28.4). The API exposes no sequence metadata, and a missing record and a denied record get the same lookup response. (revised in v0.4, DEC-26. Revised 2026-12-02, R-032, R-033, R-045, DEC-28) (revised 2026-12-02, R-033, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "Each table stores the number as a unique `bigint`."
- **Metadata:** every business table has `created_at`, `created_by`, `updated_at` and `updated_by`. Timestamps are stored in UTC.
- **No deletion of business records.** Projects and tasks are archived, not deleted (01-work-management, D-04). Comments are hidden, not deleted. C (PUB-01, DEC-02): Progress updates and risks/issues are withdrawn (PUB-01). P: There is no trash bin. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
- **Concurrency:** refer to CON-01 (after this list).
- **RAG rating (C / P, DEC-22):** C (PR-05, AC-10, DEC-31.4): to set or change the RAG rating is a project edit under AC-10 (01-work-management PR-05). C (CON-01, DEC-05): The request carries the project's detail revision (CON-01). P (the CON-01 implementation): The revision is in `If-Match`. P (the `rag` columns of section 5.1): One transaction updates the four `rag` columns, writes the project history entry to `activity` and writes the outbox event. C (PR-05, DEC-31.4): A RAG change never changes lifecycle status, priority or dates, and task changes never change RAG (PR-05). P (the `rag` columns of section 5.1): Portfolio counts by RAG (02-reporting M-09) read the current `rag` column through the POL-01 selectors. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "(P, DEC-22)". Superseded by DEC-31 (round 2): "C (CON-01, DEC-05): It carries the project's detail revision in `If-Match` (CON-01)."

**CON-01  C.** C (DEC-05, selected by DEC-31.1): Keep optimistic revisions for detail replacement. Give task moves a monotonic workflow revision, plus a scope revision changed by project/team/archive changes. A narrow move compares these revisions and current project lifecycle/permission before it saves only workflow fields. Unrelated description edits can coexist. Competing moves, a move away and back, or changed scope reject a stale board action without lost updates. Save the activity event in the same transaction. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Implementation (P): the API exposes the detail revision as the `ETag` of a record. Detail edits send it in `If-Match`. A stale revision returns `409` with the current state, so the client can show the reload message (01-work-management, KX-07 and RT-03). The move endpoint takes the expected workflow and scope revisions in its body. Architecture v0.2's per-field last-write-wins rule for the web UI is withdrawn, because it conflicts with D-05 and CON-01. P: Packet 019 builds this for the task. `GET /api/v1/tasks/{task_id}` and the task detail writes answer with `ETag: "<detail_revision>"`. `PATCH /api/v1/tasks/{task_id}` needs `If-Match` with one strong entity tag of digits. A missing or malformed `If-Match` gives `428 if_match_required`. A stale one gives `409 revision_conflict` with the current task. A team change also adds 1 to `scope_revision`. Assignee changes are not detail replacements (D-05). They take no `If-Match` and change no revision. (added 2026-12-07, packet 019)

Architecture v0.2's undo feature is removed. It is not in the specification.

### 5.5 Retention

Retention policy is in 04-non-functional-and-operations. The implementation obeys it:

- C (DEC-11, the retention row of 04-non-functional-and-operations): Business records and protected revisions: no automatic deletion. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- `activity`: no automatic deletion unless the information owner approves a retention period. Monthly partitioning is deferred until measurement shows a need. (revised 2026-12-02, R-043)
- `notification`: C (DEC-11, NT-03): purged after the approved period of 90 days (01-work-management NT-03). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "(proposed 90 days, 01-work-management NT-03)". C (DEC-45.17): Until the ADR-0008 worker exists, the API process runs this purge at start-up and every hour. (revised 2026-12-08, DEC-45)
- Export files: C (DEC-29.2, JOB-03): the `export_file` row is deleted 60 minutes after publication (JOB-03, section 7.5). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. (revised 2026-12-02, R-018) (revised 2026-12-02, DEC-29) `export_job` metadata kept under the approved audit policy.
- `outbox`: C (DEC-45.10, DEC-45.17): the API process deletes rows older than 24 hours, at start-up and every hour. P (spec 025, section c): When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor. There is no replay consumer. P (spec 065, DEC-52.16): Increment 3 adds the jobs consumer (DEC-52.1). `purge_outbox()` then reads its cursor in `outbox_relay_progress`. The purges stay in the API process after the worker exists. DEC-45.17 leaves their move to a later decision. (added 2026-12-20, DEC-52) (revised 2026-12-02, N-009, DEC-29) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "deleted 24 hours after publication, and only after both relay consumers passed the row."
- `session`: deleted after expiry or revocation. C (DEC-45.17): Until the ADR-0008 worker exists, the API process purges ended sessions at start-up and every hour. (revised 2026-12-08, DEC-45)
- Procrastinate job rows: finished jobs after 14 days, failed jobs after 30 days (ADR-0008). P (spec 065, DEC-52.16): The clean-up keeps every job row that an active `field_change` names. (added 2026-12-20, DEC-52)

---

## 6. Real-time collaboration

The behaviour is in 01-work-management (RT-01–RT-07). RT-01 is C by DEC-17. RT-04, RT-05 and RT-06 are C by DEC-31.4. RT-02, RT-03 and RT-07 are C by DEC-31.4 and DEC-37.3. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "(RT-01–RT-07, C for RT-01 by DEC-17)". (revised 2026-12-06, DEC-37) Superseded by DEC-37: "RT-02, RT-03 and RT-07 are C / P: C by DEC-31.4, with P parts that wait for AC-29." The access rule for live events is 03-access-control AC-27. The client purge rule is AC-29. This section describes the design. (revised 2026-12-02, R-001–R-003, R-010, R-014, R-016, R-017, R-038, R-040) (revised 2026-12-02, N-001, N-003, N-005, N-017, N-022, R-003, R-014, DEC-29)

**Invalidation-only events (C, DEC-29.1).** A live event carries only identifiers and a coarse change type. It never carries field values. The client then refetches the data through the normal REST API, which applies POL-01. (added 2026-12-02, DEC-29)

> Superseded in v0.6 (DEC-29.1): in v0.5 the hub filtered fields for each recipient and sent the readable record in the event. It kept a delivered set for each subscription, so that it named only cards that it had already sent. A reconnecting client sent an opaque resume token, and the hub replayed the missed events. All of this is removed.

C (DEC-45.3): The live hub in the API process listens on PostgreSQL and reads the outbox directly. No worker relay is in the live path. P (spec 025, sections b and c): The diagram shows a task move that a project-board viewer sees. (revised 2026-12-08, DEC-45)

```mermaid
sequenceDiagram
    participant A as User A (browser)
    participant API as API
    participant PG as PostgreSQL
    participant H as Live hub (in the API process)
    participant B as User B (browser)

    A->>A: Optimistic update (UI changes at once)
    A->>API: POST /api/v1/tasks/{id}/move {destination, workflow_rev, scope_rev}
    API->>PG: Write task + activity + notifications in one transaction
    API->>PG: Just before commit: outbox lock, insert outbox rows with pos, pg_notify outbox, commit
    API-->>A: 200 (new revisions; client reconciles)
    PG-->>H: NOTIFY outbox (LISTEN)
    H->>PG: Read outbox rows with pos > cursor, in pos order
    H->>PG: Just before send: may this recipient read the task in its old or new scope?
    H-->>B: {type: column.changed, sub, column, change: workflow}
    B->>API: GET the affected views (REST, POL-01)
    B->>B: Update TanStack Query cache
```

> Superseded by DEC-45: the diagram had the participant "RL as Outbox relay (worker)". Its steps after the commit were "PG-->>RL: NOTIFY outbox", "RL->>PG: Read outbox rows with pos > cursor, in pos order", "RL->>PG: NOTIFY live {pos, prev_pos, type, ids, old/new scope} (server-internal)" and "PG-->>H: Event (LISTEN)". The last step was "H-->>B: {type: task.changed, task_id, change: workflow}". The commit step had no `pg_notify`.

### 6.1 Transport and subscriptions

- C (DEC-45.1, DEC-45.3): One WebSocket per browser tab at `/api/v1/live`, served inside the API process. (revised 2026-12-08, DEC-45) Superseded by DEC-45: the bullet had no marker and was P under the rule of this document.
- After it connects, the client subscribes to topics for what it shows: `project-board:{id}`, `team-board:{id}`, `task:{id}`, `project:{id}` and its own `user:{id}` (notifications and exports). There is no `portfolio` topic: dashboards and reports get no live hint (C, DEC-28.7, RP-08 withdrawn). (revised 2026-12-02, R-016, DEC-28)
- C (DEC-45.14): The live scope of Increment 2 is the project board, task detail and assignment notifications. P (spec 025, section b): The Increment 2 topics are therefore `project-board:{id}`, `task:{id}` and `user:{id}`. `team-board:{id}` comes in Increment 3 and `project:{id}` in Increment 4. (revised 2026-12-08, DEC-45)
- P (spec 065, DEC-52.16): Increment 3 adds `team-board:{team_id}`. Its subscribe check is `TEAM_BOARD_READ`, the check of the REST read (AC-27 rule 2). A team change and a project-link change write `task.left_board` on the team board, with the old scope in the check of the frame. (added 2026-12-20, DEC-52)
- P: Packet 081 builds the `team-board:{team_id}` topic. `pm.live.team_screen` checks each team board frame before it queues (AC-27 rule 14). `pm.live.team_affected` finds the team board views that an access change affects (AC-29 rule 2). Such a view gets `view.refetch`. The `task.left_board` check on the project board now also carries the old scope. (added 2026-12-24, packet 081)
- C (AC-27 rules 2 and 4, POL-01, DEC-31.4): Each subscribe request passes the same policy check as the matching REST read (POL-01). A denied subscription returns a non-disclosing error. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- The server sends a heartbeat every 25 seconds. C (RT-05, SES-01, DEC-31.4): Heartbeats never count as user activity (SES-01, RT-05). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
- The message protocol (subscribe, event, control, error and limit messages) is published as a versioned live message schema, `live/v1` (section 10.2). Events hold only identifiers and a change type, so the schema is small. Limits are in section 6.8. (added 2026-12-02, R-038, R-050) (revised 2026-12-02, R-050, DEC-29)
- C (DEC-45.5): The handshake has two controls, as for HTTP writes: an `Origin` check, and the CSRF token in the first `hello` message. P (spec 025, section a): The server compares `Origin` with the service origin. A wrong token, or no `hello` within 5 seconds, closes the connection. A refused handshake has one form for every reason. New (packet 027). (revised 2026-12-08, DEC-45)
- P (spec 025, section a): The client offers the subprotocol `pm.live.v1`, and the server accepts only this value. It implements the `live/v1` schema. A later version gets a new subprotocol name. New (packet 027). (revised 2026-12-08, DEC-45)

**Event types (P).** (added 2026-12-02, DEC-29)

| Event | Sent on | Meaning and client action |
|---|---|---|
| `task.changed {sub, task_id, change}` | `task:{id}` | Task T changed. The client refetches the task |
| `task.left_board {sub, task_id}` | `project-board:{id}`, `team-board:{id}` | Task T left this board. The client removes the card and refetches the column counts |
| `column.changed {sub, column, change}` | `project-board:{id}`, `team-board:{id}` | Board B column C changed, for example by a reorder. The client refetches the loaded window of that column |
| `project.changed {project_id, change}` | `project:{id}` | The project, its RAG rating, its progress updates or its risks/issues changed. The client refetches the open project views |
| `notifications.changed {sub}` | `user:{id}` | The user's inbox changed. The client refetches the unread count and the open inbox |
| `export.changed {export_id}` | `user:{id}` | The user's export job changed state. The client refetches the job status |

C (DEC-45.6): Board topics carry `column.changed` and `task.left_board`. Only the task topic carries `task.changed`. The client can always reload the correct column. P (spec 025, section b): `sub` is the client's own subscription ID, which the server echoes. A move from one column to another produces two `column.changed` frames. New (packets 026 and 028). (revised 2026-12-08, DEC-45) Superseded by DEC-45: the Event column read "`task.changed {task_id, change}`", "`task.left_board {task_id}`", "`column.changed {board, column, change}`" and "`notifications.changed`". The `task.changed` row read "`task:{id}` and the board topics that show the task" and "Task T changed. The client refetches the task, or the loaded window of the affected column".

`change` is one coarse value: `created`, `detail`, `workflow`, `scope`, `order`, `comments`, `fields`, `archive` or `withdrawn`. It never holds field keys or field values. (revised 2026-12-24, packet 102) Superseded by packet 102: "`change` is one coarse value: `created`, `detail`, `workflow`, `scope`, `order`, `comments`, `archive` or `withdrawn`."

P (spec 065, DEC-52.16): A comment add, edit, hide or unhide writes `task.changed {change: comments}` on the task topic. It also writes `column.changed {change: comments}` on every board of the task. A comment changes no rank. The client treats a `comments` change as a purge of the discussion of that task. It drops the cached comment pages and the cached link preview of the task. It raises its purge generation and discards any response to an earlier request. Every tab applies the same purge. The purge applies on a `comments` event, a folded `view.refetch` and a reconnect (I3-06). (added 2026-12-20, DEC-52)

P: Packet 077 builds the `comments` change and the client purge. `web/src/discussionPurge.ts` tells every tab of the browser through the `BroadcastChannel` `pm-purge`. (added 2026-12-24, packet 077)

P: Packet 088 writes `notifications.changed` on the `user:{id}` topic of each recipient of a new status or comment notification. (added 2026-12-24, packet 088)

P (spec 147, DEC-62.18): Increment 4 adds the topic `project:{project_id}` (`TopicKind.PROJECT`). Its subscribe check is the check of `GET /api/v1/projects/{project_id}`: `visible_projects()` (AC-27 rule 2). A Portfolio viewer can subscribe to a readable project page (AC-27 rule 3). The project page and the board header subscribe. `AccessWatcher` also re-checks `project:` subscriptions after an access change. (added 2026-12-29, DEC-62)

P (spec 147, DEC-62.18): `project.changed` joins `ck_outbox_event_type` (migration `0016`) and `PAYLOAD_KEYS`, with the keys `project_id`, `change` and `changed_keys`. `changed_keys` stays in the outbox row. No client frame holds it. On this topic, `change` is `detail` (standard fields, RAG, owner), `updates`, `risks_issues`, `counts`, `fields`, `archive` or `withdrawn`. The hub maps the project board events that change column totals to `project.changed {change: counts}`. These events carry no task data (AC-27 rule 9). A withdrawal writes `project.changed {change: withdrawn}` without text (AC-27 rule 11). (added 2026-12-29, DEC-62)

P (spec 147, DEC-62.18): The `Change` value `archive` joins `api/src/pm/live/enums.py`. A task archive writes `task.left_board` on the project board and the team board, and `task.changed {change: archive}` (DEC-29.1). A task restore writes `column.changed {change: archive}` on the boards where the task returns, and `task.changed {change: archive}`. (added 2026-12-29, DEC-62)

C (DEC-62.8): A project archive or restore writes one outbox event, `project.archive_changed`. The hub expands it into the frames of each recipient. For an archive, the hub sends `task.left_board` for each task on the open project board and team boards, to entitled recipients only. It also sends `task.changed {change: archive}` to open task pages. For a restore, the hub sends `column.changed {change: archive}`. The outbox commit lock stays short (DEC-37.10). Section 6.3 does not change. P (spec 147, DEC-62.18): For a restore, the hub also sends `task.changed {change: archive}` to open task pages. The event holds the project ID only. It joins `ck_outbox_event_type` (migration `0022`) and `PAYLOAD_KEYS`. The hub finds the open views by a query that uses `visible_tasks()` of the recipient. Each frame passes the check before send (DEC-29.3). (added 2026-12-29, DEC-62)

P: Packet 102 adds the `fields` change. A change of the fields shown on cards writes `column.changed {change: fields}` with no task. A `card_field_keys` change reaches the one project board. An organisation field with "show on cards" reaches every open project board and team board. The hub sends one frame for each column. (added 2026-12-24, packet 102)

C (DEC-52.14): The CF-10 job writes one grouped outbox event. The hub expands it for each board column and recipient. P (spec 065, DEC-52.16): The event type is `field.values_changed`. It holds the changed task IDs grouped by board column, with the originating scope of each change. The hub sends `column.changed` frames, and `task.changed` frames to open task pages of changed tasks. At hand-off, a frame from a CF-10 change reaches a watcher only under one condition. The watcher passes both current task access and originating-scope access for the same task. This applies to column frames and task-page frames. The OR rule of the old-scope check does not apply to these frames. (added 2026-12-20, DEC-52.14)

Control messages are `subscription.closed`, `view.refetch` and `connection.closed` (section 6.4). (revised 2026-12-02, DEC-30: `live.degraded` and `live.restored` are removed with the degraded mode, section 6.8)

P (spec 025, section b): The control frames are `subscribed {sub}`, `error {sub, code}`, `subscription.closed {sub, reason}`, `view.refetch {sub}`, `connection.closed {reason}` and `heartbeat`. A denied subscription gets `error {sub, code: not_found}`. C (AC-27 rule 4): This is the same answer as for a missing record. (revised 2026-12-08, DEC-45)

### 6.2 Publishing: transactional outbox and relay

- Every change writes its event to the `outbox` table in the same transaction as the data. A rolled-back change never produces an event. A committed change never loses one.
- Each outbox row has a stable event `id` (UUIDv7) and an internal position `pos` (`bigint`). `pos` never leaves the server. Clients never receive it (section 6.5). (revised 2026-12-02, R-001, R-017)

> Superseded in v0.5 (R-010): "Each outbox row records `txid xid8 DEFAULT pg_current_xact_id()`." and "The relay reads only rows whose transaction is older than the oldest running transaction (`txid < pg_snapshot_xmin(pg_current_snapshot())`). It reads them in `(txid, id)` order." This gate held every committed event behind any older open transaction that had a transaction ID, including unrelated work. "The relay assigns each event a gap-free, increasing `seq` as it publishes. Clients and catch-up use `seq`." is superseded by R-001 (section 6.5).

**Ordering without a global gate (C, DEC-37.10).** (added 2026-12-02, R-010) The values that this design marks P stay P. (revised 2026-12-06, DEC-37) Superseded by DEC-37: "Ordering without a global gate (P)."

1. The service layer collects a transaction's events in its unit of work. It does not insert them during the transaction.
2. Immediately before commit, the unit of work runs `SET CONSTRAINTS ALL IMMEDIATE`. It then takes a transaction-level advisory lock, `pg_advisory_xact_lock(<outbox order key>)`, with `lock_timeout` set to 2 seconds (P).
3. Under that lock, it inserts the collected events with `pos = nextval('outbox_pos')`, in the order the service raised them. Then it commits. PostgreSQL releases the lock only after the commit is visible to other transactions.
4. A later transaction therefore receives a higher `pos` only after every lower `pos` is either committed and visible, or rolled back. When the relay reads `pos > cursor ORDER BY pos`, no lower `pos` can appear later. A missing `pos` is a permanent gap from a failed commit. The relay skips it.
5. Transactions that write no events never take the lock. Read-only transactions, including long export snapshots (section 7.5), take no lock and receive no transaction ID. They cannot delay the relay or the commit of a transaction that writes events.
6. The lock is the last step of the transaction. All row locks are already held, and nothing waits for user input or other services while the lock is held. PostgreSQL deadlock detection covers advisory locks. A `lock_timeout` failure rolls back the change and returns a retryable `503`.

**Trade-off.** The lock serialises the final step of every transaction that writes events: one sequence call, a few inserts and the commit flush. This takes a few milliseconds (P, to measure). At about 30 active users that is far less than the capacity of one lock.

A slow commit, for example on a stalled disk, can delay other writers by up to `lock_timeout`. It never delays readers, export snapshots or jobs that write no events. In return, the relay has one global order, so the hub's gap reads and access-change events need one cursor. (revised 2026-12-02, DEC-29)

The rejected alternative is to order events per board stream only. It removes the shared lock. But it loses the order between an access change and content events on other streams, and it needs one cursor per stream. Revisit per-stream ordering only if the measured lock wait exceeds 50 ms at p95 (P). The lock wait is monitored (section 13). C (DEC-37.10): The burst lock wait of the ADR-0008 spike (p95 251–258 ms) is a stress case far above the workload. It is not a breach. Before the Increment 2 live-update acceptance, the outbox lock wait is measured again on the central PostgreSQL 17 instance at the FIX-02 workload. If the p95 is more than 50 ms, per-stream ordering gets a review then. The 50 ms value stays P. It is a review trigger. (added 2026-12-06, DEC-37)

**Live path in the API process (C, DEC-45.3, DEC-45.4).** The live path runs in the API process. The hub listens on PostgreSQL and reads the outbox directly. There is no worker and no Procrastinate in the live path. Increment 2 live does not wait for ADR-0008. (revised 2026-12-08, DEC-45)

- P (spec 025, section c): In the same transaction as the outbox insert, the write calls `pg_notify('outbox', '')`. PostgreSQL delivers it at commit only, so a rolled-back write wakes nobody.
- P (spec 025, section c): At start-up, the API opens one dedicated psycopg connection in autocommit mode, outside the SQLAlchemy pool. It runs `LISTEN outbox`, `LISTEN disclosure_changed` and `LISTEN session_ended`.
- P (spec 025, section c): At start-up, the hub sets its cursor to the highest committed `pos`. On each `outbox` notification, and also every second, it reads `pos > cursor ORDER BY pos` in batches of 500. It skips a permanent gap.
- P (spec 025, section c): The cursor lives in memory only, because a hub restart ends every connection. The live path therefore needs no `outbox_relay_progress` row and no live consumer cursor.
- C (DEC-45.10, DEC-45.17): The API process deletes outbox rows older than 24 hours, at start-up and every hour. P (spec 025, section c): When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor.
- P (spec 025, section c): The outbox payload holds only internal identifiers. These are the task, project and team IDs, the old and new scope and column, the changed field keys and the recipient user IDs.
- P: Packet 087 adds `tasks` to the internal `access.changed` payload of a bulk team change. Each record holds `task_id`, `project_id`, `from_team_id` and `to_team_id`. Packet 088 adds `from_project_id` to the payload of a project-link change. (added 2026-12-24, packets 087 and 088)
- New (packet 026): the `outbox` table, the sequence `outbox_pos`, the `LISTEN` connection and the hub. (revised 2026-12-08, DEC-45)

**Relay steps (P).** (revised 2026-12-02, R-017, R-040) C (DEC-45.3): The relay steps below no longer carry the live path. They apply to the jobs consumer when the ADR-0008 worker exists. (revised 2026-12-08, DEC-45)

- One **outbox relay** runs in the worker process. A session-level PostgreSQL advisory lock keeps exactly one relay active. `LISTEN/NOTIFY` wakes it, and a 1-second poll covers a missed notification.
- C (DEC-45.3): The relay has one consumer, the jobs consumer. P: Its cursor is persisted in `outbox_relay_progress (consumer, last_pos)`. (revised 2026-12-08, DEC-45) Superseded by DEC-45: "The relay has two independent consumers. Each has its own cursor, persisted in `outbox_relay_progress (consumer, last_pos)`."
  - **Jobs consumer.** In one transaction on the relay's own connection, it creates the jobs for a batch of events and advances its cursor (Procrastinate external-connection feature, ADR-0008). The consumer writes a unique `(event_id, job_kind)` row in `outbox_job_effect` in the same transaction. Job creation therefore happens exactly once per event and job kind.
    P: In the atomic design, the cursor lock already makes job creation happen exactly once. The unique row is a guard and an operator mapping from an event to its job (ADR-0008 spike, section 3.1, item 4, follow-up 9). (added 2026-12-06, packet 010)
  - **Live consumer.** C (DEC-45.3): There is no live consumer. The hub reads the outbox directly (above). This is the other option of section 17, question 9. (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "It sends each event to the live hub through PostgreSQL `LISTEN/NOTIFY` (C, DEC-30.2). The `NOTIFY` carries the internal message with its `pos` and the previous published `pos` (`prev_pos`). Then it advances its cursor. The other option in section 17, question 9 is that the hub reads the outbox directly when notified (P)."
- **Connection for `LISTEN` (DEC-31.5).** The hub and the relay hold `LISTEN` on a direct or session-pooled connection to the central PostgreSQL instance. A transaction-pooling connection pooler cannot carry `LISTEN` (DEC-30.2). The central service must allow this. It must also give enough connections for the API, the worker, the export worker and the live listener. Both conditions are open item OI-13. (added 2026-12-02, DEC-31)
- C (DEC-45.3): The live path does not use the relay. A relay failure therefore stops no live events. P: Job creation, including export admission, depends only on the jobs consumer (section 6.8). (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "The consumers never wait for each other. A failure of the live consumer stops only live events. Job creation, including export admission, continues (section 6.8)."
- Recovery at each crash point:
  - Before commit: no event exists.
  - After commit, before the relay reads the event: the event waits in the outbox.
  - During job creation: the batch transaction commits completely or not at all.
  - C (DEC-45.3): The live consumer case no longer applies, because there is no live consumer. (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "After a `NOTIFY`, before the cursor update: the event is sent again. The hub drops a `pos` that it processed before."
  - C (DEC-29.1): Hub restart: clients reconnect and refetch their open views (section 6.5). (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Relay steps (P)".
- The outbox rows that the hub reads carry only these values. They are the event type and ID, `pos`, record IDs, changed field keys and the old and new scope (project and team). They carry no titles, text, field values or ranks. Only the hub uses the changed field keys (section 6.3). They never reach a client. (revised 2026-12-02, DEC-29) They stay inside PostgreSQL and the API process. (revised 2026-12-02, DEC-30) (revised 2026-12-08, DEC-45) Superseded by DEC-45: "Internal live messages carry only the event type, event ID, `pos`, `prev_pos`, record IDs, changed field keys and the old and new scope (project and team)."

### 6.3 Per-recipient check (AC-27)

(revised 2026-12-02, N-001, R-003, DEC-29)

- For each event, the hub in the API process finds the local connections whose topics match.
- **Entitlement rule (C, DEC-29.1).** The hub sends an event to a recipient only if the recipient is entitled to read the task at send time. This entitlement can be in the task's old scope or in its new scope. The same rule applies to a project and its records. An event can name only a record that the recipient is entitled to read. When an event names such a record, this is not a disclosure, even if the recipient never loaded it (03-access-control AC-27).
- The hub skips a recipient when none of the changed fields is readable for that recipient. An example is a change only to a "Contributors only" field, for a Portfolio viewer (CF-07). The hub uses the changed field keys of the internal message (section 6.2) for this.
- C (POL-01, AC-27 rule 2, DEC-31.4): Operational-task and restricted-project rules apply as for REST reads (03-access-control, AC-17 and AC-04). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Check before send (C, DEC-29.3).** Each connection has one writer task. Immediately before the writer hands a frame to the socket, it checks the recipient against committed access state. The check runs in a short read transaction. That transaction holds the `disclosure_revision` row `FOR SHARE` until the frame is handed over. Every access change takes that row exclusively (section 4.5). A revocation therefore either commits before the check, and the check sees it, or it waits until the writer hands over the frame. If the check fails or cannot run, the writer drops the frame. (added 2026-12-02, N-001, R-003, DEC-29)
- **Session row lock (C, DEC-45.8).** The hand-off locks the session row. P (spec 025, section d2): The hand-off transaction locks the `disclosure_revision` row `FOR SHARE`, then the session row `FOR SHARE OF session`. A new locking form of `check_session()` reads the session row with the `_valid()` conditions. A sign-out or a suspension that commits first stops the frame. One that comes later waits for the hand-off. A failed session step closes the connection with `connection.closed {reason: session_ended}`. The runtime role already has `UPDATE` on `session`, so no new grant is necessary. New (packet 027). (revised 2026-12-08, DEC-45)
- **Bounded hand-off (P, spec 025, section d2).** The writer wraps all socket sends of one hand-off transaction in a send deadline. One transaction sends at most a batch budget of frames. When the deadline passes, the writer rolls back the transaction, which releases both locks. It then aborts the connection as `slow_client`. The transaction also sets `idle_in_transaction_session_timeout` to 2 seconds as a backstop. P (start values, DEC-45.12): a 1-second send deadline and 50 frames or 256 KiB for each transaction. Packet 033 measures them. C (DEC-37.15): The bound covers one stalled send only, not the total wait of a writer. New (packet 027). (revised 2026-12-08, DEC-45)
- **Accepted boundary (C, DEC-29.3).** A frame that was handed to the network before a revocation committed can still arrive. This is the accepted boundary. There is no grace period based on a revision that the hub observed.
- **Isolation level (C, DEC-37.14).** The check before send runs in a READ COMMITTED transaction (`docs/reviews/check-before-send-spike.md`, section 3.1, item 3). (added 2026-12-06, DEC-37)
- **Backend death before the hand-off (C, DEC-37.14).** The window of a backend death after the session confirmation is part of the accepted boundary. Three rules apply:
  1. The writer confirms its session immediately before the hand-off.
  2. A failed COMMIT after a hand-off closes the connection.
  3. A backend death in the last reply window can let one identifier-only frame out after the commit.

  The evidence is spike point 11, case h (`docs/reviews/check-before-send-spike.md`, sections 1.3 and 6). (added 2026-12-06, DEC-37)

> Superseded in v0.6 (N-001, DEC-29.3): the v0.5 release boundary compared each frame's revision with "the latest revision the hub has observed". Thus, in that design, the hub can possibly release a frame after a revocation commits, until the hub observes the change.

- **Scope changes (C, DEC-29.1).** When a task leaves a board (team change, project-link change, archive), the hub sends a "task left this board" event to some subscribers of that board. These are the subscribers who are entitled to read the task in its old or new scope. The hub does not track which cards a client loaded. The client refetches the column counts. P (the event names of section 6.1): The event is `task.left_board`. (revised 2026-12-02, R-002, N-005, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. The first sentence said "the hub sends `task.left_board` to some subscribers of that board".
- C (DEC-29.1, POL-01): Withdrawn and hidden content: the client refetches it through REST, which applies the same rules as any other read. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Reorders (C, DEC-29.1, DEC-31.4).** A reorder sends `column.changed {change: order}` to the subscribers of that board who are entitled to read the reordered task (section 5.3). A recipient who cannot read the task receives no event (03-access-control AT-92). Events never carry ranks or positions. (revised 2026-12-02, R-005, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- Cost: one access check per recipient per event, and one small REST read per change per viewer. At 30 active users this is cheap. The writer can do the check of several queued frames of one connection in one transaction. If measurement shows a need, cache access results per event, never across events. P: Spike point 11 shows that this batch mode works and keeps the boundary for the whole batch. Increment 2 can use it from the start (`docs/reviews/check-before-send-spike.md`, section 6, follow-up 6). (added 2026-12-06, packet 014)
- P: AT-102 and AT-88 run in Increment 2 with a real WebSocket. They add the socket write after the hand-off, the network and the closure message `subscription.closed` (`docs/reviews/check-before-send-spike.md`, section 6, follow-up 7). (added 2026-12-06, packet 014)

### 6.4 Access changes and session end

- Changes to roles, suspension, project grants, team membership, ownership, visibility, and every disclosure-revision increment (JOB-04) publish an `access.changed` event. The event names the affected users, or all users for organisation-wide changes. C (AC-27 rule 14, DEC-31.4): This event stays inside the server. The client never receives a revision value or an organisation-wide access signal. (revised 2026-12-02, N-003) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. C (DEC-33): Team retirement also publishes an `access.changed` event (03-access-control, AC-27 rule 17). (added 2026-12-04, DEC-33)
- C (AC-27 rules 17, 18 and 19, DEC-31.4): The hub re-checks every open subscription of the affected connections. It closes subscriptions the user can no longer read. The client then reloads that view and receives the normal denial. P (the control messages of section 6.1): The hub closes them with `subscription.closed {reason: access}`. P (packet 056): One examination re-checks the subscriptions of every user in one read-only `REPEATABLE READ` snapshot. Its first statement reads the actors of all users. Set-based queries then check every subscription with the actor of its user. So one examination sends a fixed number of statements inside the batch limits. (revised 2026-12-17, packet 059) Superseded by packet 059: "So one examination makes a fixed number of round trips inside the batch limits." Each statement has at most 250 branches and 30,000 bind parameters. A very large set adds one query for each further batch. One branch over the parameter limit runs alone in its own statement. If the database refuses it, the examination fails closed. (added 2026-12-16, packet 056) P (packet 059): The notification, membership and drain reads of the examination use a server-side cursor in the same snapshot. Each fetch takes at most 500 rows, and the event loop gets a turn between fetches. A larger result therefore needs more round trips. (added 2026-12-17, packet 059) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. The second sentence said "It closes subscriptions the user can no longer read with `subscription.closed {reason: access}`."
- **Partial access loss (AC-29).** C (AC-29, DEC-37.3): The user can still read a view but possibly lost part of it. The hub then sends a refetch control on that subscription only. P (the control messages of section 6.1): The control is `view.refetch {subscription}`. C (AC-29, DEC-37.3): The message carries no record ID. The hub sends it only in these conditions:
  - The user's own authority changed (role, suspension, grant, team membership, team retirement or ownership). (revised 2026-12-04, DEC-33) Superseded by DEC-33: "The user's own authority changed (role, suspension, grant, team membership or ownership)."
  - The change concerns a record or field that the user was entitled to read before the change.

  This applies to Portfolio viewers as well as Contributors. (added 2026-12-02, N-003) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the bullet had no marker and was P under the rule of this document, because it waited for AC-29. The second sentence said "The hub then sends `view.refetch {subscription}` on that subscription only."
- C (SES-01 implementation item 7, DEC-09): Session expiry, revocation or suspension closes the whole connection (section 4.3). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Session end signal (C, DEC-45.8).** Sign-out sends `NOTIFY session_ended`. A 5-second reconciliation and a re-examination after each `LISTEN` reconnect cover a lost notification. P (spec 025, sections d and d2): `logout()` sends the notification in the transaction that deletes the session. A sign-in that replaces an earlier session sends the same notification. The payload is the session row ID, never the token or its hash. The hub closes the connections of that session. The reconciliation runs one `SELECT` of the session IDs of the open connections. `purge_sessions()` sends no notification. New (packet 027). (revised 2026-12-08, DEC-45)
- **Signal independent of the relay (P).** `policy.bump_disclosure(tx)` (section 7.5) also issues `NOTIFY disclosure_changed` in the same transaction. PostgreSQL delivers it at commit. The API process listens on that channel and also reads the single `disclosure_revision` row every second. The hub therefore re-checks subscriptions without the relay. The send step does not depend on this signal, because each frame is checked before send (section 6.3). (added 2026-12-02, R-003) (revised 2026-12-02, N-001, DEC-29) (revised 2026-12-02, DEC-30) P: The signal is not built yet. Increment 2 builds it with the live hub. AT-102 point 3 tests it (`docs/reviews/check-before-send-spike.md`, section 6, follow-up 5). (added 2026-12-06, packet 014)
- **Closure deadline (C / P).** P (the 5-second value in AC-27): Within 5 seconds after an access change commits, the hub closes each subscription that the user can no longer read (AC-27, 03-access-control). C (AC-27 rule 18, DEC-29.3, DEC-31.4): This deadline limits only how long an unreadable subscription stays open. The release guarantee is the check before send (section 6.3). P (the 5-second value in AC-27): If the hub cannot read PostgreSQL for 5 seconds, it closes every live connection with `connection.closed {reason: unavailable}`, and clients reconnect with backoff. The hub fails closed. (added 2026-12-02, R-003) (revised 2026-12-02, N-001, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet was P under "Closure deadline (P)".

### 6.5 Ordering, gaps and reconnect (RT-07)

(revised 2026-12-02, R-001, R-002, R-017) (revised 2026-12-02, N-005, N-009, N-022, DEC-29)

> Superseded in v0.5 (R-001): clients received the global `seq` and resumed with `resume {after: N}`. A resync followed when more than 1,000 events were missing. Gaps in `seq` and that threshold can possibly reveal hidden activity (AC-27 rule 14).

> Superseded in v0.6 (DEC-29.1):
>
> - opaque resume tokens
> - event replay after a reconnect
> - the resync rule
> - delivered sets kept after a connection closed
> - the replay-to-live handoff.
>
> A reconnecting client now refetches its open views.

- The relay publishes in `pos` order. The hub processes the events in that order. `pos` stays inside the server.
- **Reconnect (C, DEC-29.1).** After a reconnect, the client subscribes again and refetches every open view through the REST API. There is no event replay. The server keeps no state for a closed connection.
- **Duplicates.** An event is an idempotent invalidation. A duplicate causes at most one extra refetch. The client does not deduplicate by event ID. One event that affects several open views therefore refetches each of them. (added 2026-12-02, N-022)
- **Gaps.** The hub reads the missing range from the outbox before it continues in these conditions: (revised 2026-12-02, DEC-30)
  - A message's `prev_pos` differs from the last `pos` that the hub received.
  - The hub lost its `LISTEN` connection to PostgreSQL.

  PostgreSQL does not keep a notification for a listener that is not connected, so this step matters. This read is inside the server. It is not a client replay.
- Tests: 03-access-control AT-84 and AT-100–AT-111, revised there for the invalidation model. (revised 2026-12-02, N-013, DEC-29)

### 6.6 Client behaviour

- P (TanStack Query, section 3.3): An incoming event invalidates the affected TanStack Query entries. C (DEC-29.1, RT-02, DEC-31.4): The client refetches the open ones through REST. Cards and column counts change after the refetch (RT-02). Refetches are debounced per view (300 ms, section 5.3). (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- P: Packet 091 keeps an unchanged card as the same object after a refetch, so only changed cards repaint. The 300 ms window and the column refetch do not change. (added 2026-12-24, packet 091)
- P: Packet 095: a `task.left_board` frame can name a card that the board did not load. The board then reloads each column that has a next page. (added 2026-12-24, packet 095)
- C (RT-02, DEC-31.4): A card that the user drags does not move until the drop ends. Refetches that affect it are held until then (RT-02). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-31.4, the rank and sort design of section 5.3): `column.changed` makes the client refetch the loaded window of that column, also while a board Sort by is active. The client never places a card from an event (section 5.3). (revised 2026-12-02, R-005, R-022, R-023, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (RT-02, DEC-31.4): A task that no longer matches the board filter after a refetch leaves with a short notice (RT-02). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (RT-02, DEC-31.4, DEC-17): The board shows a connection indicator: Live, or Reconnecting with the time of the last update received (RT-02). This replaces KX-01's last-refresh time. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Open editors (RT-03).** C (RT-03, DEC-31.4): When another user changes a task that is open in an editor, the client refetches the task. The editor shows "Changed by <name>" and the new values from the refetched record. P (the event names of section 6.1): The event is `task.changed`. C (AC-29, the RT-03 exceptions, DEC-37.3): It keeps the user's unsaved text in fields that the user can still read. C (RT-03, CON-01): CON-01 still applies on save. C (AC-29, DEC-37.3): AC-29 takes priority. The client discards unsaved text that can show data that the user can no longer read. Sign-out or an account switch discards all of it (01-work-management, RT-03). (revised 2026-12-02, R-014) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. The first sentence said "On `task.changed` for an open task, the client refetches the task." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the markers "P (AC-29, the RT-03 exceptions)" and "P (AC-29)".
- **Purge on access loss (AC-29, 03-access-control).** C (AC-29, DEC-37.3): On `subscription.closed`, on `view.refetch`, on sign-out and on an account switch, the client applies AC-29. It drops queued refetches and held events, removes the affected cached queries (all cached data on sign-out or account switch) and reloads the open views. An open editor keeps only the user's own input that shows no data the user can no longer read. (added 2026-12-02, R-014) (revised 2026-12-02, N-003, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the bullet had no marker and was P under the rule of this document.
- **Browser state (C, DEC-29.5).** (added 2026-12-02, N-017, DEC-29)
  - URLs, history state and return state (KX-07) hold IDs only: record, team, user and option IDs, workflow states, field keys and sort direction. They never hold names, titles, search text or typed filter values. Search terms and date or number ranges stay in memory and are lost on reload.
  - On sign-out or account switch, the client clears history state, cached pages and stored query data before it renders anything. It replaces the current history entry with the signed-out page. Every tab clears browser storage and its in-memory caches.
  - A page restored from the browser's back-forward cache, or a resumed tab, shows no application content until the client confirms the current session. If the session ended or belongs to another user, the client clears everything first.
  - Authenticated responses use `Cache-Control: no-store` (section 10.2, OPS-04).
  - C (DEC-52.15): Back to board restores the loaded pages and the scroll position (DEC-47.17) from a session-bound memory store in the tab. The store holds the loaded counts, anchor card IDs and the scroll offset. The history state keeps only the content above. A reload loses the position. P (spec 065, DEC-52.16): The store lives in page memory only, never in browser storage. Its key is a random ID in the history state. P: Packet 079 builds the store in `web/src/boardPosition.ts`. The key is 20 random lower-case letters. It names no record and holds no number of the board (AC-29 rule 10). It holds at most 20 board visits. Sign-out, session expiry and an account switch clear it with the other caches (AC-29 rule 7). (added 2026-12-20, DEC-52.15) (revised 2026-12-24, packet 079) Superseded by packet 079: "P: The I3-04 packet confirms that this key fits AC-29 rule 10. Otherwise it asks for a DEC (PR open item 10)."
  - P: Packet 073 orders the sign-out. `requestJson()` holds every API answer while `clearBrowserState()` runs. `endSession()` commits the signed-out view only after this purge ends. Packet 085 makes a live close with code 4001 report the session end before the live client halts. (added 2026-12-24, packets 073 and 085)
  - P: Packet 086 adds the field purge `web/src/fieldPurge.ts`. It tells every tab through the `BroadcastChannel` `pm-purge-fields`. (added 2026-12-24, packet 086)
- P (the event and topic names of section 6.1): `notifications.changed` on the `user:{id}` topic makes the client refetch the unread count. C (RT-04, DEC-31.4): When the connection is down, the client polls at most every 60 seconds, without the activity marker (RT-04). (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. C (DEC-45.7): The interval is 60 seconds. Each poll refreshes the count and, when the inbox is open, its first page. Build-plan condition 1 of DEC-45 applies to the inbox refresh (07-decision-register). (revised 2026-12-08, DEC-45)
- C (RT-06, DEC-28.7, DEC-31.4): Dashboards and reports do not update live (RT-06). They refresh on load and on Refresh. There is no "new changes available" hint (RP-08 withdrawn). (revised 2026-12-02, R-016, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-28.7, RP-08 withdrawn)" followed the last sentence only.
- C (RT-07, DEC-18, DEC-31.4): Presence ("who is viewing") is not in the first release (RT-07). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

### 6.7 Latency and scale

- Budget for RT-01 (about 1 second): commit, NOTIFY wake-up, relay read and `NOTIFY` to the hub (target p95 under 100 ms, ADR-0008 validation), hub access check and send, and the client's REST refetch. (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30)
- C (the live-update metric, DEC-37.3): The pass criterion is the single live-update metric in 04-non-functional-and-operations. It measures the time from the saved acknowledgement in one browser to the change shown in another browser, at p95. Commit-to-send and relay lag are recorded only as component timings (section 13). (revised 2026-12-02, R-041) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the bullet had no marker and was P under the rule of this document.
- One API process serves all WebSocket connections in the first release (C, DEC-28.6, section 12.1). It can hold hundreds of connections. C (DEC-30.2): If there is a second replica, it also listens on PostgreSQL. PostgreSQL `LISTEN/NOTIFY` is then the shared fan-out (C, DEC-30.2). C (DEC-29.1): A reconnect to another replica needs no server state, because the client refetches its views. (revised 2026-12-02, R-043, DEC-28) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.

### 6.8 Limits and degraded mode

(added 2026-12-02, R-038, R-040)

All numbers are P, except the 300 ms refetch debounce. Section 5.3 decides it (C, DEC-31.4). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "All numbers are P." The live workload test (06-delivery-and-acceptance) confirms them, including slow clients, oversized messages, repeated reconnects and a reconnect burst. (revised 2026-12-02, DEC-29)

| Limit | Value (P) | When exceeded |
|---|---|---|
| Connections per session | 10 | The oldest connection of the session closes |
| Connections per API process | 1,000 | The upgrade is refused with `503` and `Retry-After` |
| Subscriptions per connection | 50 | The subscribe request is refused |
| Incoming message size | 16 KiB | The connection closes |
| Incoming message rate | 20 per second per connection | The connection closes |
| Outbound queue | 500 frames or 1 MiB per connection | The connection closes as a slow client. The client reconnects and reloads its views |
| Refetch after events | C (DEC-31.4, section 5.3): debounced per view, 300 ms | — (revised 2026-12-02, DEC-29: resume requests removed) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the value was P under "Value (P)" |
| Client reconnect | Exponential backoff with jitter, 1 to 30 seconds. P (spec 053): full jitter. Before attempt n, counted from 0, the client waits a random time from 1 second to the lower of 30 seconds and 5 seconds x 2^n. The first window is 1 to 5 seconds. The reconnect when the page becomes visible or the browser comes online waits no delay (spec 025) (revised 2026-12-16, packet 053) | — |
| Database connections per API process | 34: the request pool 15 (5 and overflow 10), the live connection pool 15, the live check pool 3 and the `LISTEN` connection 1. The live check pool serves the access check of section 6.4 and the session reconciliation. The live connection pool serves the checks of each live connection: the deadline timer at each idle deadline, the subscribe check and the hand-off. The handshake admission read gives the first deadline, so the timer reads nothing when a connection opens. The connection closes at the absolute deadline without a read (DEC-49). (revised 2026-12-17, DEC-49) Superseded by DEC-49: "the deadline timer at each deadline". Requests cannot take the connections of the live pools (added 2026-12-16, packets 053 and 055) | A live check that waits past its bound fails closed (section 6.4). A request waits for the request pool. OI-13 must allow the connections |

Degraded mode:

(revised 2026-12-02, DEC-30)

- `/readyz` checks PostgreSQL only (section 13).
- Live events use PostgreSQL `LISTEN/NOTIFY` (C, DEC-30.2). C (DEC-30.2): There is no separate message service, so live events need no separate degraded mode. P (AC-27, the 5-second value): If the hub cannot read PostgreSQL, the closure rule of section 6.4 applies. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the rule of this document.
- Job creation and export admission do not depend on the live consumer (section 6.2).

> Superseded by DEC-30 (v0.7): "A Redis outage never takes the API out of service." When the hub lost Redis, it sent `live.degraded` and the client showed that live updates were paused. When Redis returned, the hub read the missed range from the outbox and sent `live.restored`. Job creation and export admission did not depend on Redis.

---

## 7. Background work

**Procrastinate** workers run the durable jobs and the periodic tasks, with jobs stored in PostgreSQL (ADR-0008). P (spec 065, DEC-52.16): The API process runs the outbox, notification and session purges (section 5.5). (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "**Procrastinate** workers run all background work, with jobs stored in PostgreSQL (ADR-0008)." Procrastinate implements the durable-job parts of JOB-01–JOB-04:

- Jobs are rows in the main database.
- Workers claim them with `FOR UPDATE SKIP LOCKED`.
- There is no broker.
- Retries are bounded.
- Stalled jobs are detected.

Procrastinate is the only component that retries a job (section 7.3). The application adds the attempt fencing, the disclosure revision and the file store in PostgreSQL. (revised 2026-12-02, R-019) (revised 2026-12-02, DEC-29)

### 7.1 How jobs are created

- Request handlers never enqueue jobs directly. They write data and an `outbox` row in one transaction.
- The relay's jobs consumer creates the job from the event in the same transaction that advances its cursor (section 6.2). A unique `(event_id, job_kind)` record prevents a second job for the same event. A job is therefore never created for a rolled-back change, never lost for a committed one and never created twice. (revised 2026-12-02, R-017)
- This also applies to jobs that users start, such as exports. The export request writes `export_job` and its outbox event in one transaction.
- Jobs must still be idempotent, because Procrastinate can start a job again after a stalled worker. Each job does a check of the state before it acts, for example `WHERE state = 'queued'`. (revised 2026-12-02, R-017)

C (NT-02, DEC-03): Notifications are not jobs. They are written in the same transaction as the business event (01-work-management, NT-02). P: They are delivered live through the outbox. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Notifications are not jobs. They are written in the same transaction as the business event (01-work-management, NT-02) and delivered live through the outbox."

### 7.2 Jobs and queues

| Job | Trigger | Queue |
|---|---|---|
| PDF and CSV exports (JOB-01–JOB-05) | User request | C (JOB-01, DEC-08): `exports` (export worker only, one at a time) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Custom field option removal and safe type conversion (CF-10). P (spec 065, DEC-52.16): the first job of the worker. The job is `apply_field_change`. A `field_change` row (section 5.1) admits and fences it. Each row has at most 3 runs, counted in `runs` across all job IDs. Only the run that passes the fencing check and commits the field change marks the row `done`. This also applies to the third run. An obsolete run can complete its Procrastinate job without the field change. A periodic check reads only unfinished rows, that is rows in `dispatched` or `running` whose job ended or is missing. For such a row, a job that ended as `succeeded` or `failed` counts one run. Below the budget, the check replaces the job. At the budget, the row becomes `failed`. A `cancelled`, `aborted` or missing job ends the row `failed` (added 2026-12-20, DEC-52) | Definition change | `default` |
| Export file expiry: `DELETE` of `export_file` rows older than 60 minutes (JOB-03, section 7.5) | C (DEC-29.2, JOB-03): Every 5 minutes and at start-up | C (DEC-29.2, JOB-03): `default` (revised 2026-12-02, R-018) (revised 2026-12-02, DEC-29: the `export-files` queue is removed) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Display-ID high-water mark to the off-host security log (OPS-03, section 12.5) | C (DEC-29.6): Hourly | P: `default` (added 2026-12-02, R-033, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Stalled-job retry (Procrastinate, the only retry owner, section 7.3) | Every minute | `default` (added 2026-12-02, R-019) |
| Periodic check of running exports: recover each `running` export whose Procrastinate job is not `doing` (DEC-34.1, section 7.3) | P: a fixed period, to set | P: `default` (added 2026-12-05, DEC-34) |
| Start-up catch-up of the worker: overdue periodic tasks of the `default` queue (R-040). P (spec 065, DEC-52.16): The API process runs the catch-up of the outbox, notification and session purges at its own start-up (DEC-45.17, section 5.5) | Worker start | `default` (added 2026-12-02, R-040) (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "Start-up catch-up: overdue outbox and session purges (R-040)" |
| Outbox purge, expired session purge. C (DEC-45.10, DEC-45.17): The API process deletes outbox rows older than 24 hours. P (spec 025, section c): When the ADR-0008 jobs consumer exists, the purge also keeps the rows after its persisted cursor. | Hourly | C (DEC-45.17): the API process, until the worker exists. P (spec 065, DEC-52.16): They stay in the API process after the worker exists (section 5.5). They use no queue (revised 2026-12-02, N-009, DEC-29) (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "Outbox purge (24 hours, rows that both relay consumers passed), expired session purge" and "`default`" |
| Procrastinate job-table clean-up. P (spec 065, DEC-52.16): It keeps every job row that an active `field_change` names (section 5.5) | Nightly | `default` (revised 2026-12-02, R-043: activity partition creation deferred) (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "Notification retention purge, Procrastinate job-table clean-up" |
| Notification retention purge (90 days, NT-03, section 5.5) | C (DEC-45.17): At start-up and every hour | C (DEC-45.17): the API process, until the worker exists. P (spec 065, DEC-52.16): It stays in the API process after the worker exists. It uses no queue (added 2026-12-20, DEC-52.16) |
| Rank repair: rewrite long manual-order keys per board column, only if the benchmark shows the job is needed (DEC-23, section 5.3) | C (DEC-31.4, section 5.3): Nightly | P: `default` (revised 2026-12-02, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Okta user-status check (OPS-02 automation option, not adopted by DEC-31.3, OI-04 closed) | Not scheduled | — (revised 2026-12-04, DEC-31) Superseded by DEC-31: "not approved, OI-04", "Hourly, only if approved" and "`default`" |

Removed from v0.2: due-date reminders, recurring items, automations, attachment processing, Monday.com and ClickUp import, email digests and Excel export. Fractional-index rebalancing was removed in v0.3 and is reinstated in v0.4 for manual card order (DEC-23). In v0.5 it is limited to measured long-key repair (R-025). Procrastinate schedules a missed period only within a bounded delay, so the workers run overdue clean-up once at start-up (R-040).

### 7.3 JOB-01

**JOB-01  C / P.** C (DEC-08, selected by DEC-31.1): Generate PDFs asynchronously. The API request validates filters and scope, creates a durable PostgreSQL job and returns the job status promptly. P (DEC-08, DEC-31.2, the proposed queue library): Procrastinate provides the durable job. C (DEC-08): A separate Compose worker service uses the same versioned application image, serves only the `exports` queue and starts with one render at a time. PostgreSQL stores actor, report/mode/filters, state, attempts, lease/expiry and safe error information in `export_job`. Use short lease transactions and recover expired leases after crashes. The render never holds a database lock or transaction open. Duplicate attempts must not publish obsolete or duplicate results. No additional broker is used. (revised 2026-12-02, DEC-15) (revised 2026-12-02, DEC-30) Superseded by DEC-30: "Redis is not used for jobs." DEC-30.2 drops Redis. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the last sentence said "No additional broker is proposed."

Implementation (P):

- **One retry owner.** Procrastinate is the only component that retries an export. Its worker heartbeat is the lease required by JOB-01. A running attempt keeps the lease for as long as its worker process sends heartbeats, however slow the render is. When the heartbeat stops for a configured time (P: 60 seconds), the stalled-job retry (section 7.2) retries the job within the JOB-02 attempt budget. The application has no second lease and no expiry check. (revised 2026-12-02, R-019)
- **Budget check in the stalled-job retry (P).** The stalled-job retry checks the JOB-02 attempt budget itself. At the budget, it fails the Procrastinate job and marks `export_job` failed. Reason: Procrastinate's stalled-job functions do not apply the retry strategy. Without the check, a worker that dies on every attempt retries forever (ADR-0008 spike, section 3.1, item 2). (added 2026-12-05, DEC-34)
- **Periodic check of running exports.** C (DEC-34.1): A periodic check finds each `running` export whose Procrastinate job is not `doing`. It recovers that export. No export stays `running` without a live job. P: the check runs on the `default` queue. P: The reason is a gap in the stalled-job retry. An obsolete attempt can return normally and complete the shared Procrastinate job while the newer attempt still renders. If the newer attempt then dies, the stalled-job retry does not see the job, because it selects only `doing` jobs (ADR-0008 spike, validation 8). P: the recovery action is a re-queue within the JOB-02 attempt budget, and a terminal failure at the budget. P: the period of the check and the detection query, for example how the query treats a job that waits for a retry (`todo`). P: How the check treats an export whose newer attempt still renders (a concurrent attempt) is part of the detection query and the recovery action. Both stay P. P: operator dashboards read `export_job` for the export state, not the Procrastinate job state (section 13). (added 2026-12-05, DEC-34)
- An attempt starts with one short transaction: `UPDATE export_job SET state = 'running', attempt = :attempt WHERE id = :id AND state IN ('queued', 'running') AND attempt < :attempt`. `:attempt` is the Procrastinate attempt number. The claim is monotonic: a late claim by an older attempt changes nothing, and that attempt stops. Failure updates use the same attempt check. (revised 2026-12-02, N-008)
- **Temporary files.** An attempt writes its staging and output files only in the export worker's private temporary directory, a `tmpfs` (section 7.5). The worker runs one attempt at a time. It empties the directory at the start of each attempt and deletes the attempt's files when the attempt ends. A container restart also clears it. (added 2026-12-02, R-019) (revised 2026-12-02, N-007, DEC-29)
- **Publication (C, DEC-29.2).** Publication is one transaction. It runs the JOB-04 checks (section 7.5), inserts the `export_file` row, and marks the job done with a compare-and-set. The compare-and-set marks the job completed only if the job ID and the attempt number match and the job is still running. P (DEC-37.5): The statement is `UPDATE export_job SET state = 'completed', published_at = now() WHERE id = :id AND attempt = :attempt AND state = 'running'`. C (DEC-29.2): If the update changes no row, the transaction rolls back, so no file is stored. A slow attempt that Procrastinate replaced fails the compare-and-set, because `attempt` changed. A later attempt or a cancelled job therefore never receives an obsolete file. There is no rename step and no orphan file. (revised 2026-12-02, R-006, R-019) (revised 2026-12-02, N-007, N-008, DEC-29) (revised 2026-12-06, DEC-37) Superseded by DEC-37: "It runs the JOB-04 checks (section 7.5), inserts the `export_file` row, and marks the job done with a compare-and-set: `UPDATE export_job SET state = 'completed', published_at = now() WHERE id = :id AND attempt = :attempt AND state = 'running'`."
- Job status is available at `GET /api/v1/exports/{id}` (a `background` endpoint) and as a live event on the user's topic.

### 7.4 JOB-02

**JOB-02  C.** C (DEC-08, selected by DEC-31.1): Allow at most one queued/running export per user and 20 queued jobs overall. Explicitly configure render wall-time, memory/CPU, input/page/output-size and temporary-disk limits after a representative benchmark. Use three milestones (06-delivery-and-acceptance, 07-decision-register DEC-08). Before Increment 2 (GATE-I2), show that the export design is feasible. Before Increment 6 starts, approve the numeric resource budgets. Before release, approve the supported maximum for every report/mode from the Increment 6 tests (02-reporting EX-02, DEC-28.2), and prove full-volume, crash/restart and saturation behaviour. Export all matching authorised records or return a clear limit/failure response. Never label a truncated result complete. Queue/status polling does not renew session activity. Approve a bounded maximum attempt count and retry backoff. Validation, permission and disclosure-revision failures are terminal. Retryable infrastructure failures stop at the attempt budget and become a visible failed job. A repeatedly crashing render cannot monopolise the worker indefinitely. (revised 2026-12-02, R-011, R-055, DEC-28) (revised 2026-12-02, N-019) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the first sentence began "Propose at most one".

Implementation (P): a partial unique index on `export_job (user_id) WHERE state IN ('queued', 'running')` enforces one export per user. The overall limit of 20 is checked in the request transaction under an advisory lock. The Procrastinate retry strategy sets the attempt budget and exponential backoff. The numbers need approval (DEC-08). Terminal failures raise an exception type that the retry strategy does not retry.

Supported maximum (C, DEC-28.2. Detail P): P: the request transaction counts the matching authorised records through the POL-01 selectors. C (DEC-28.2, JOB-02): A request above the EX-02 maximum for that report and mode is refused at once with a clear message that suggests narrower filters. No job is created. P: The snapshot checks the count again. If it now exceeds the maximum, the job fails terminally with the same message. C (DEC-28.2): A partial file is never produced. P (EX-02): the maximum values. The Increment 6 load tests record them. C (EX-02, DEC-37.3): the report, mode and maximum in the message. (added 2026-12-02, R-011, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the paragraph had one marker for all sentences, "(C, DEC-28.2. Detail P)". (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P (EX-02, a scope-note ID of DEC-31.4): the maximum values, and the report, mode and maximum in the message."

### 7.5 JOB-03 and JOB-04

**JOB-03  C.** C (DEC-08, selected by DEC-31.1): Use the same job path for CSV initially. Take a short consistent authorised data snapshot with its disclosure revision, then render outside the transaction. Retain completed files privately for 60 minutes from publication. Serve them only through authenticated downloads by the requesting user only, subject to current authorisation. No public/static file URLs, permanent report history or ordinary backup of generated files. Remove expired/failed files and monitor cleanup/disk failures. Retain only safe job metadata under the approved audit policy. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Implementation (P):

- The snapshot is a `REPEATABLE READ, READ ONLY` transaction through the POL-01 selectors. It reads the disclosure revision in the same transaction.
- **Bounded snapshot (P).** The snapshot transaction has a `statement_timeout` and an overall time limit (P: 60 seconds each, set from the JOB-02 benchmark). It streams rows with a server-side cursor, in batches of 1,000, into a staging file (JSON Lines) in the export worker's temporary directory (section 7.3). Memory holds one batch. The staging file has a byte limit derived from the EX-02 maximum. If the snapshot exceeds a limit, the attempt fails terminally with the EX-02 message. On cancellation or failure, the attempt's files are deleted. The snapshot is read-only, so it receives no transaction ID and cannot delay live events (section 6.2). Its time limit also bounds how long it holds back vacuum. Snapshot time is measured separately from render time (section 13). (added 2026-12-02, R-020) (revised 2026-12-02, DEC-29)
- **File store (C, DEC-29.2).** Published files are stored in PostgreSQL, in the `export_file` table (section 5.1). There is no export volume. C (JOB-03, DEC-08): Physical backups and WAL hold no file data. P: The table is `UNLOGGED` for this purpose. P (roles, open item OI-12, DEC-31.5): the migration (owner) role creates the table, so that role needs permission to create `UNLOGGED` tables on the central instance. The runtime role gets only the data permissions that it needs on the table. (revised 2026-12-02, DEC-31) Logical backups exclude its data. P: A default `pg_dump` includes the data of unlogged tables. Logical backups of the central database service therefore need `--no-unlogged-table-data`, or must exclude the `export_file` data. The backup options of OI-11 stay open (DEC-37.13, ADR-0008 spike, follow-up 4). (added 2026-12-06, packet 010) The output-size limit of JOB-02 bounds each row. Database size grows only by the active exports (60-minute retention). PostgreSQL empties an unlogged table after a crash. A download of a completed job whose file is gone is refused, and the user is invited to regenerate. (revised 2026-12-02, R-018) (revised 2026-12-02, N-007, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "The table is `UNLOGGED`, so physical backups and WAL hold no file data." was under the C marker of the File store bullet. DEC-29.2 does not select an unlogged table.
- Downloads use `GET /api/v1/exports/{id}/file` with `Content-Disposition: attachment` and `Cache-Control: no-store`. The API reads the file from `export_file`. (revised 2026-12-02, DEC-29)
- **Expiry (C, DEC-29.2).** Expiry is a `DELETE` of `export_file` rows older than 60 minutes. A periodic job on the `default` queue runs it every 5 minutes and at start-up (section 7.2). Denial at expiry does not depend on deletion: the download endpoint refuses a file more than 60 minutes after publication. Table size and expiry failures are monitored (section 13). (added 2026-12-02, R-018) (revised 2026-12-02, N-007, DEC-29)
- CSV content rules are in 02-reporting (RP-02, RCF-03). The CSV formatter applies the formula-escaping policy RP-09 to every text-bearing column. (revised 2026-12-02, R-034)

**JOB-04  C / P.** C (DEC-08, selected by DEC-31.1): For this deployment, use one organisation-wide disclosure revision. Increment it in the same transaction as changes to: (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."

- grants (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- project ownership (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- membership (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- C (DEC-33): team retirement (03-access-control, AC-25 rule 20) (added 2026-12-04, DEC-33)
- roles (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- suspension (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- visibility (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- task scope (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- published-text correction/withdrawal/restoration (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- custom field "Contributors only" flag changes, retirement or restoration (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- custom field promotion (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the marker "JOB-04  P."
- the archive or restore of a project or task. C (D-06, DEC-37.3): including the effect of a parent project's archive on its tasks (03-access-control, AC-25 rule 20). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06, a scope-note ID of DEC-31.4)".

The authoritative list of triggers is 03-access-control AC-25. Capture the revision when the request is accepted and with report data. Recheck requesting actor state, role, current scope and revision before publication and on each download. Refuse obsolete results and invite regeneration. This deliberately invalidates more files than necessary. Maintain a complete mutation list and do tests on it, including bulk/administrator paths. An already-started authorised response or downloaded copy cannot be recalled. (revised 2026-12-02, DEC-16, R-006) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P", and the first sentence said "For this deployment, propose one organisation-wide disclosure revision."

Implementation (P): one service-layer function, `policy.bump_disclosure(tx)`, increments the counter, writes an `access.changed` outbox event and issues `NOTIFY disclosure_changed` (section 6.4). A test enumerates every mutation in the list, including bulk, administrator and parent-effect paths, and makes sure that it calls the function. (revised 2026-12-02, R-003, R-006)

P: Packet 036 builds the responsible-team part of the "task scope" trigger. `update_task()` in `modules/tasks/edit.py` calls `bump_disclosure_revision()` in `policy/write.py` when the team changes (section 4.5, Write helper). C (DEC-42.2): A separate packet builds the project-link change (AC-15). C (AC-25 rule 20, DEC-37.3): A project-link change increments the disclosure revision in its transaction. P: That packet builds the project-link part of the trigger. Spec 036 records an audit of every write in the AC-25 rule 20 list. At packet 036, no test enumerated every mutation of the list. (added 2026-12-09, packet 036)

C (DEC-46.6): Every operator write that changes access is an access change under AC-25 rule 20. This covers the administrator bootstrap (`admin-bootstrap`), the development seed (`dev-seed`) and its fixtures. Packet 038 (PR #68) builds the change. P: `admin-bootstrap` and `dev-seed` take `disclosure_revision` `FOR UPDATE` as the first statement of their transaction. They increment it only when they change access. Before packet 038, these operator writes did not increment the disclosure revision (spec 036, "AC-25 rule 20 audit"). (added 2026-12-09, DEC-46)

The revision is checked at four points (added 2026-12-02, R-006):

| Point | Check | Outcome when the revision changed |
|---|---|---|
| Request | The request revision is stored on `export_job` | — |
| Snapshot | The snapshot revision must equal the request revision | A queued job fails terminally as obsolete. The user is invited to regenerate |
| Publication | In one transaction, in the lock order of section 4.5:<br>(1) `SELECT value FROM disclosure_revision FOR SHARE`.<br>(2) The revision must equal the snapshot revision.<br>(3) The actor must still be enabled with a role that allows the report.<br>(4) Then the file insert and the compare-and-set of section 7.3. | A running job fails terminally as obsolete. A concurrent access change is ordered before or after publication (AC-28) (revised 2026-12-02, N-002, DEC-29) |
| Download | The current revision must equal the snapshot revision. The actor must have authorisation | The download is refused. The user is invited to regenerate |

### 7.6 JOB-05

**JOB-05  C / P.** C (DEC-08, selected by DEC-31.1): Select a maintained, pinned and security-patched WeasyPrint release. Render trusted application templates with all user text escaped. No user HTML/CSS/SVG or file attachments. Permit only fixed packaged fonts/images/styles through the selected release's supported fetcher API. Deny all other network/filesystem URLs, redirects, path traversal and symlink escape. Never use a general fetcher as a fallback. Limit the render subprocess's privileges, filesystem, runtime and memory. A container alone is not a network-fetch prohibition. Do tests with malicious references and long text. P (DEC-08, DEC-31.2): the renderer library WeasyPrint. DEC-31.1 adopts the provider-independent rule, not the proposed library. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Implementation (P): Jinja2 templates with autoescape. The field type registry formats custom field values, and the values are escaped (section 5.2). The render boundary is separate from the database-connected worker: (revised 2026-12-02, R-015)

- **Separate render container.** C (DEC-34.2): The renderer runs in a separate render container, not in the export-worker container. The render container has `network_mode: none` and no secrets. It receives its input over a pipe or socket. P: the image of the render container, the transport details and the limits (section 12.1). Security review verifies the restrictions as deployed. The reason is the ADR-0008 spike, validation 10: the deployed runtime (Docker default profiles) does not allow the namespace sandbox. (added 2026-12-05, DEC-34)
- **New process.** The renderer runs as its own process in the render container, never as a fork of the export worker. The renderer inherits no database connection, file descriptor or worker memory. (revised 2026-12-05, DEC-34) Superseded by DEC-34: "The export worker starts the renderer as a new process (`subprocess` with `close_fds=True`), never with a fork of the worker."
- **No access through `/proc` (P).** Before the export worker starts a child process, it sets `PR_SET_DUMPABLE` to 0, or the child runs as another user. Otherwise a child of the same user reads the worker's environment and file descriptors through `/proc` (ADR-0008 spike, validation 10). (added 2026-12-05, DEC-34)
- **No credentials.** The renderer starts with an empty environment plus a fixed allowlist (locale and paths). It receives no database URL, password, session key or Okta secret.
- **No network and a minimal file system.** C (DEC-34.2): The render container has `network_mode: none`, so the renderer has no route to PostgreSQL or anywhere else. No secret is in the render container. P: The render container shows only the read-only application code, templates, fonts and images. A private `tmpfs` is its only writable path. The WeasyPrint fetcher allowlist stays as a second control. (revised 2026-12-05, DEC-34) Superseded by DEC-34: "The renderer runs in a sandbox with its own network namespace and no interfaces, so it has no route to PostgreSQL or anywhere else (for example bubblewrap with `--unshare-net`). The sandbox shows only the read-only application code, templates, fonts and images, and the attempt's temporary directory as the only writable path. (revised 2026-12-02, DEC-29) Secret files are not visible."
- **Input over a pipe.** C (DEC-34.2): The renderer receives its input over a pipe or socket. P: The worker sends the authorised, escaped dataset from the staging file (section 7.5) on the renderer's standard input. The renderer writes the PDF to its standard output, and the worker writes it to the temporary directory before publication. (revised 2026-12-05, DEC-34) Superseded by DEC-34: the bullet had no marker and was P under the rule of this document.
- **Render without blocking (P).** An export attempt awaits the render without blocking the event loop, for example with `asyncio.create_subprocess_exec()`. A blocking call stops the worker heartbeat, and Procrastinate then retries a healthy attempt (ADR-0008 spike, section 3.1, item 3). (added 2026-12-05, DEC-34)
- **Limits and termination.** `setrlimit` limits CPU time, address space, open files and processes, and a wall-clock timeout applies. The render container also has CPU, memory and process limits in Compose (P, section 12.1). On timeout or failure, the renderer's whole process group stops. The transport details decide which component stops it (P, DEC-34.2). (revised 2026-12-05, DEC-34) Superseded by DEC-34: "On timeout or failure, the worker kills the renderer's whole process group."
- **Fallback.** Superseded by DEC-34: "Docker's default seccomp profile can block new namespaces. If the deployed runtime does not allow the sandbox, a separate render container is used. It has `network_mode: none` and no secrets, and it receives input over a pipe or socket. The ADR-0008 validation spike decides this (section 17, question 10). Security review verifies the restrictions as deployed." The spike showed that the deployed runtime does not allow the sandbox. DEC-34.2 makes the separate render container the design (first bullet of this list). (revised 2026-12-05, DEC-34)

The export-worker container runs as a non-root user with a read-only root file system. A private `tmpfs` is its only writable path, and it has no outbound network route except to the central PostgreSQL instance. (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-31)

---

## 8. Search

Search behaviour is 01-work-management FND-01. PostgreSQL is enough at this scale:

- C (FND-01, DEC-03, DEC-26, DEC-27(7)): Display-ID matching obeys the lookup rules in FND-01 (01-work-management): prefixed and unprefixed terms, record-type scope and ordering (DEC-26, DEC-27(7), section 5.4). The API identifies records by their canonical UUID, never by display number. P: Title and name matching uses `pg_trgm` GIN indexes. (revised 2026-12-02, R-049) The central instance must provide the `pg_trgm` extension (open item OI-12, DEC-31.5). (added 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (FND-01, CF-13, DEC-03, DEC-31.4): No search of comments, retained revisions, withdrawn text or custom field text (FND-01, CF-13). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (POL-01, FND-01, DEC-07, DEC-03): Results come from the POL-01 selectors. Authorisation applies before matching, suggestions, totals and pagination. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-46.3): Name and title matching is "contains", case-insensitive, as in the board text filter (KX-03). It is not "starts with". (added 2026-12-09, DEC-46)
- C (DEC-46.1): Indexed text matching waits until OI-12 confirms that the central instance provides `pg_trgm`. Until then, name, title and bare-number text matching can use a sequential scan of the authorised rows. Display-ID lookups stay indexed. A later packet adds the indexed text matching after the OI-12 answer. Packet 033 measures search in the approved interactive performance workload. (added 2026-12-09, DEC-46)
- C (DEC-46.2): A term in the canonical UUID form (8-4-4-4-12 hexadecimal digits, any case) is no search term. It matches nothing, also when a name or title contains that text. (added 2026-12-09, DEC-46)
- C (DEC-46.4): Increment 4 builds the FND-01 archive switch with the archive writes. Increment 2 search returns unarchived records only (D-06). (added 2026-12-09, DEC-46)
- C (DEC-62.5): The archive switch of search and My tasks has two values: Unarchived only (the default) and Include archived. Archived only stays in the archived views. P (spec 147, DEC-62.18): Increment 4 adds `archive_scope` to `GET /api/v1/search` and `GET /api/v1/my-tasks`, with the values `unarchived_only` and `include_archived`. The cursor context of each route includes the scope. Search gets no risk/issue branch (FND-01, AT-137). (added 2026-12-29, DEC-62)
- P (packet 037): `GET /api/v1/search` (section 10.2) in `modules/search/` implements these rules. `terms.py` parses the term. A `T-` or `P-` term with digits, and a number alone, match display IDs through number ranges. The unique indexes `task_display_number_key` and `project_display_number_key` serve these ranges. A `T-` or `P-` term alone has no number predicate. It lists every authorised row of that type, so its plan scans those rows. Each record type has up to two branches, joined by `UNION ALL`: a display-ID branch and a text branch. The text branch leaves out the rows of the display-ID branch. So each record appears once, in its first group. `%`, `_`, `/` and `\` in a term match literally. Packet 037 adds no migration and no extension. (added 2026-12-09, packet 037)
- A command palette (⌘K / Ctrl+K) offers search and navigation. P (packet 037): The command palette is not built. Packet 037 adds a search form in the app header and a results page at `/search`. (added 2026-12-09, packet 037)

A separate search engine is not needed.

---

## 9. Frontend architecture

### 9.1 Structure

```
web/src/
  app/              # router, providers, layout shell
  api/              # generated client + TanStack Query hooks
  live/             # WebSocket client, event → query invalidation and refetch, refetch after reconnect
  session/          # interaction marker, activity classes, sign-in/out
  features/
    projects/       # project list, overview, owner and grants, RAG rating, progress updates
    boards/         # project board and team board (four fixed columns), manual order, Sort by
    tasks/          # task detail, comments, activity
    risks-issues/
    custom-fields/  # one folder per field type: card display, editor, filter
    my-tasks/
    inbox/          # in-app notifications
    search/         # command palette
    dashboards/
    reports/        # report tables, export requests and downloads
    admin/          # users, roles, teams, memberships, organisation fields, audit
  components/ui/    # shadcn/ui components (owned and themed)
  lib/              # date utilities, formatting
  styles/           # Tailwind theme tokens
```

C (DEC-15): The administration area replaces the Django admin site that DEC-15 gives up. P: The area is the `admin/` folder. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. It said "The `admin/` area replaces the Django admin site that DEC-15 gives up."

P: The demo screens of packet 013 are flat files in `web/src`, for example `App.tsx`, `Board.tsx`, `api.ts`, `route.ts` and `styles.css`. They do not use the `app/`, `api/` and `styles/` folders of the structure above yet. (added 2026-12-06, packet 013)

P: Packet 024 adds the board filter bar and the My tasks page as flat files too, for example `BoardFilterBar.tsx`, `boardFilters.ts`, `useFilterOptions.ts`, `MyTasks.tsx`, `useMyTasks.ts` and `myTasksApi.ts`. (added 2026-12-08, packet 024)

P: Packet 037 adds the search form and the search results page as flat files too: `SearchForm.tsx`, `Search.tsx`, `searchApi.ts` and `useSearch.ts`. `route.ts` adds the route `/search`. The search term stays in page memory. C (DEC-29.5): The search term is never in the page address or the history state. C (AC-29 rule 7, DEC-29.5, DEC-37.3): A sign-out, an account switch and a session expiry drop the search term and the results. P: A change of the role also drops them. (added 2026-12-09, packet 037)

P: Packet 076 adds the team board screens as flat files too. `TeamBoardList.tsx` lists the team boards. `route.ts` adds the routes `/teams` and `/teams/{id}`. One board screen serves the project board and the team board. Packet 079 adds `boardPosition.ts`, the position store of section 6.6. (added 2026-12-24, packets 076 and 079)

P: Packet 082 adds the discussion of the task page as flat files: `TaskDiscussion.tsx`, `DiscussionComment.tsx`, `CommentForm.tsx`, `useDiscussion.ts` and `commentsApi.ts`. Packet 091 adds `BoardCard.tsx`. (added 2026-12-24, packets 082 and 091)

P: Packet 096 adds the select mode and the bulk dialog on both boards, the retirement checklist and the inactive-owner list. It adds the shadcn/ui components `components/ui/checkbox.tsx` and `components/ui/dialog.tsx`. Packet 099 adds the field administration as flat files, for example `AdminFields.tsx`, `ProjectFields.tsx`, `FieldManager.tsx` and `fieldsApi.ts`. `route.ts` adds the route `/admin/fields`. (added 2026-12-24, packets 096 and 099)

### 9.2 What makes it feel fast

- **Optimistic edits.** P (TanStack Query, section 3.3): Moves and saves update the TanStack Query cache at once. C (KX-08, DEC-03): On failure the client restores the server state and announces the reason (01-work-management, KX-08). C (DEC-31.4, section 5.3): A reorder moves the card visually. The client never computes a rank (section 5.3). (revised 2026-12-02, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Drag and drop with an equivalent control.** P (the dnd-kit library, section 3.3): dnd-kit for dragging. C (KX-08, KX-09, DEC-03): a Move to control usable by keyboard and simple tap (KX-08, 04-non-functional-and-operations accessibility). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker, and the text said "dnd-kit for dragging, and a Move to control usable by keyboard and simple tap".
- **Reorder without dragging (C, KX-10, KX-11, DEC-31.4).** The card menu offers Move up, Move down, Move to top and Move to bottom, usable by keyboard and simple tap (KX-10, WCAG 2.5.7). Drag-to-reorder within a column and these four actions are off while a board Sort by is active (KX-11). (revised 2026-12-02, R-024) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (KX-07, DEC-03): **Task detail** opens in a side panel on desktop and as a full page on narrow screens (KX-07). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Command palette** and keyboard shortcuts.
- **Live updates** without refresh (section 6).
- **Skeleton loaders** and route-level code splitting.
- C (KX-09, DEC-03, DEC-18): **Responsive layouts** with a column selector on phones (KX-09). No PWA (DEC-18). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- **Small animations** that respect `prefers-reduced-motion`.

### 9.3 Visual design system

- **Design tokens** (CSS variables through Tailwind v4 `@theme`) for colour, radius, spacing and elevation.
- **Option colour palette** of about 20 accessible colours for single-select and multi-select options (CF-04). Each colour has a tested foreground and background pair that meets WCAG AA contrast.
- **Distinct identity:** our own colours, typography, icons (Lucide) and illustration style.
- **Accessibility target:** C (DEC-11): WCAG 2.2 AA (04-non-functional-and-operations). P: Base UI primitives provide focus management and ARIA. shadcn/ui made Base UI its default in July 2026, and David chose it on 2026-12-18. Playwright runs axe checks. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. (revised 2026-12-18, packet 064) Superseded by packet 064: "P: Radix primitives provide focus management and ARIA."

### 9.4 Content Security Policy — CSP-01

**CSP-01  C.** C (DEC-07, selected by DEC-31.1): Enforce a tested Content Security Policy with same-origin packaged scripts, styles and assets. Deny objects, framing and inline or eval scripts. Serve the SPA as packaged static files. Load no runtime CDN scripts, fonts or styles. Render all user text as text. Do not use `dangerouslySetInnerHTML` or any other HTML injection for user content. Render URL custom field values as links only for `http` and `https` schemes, with `rel="noopener noreferrer"`. Prefer components that do not inject `<style>` elements. If one is needed, allow it by hash or nonce, never by `'unsafe-inline'`. Verify the actual Okta redirect, the drag library, the chart library and every interactive screen with the policy enforced. Do not weaken it just to silence component failures. (revised 2026-12-02, DEC-15) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

Proposed header (set by the proxy on `index.html` and by the API on its responses):

```
default-src 'none';
script-src 'self';
style-src 'self';
img-src 'self';
font-src 'self';
connect-src 'self' wss://<service-host>;
manifest-src 'self';
base-uri 'none';
form-action 'self';
frame-ancestors 'none';
object-src 'none';
```

Notes (P):

- The SPA HTMX settings of specification v1.11 CSP-01 no longer apply after DEC-15.
- `connect-src` names the WebSocket origin explicitly, because older browsers do not match `wss:` with `'self'`.
- React sets inline styles through the DOM style API, which CSP does not block. dnd-kit and Motion use this path.
- `form-action` must allow the sign-in and sign-out redirects to Okta if those start from form submissions. Verify this in staging.
- `require-trusted-types-for 'script'` is a candidate hardening step after the libraries are checked.
- Other headers: HSTS, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`. Hashed asset files are cached as immutable. `index.html` is not cached.
- C (DEC-39): CI runs the Playwright suite in the `E2E` workflow, on push to `main` and on manual start. It is not a required check. P: CI runs the suite with the policy enforced and fails on any violation report. (revised 2026-12-06, DEC-39) Superseded by DEC-39: the bullet had no marker and was P under the heading "Notes (P)". It said "CI runs the Playwright suite with the policy enforced and fails on any violation report."
- P: Packet 016 builds the CI job of the bullet above, the `E2E` workflow (section 15.2). The smoke test checks no CSP violation report. The job therefore does not fail on a violation report yet. (added 2026-12-06, packet 015) (revised 2026-12-07, packet 016) Superseded by packet 016: "The CI job of the bullet above is not built yet. Packet 015 runs Playwright locally only, and its tests check no CSP violation report (section 15.2)."

---

## 10. Backend structure and API

### 10.1 Structure

```
api/src/pm/
  main.py               # FastAPI app factory
  config.py             # pydantic-settings (environment-driven), production start-up checks
  db/                   # engine, session, base model, Alembic env
  auth/                 # Authlib OIDC, ID-01 profile lookup, sessions (SES-01), CSRF, admin bootstrap command
  policy/               # actor, selectors, action checks, field filtering, disclosure revision (POL-01–POL-03)
  modules/
    users/
    teams/
    projects/           # projects, grants, ownership, RAG rating, archive
    tasks/              # tasks, assignments, workflow moves (CON-01), manual order and ranks, board sort, bulk actions
    comments/
    progress_updates/
    risks_issues/
    custom_fields/      # definitions, field type registry, value validation
    notifications/
    search/
    activity/
    reporting/          # current-reporting layer for dashboards, reports and exports
    exports/            # export requests, file store and expiry, downloads, sandboxed render entry point (JOB-01–JOB-05)
  live/                 # WebSocket endpoint, subscriptions, entitlement check before send, limits, fan-out, live/v1 schema
  worker/               # Procrastinate app, jobs, periodic tasks, outbox relay
  common/               # errors, pagination, ids (UUIDv7), activity classes
```

Each module has `router.py` (HTTP), `schemas.py` (Pydantic), `models.py` (SQLAlchemy), `service.py` (business rules and policy calls) and `events.py` (outbox events it writes). Route handlers stay thin. Services are tested directly. The reporting module is the single current-reporting layer of 02-reporting.

P: Packet 012 adds the module `modules/boards/` for the project board read. It has no `models.py`. Its service reads the `project` and `task` tables through the policy selectors. The rank code is `modules/tasks/ranks.py`. `modules/activity/` writes task activity. (added 2026-12-06, packet 012) (revised 2026-12-07, packet 019) Superseded by packet 019: "`modules/activity/` writes task activity and has no route yet." P: Packet 019 adds the activity read route to `modules/activity/`. It also adds the module `modules/notifications/`, which writes the assignment notification rows and has no route. (added 2026-12-07, packet 019) P: Packet 024 adds `modules/boards/filters.py`. It holds the board filter conditions, the check of the filter references and the filter digest. Packet 024 also adds the module `modules/my_tasks/` for the My tasks routes. It has no `models.py`. (added 2026-12-08, packet 024)

P: Packet 075 adds `modules/boards/team_board.py` for the team board read. Packet 077 adds the module `modules/comments/` for the comment routes. (added 2026-12-24, packets 075 and 077)

P: Packet 084 adds the module `modules/fields/` for the definitions, and `modules/audit/` for the administrator audit route. The design above names this field module `custom_fields/`. Packet 087 adds the bulk actions to `modules/tasks/`. (added 2026-12-24, packets 084 and 087)

### 10.2 API-first internal API (C, DEC-19)

C: the web UI uses only the documented, versioned JSON API (OpenAPI). The service layer enforces all rules. There are no private UI-only endpoints for business operations.

Interpretation (P): DEC-19 means one documented service boundary, not JSON for every response. (added 2026-12-02, R-050)

- OpenAPI documents every HTTP endpoint under `/api/v1`, including binary downloads (`application/pdf`, `text/csv`) and their error responses.
- The `/auth` routes (section 4.1) are browser redirects for sign-in. OpenAPI lists them, but they are not business operations.
- A versioned live message schema, `live/v1`, documents the live protocol at `/api/v1/live`. It covers subscribe, event, control, error and limit messages. C (DEC-29.1): Events hold only identifiers and a coarse change type (section 6.1). P: Thus the schema is small. The schema is generated as JSON Schema from the Pydantic message models and stored next to the OpenAPI schema. CI checks it for breaking changes, as for OpenAPI. The access and limit rules are in section 6 and AC-27. (revised 2026-12-02, R-050, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Events hold only identifiers and a coarse change type (section 6.1), so the schema is small." was P under "Interpretation (P)".

Conventions (P):

| Concern | Convention |
|---|---|
| Base path and versioning | `/api/v1`. Within a version, only backward-compatible changes. The UI and API deploy together in the first release. Exception (DEC-48): every read under `/api/v1` now needs `X-PM-CSRF-Token`, except `GET /api/v1/me`. A client that reads without the token gets `401 session_changed`. The UI and API change together, and no external client exists yet (DEC-19) (revised 2026-12-14, DEC-48) |
| Format | JSON, `snake_case` field names, ISO 8601 UTC timestamps, date-only values as `YYYY-MM-DD` |
| Errors | RFC 9457 problem details with a stable `type` code and per-field validation errors. Distinguish validation failures, revision conflicts (`409`) and denials. P: The `type` codes so far are `unauthenticated` (`401`), `csrf_rejected` (`403`), `not_found` (`404`), `forbidden` (`403`), `invalid_cursor` (`400`) and `write_conflict_retry` (`503`). Each body is fixed and never depends on the request. The media type is `application/problem+json` (added 2026-12-04, packet 008). P: Packet 012 adds `invalid_reference` (`422`) and `revision_conflict` (`409`). `invalid_reference` means that a record named in the request body is missing, not visible to the actor or not usable. The `revision_conflict` body adds `current`, the record as the actor sees it now. The per-field validation errors are not built yet. A request body that fails validation gets the FastAPI `422` body (`{"detail": [...]}`) without its `input` and `ctx` members (added 2026-12-06, packet 012). P: Packet 019 adds `if_match_required` (`428`). Its fixed body is `{"type": "if_match_required", "title": "Send If-Match with the detail revision.", "status": 428}` (added 2026-12-07, packet 019). P: Packet 024 also gives `invalid_reference` (`422`) for a filter value in the query string. The value is missing or not visible to the actor (refer to "Board filter and My tasks routes" below) (added 2026-12-08, packet 024). P: Packet 051 adds `session_changed` (`401`). A read gets it when its `X-PM-CSRF-Token` is missing or is not the token of the session cookie (section 4.1, DEC-48). Its fixed body is `{"type": "session_changed", "title": "The session changed. Read /api/v1/me again.", "status": 401}`. OpenAPI documents the header and this example on every checked read (revised 2026-12-14, DEC-48). P: Packet 077 adds `comment_hidden` (`409`), `link_preview_changed` (`409`), `link_with_detail_change` (`422`) and `preview_token_required` (`428`) (added 2026-12-24, packet 077). P: Packet 084 adds `record_type_not_available`, `field_settings_not_valid`, `option_removal_not_allowed`, `field_key_not_available` and `audit_filter_required` (`422`). It also adds `field_limit_reached` and `field_not_promotable` (`409`). Packet 086 adds `field_value_not_valid` (`422`). These two field value bodies add `key`, and `field_value_not_valid` also adds `label`. Packet 087 adds `bulk_rejected` (`422`) and `bulk_stale` (`409`) (added 2026-12-24, packets 084, 086 and 087) |
| Pagination | Cursor-based. Default 50, maximum 200 per request (limits in 01-work-management). Totals are computed before pagination. Cursors are opaque and bound to their context (section 5.3) (revised 2026-12-02, R-022). P: The query parameters are `limit` (1 to 200, default 50) and `cursor`. A page has `items`, `total` and `next_cursor`. `next_cursor` is null on the last page. The API reads `total` and the page in one `REPEATABLE READ` read-only transaction. A cursor of another list or archive scope gives `400` with `invalid_cursor` (added 2026-12-04, packet 008). P: Packet 024 binds the column cursor of the project board and the My tasks cursor to a SHA-256 digest of the canonical filter (section 5.3). A cursor of another filter gives `400` with `invalid_cursor`. P: For My tasks, an explicit selection of the default states (To Do, In Progress and Blocked) is the same filter as no `state`. C (DEC-44.8): Both work origins are the same filter as no `origin`, with one cursor context (added 2026-12-08, packet 024, DEC-44) |
| Filtering | Board and report filters as query parameters, including custom fields (CF-13, RCF-01). P (the parameter names of packet 008. D-06 itself is C, DEC-37.3): The project list takes `archive_scope` with `unarchived_only` (the default), `include_archived` or `archived_only` (added 2026-12-04, packet 008) (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker was "P (D-06)". P: Packet 024 adds the project board filter parameters `q`, `assignment`, `assignee` and `team`. It adds the My tasks filter parameters `state`, `team`, `project` and `origin` (refer to "Board filter and My tasks routes" below) (added 2026-12-08, packet 024). P: Packet 075 adds the team board filter parameters `project` and `origin`. Packet 096 adds the `assignment` value `needs_active` on both boards. Packet 097 adds the custom field parameters `cf.<key>`, `cf.<key>.from` and `cf.<key>.to` (section 5.3) (added 2026-12-24, packets 075, 096 and 097) |
| Custom fields | Values keyed by field key. Definitions available from the custom field endpoints, filtered by the actor's readable fields |
| Partial updates | `PATCH` with only the fields to change, plus `If-Match` with the detail revision (CON-01) |
| Moves | C (CON-01, KX-08, DEC-05, DEC-03, DEC-31.4): A narrow move operation with expected workflow and scope revisions (CON-01, KX-08). A drag can add its drop neighbours for the board where the drag happened (section 5.3) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under "Conventions (P)" |
| Reorder | C (DEC-31.4, section 5.3): `POST /api/v1/tasks/{id}/reorder` with `{board, column, before_id?, after_id?}` or `{board, column, to: top\|bottom}`. No revision check. `409` if the task left the named column. Last write wins for rank within a column. No response contains a rank (KX-10, section 5.3) (revised 2026-12-02, R-005, R-021) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Board sort | C (DEC-31.4, section 5.3): `sort` and `dir` query parameters on board column endpoints. Nothing is stored (KX-11, section 5.3) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. P: Packet 097 adds `sort=cf.<key>` (section 5.3) (added 2026-12-24, packet 097) |
| Bulk actions | C (BK-01, BK-02, DEC-05): Selected-task operations of at most 100 IDs, in one transaction (01-work-management, BK-01 and BK-02) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. P: Packet 087 builds the bulk routes (refer to "Bulk and administration routes" below) (added 2026-12-24, packet 087) |
| Idempotency | `Idempotency-Key` header on create requests, so a retried submit never creates duplicates (KX-06) |
| Activity class | C (SES-01 implementation item 4, DEC-09): Every endpoint declares `interactive` or `background` for SES-01 (section 4.3) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Correlation | Every response has an `X-Request-Id`, which also appears in server logs |
| Caching | C (DEC-29.5): `Cache-Control: no-store` on every authenticated API response, not only on export files (OPS-04) (added 2026-12-02, R-039) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. |
| Live messages | Versioned `live/v1` schema next to OpenAPI (list before this table, section 6) (added 2026-12-02, R-050) |

**Demo slice routes (P).** (added 2026-12-06, packet 012) Packet 012 adds these routes under DEC-36. Each is an `interactive` route. Each write goes through the write helper (section 4.5).

| Route | Action | Request and response | Problem types |
|---|---|---|---|
| `POST /api/v1/projects` | `project.create` | Name, optional description, start and target dates, priority and visibility. `201` with `ProjectManagerView`. The creator is the owner, and the status is Planned | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `write_conflict_retry` (`503`) |
| `POST /api/v1/tasks` | `task.create` | Title, optional description, `team_id` and optional `project_id`. `201` with the task. A missing, invisible or retired team, or a missing or invisible project, gives `invalid_reference` | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `invalid_reference` (`422`), `write_conflict_retry` (`503`) |
| `GET /api/v1/projects/{project_id}/board` | `project.board.read` | `done` (`recent`, the default, or `all`, KX-05) and `limit` (1 to 200, default 50, for each column). The four columns in the fixed order, each with `items` and `total`. `done_window` gives the cutoff, the recent Done count and the complete Done count | `unauthenticated` (`401`), `forbidden` (`403`), `not_found` (`404`) |
| `POST /api/v1/tasks/{task_id}/move` | `task.move` | `status`, `expected_workflow_revision` and `expected_scope_revision`. The updated card | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `revision_conflict` (`409`), `write_conflict_retry` (`503`) |

P: A request that fails validation on any of these routes gets the FastAPI `422` body (Errors row). Examples are a body with an unknown field and a `limit` above 200. (added 2026-12-06, packet 012)

P: The task move is the CON-01 move. It compares the expected workflow and scope revisions with the locked task row. A stale revision or a changed scope gives `409` with `revision_conflict` and the current card. A move to the current state writes nothing. Cards show `workflow_revision` and `scope_revision`. (added 2026-12-06, packet 012) (revised 2026-12-07, packet 019) Superseded by packet 019: "No route takes `If-Match` yet, because there is no detail edit."

**Task detail routes (P).** (added 2026-12-07, packet 019) Packet 019 adds these routes. Each is an `interactive` route. Each write goes through the write helper (section 4.5). Each task detail answer has the header `ETag: "<detail_revision>"` (section 5.4).

| Route | Action | Request and response | Problem types |
|---|---|---|---|
| `GET /api/v1/tasks/{task_id}` | Read through `visible_tasks()` | `200` with `TaskDetail` | `unauthenticated` (`401`), `not_found` (`404`) |
| `PATCH /api/v1/tasks/{task_id}` | `task.update` | `If-Match` with the detail revision. At least one of `title`, `description` and `team_id`. A `project_id` field gives `422`. `200` with `TaskDetail` | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `revision_conflict` (`409`), `invalid_reference` (`422`), `if_match_required` (`428`), `write_conflict_retry` (`503`) |
| `GET /api/v1/tasks/{task_id}/assignee-candidates` | `task.assign` | `limit` and `cursor`. A page of the eligible people who can become a new assignee, with `id` and `name` only, in name order | `invalid_cursor` (`400`), `unauthenticated` (`401`), `forbidden` (`403`), `not_found` (`404`) |
| `POST /api/v1/tasks/{task_id}/assignees` | `task.assign` | `user_id`. `201` with `TaskDetail` for a new assignee. `200` when the person is an assignee already, and nothing changes | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `invalid_reference` (`422`), `write_conflict_retry` (`503`) |
| `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}` | `task.unassign` | `200` with `TaskDetail`, also when the person is not an assignee | `unauthenticated` (`401`), `forbidden` or `csrf_rejected` (`403`), `not_found` (`404`), `write_conflict_retry` (`503`) |
| `GET /api/v1/tasks/{task_id}/activity` | Read through `visible_tasks()` | `limit` and `cursor`. A page of the activity entries of the task, newest first | `invalid_cursor` (`400`), `unauthenticated` (`401`), `not_found` (`404`) |

P: Packet 019 adds `assignees` to every task card, in name order. A Portfolio viewer gets the same `404` as for a missing task on every task route (AC-02). (added 2026-12-07, packet 019)

**Board filter and My tasks routes (P).** (added 2026-12-08, packet 024) Packet 024 adds filter parameters to the board routes and adds three routes. Each is an `interactive` route and a read. No route of packet 024 writes. Every answer has `Cache-Control: no-store`.

The board filter parameters on `GET /api/v1/projects/{project_id}/board` and `GET /api/v1/projects/{project_id}/board/columns/{status}`:

| Parameter | Values | Meaning |
|---|---|---|
| `q` | 1 to 200 characters after the outer spaces are removed | Title or ID text, case-insensitive. `%`, `_` and `/` match literally. A number also matches the display numbers that start with it. `T-<number>` matches display numbers only. A blank value is no filter |
| `assignment` | `anyone` (the default), `me`, `unassigned` or `people` | One assignment mode. `me` and `people` match stored assignees (TK-03). `unassigned` means no stored assignee (ON-03) |
| `assignee` | 1 to 50 user UUIDs, repeated | The selected people. Only with `assignment=people`, and required there |
| `team` | 1 to 50 team UUIDs, repeated | The responsible teams |

- P: Different fields combine with AND. Values within one field combine with OR (KX-03).
- P: Each column `total` and the Done window counts `recent_total` and `all_total` count the filtered cards before the limit (KX-01, KX-05).
- P: The server checks the project (`404`, then `403`) before the filter references. So a filter never widens a board.
- C (DEC-44.4): A hidden or missing filter value gives `422 invalid_reference`. P: On the board, this covers a hidden team, a missing team and a person who is not an eligible person of the project.
- C (DEC-44.7): The filters offer no suspended person. A task of a suspended assignee still counts as assigned. Only an administrator can filter by a retired team. P: The team filter accepts the teams of `visible_teams()`.
- P: The other invalid values get the FastAPI `422` body (Errors row). Examples are a `q` over 200 characters, a `q` with a NUL character, more than 50 values, and `assignee` without `assignment=people`.

| Route | Action | Request and response | Problem types |
|---|---|---|---|
| `GET /api/v1/projects/{project_id}/board/people` | `project.board.read` | `limit` and `cursor`. `200` with `CandidatePage`: the eligible people of the project (`eligible_project_people()`), with `id` and `name` only, in name and ID order, with `total` and `next_cursor`. The cursor is bound to the project | `invalid_cursor` (`400`), `unauthenticated` (`401`), `forbidden` (`403`), `not_found` (`404`) |
| `GET /api/v1/my-tasks` | `my_tasks.read` | `state` (`todo`, `in_progress`, `blocked` or `done`, repeated), `team` and `project` (1 to 50 UUIDs each, repeated), `origin` (`project` or `operational`, repeated), `limit` and `cursor`. `200` with `MyTaskPage`: `items`, `total` and `next_cursor` | `invalid_cursor` (`400`), `unauthenticated` (`401`), `forbidden` (`403`), `invalid_reference` (`422`) |
| `GET /api/v1/my-tasks/filter-options` | `my_tasks.read` | `200` with `MyTaskOptions`: `teams` (`id`, `name`) and `projects` (`id`, `display_id`, `name`), each in name and ID order | `unauthenticated` (`401`), `forbidden` (`403`) |

- P: My tasks lists the tasks where the actor is a stored assignee, through `visible_tasks()`. The task and its project have no archive flag. Each task comes once.
- P: Without `state`, My tasks shows To Do, In Progress and Blocked. Done comes only when the request names it (MY-01). A project filter excludes operational tasks. The total and the page come from one snapshot.
- C (DEC-44.6): My tasks sorts by display ID descending. P: The cursor holds the display number of the last row.
- P: A My tasks team that the actor cannot see, and a project that the actor cannot see or that is missing, give `422 invalid_reference`.
- P: The filter options are the teams and projects of the actor's own My tasks rows in every state. They pass `visible_teams()` and `visible_projects()`, the selectors of the reference check.
- C (DEC-44.2): Contributors and administrators land on My tasks at `/`. Portfolio viewers keep the project list (MY-01). P: A Portfolio viewer gets `403` on both My tasks routes (AC-21).

**Search route (P).** (added 2026-12-09, packet 037) Packet 037 adds one route. It is an `interactive` route and a read. It has no action check (section 4.5). C (DEC-29.5): Its answer has `Cache-Control: no-store`.

| Route | Action | Request and response | Problem types |
|---|---|---|---|
| `GET /api/v1/search` | Read through `visible_projects()` and `visible_tasks()` | `q` (required), `limit` and `cursor`. `200` with `SearchPage`: `items`, `total` and `next_cursor`. Each item has `type`. A `project` item has `id`, `display_id` and `name`. A `task` item has `id`, `display_id`, `title`, `status`, `team` and `project`. `project` is null for an operational task | `invalid_cursor` (`400`), `unauthenticated` (`401`) |

- C (FND-01, DEC-03): The display-ID lookup rules of FND-01 decide the display-ID matching and the one sort order (section 8). C (DEC-46.3): Name and title text matching is "contains". C (DEC-46.2): A term in the canonical UUID form matches nothing.
- C (FND-01): A search term has a 200-character limit. P: The server trims `q` and applies the limit to the trimmed term. A blank term, a term over the limit and a term that is not storable text get the FastAPI `422` body (Errors row). The body does not echo the term. David Tidey did not decide the blank-term answer and the limit on the trimmed term separately (07-decision-register, DEC-46).
- C (FND-01, DEC-03): The total counts only authorised matches, before pagination. P: The total and the page come from one `REPEATABLE READ` read-only snapshot. The cursor holds the group, the record type and the display number of the last row. It is bound to a SHA-256 digest of the trimmed term. A cursor of another term or another list gives `400 invalid_cursor`.
- P: The details of a task item come from `card_statement(actor)`, so they pass `visible_tasks()` again.
- C (FND-01, DEC-03): A display ID that the actor cannot read and a display ID that does not exist give the same result. P: Both give the same `200` body.
- C (DEC-46.4): Search returns unarchived records only, with no archive switch, until Increment 4. C (D-06, DEC-37.3): An archived project, an archived task and a task of an archived project are left out.

**Team board routes (P).** (added 2026-12-24, packet 075) Packet 075 adds these routes. Each is an `interactive` route and a read.

| Route | Action | Request and response |
|---|---|---|
| `GET /api/v1/team-boards` | `team.board.read` for each team | `200` with the teams whose board the actor can open, for the navigation |
| `GET /api/v1/teams/{team_id}/board` | `team.board.read` | The board filter parameters, `project`, `origin`, `done` and `limit`. The four columns in the fixed order, as for the project board |
| `GET /api/v1/teams/{team_id}/board/columns/{status}` | `team.board.read` | The same filters, `limit` and `cursor`. One page of one column |
| `GET /api/v1/teams/{team_id}/board/people` | `team.board.read` | `limit` and `cursor`. The people choices of the assignment filter, with names only |
| `GET /api/v1/teams/{team_id}/board/projects` | `team.board.read` | The project choices of the project filter |

- P: `team.board.read` allows a Contributor member of a team that is not retired, and an administrator (AC-18).
- P: A reader who cannot open the board gets `404` before any `400` or `422`. The routes also answer `invalid_cursor` (`400`), `column_changed` (`409`) and `invalid_reference` (`422`).
- P: `project` takes 1 to 50 project UUIDs. `origin` takes `project` or `operational`.

**Comment routes (P).** (added 2026-12-24, packet 077) Packet 077 adds these routes. Each is an `interactive` route. Each write goes through the write helper (section 4.5). While `PM_COMMENTS_ENABLED` is `false`, each comment route answers like a missing task (section 12.3).

| Route | Action | Request and response |
|---|---|---|
| `GET /api/v1/tasks/{task_id}/comments` | Read through `visible_tasks()` | `limit` and `cursor`. A page of comments, oldest first (DEC-52.4). A hidden comment has `body: null` for a reader who is not an administrator |
| `POST /api/v1/tasks/{task_id}/comments` | `comment.add` | `body`. `201` with the comment |
| `PATCH /api/v1/comments/{comment_id}` | `comment.edit` | `If-Match` with the comment revision, and `body`. A hidden comment gives `409 comment_hidden` |
| `POST /api/v1/comments/{comment_id}/hide` | `comment.hide` | The comment, hidden |
| `POST /api/v1/comments/{comment_id}/unhide` | `comment.hide` | The comment, shown again |
| `GET /api/v1/tasks/{task_id}/project-link-comments` | Read of the task | `cursor` and `limit`. The next page of the comments of a project-link preview. A changed preview gives `409 link_preview_changed` |

- P: `GET /api/v1/tasks/{task_id}/project-link-options` adds the description, the comments and a `preview_token` for each choice (AT-105). A project-link save sends the token of the confirmed choice.
- P: A changed preview gives `409 link_preview_changed`. A project-link save with other fields gives `422 link_with_detail_change`.
- P: While `PM_COMMENTS_ENABLED` is `false`, the server checks the token only when the client sends it. With `true`, or once a comment exists, a save without the token gets `428 preview_token_required`.

**Field routes (P).** (added 2026-12-24, packets 084 and 094) Packet 084 adds these routes, and packet 094 adds `GET /api/v1/people`. Each is an `interactive` route. Each write goes through the write helper (section 4.5).

| Route | Action | Request and response |
|---|---|---|
| `GET /api/v1/fields` | `field.read` | `record_type`, optional `project_id` and `state`. Organisation fields first, then the project custom fields |
| `POST /api/v1/fields` | `field.manage` | A new definition. `201` with the field |
| `GET /api/v1/fields/{field_id}` | `field.read` | The field, with `ETag` |
| `PATCH /api/v1/fields/{field_id}` | `field.manage` | `If-Match` with the field revision. The changed settings and flags |
| `POST /api/v1/fields/{field_id}/retire` | `field.manage` | The field, retired |
| `POST /api/v1/fields/{field_id}/restore` | `field.manage` | The field, active again |
| `GET /api/v1/fields/{field_id}/promotion` | `field.promote` | The preview of a promotion |
| `POST /api/v1/fields/{field_id}/promote` | `field.promote` | `If-Match`. The field, now an organisation field |
| `PUT /api/v1/projects/{project_id}/card-fields` | `field.manage` | `keys`: the project custom fields on the project board cards, in order |
| `GET /api/v1/admin/audit` | `audit.read` | Exactly one of `task_id` and `field_id`, with `limit` and `cursor`. A page of administrator audit entries |
| `GET /api/v1/people` | `field.people.read` | `field_id`, and `task_id` or `record_type` with an optional `project_id`. Optional `q` and `cursor`. 20 enabled people for each page, with no total (section 5.2) |

- P: An audit request without exactly one of `task_id` and `field_id` gets `422 audit_filter_required`.
- P: Every denial of `GET /api/v1/people` is a `404`. A wrong combination of the parameters gets the FastAPI `422` body.

**Bulk and administration routes (P).** (added 2026-12-24, packets 087, 089 and 096) Each is an `interactive` route.

| Route | Action | Request and response |
|---|---|---|
| `POST /api/v1/tasks/bulk/preview` | `task.update` or `task.assign` for each task | `action` (`replace_assignee` or `change_team`) and 1 to 100 tasks. `BulkResult`: the count, the result and the `change_revision` of each task. Nothing changes |
| `POST /api/v1/tasks/bulk` | `task.update` or `task.assign` for each task | The preview body with the revisions of the preview. `BulkResult`. One transaction (BK-02) |
| `GET /api/v1/teams/{team_id}/outstanding-tasks` | `team.manage` | `limit` and `cursor`. The tasks that block the retirement of the team (DEC-53.1) |
| `GET /api/v1/admin/inactive-owner-projects` | `user.manage` | `limit` and `cursor`. The projects of an owner who is suspended or is not a Contributor or administrator. Each item has `owner_state` (DEC-52.9) |

- P: Packet 087 builds the bulk routes and the outstanding-tasks list. One stale task gives `409 bulk_stale` (DEC-52.7). One denied, missing or invalid task gives `422 bulk_rejected`. Either answer changes nothing.
- P: A bulk team change is an access change. It increments the disclosure revision (AC-25 rule 20).
- P: Packet 089 makes the outstanding-tasks list and the retirement use `blocks_retirement()` (section 5.1).
- P: Packet 096 adds `needs_active_assignee` to every task card, and the inactive-owner list. The list also shows Closed and archived projects.

P: CI generates the OpenAPI schema. The TypeScript client is regenerated from it. CI compares the schema with the last release (for example with `oasdiff`) and reports breaking changes. This prepares for external access later (section 11). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the paragraph had no marker after the "Conventions (P)" table.

---

## 11. API for external programs — later design (deferred, DEC-19)

C: access for other programs (personal access tokens, service accounts, scopes, webhooks, published client libraries) is **deferred until after the first release**. The design must not prevent it. This section keeps the v0.2 design as the starting point for that later work. **Nothing in this section is in the first release.**

### 11.1 What the first release must do so that this stays possible

- Every business operation is available through `/api/v1` (section 10.2).
- The policy module uses an `Actor`, not a browser session. A later service-account principal can use the same selectors.
- Outbox events are typed and versioned. Webhooks can later be fed from the same outbox without a change to how data is written.
- Stable public IDs, idempotency keys and revision-based concurrency already exist.
- CSRF protection applies only to cookie sessions. Thus the team can add bearer-token callers later without change.

### 11.2 Authentication for programs (later)

| Caller | Credential | Acts as |
|---|---|---|
| A person's own scripts | Personal access token (PAT), sent as `Authorization: Bearer ...` | That user, limited to the token's scopes |
| Another system | Okta OAuth 2.0 client credentials. The API validates the JWT signature, issuer, audience and expiry locally against cached signing keys | A service account registered in the service |

- PATs: name, scopes, optional expiry (default 90 days, maximum set by administrators), hash-only storage, shown once, `pat_` prefix for secret scanning.
- Service accounts: created by administrators, mapped to an Okta client ID, given access through the same AC rules as people.
- Suspension or deactivation stops all tokens of a user at once.
- **Okta licensing:** client credentials for our own API need an Okta custom authorization server, which comes with API Access Management. Org authorization server access tokens are for Okta's own APIs. C (DEC-31.3): DEC-31.3 closed open item **OI-04**. API Access Management is necessary only if external API access (DEC-19) is added later. P: Without it, service accounts will use service-issued tokens. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Refer to open item **OI-04**."

### 11.3 Scopes (later)

Tokens are limited by scopes and by the principal's permissions. Both must allow an action. Candidate scopes: `projects:read`, `tasks:read`, `tasks:write`, `comments:read`, `comments:write`, `reports:read`, `users:read`, `fields:read`, and later `webhooks:manage` and `admin`.

### 11.4 Contract and stability (later)

- Breaking changes go into `/api/v2`, which runs alongside v1. At least 6 months' notice, `Deprecation` and `Sunset` headers and a changelog announcement.
- CI fails on an unapproved breaking change.
- Interactive API reference at `/api/docs`, a getting-started guide and an authentication guide.
- A published Python client (`openapi-python-client`) if users ask for it.

### 11.5 Conventions for external callers (later)

| Concern | Convention |
|---|---|
| Rate limits | Per token, returned as `RateLimit-*` headers, `429` with `Retry-After` |
| Incremental sync | `?updated_since=<timestamp>` on lists |
| Batch | A larger batch endpoint for programs, if needed |
| Concurrency | `If-Match` as for the UI |

### 11.6 Webhooks (later)

- Subscriptions with target URL, event types and scope (project or team).
- Delivery jobs created by the outbox relay. Signed with HMAC-SHA256 and a timestamp (Standard Webhooks). At-least-once delivery with retries for up to 24 hours. Unique event IDs. Failing subscriptions disabled automatically.
- Payloads contain only IDs and changed field keys. Receivers call the API for content, so webhooks never expose data that the subscriber cannot read.
- Targets restricted to an allow-list of internal hosts to prevent server-side request forgery.

### 11.7 Network exposure for programs (later)

Programs must run inside the organisational network or connect through the VPN (section 12.4). If outside access is ever needed, expose only `/api` through the organisation's perimeter with a web application firewall. Also require client credentials and apply stricter rate limits.

### 11.8 Governance (later)

Every call is attributed to a principal and token in activity. Administrators can list and revoke tokens and service accounts. Per-token usage metrics go to Prometheus.

---

## 12. Deployment (on-prem)

C: deploy on Linux using Docker Compose. Access only from the organisational network or VPN. Ownership of operations is recorded in 04-non-functional-and-operations.

### 12.1 Host and topology

| Setting | Proposal |
|---|---|
| Distribution | P: the organisation's supported Linux standard. For a new host with no standard, Ubuntu Server 26.04 LTS after container and tool validation. Existing supported 24.04 hosts need not be upgraded for this project. O: actual host approval |
| Starting resources | C (DEC-11, selected by DEC-31.1): one VM. P: 4 vCPU, 8 GB RAM and 80 GB SSD. Validate with the scale fixture (06-delivery-and-acceptance, FIX-02), allowing for logs, images, growth and the export worker's temporary files. C (DEC-31.5): the database is not on this VM. (revised 2026-12-02, DEC-31) Superseded by DEC-31: “allowing for logs, images, growth, export files and temporary restore space”. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: one VM with 4 vCPU". |
| Database placement | C (DEC-31.5): an existing, centrally managed PostgreSQL 17 instance, outside the application VM. Development and production use it. The service runs no database container. The application connects to the instance with TLS. Network and TLS rules between the VM and the instance are open item OI-14 (revised 2026-12-02, DEC-31) Superseded by DEC-31: “P: PostgreSQL on the same VM with a named persistent volume. A separate database VM, or an existing managed PostgreSQL service, is an option”. |
| Persistent storage | C (DEC-31.5): the application VM has no database volume. The central database service owns the database storage and its backups (section 12.5). Export files are in PostgreSQL, so there is no export volume (C, DEC-29.2, section 7.5) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-31) Superseded by DEC-31: “P: a named volume on supported storage for PostgreSQL. Container replacement must preserve it. It still needs independent off-host backups.” |
| HTTPS | P: the organisation's proxy and certificate service where available, otherwise Nginx with a trusted certificate. C (DEC-31.5): the application connects to the central PostgreSQL instance with TLS (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) Superseded by DEC-31: “Keep database access private”. |
| DNS and network | C: access only from the organisational network or VPN. P: the development team coordinates DNS and network rules with their owners. The host needs outbound HTTPS to the organisation's Okta domain. O: hostname and rules |

Compose services:

Container and process counts are stated separately. Acceptance tests use these counts (06-delivery-and-acceptance, AT-132). (added 2026-12-02, N-018)

| Container | Containers | Processes per container | Notes |
|---|---|---|---|
| `proxy` (Nginx, unless the organisation's proxy is used) | 1 | Nginx default | TLS, CSP and security headers, serves SPA static files, proxies `/api/v1`, `/auth` and the WebSocket upgrade. Access logs record the path without the query string (section 13) (revised 2026-12-02, R-037, R-039) |
| `api` | 1 | 1 Uvicorn worker process | C (DEC-28.6): one replica in the first release, with one Uvicorn worker process, so that all live connections share one live hub (section 6, section 6.7). Also serves the WebSocket endpoint. A deploy causes a brief downtime outside working hours (section 12.7) (revised 2026-12-02, R-043, DEC-28) (revised 2026-12-02, N-018, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P: one Uvicorn worker process, so that all live connections share one live hub (section 6)." C (DEC-45.3, DEC-45.17): The API process also runs the live hub, which reads the outbox directly, and the periodic purges until the worker exists. (revised 2026-12-08, DEC-45) |
| `worker` | 1 | 1 Procrastinate worker process | P: `default` queue, periodic tasks (including the display-ID high-water mark) and the jobs consumer of the outbox relay (one active relay through an advisory lock). C (JOB-03, DEC-08, DEC-29.2): export file expiry is a periodic job on the `default` queue. (revised 2026-12-02, N-018, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "`default` queue, periodic tasks (including export file expiry and the display-ID high-water mark) and the outbox relay (one active relay through an advisory lock)". C (DEC-45.3, DEC-45.4): The worker does not run the live relay. The live hub in the API reads the outbox directly (section 6.2). Increment 2 live does not wait for the worker. C (DEC-45.17): Until the worker exists, the API process runs the outbox purge, the 90-day notification purge and the purge of ended sessions. (revised 2026-12-08, DEC-45) Superseded by DEC-45: "and the outbox relay (one active relay through an advisory lock)". C (DEC-52.1): Increment 3 builds this service with Procrastinate and the relay jobs consumer. P (spec 065, DEC-52.16): It runs one Procrastinate worker process on the `default` queue, with the runtime role. Its first job is the CF-10 job (section 7.2). The outbox, notification and session purges stay in the API process (section 5.5) (added 2026-12-20, DEC-52) |
| `export-worker` | 1 | 1 Procrastinate worker process | C (JOB-01, DEC-08): Same image. Serves the `exports` queue with concurrency 1. C (DEC-34.2): Sends each PDF render to the render container over a pipe or socket (section 7.6). The renderer does not run in this container. C (DEC-29.2): No volume. P: a private `tmpfs` holds the files of the running attempt. C (DEC-29.2): Published files go to PostgreSQL (section 7.5). C (JOB-02, JOB-05, DEC-08): CPU and memory limits set in Compose (JOB-01, JOB-02, JOB-05) (revised 2026-12-02, R-015, R-018) (revised 2026-12-02, N-018, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the notes had no marker and were P under the rule of this document. (revised 2026-12-05, DEC-34) Superseded by DEC-34: "1 Procrastinate worker process, plus one sandboxed render subprocess while a PDF renders" and "P (the fallback of section 7.6): Starts each PDF render in a sandboxed subprocess (section 7.6)." |
| `renderer` (P: the name) | P: 1 | P: 1 renderer process while a PDF renders | C (DEC-34.2): The separate render container. `network_mode: none`. No secrets. It receives its input from the export worker over a pipe or socket (section 7.6). P: the image, the transport details and the CPU, memory and process limits in Compose. P: a non-root user, a read-only root file system and a private `tmpfs` as the only writable path (added 2026-12-05, DEC-34) |
| `dex` | 0 | — | C (LOCAL-01, DEC-06): Development profile only. Never in the production profile (LOCAL-01) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the notes had no marker and were P under the rule of this document |

C (DEC-30.2): There is no separate message-service container. Live events use PostgreSQL `LISTEN/NOTIFY` (section 6.2). (revised 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-30.2, section 6.2)" followed the second sentence only.

C (DEC-31.5): There is no database container. The application containers connect to the central PostgreSQL 17 instance with TLS. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-31.5)" followed the second sentence only. Superseded by DEC-31: the `postgres` row “1 | PostgreSQL default | PostgreSQL 18. Data on a named volume”. P (roles, OI-12): migrations use a migration (owner) role for Alembic DDL. That role creates every table, including the `UNLOGGED` tables. The application runs with a separate least-privilege runtime role. It gets only the data permissions that it needs. These roles, the `UNLOGGED` table permission and the extensions are open item OI-12. The connections and `LISTEN/NOTIFY` are open item OI-13. Maintenance windows, upgrades, monitoring access and network rules are open item OI-14. (added 2026-12-02, DEC-31)

All containers run as non-root users. Restart policies and start at boot are configured.

P: The services `api`, `api-dev`, `migrate` and `operator` mount the database root certificate read-only. The host path comes from `PM_DATABASE_CA_FILE` (section 12.3). The path in the container is the same as on the host. One `sslrootcert` value in the database URLs therefore works on the host and in Compose. (added 2026-12-06, packet 011)

One `Dockerfile` builds all the images of the service. (added 2026-12-04, packet 003) Its targets are:

- `app`: the application image. It runs the API, the migration step and the operator commands (section 12.8). (revised 2026-12-04, packet 007) Superseded by packet 007: "It runs the API and the migration step."
- `proxy`: the production Nginx with the built web bundle.
- `proxy-dev`: the development Nginx (section 12.8).
- `web-dev`: the Vite development server (section 12.8).

### 12.2 Path to Kubernetes

Deferred. No Helm chart or Kubernetes work is planned for the first release. The images do not depend on Compose, so a later move stays possible. (revised 2026-12-02, R-043)

### 12.3 Configuration and secrets

- All configuration comes from environment variables (`pydantic-settings`).
- The application reads these variables: (added 2026-12-04, packet 002)
  - `PM_DATABASE_URL`: the runtime role. The API reads only this database URL.
  - `PM_MIGRATION_DATABASE_URL`: the migration (owner) role. Alembic and the operator commands (`admin-bootstrap`, `sessions-purge`, `dev-seed`) read it (OI-12). The API never reads it. (revised 2026-12-04, packet 007) Superseded by packet 007: "Only Alembic reads it (OI-12)."
  - `PM_ENVIRONMENT`: `production` (the default), `development` or `test`.
  - `PM_DATABASE_TLS_DISABLED_FOR_TESTS`: test only. Only `PM_ENVIRONMENT=test` accepts `true`.
- The API also reads these sign-in and session variables: (added 2026-12-04, packet 007)
  - `PM_OIDC_ISSUER`: the exact issuer of the identity provider. `https` only.
  - `PM_OIDC_CLIENT_ID` and `PM_OIDC_CLIENT_SECRET`: the OIDC client.
  - `PM_OIDC_REDIRECT_URI`: `https://<service-host>/auth/callback`. Its origin is the only allowed `Origin`.
  - `PM_IDENTITY_MODE`: `okta` (the default) or `development`. Production refuses `development`.
  - `PM_OIDC_CA_FILE`: development identity mode only. An extra trusted root certificate.
  - `PM_SESSION_IDLE_SECONDS` and `PM_SESSION_ABSOLUTE_SECONDS`: the session limits in seconds. The defaults are 1800 and 28800 (section 4.3).
- The API also reads `PM_COMMENTS_ENABLED`, the comments deploy step of spec 065, section b. `false` (the default) is step 1, with the comment routes off. `true` is step 2. The comment routes are on, and every project-link save must send the preview token. Compose passes the value to `api` and `api-dev`, default `false`. (added 2026-12-24, packet 077)
- The migration step and the operator commands read these variables: (added 2026-12-04, packet 007)
  - `PM_RUNTIME_DATABASE_ROLE`: Alembic only, optional. The runtime role that gets the table privileges of the API (OI-12). Without it, the migration grants nothing.
  - `PM_OIDC_ISSUER`: the operator commands accept only this issuer.
  - `PM_OPERATOR_ACCOUNT`: operator commands only, optional. The host account in the audit entry. Compose sets it from `USER`.
- An empty optional variable means "not set", because Compose forwards an unset variable as an empty value. (added 2026-12-04, packet 007)
- The Compose stack reads these variables: (added 2026-12-04, packet 003)
  - `PM_SERVICE_HOST`: the service host name. The `prod` proxy refuses to start without it.
  - `PM_TLS_CERT_DIR`: the folder with the certificate and the key for the `prod` proxy.
  - `PM_IMAGE_TAG`: the tag of the images that Compose builds.
  - `PM_COMPOSE_NETWORK_PREFIX`: the first three octets of the Compose network.
  - `PM_DATABASE_CA_FILE`: the absolute host path of the root certificate that signed the database server certificate. It is required in every profile. Compose stops when it is not set. The database URLs name the same path in `sslrootcert` (section 12.1). (added 2026-12-06, packet 011)
  - `PM_DEV_HTTPS_PORT`: the port of the local origin in the `dev` profile, default `8443` (section 12.8). It must be one port from 1 to 65535 without a leading zero. Compose refuses a range, a colon or a space. The `proxy-dev` start-up check refuses 0, 65536 and a leading zero. No other profile reads it. (added 2026-12-06, packet 015)
  - `PM_DEV_PUBLIC_ORIGIN` and `PM_DEV_PUBLIC_HOST`: the public origin of a published demo and its bare host name, in the `dev` profile only (section 12.8, DEC-51). Both are optional. Set both or neither. No other profile reads them. The `operator` service does not forward `PM_DEV_PUBLIC_ORIGIN`. (added 2026-12-19, packet 066)
  - `PM_DEV_BIND_ADDRESS`: the host address of the published port of `proxy-dev`, default `127.0.0.1`. Compose refuses a value that is not an IP address. (added 2026-12-19, packet 066)
- Compose sets `PM_FORWARDED_ALLOW_IPS` in each API container to the address of its proxy. Uvicorn trusts forwarded headers only from that address. (added 2026-12-04, packet 003)
- The database URLs come from a credentials file that `docker compose --env-file` names. Compose stops when a URL is missing. (added 2026-12-04, packet 003)
- Secrets (the Okta client secret and the database passwords) come from the organisation's secret store or Docker secrets. They are never in the image or the repository. Sessions and CSRF tokens need no key (section 4.1). (revised 2026-12-04, packet 007) Superseded by packet 007: "Secrets (Okta client secret, database password, session and CSRF keys)".
- **Production start-up checks (C, LOCAL-01, DEC-06):** the API refuses to start in production in these conditions: (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
  - Development identity mode is on. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the rule of this document.
  - The issuer or a secret matches a known development value. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the rule of this document.
  - The issuer or callback URL is not in the approved configuration. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under the rule of this document.
  - C (DEC-51): `PM_DEV_PUBLIC_ORIGIN` is set. The test environment refuses it too. (added 2026-12-19, DEC-51)

### 12.4 Network exposure

- C: the service is reachable from the organisational network or VPN only (04-non-functional-and-operations, AT-33).
- The proxy listens only on internal interfaces, with an internal DNS name and a certificate the managed browsers trust.
- Firewall rules allow HTTPS to the proxy from internal subnets only. C (DEC-31.5): the application VM connects to the central PostgreSQL instance with TLS. The network and TLS rules between them are open item OI-14. (revised 2026-12-02, DEC-30) (revised 2026-12-02, DEC-31) Superseded by DEC-31: “PostgreSQL is not reachable from outside the host.”
- Every call needs authentication. A location on the internal network never grants access.

### 12.5 Backups and recovery

C: RPO 24 hours and RTO 4 business hours (04-non-functional-and-operations).

C (DEC-31.5): the central database service provides database backups, point-in-time recovery and restore. The application team does not run them. The RPO and the RTO do not change. Evidence that the central service meets them is open item OI-11. The evidence includes a restore-test record before the pilot. (added 2026-12-02, DEC-31)

| What | How (P) | Expected result |
|---|---|---|
| PostgreSQL | C (DEC-31.5): the central database service backs up the instance and gives point-in-time recovery. The application team does not run backup tooling (revised 2026-12-02, DEC-31) Superseded by DEC-31: “**pgBackRest** (or Barman): nightly full backup plus continuous WAL archiving to off-host protected storage. Alternative: the organisational backup service, or logical exports with roles and configuration, if the schedule meets the RPO” | Meets the C targets. Evidence: OI-11 |
| Configuration | Compose files and runbook in the repository. Secrets in the secret store | Rebuilds the host within the RTO |
| Export files | C (DEC-29.2, JOB-03): In the `export_file` table. Backups hold no file data. Logical backups exclude its data (JOB-03, section 7.5). P: The table is unlogged. (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had no marker and was P under the rule of this document. The first sentence said "In the unlogged `export_file` table, so backups hold no file data." | — |
| Recovery-point age | The central database service monitors it continuously, with an alert before the age approaches 24 hours. The application team needs monitoring access (OI-14) (revised 2026-12-02, DEC-31) | — |
| Restore test | The central database service runs it before the pilot and at least quarterly (04-non-functional-and-operations). The restore-test record is OI-11 evidence (revised 2026-12-02, DEC-31) Superseded by DEC-31: “An automated monthly restore into staging is proposed” | Evidence for AT-34 |

**Restore runbook (C / P).** The development operational lead runs it (C, DEC-28.5). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Restore runbook (P)." The rules are in 04-non-functional-and-operations, OPS-03. After the database is back, and before the service reopens: (revised 2026-12-02, R-012, R-033, R-001, R-019, DEC-28) (revised 2026-12-02, R-033, DEC-29)

1. C (DEC-28.5): Keep the service closed to users. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Restore runbook (P)."
2. C (DEC-28.5, SES-01 implementation item 9): Delete all `session` rows. Every user must sign in again. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Restore runbook (P)."
3. C (DEC-28.5): Replay the access-administration events after the recovery point from the off-host security log (section 13): suspensions, role changes, grant changes, membership changes and ownership changes. C (JOB-04, DEC-08): Each replayed change increments the disclosure revision. P (07-decision-register, AT-111 entry: no C rule requires these audit entries): Each replayed change is an audited administrator action. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Restore runbook (P)." The last sentence said "Each replayed change is an audited administrator action and increments the disclosure revision."
4. C (DEC-29.6): Set each display-ID sequence (`T-`, `P-`, `RI-`) to the last high-water mark for that sequence in the off-host security log plus 1,000. The marks are written every hour (section 7.2). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker "(C, DEC-29.6)" followed the first sentence only, and the second sentence said "A worker job writes the marks every hour (section 7.2)."
5. P: Mark every queued and running export job as failed. Delete all rows of `export_file`.
6. P: Let restored pending jobs run only after step 3. C (AC-28, DEC-37.3): Each job does a check of authority inside its transaction (AC-28). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of both sentences was "P (AC-28)".
7. P: Rotate the key for pagination cursors. Clients then reload their views. (There are no resume tokens, DEC-29.1.)
8. C (DEC-28.5): Reopen the service. (revised 2026-12-04, DEC-31) Superseded by DEC-31: P under "Restore runbook (P)."

### 12.6 Environments

P (the environment names and their order): `dev` (Compose on laptops with Dex, connected to the existing development PostgreSQL 17 instance, DEC-31.5) → `test`/`staging` (on-prem, separate real Okta test registration) → `production`. C (LOCAL-01, DEC-06, DEC-31.5): Development uses Dex and the existing development PostgreSQL 17 instance. C (LOCAL-02, DEC-06): Staging uses a separate real Okta test registration. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document. The first version of this packet marked the whole sentence "C (LOCAL-01, LOCAL-02, DEC-06, DEC-31.5)".

### 12.7 Releases and database migrations

- One version-controlled repository, locked dependencies, migrations, a release manifest and an operator runbook. Frontend assets are built into the release image.
- Do a test of each release in the test environment. Before a risky migration, confirm a recent verified recovery point with the central database service (DEC-31.5). Deploy an immutable release tag. Run sign-in and task-move checks after deployment.
- Migrations use **expand/contract** where, without it, a change can make an image rollback unsafe. A release adds tables, columns and indexes in a backward-compatible way. A later release removes or renames them. C (DEC-28.6): With one API replica (DEC-28.6), old and new versions do not run side by side. (revised 2026-12-02, R-043, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
- Migrations run as a one-off step before the new containers start, never at application start-up. They use the migration (owner) role. The application uses the separate runtime role (OI-12, DEC-31.5). (added 2026-12-02, DEC-31)
- An image rollback alone cannot undo an incompatible migration. The runbook states the rollback limits.
- A deploy stops the API and workers, runs the migrations and starts the new release. It causes a brief downtime and runs outside working hours (C, DEC-28.6). Rolling-deploy automation is deferred. (revised 2026-12-02, R-043, DEC-28)
- Review dependencies and OS patches monthly. Apply urgent security fixes under organisational policy.

### 12.8 Local development — LOCAL-01 and LOCAL-02

**LOCAL-01  C / P.** C (DEC-06, selected by DEC-31.1): Use a pinned Dex container as a development-only OIDC provider in an explicit Compose profile, with synthetic local users and stable issuer/subject identities. Exercise the same Authlib authorization-code flow, signed-token validation and profile mapping (ID-01) as production. There is no sign-in bypass. Document a single exact issuer hostname reachable by browser and containers. Seed roles against synthetic identity pairs, never production email. Production startup rejects development identity mode, known development issuers/secrets and unapproved issuer/callback configuration. The production profile excludes Dex. P (DEC-06, DEC-31.2): the OIDC library Authlib. DEC-31.1 adopts the provider-independent rule, not the proposed library. (revised 2026-12-02, DEC-15) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P". C (DEC-51): In development only, the operator can set one public origin, `PM_DEV_PUBLIC_ORIGIN`, for a demo behind an access gate that the operator runs. Then the browser origin, the Dex issuer and the callback use it instead of the local origin. One exact issuer still applies at a time. Production and test refuse the variable at start-up. (revised 2026-12-19, DEC-51)

**LOCAL-02  C / P.** (revised 2026-12-02, DEC-31) C (DEC-06, selected by DEC-31.1): A newcomer must be able to start the app and local identity from a clean checkout. The app connects to the existing development PostgreSQL 17 instance (C, DEC-31.5). P (open item OI-14): Each developer uses personal credentials that work only on that development instance (open item OI-14). A clean start needs no organisational secrets other than these development-only credentials. C (DEC-06): The newcomer must also be able to sign in as each synthetic role without organisational secrets. Demonstrate this before Increment 2. Dex does not prove Okta assignments, MFA or organisational session behaviour. A separate real Okta test registration and staging verification are required before production release. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the marker was "P".

> Superseded by DEC-31 (DEC-31.5): "A newcomer must be able to start app, database and local identity from a clean checkout without organisational secrets." Development now connects to the existing development instance. Each developer uses personal, development-only credentials for that instance (OI-14).

Implementation (P): `docker compose --profile dev up` starts Dex, the API with hot reload, the Vite development server and the development proxy. The job queue packet adds the worker and the export worker (ADR-0008). (revised 2026-12-04, packet 003) Superseded by packet 003: "`docker compose --profile dev up` starts Dex, the API with hot reload, the worker and the export worker." C (DEC-31.5): they connect to the existing development PostgreSQL 17 instance with TLS. There is no local database container. (revised 2026-12-02, DEC-31) The browser uses one local HTTPS origin, served by the development proxy with a locally trusted certificate (for example from mkcert). (revised 2026-12-02, DEC-30)

The proxy sends `/` to the Vite development server, and `/api/v1`, `/api/v1/live` and `/auth` to the API, as in production. The `__Host-` session cookie therefore keeps its `Secure` attribute, and sign-in, callback and sign-out use the production routes (section 4.1). The Dex redirect URI is `<local origin>/auth/callback`. The repository README documents the exact local origin and the Dex issuer (LOCAL-01). `mock-oauth2-server` from v0.2 is dropped. (revised 2026-12-02, R-037)

Compose profiles in `deploy/compose/compose.yaml`: (added 2026-12-04, packet 003)

- `prod`: the production-like stack, `proxy` and `api`.
- `dev`: the development stack, `dex`, `api-dev`, `web-dev` and `proxy-dev`.
- `migrate`: the one-off migration step, `migrate`. It uses the migration (owner) role (section 12.7).
- `operator`: the one-off operator commands, `operator`. They also use the migration (owner) role. The API never receives its URL. (added 2026-12-04, packet 007)

Operator commands of the application image entry point, through `docker compose run --rm operator <command>`: (added 2026-12-04, packet 007)

- `admin-bootstrap --issuer ... --subject ...`: creates or restores a service administrator (section 4.2, AC-16).
- `sessions-purge`: deletes every session and login request. Use it after a database restore (section 12.5, SES-01 implementation item 9).
- `dev-seed`: development only. Gives the synthetic Dex users their roles (LOCAL-01). It refuses to run without `PM_ENVIRONMENT=development` and the Dex issuer. P: It also writes the access fixture (packet 008) and the demo fixture (packet 012). The demo fixture holds two projects with tasks in all four board columns. (added 2026-12-06, packet 012) P: The Dex issuer is the issuer of the configured port. `dev-seed` reads it from `PM_OIDC_ISSUER`. It accepts only the exact form `https://pm.localhost:<port>/dex`, with a port from 1 to 65535. (added 2026-12-06, packet 015) P: With `PM_DEV_PUBLIC_ORIGIN` (DEC-51), it also accepts exactly `<origin>/dex`. The operator passes the variable to `dev-seed` with `-e`. (added 2026-12-19, packet 066)

Local values: (added 2026-12-04, packet 003)

- The local origin is `https://pm.localhost:<port>`. The default is `https://pm.localhost:8443`. (revised 2026-12-06, packet 015) Superseded by packet 015: "The local origin is `https://pm.localhost:8443`."
- The Dex issuer is `https://pm.localhost:<port>/dex`. The default is `https://pm.localhost:8443/dex`. (revised 2026-12-06, packet 015) Superseded by packet 015: "The Dex issuer is `https://pm.localhost:8443/dex`."
- The Dex redirect URI is `https://pm.localhost:<port>/auth/callback`. The default is `https://pm.localhost:8443/auth/callback`. (revised 2026-12-06, packet 015) Superseded by packet 015: "The Dex redirect URI is `https://pm.localhost:8443/auth/callback`."
- P: `<port>` is the value of the Compose variable `PM_DEV_HTTPS_PORT`, default `8443` (section 12.3). The development proxy listens on this port in its container. It publishes the same port on `PM_DEV_BIND_ADDRESS` of the host, default `127.0.0.1`. (added 2026-12-06, packet 015) (revised 2026-12-19, packet 066) Superseded by packet 066: "It publishes the same port on `127.0.0.1` of the host."
- P: The `proxy-dev` image fills in only `PM_DEV_HTTPS_PORT` in its Nginx template at start-up. The Dex configuration reads the same variable, with the default `8443`. (added 2026-12-06, packet 015)
- P: The port is a part of the Dex issuer. A port change therefore gives the synthetic users new identities. `dev-seed` does not move the fixture grants to them, so a port change needs a fresh database. (added 2026-12-06, packet 015)
- The development proxy also sends `/dex/` to Dex. The browser and the containers therefore use the same issuer.
- C (DEC-51): With `PM_DEV_PUBLIC_ORIGIN`, the local origin is that public origin. The Dex issuer is `<origin>/dex`, and the Dex redirect URI is `<origin>/auth/callback`. Without it, the values above apply. (added 2026-12-19, DEC-51)
- C (DEC-51): The published demo runs only behind an access gate that the operator runs. The synthetic users and their passwords are public, so the gate is the real protection. The README section "Publish the demo behind an access gate" is the operator runbook. (added 2026-12-19, DEC-51)
- P: The Dex configuration reads `PM_DEV_PUBLIC_ORIGIN` first. Without a value, it uses `https://pm.localhost:<port>`. The `proxy-dev` start-up check writes `listen 443 ssl` and the public `server_name` when both public variables are set and match. Compose does not publish port 443. (added 2026-12-19, packet 066)
- P: The containers reach the public issuer through the Compose network alias of the public host, not through the internet. `make dev-certs` adds the public host to the mkcert certificate, so the API trusts the issuer. (added 2026-12-19, packet 066)
- P: The development proxy sends `Host: pm.localhost` to the Vite development server, because Vite refuses an unknown host name. (added 2026-12-19, packet 066)

P: The local stack needs the root certificate of the development database. `PM_DATABASE_CA_FILE` names it in the credentials file (section 12.3). (added 2026-12-06, packet 011)

P: A browser on another computer reaches the local stack in two steps. The repository README gives the commands ("Browser on another computer"). (added 2026-12-06, packet 011)

1. An SSH port forward to `127.0.0.1:8443` of the stack host. The development proxy listens only on that address.
2. The other computer trusts `.dev-certs/rootCA.pem`, the mkcert root certificate without its key.

P: The Vite development server uses `appType: "spa"`. It answers every page path, for example `/projects/<id>`, with `index.html`. This is the same SPA fallback as `try_files $uri /index.html` of the production proxy. (added 2026-12-06, packet 013)

---

## 13. Observability

| Concern | Tooling |
|---|---|
| Logs | Structured JSON (`structlog`) with request ID and user ID, sent to the organisation's log platform. C (SES-01 implementation item 10, DEC-09): Never log tokens or session secrets. C (OPS-04, DEC-37.3): Never log passwords, restricted comment bodies or custom field values (04-non-functional-and-operations). Telemetry uses allowlisted fields and the redaction rules of OPS-04. Application, proxy and error logs contain no query string on `/auth/callback`, and no filter values, request bodies, cookies or authorisation headers. C (DEC-28.5, DEC-11, the retention row of 04-non-functional-and-operations): Access-administration audit entries also go to the off-host security log (90 days), so that a restore can replay them (OPS-03, section 12.5). P: The entries hold actor, target, change and time. C (DEC-29.6): The hourly display-ID high-water marks go to the same log (revised 2026-12-02, R-012, R-039) (revised 2026-12-02, R-033, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the row had one marker "(C, DEC-29.6)" on its last sentence, and the text said "Never log passwords, tokens, session secrets, restricted comment bodies or custom field values (04-non-functional-and-operations)." and "Access-administration audit entries also go to the off-host security log (90 days), with actor, target, change and time, so that a restore can replay them (OPS-03, section 12.5)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "Never log passwords, restricted comment bodies or custom field values (04-non-functional-and-operations)." and of the two sentences after it was "P (OPS-04, a scope-note ID of DEC-31.4)". |
| Metrics | The organisation's existing metrics platform, if there is one (section 17, question 2). The API exposes a Prometheus endpoint. No extra observability service is added for the first release (revised 2026-12-02, R-043) C (DEC-45.13): The Prometheus endpoint comes later than Increment 2. Until then, the summary log line of the Live updates row reports the live values. (revised 2026-12-08, DEC-45) |
| Errors | The organisation's existing error tracking, if there is one. Otherwise errors go to the logs. Self-hosted GlitchTip is deferred. Error reports carry no request bodies, query strings, cookies or user-entered values (OPS-04) (revised 2026-12-02, R-039, R-043) |
| Jobs and outbox | Queue length, age of the oldest waiting job, failed and stalled jobs, outbox lag per relay consumer, outbox lock wait (section 6.2). Alert if outbox lag exceeds 30 seconds. The longest rank key (revised 2026-12-02, R-010, R-025) |
| Exports | Running and queued exports, snapshot time and render time measured separately, limit failures, `export_file` table size, expiry failures (revised 2026-12-02, R-020) (revised 2026-12-02, DEC-29). P: Dashboards read the export state from `export_job`, not from the Procrastinate job state. They also show the exports that the periodic check of running exports recovered (DEC-34.1, section 7.3) (added 2026-12-05, DEC-34) |
| Live updates | Open connections. The live-update metric of 04-non-functional-and-operations is the pass criterion. Commit-to-send latency is a component timing. Refetches after events, frames dropped by the check before send, closed subscriptions, slow-client closures, time from an access-change commit to closure (5-second deadline) (revised 2026-12-02, R-003, R-038, R-041) (revised 2026-12-02, DEC-29) C (DEC-45.13): In Increment 2 a summary log line every 60 seconds reports these values. The Prometheus endpoint comes later. P (spec 025, section h): The line holds open connections, outbox lag, the outbox lock wait, frames dropped by the check before send and closures. It also shows the last run of each periodic task. New (packet 027). (revised 2026-12-08, DEC-45) |
| Backups | P (04-non-functional-and-operations, RPO row P part): Recovery-point age and last successful restore test. C (DEC-31.5): The central database service provides the backups. P (04-non-functional-and-operations, RPO row P part): The service also supplies these two values to monitoring. P (open item OI-14): monitoring access. (revised 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: an earlier round of this packet said "C (DEC-31.5): The central database service provides the backups and these values." The first version of this packet marked the whole row "C (DEC-31.5)". Before that, the row had no marker and was P under the rule of this document. |
| Host | Disk, certificate expiry, container restarts |
| Tracing | Deferred. If it is added later, it uses the OPS-04 attribute allowlist (revised 2026-12-02, R-039, R-043) |
| Health | `/healthz` (liveness), `/readyz` (PostgreSQL only). Live events also use PostgreSQL, so there is no separate live-service status (section 6.8) (revised 2026-12-02, R-040) (revised 2026-12-02, DEC-30) |

Architecture v0.2's optional product analytics is removed. It is not in the specification.

---

## 14. Security

- C (AU-01): Okta sign-in only. No local passwords. MFA by Okta policy. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- TLS for browser traffic. Internal connections on the host stay on private networks. C (DEC-31.5): Connections to the central PostgreSQL instance use TLS (DEC-31.5). (revised 2026-12-02, DEC-31) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
- C (POL-01, POL-02, DEC-07, AC-27): One policy boundary for every request, response field, live event, report and export (POL-01, POL-02, 03-access-control AC-27). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (ID-01, DEC-06): Identity keyed only by issuer and subject (ID-01). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (SES-01, DEC-09): Server-side sessions with two clocks and immediate revocation (SES-01). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- CSRF protection on cookie requests. `Origin` check on WebSocket upgrades.
- C (CSP-01, DEC-07): Content Security Policy (CSP-01). P (section 9.4 notes): the other security headers, HSTS, `X-Content-Type-Options: nosniff` and `Referrer-Policy: same-origin`. (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document. An earlier round of this packet said "C (CSP-01, DEC-07): Content Security Policy and security headers (CSP-01)."
- All user content is plain text. No HTML in comments, descriptions or custom fields (CF-11). URL fields allow only `http` and `https`.
- C (DEC-18): No file uploads (DEC-18). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-34.2): PDF rendering under JOB-05 runs in a separate render container with no network and no secrets (section 7.6). C (RP-09, DEC-37.3): CSV formula escaping under 02-reporting RP-09. (revised 2026-12-02, R-015, R-034) (revised 2026-12-05, DEC-34) Superseded by DEC-34: "PDF rendering under JOB-05, in a sandboxed subprocess with no database credentials and no network (section 7.6)." The bullet had no marker and was P under the rule of this document. (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of "CSV formula escaping under 02-reporting RP-09." was "P".
- Live connection limits and slow-client handling (section 6.8). (added 2026-12-02, R-038)
- C (OPS-04, DEC-37.3): Telemetry and log redaction (OPS-04, section 13). (revised 2026-12-06, DEC-37) Superseded by DEC-37: the marker of this sentence was "P (OPS-04, a scope-note ID of DEC-31.4)". C (DEC-29.5): `Cache-Control: no-store` on authenticated responses (section 10.2). (added 2026-12-02, R-039) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- Rate limiting: coarse per-IP limits at the proxy, and application limits on expensive operations such as search and export creation (JOB-02).
- Leavers: OPS-02 local suspension (C, DEC-09). C (DEC-31.3): DEC-31.3 does not adopt the automation option of section 4.4. (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Leavers: OPS-02 local suspension, with the automation option of section 4.4."
- Dependency scanning (`pip-audit`, `npm audit` or Renovate) and container scanning (Trivy) in CI.
- Audit: `activity` holds task activity and administrator audit. P (07-decision-register, AT-111 entry: no C rule requires these entries): Access administration changes are audited. C (CF-12, DEC-31.4): Custom field definition changes are audited. C (DEC-28.5): Access-administration audit also goes to the off-host security log (section 13). (revised 2026-12-02, R-012) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker, and the text said "Access administration and custom field definition changes are audited." P: Until the `activity` table exists, the operator commands write their audit entries to the `admin_audit` table (section 5.1). (added 2026-12-04, packet 007) P: Packet 012 creates `activity` for task events only. The operator commands still write to `admin_audit` (section 5.1). (added 2026-12-06, packet 012)
- C (the confirmed hosting rule): The service is reachable from the internal network only (section 12.4). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

---

## 15. Development workflow

### 15.1 Repository layout (monorepo)

```
/
  api/                  # Python backend (uv project)
  web/                  # React frontend (npm, package-lock.json)
  Dockerfile            # all images: app, proxy, proxy-dev, web-dev
  deploy/
    app/                # entry point of the application image
    compose/            # compose.yaml with prod, dev, migrate and operator profiles
    dex/                # development Dex configuration
    nginx/
  docs/
    ARCHITECTURE.md
    requirements/       # 00–07 requirement documents
    adr/                # Architecture Decision Records
  .github/ or .gitlab/  # CI pipelines
```

(revised 2026-12-04, packets 002 and 003) Superseded by packets 002 and 003: the `web/` line said "React frontend (pnpm)". The `compose/` line said "compose.yaml with dev and prod profiles, .env.example". The layout had no `Dockerfile`, `app/` or `dex/` line. Section 12.8 gives the Compose profiles, the local origin and the Dex issuer.

(revised 2026-12-04, packet 007) Superseded by packet 007: the `compose/` line said "compose.yaml with prod, dev and migrate profiles".

P: The repository also has `spikes/adr-0008/`, the ADR-0008 validation spike of packets 010 and 014. `make spike-0008` runs it. It is not part of `make test` or CI. The application package `pm` imports no spike code (section 4.5, contract 4). (added 2026-12-06, packets 010 and 014)

P: The repository also has `e2e/`, the browser smoke test of packet 015. It is a separate npm package with its own `package-lock.json`. It holds the Playwright tests, the runner image `e2e/Dockerfile`, the run script `e2e/run_e2e.py` and the Compose override file `e2e/compose.e2e.yaml`. The runner image is not an application image. `make e2e-dev` runs the smoke test. It is not a part of `make test` or the `CI` workflow. C (DEC-39): the `E2E` workflow runs `make e2e-dev` on push to `main` and on manual start (section 15.2). (added 2026-12-06, packet 015) (revised 2026-12-07, packet 016) Superseded by packet 016: "It is not a part of `make test` or CI."

### 15.2 CI pipeline

1. Lint and type-check (Ruff, mypy, import-linter, ESLint, `tsc`).
2. Unit and integration tests (pytest with real PostgreSQL 17 through testcontainers, the production version (DEC-31.5), Vitest). C (POL-02, DEC-07): Include negative direct-request access tests for every endpoint and live topic (POL-02). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the sentence had no marker and was P under the rule of this document.
3. Generate the OpenAPI schema. Fail if the TypeScript client is out of date. Report breaking changes.
4. Build images, scan them (Trivy), push to the registry.
5. C (DEC-39): Playwright end-to-end tests run in a separate `E2E` workflow, on push to `main` and on manual start only. They do not run on pull requests. The `E2E` job is not a required check. P: the tests run against the Compose stack and a PostgreSQL 17 test container (DEC-31.5), with CSP enforced and axe checks. (revised 2026-12-06, DEC-39) Superseded by DEC-39: the item had no marker and was P under the rule of this document. It said "Playwright end-to-end tests against the Compose stack and a PostgreSQL 17 test container (DEC-31.5), with CSP enforced and axe checks."
6. Deploy to test automatically. Deploy to production manually with approval.

P: Packet 015 builds a local form of item 5. Packet 016 builds the `E2E` workflow of item 5. (added 2026-12-06, packet 015) (revised 2026-12-07, packet 016) Superseded by packet 016: "Packet 015 builds a local form of item 5 only. There is no CI job for it yet."

- `make e2e-dev` runs the Playwright tests in Chromium only. It runs them against a throwaway Compose project `pm-app-e2e-<id>`.
- `e2e/compose.e2e.yaml` adds a throwaway PostgreSQL 17 test container with TLS to that project only. The `dev` profile keeps no database container (DEC-31.5).
- The run removes its containers, networks, volumes, image tags and temporary folder. `make e2e-clean` removes what earlier runs left, for example after a `kill -9`.
- The tests cover the sign-in of each synthetic user, the demo walk-through and Back after sign-out. They check no CSP violation report and run no axe checks.
- Other browsers are open item OI-16. The CI job is C (DEC-39), refer to item 5. (revised 2026-12-06, DEC-39) Superseded by DEC-39: "A CI job and other browsers are open item OI-16."

P: Packet 016 builds the `E2E` workflow in `.github/workflows/e2e.yml`, with one job, `e2e`. (added 2026-12-07, packet 016)

- The job runs on `ubuntu-latest`, with `timeout-minutes: 45`.
- The workflow has the permission `contents: read` only. No step reads a secret.
- The concurrency group is `e2e-${{ github.ref }}`, with `cancel-in-progress: false`. A running smoke test is never cancelled.
- The steps use `actions/checkout@v7`, `astral-sh/setup-uv@v10.4.1` and `actions/upload-artifact@v7`. There is no `actions/setup-node`, because the runner image holds Node.
- The job sets `UV_NO_PROJECT=1`. `uv run` then installs Python 3.14 and no project dependency. `e2e/run_e2e.py` uses the Python standard library only.
- The step "Browser smoke test" runs `make e2e-dev` in Chromium only. It copies the output to `e2e/test-results/run.log`.
- After a failure, the step "Upload failure files" uploads the artifact `e2e-failure-<run id>-<attempt>`. GitHub keeps it for 7 days.
- The artifact holds an allowlist: `run.log`, `stack.log` and the PNG screenshots. The repository is public, so the artifact is public.
- The Playwright traces stay out of the artifact, because they hold cookies and form posts.
- The step "Remove leftovers" runs `make e2e-clean` after every run. It fails the job when a run left something behind.
- The job has no Docker layer cache. Spec 016, "Decision log", gives the reasons.

Human review of AI-generated changes, fixtures and the acceptance catalogue are in 06-delivery-and-acceptance (DEV-01–DEV-04, FIX-01–FIX-03, TEST-01).

### 15.3 Decision records

Significant technical decisions are short ADRs in `docs/adr/`. ADR-0000 records the build decision (DEC-20). ADR-0008 records the job queue. The decisions in section 18 become further ADRs. Product decisions are in 07-decision-register.

---

## 16. Delivery

The delivery plan is the seven-increment sequence and the GATE-I2 gate in **06-delivery-and-acceptance**. Architecture v0.2's phases 0–4 are withdrawn.

Architecture work that must finish before GATE-I2 (refer to 06-delivery-and-acceptance and 07-decision-register for the decisions):

- C (DEC-06): ID-01 identity and LOCAL-01/LOCAL-02 clean-checkout sign-in (DEC-06). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-07): POL-01–POL-03 policy module, entry-point inventory and first deny cases, and CSP-01 (DEC-07). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-08, the first export milestone): Export topology and failure contract (JOB-01–JOB-04), including the ADR-0008 validation spike (DEC-08). This is the first of the three export milestones of JOB-02: design feasibility before Increment 2. Resource budgets follow before Increment 6, and supported maxima from the Increment 6 tests before release (section 7.4). (revised 2026-12-02, N-019) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-05): CON-01 revisions (DEC-05). (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-31.4, DEC-14, DEC-29.4, DEC-26): The design of the rank columns, server-only ranks and lock order (section 5.3), and of the display-ID sequences (section 5.4). The reorder endpoint, display IDs and board Sort by on standard fields are built and accepted in Increment 2, where 06-delivery-and-acceptance places them (DEC-23, DEC-24, DEC-26). (revised 2026-12-02, R-025, R-044) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-30.1: the evidence of the High findings R-001, R-010 and R-015 before GATE-I2): The outbox ordering and its open-transaction test, the check before send and the single lock order, and the render sandbox decision (sections 4.5, 6.2, 6.3, 7.6, ADR-0008 validation). (added 2026-12-02, R-001, R-010, R-015) (revised 2026-12-02, N-001, N-002, DEC-29: the resume-token scheme is removed) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.
- C (DEC-30.1): Foundation evidence for the High findings that DEC-30.1 adds to GATE-I2: R-001–R-015, N-001, N-002, N-005, N-007, N-008 and N-017. Each closes with its document fix and the matching test or spike evidence (section 16.1, 06-delivery-and-acceptance GATE-I2). (added 2026-12-02, DEC-30) (revised 2026-12-04, DEC-31) Superseded by DEC-31: the bullet had no marker and was P under the rule of this document.

Demo slice (added 2026-12-06, packets 012 and 013):

- C (DEC-36): The demo slice is the first usable slice of 06-delivery-and-acceptance, section 2.4, without its live part. It can come before GATE-I2.
- P: Packet 012 (the write API and the project board read) and packet 013 (the web screens) deliver the demo slice. C (DEC-36): The live part waits for GATE-I2.
- C (DEC-37.16): Packets 012 and 013 count as Increment 2 delivery once GATE-I2 passes and the Increment 2 acceptance tests pass. Packet 012 delivers the display IDs before the gate, under DEC-36.

### 16.1 Engineering items for the foundation spike

(added 2026-12-02, DEC-29)

C (DEC-29.7): external document review is closed. The remaining implementation-detail findings are tracked engineering items. The foundation spike and the acceptance tests close them. They are not specified further in this document. Each item is P.

| Item | Engineering task | Evidence |
|---|---|---|
| R-017 | Do tests of the relay crash points of both consumers, including the non-atomic fallback of ADR-0008 | ADR-0008 validation 2 and 6 |
| R-021 | Make the reorder request carry the board scope ID as well as the column. Do tests of a same-column scope change and both stale-neighbour cases | 06-delivery-and-acceptance AT-96 |
| R-022 | Define the stale-column signal between page requests in the API. Do tests of paging with changes between pages | AT-97 |
| R-023 | Do a test to make sure that option reordering and person renames refetch the affected sorted columns | Board Sort by tests (KX-11) |
| R-034 | Record the supported CSV clients and import paths. Do tests of the leading characters that they normalise | 02-reporting RP-09, AT-126 |
| R-038 | Run one named live stress test: slow clients, oversized messages, reconnect bursts and the section 6.8 limits. C (DEC-37.15): The test also measures the access-change wait of section 4.5 at the real workload (added 2026-12-06, DEC-37) | Live workload test (06-delivery-and-acceptance) |
| N-004 | Cap subscriptions, queued frames and refetch rate across all connections of a session and of the API process | Live workload test |
| N-006 | Keep the paging position across rank repair and hidden inserts, or re-anchor on card identity. Do a test to make sure that there are no skips or duplicates | KX-04 paging tests |
| N-009 | P (spec 065, DEC-52.16): When the jobs consumer exists, keep the outbox rows after its cursor. It is the only relay consumer. Do a test with the jobs consumer stopped. Replay retention no longer applies (DEC-29.1) (revised 2026-12-20, DEC-52.16) Superseded by DEC-52.16: "Purge only outbox rows that both relay consumers passed. Do a test with one consumer stopped." | ADR-0008 validation 2 |

---

## 17. Open questions

Open items owned by 07-decision-register:

- **OI-04** — Closed by DEC-31.3 (2026-12-02): there is no Okta API service app. Leaver handling stays manual (section 4.4). API Access Management is necessary only if external access is added later (section 11.2). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Okta API service app for leaver automation (section 4.4). API Access Management for later external access (section 11.2)."
- **OI-05** — Closed by DEC-31.4 (2026-12-02): the requester approved the detail rules as written. The named scope includes the rank and sort design (section 5.3). The approver confirmed the DEC-31.4 scope note (DEC-37.3). Its former P parts are C, except the parts that stay P for another reason (07-decision-register, section 5.10). (revised 2026-12-02, R-045) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "Approval of the proposed rules, with the scope that 07-decision-register records. DEC-27 items are decided and are no longer part of it. The new P rules from the independent review are added there. This architecture implements them, including the v0.6 relay, live-protocol and export designs (sections 6 and 7)." (revised 2026-12-06, DEC-37) Superseded by DEC-37: "The P parts of the extra IDs in the DEC-31.4 scope note stay P until the approver confirms that scope (07-decision-register, section 5.10)."
- **OI-09** — Closed by DEC-30.1 (2026-12-02): yes. Do the High findings of the independent review (R-001–R-015) and of its re-check (N-001, N-002, N-005, N-007, N-008, N-017) join GATE-I2 alongside the ten original High findings? Recommended: yes. Each closes with its document fix and the matching foundation evidence (section 16.1). (added 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30)
- **OI-10** — Closed by DEC-30.2 (2026-12-02): PostgreSQL `LISTEN/NOTIFY` is the live fan-out (question 9 in this section). (added 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30)
- **OI-11** — Backup and recovery: the central database service's backups and point-in-time recovery meet the RPO and RTO, with a restore-test record before the pilot (section 12.5). (added 2026-12-02, DEC-31)
- **OI-12** — Roles and features (sections 7.5, 8, 12.1, 12.7): (added 2026-12-02, DEC-31)
  - a migration (owner) role for Alembic DDL. This role creates every table, including the `UNLOGGED` tables such as `export_file` (DEC-29.2).
  - a separate least-privilege runtime role. It gets only the data permissions that the application needs.
  - permission for the migration role to create `UNLOGGED` tables
  - the `pg_trgm` extension.
- **OI-13** — Connections and notifications: enough connections for the API, the worker, the export worker and the live `LISTEN` connection. `LISTEN/NOTIFY` on a direct or session-pooled connection, because a transaction-pooling connection pooler cannot carry `LISTEN` (DEC-30.2, section 6.2). (added 2026-12-02, DEC-31)
- **OI-14** — Operations (sections 3.5, 12.1, 12.4, 13, LOCAL-02): (added 2026-12-02, DEC-31)
  - maintenance windows
  - the upgrade policy from PostgreSQL 17 to later versions
  - monitoring access
  - network and TLS rules between the application VM and the instance
  - personal, development-only credentials for each developer on the development instance (LOCAL-02).

Accepted risk (07-decision-register): **AR-01** — sequential display IDs allow inference of record counts (section 5.4, DEC-28.4). (added 2026-12-02, R-032, DEC-28)

Closed on 2026-12-02 (07-decision-register): OI-01 by DEC-25 (no migration), OI-02 by DEC-22 (manual RAG rating), OI-03 by DEC-23 (manual card order), OI-06 by DEC-21 (custom fields for dates, priority and labels), OI-07 by DEC-26 (display IDs) and OI-08 by DEC-20 (build). OI-04 by DEC-31.3 and OI-05 by DEC-31.4. (revised 2026-12-04, DEC-31)

Architecture questions (P, to confirm with the development operational lead and the service product owner):

1. ~~Is there an existing managed PostgreSQL service or organisational backup tooling to use instead of pgBackRest?~~ Closed by DEC-31.5: the existing, centrally managed PostgreSQL 17 instance and its backups (OI-11).
2. Are log, metrics and error-tracking platforms already available?
3. Is the organisation's HTTPS proxy available for this service, or do we run Nginx?
4. ~~Temporary export files: private volume or PostgreSQL (JOB-03)?~~ Closed: PostgreSQL (DEC-29.2).
5. Does any data need special classification that affects retention or hosting?
6. ~~Display-ID prefixes for projects (`P-`) and risks/issues (`RI-`).~~ Closed: accepted by DEC-27.
7. ~~Rank placement on the other board after a drag to another column.~~ Closed: bottom of the destination column (DEC-27, KX-04).
8. ~~Sort semantics of a person field that holds several people.~~ Closed: alphabetically first display name (DEC-27, CF-15).
9. ~~Live-event fan-out service.~~ Closed by DEC-30.2: PostgreSQL `LISTEN/NOTIFY` is the fan-out (C). The relay's live consumer sends `NOTIFY` with the internal message, or the hub reads the outbox directly when notified (P, section 6.2). One service fewer runs, and the separate degraded mode (section 6.8) is no longer needed. If there is a second replica, it also listens on PostgreSQL. (added 2026-12-02, R-043) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30)
10. ~~Does the deployed container runtime allow the render sandbox (section 7.6)? If not, use the separate render container.~~ Closed by DEC-34.2: no. The ADR-0008 spike showed that the Docker default profiles do not allow the namespace sandbox. The renderer runs in a separate render container (C, section 7.6). (added 2026-12-02, R-015) (revised 2026-12-05, DEC-34)

Closed in v0.4: the display format for tasks (DEC-26) and the build-vs-buy decision (DEC-20, ADR-0000 Accepted: build).

Resolved or removed from v0.2: Kubernetes platform (Compose is C), object storage (no attachments), Okta group mapping (roles are local), Monday.com history migration (no migration, DEC-25), integrations at launch (deferred by DEC-19), subitems (not in scope), data volume targets (now the specification workload).

---

## 18. Summary of key decisions

| # | Decision | Basis |
|---|---|---|
| 0 | Build the service. ADR-0000 Accepted: build | C, DEC-20 |
| 1 | Modular monolith: one Python codebase, run as API (with WebSockets), worker and export-worker processes | P |
| 2 | FastAPI + React. Python, Tailwind CSS, PostgreSQL and Docker Compose stay | C, DEC-15 |
| 3 | FastAPI, SQLAlchemy 2, Alembic and Pydantic v2 on Python 3.14. The existing, centrally managed PostgreSQL 17 instance | C (PostgreSQL 17, DEC-31.5), P (Python 3.14 and the library set) (revised 2026-12-02, DEC-31) Superseded by DEC-31: “PostgreSQL 18 \| P” |
| 4 | React + TypeScript SPA (Vite, TanStack, Tailwind, shadcn/ui) with a client generated from OpenAPI | P (React is C by DEC-15) |
| 5 | Okta OIDC through a backend-for-frontend with Authlib. Identity keyed on issuer and subject. Server-side sessions in PostgreSQL. No tokens in the browser | C (ID-01, DEC-06. SES-01 implementation, DEC-09), P (Authlib and the details of section 4.1) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P (ID-01, SES-01)" |
| 6 | One explicit-actor policy module for requests, fields, live events, reports and exports | C (POL-01–POL-03, DEC-07) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P (POL-01–POL-03)" |
| 7 | Custom fields as definitions plus JSONB values keyed by field key on projects, tasks and risks/issues | C feature (DEC-16), P design |
| 8 | Real-time through WebSockets, fed in order from a transactional outbox (position allocated just before commit, no oldest-transaction gate). Invalidation-only events, sent only to entitled recipients, checked against committed access state before send. The client refetches through REST, also after a reconnect. No replay. Fan-out through PostgreSQL `LISTEN/NOTIFY` | C target (DEC-17). C (DEC-29.1, DEC-29.3, DEC-30.2). P design (revised 2026-12-02, R-001, R-003, R-010) (revised 2026-12-02, DEC-29) (revised 2026-12-02, DEC-30) |
| 9 | Optimistic UI with revision-checked writes (CON-01) | C (CON-01, DEC-05), P (the optimistic UI design of section 9.2) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P" |
| 10 | Procrastinate on PostgreSQL for background jobs, exports and periodic tasks. No broker. Export files stored in PostgreSQL and published in one transaction with the job state | C (JOB-01–JOB-04, DEC-08. DEC-29.2), P (Procrastinate, ADR-0008) (revised 2026-12-02, DEC-29) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P (JOB-01–JOB-04, ADR-0008). C (DEC-29.2)" |
| 11 | WeasyPrint for PDFs under JOB-05, in a separate render container with no network and no secrets | C (JOB-05 rule, DEC-08. The render container, DEC-34.2), P (WeasyPrint, and the image, transport details and limits of the render container, section 7.6) (revised 2026-12-02, R-015) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P" (revised 2026-12-05, DEC-34) Superseded by DEC-34: "in a sandboxed render subprocess" and "P (WeasyPrint and the render subprocess design of section 7.6)" |
| 12 | PostgreSQL search with `pg_trgm`. No search engine | P |
| 13 | One Linux VM with Docker Compose and one API replica. Kubernetes and Helm deferred | C (Compose. One API replica, DEC-28.6. One VM, DEC-11) (revised 2026-12-02, R-043, DEC-28) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P (one VM)" |
| 14 | API-first internally. External access deferred, design kept in section 11 | C, DEC-19 |
| 15 | Manual card order per board with server-only fractional-index ranks (`COLLATE "C"`, `id` tie-break, one lock per column, measured repair). Temporary board Sort by, including custom fields, with per-column keyset pagination and opaque cursors | C feature (DEC-23, DEC-24). C design (DEC-31.4), C (the AC-28 and LIF-03 checks, DEC-37.3), P (the 64-character repair length and the ICU root collation) (revised 2026-12-02, R-005, R-022, R-025) (revised 2026-12-04, DEC-31) Superseded by DEC-31: "P design" (revised 2026-12-06, DEC-37) Superseded by DEC-37: "P (the AC-28 and LIF-03 checks, the 64-character repair length and the ICU root collation)" |
| 16 | Manual project RAG rating stored on `project`, with each change in project history (`activity`) | C feature (DEC-22), P design |
| 17 | Readable display IDs from PostgreSQL sequences (`T-` for tasks, `P-` for projects, `RI-` for risks/issues). Hourly high-water mark in the off-host security log for restore | C (DEC-26, DEC-27(7), DEC-29.6). Inference accepted as AR-01 (revised 2026-12-02, R-032, R-045) (revised 2026-12-02, R-033, DEC-29) |
| 18 | One lock order for the whole application: project, board column, task. No lock upgrades | C (DEC-29.4), P detail (added 2026-12-02, N-002, DEC-29) |

---

## 19. Change log

### v0.8 (2026-12-02)

Applies decision DEC-31.5 (07-decision-register): the service uses an existing, centrally managed PostgreSQL 17 instance. This version also applies the C / P markers of DEC-31.2 and DEC-31.4 (marker part 7 of 7, last row). (revised 2026-12-04, DEC-31) Superseded by DEC-31: "This version changes no other C / P marker. A separate packet applies the marker changes of DEC-31.2 and DEC-31.4." This document adds no requirement IDs. It refers to the new open items OI-11–OI-14. Status line and C-source statement now cite DEC-15–DEC-31.

| Item | Change | Sections |
|---|---|---|
| DEC-31.5 | PostgreSQL 18 → PostgreSQL 17, an existing, centrally managed instance for development and production. Context diagram: PostgreSQL moved out of the VM into a "Central database service" subgraph, edges labelled TLS. Version 17 upgrade policy is OI-14 | 2, 3.4, 3.5, 18 |
| DEC-31.5 | UUIDv7 primary keys generated in Python, because PostgreSQL 17 has no built-in UUIDv7 function. The server still checks client-supplied IDs | 5.4 |
| DEC-31.5 | `postgres` container removed from the Compose services. Database placement, persistent storage, HTTPS, network exposure and starting-resource rows revised. The application connects to the central instance with TLS | 7.6, 12.1, 12.4, 14 |
| DEC-31.5 | Backups, point-in-time recovery and restore come from the central database service. pgBackRest design removed. RPO and RTO unchanged. Evidence is OI-11 | 1, 12.5, 12.7, 13 |
| DEC-31.5 | Tests and CI use PostgreSQL 17 in testcontainers. Development connects to the existing development instance with per-developer development-only credentials (OI-14). No local database container in the `dev` profile. LOCAL-02 old text in a "Superseded by DEC-31" note. LOCAL-02 stays P | 3.2, 12.6, 12.8, 15.2 |
| DEC-31.5 | Migration (owner) role creates the `UNLOGGED` tables. Least-privilege runtime role. `pg_trgm` on the central instance. Session-level `LISTEN` connection. Open items OI-11–OI-14 referenced. Architecture question 1 closed | 6.2, 7.5, 8, 12.1, 12.7, 17 |
| DEC-31.2, DEC-31.4 (marker part 7, 2026-12-04) | P to C where a selected DEC adopts the item or decides the clause. ID-01 and LOCAL-01, LOCAL-02 (DEC-06), POL-01–POL-03 and CSP-01 (DEC-07), CON-01 (DEC-05), JOB-01–JOB-05 (DEC-08) and SES-01 implementation (DEC-09). The rank and sort design (DEC-31.4). One VM and versions (DEC-11), the FIX-02 workload (DEC-14) and one API worker process (DEC-28.6). Kept P: the libraries, Python 3.14, and the parts that wait for AC-28, AC-29, LIF-03, D-06, EX-02, RP-09 or OPS-04. The OPS-02 automation option is not adopted (DEC-31.3). OI-04 and OI-05 are closed. Old text is in "Superseded by DEC-31" notes | 1–18 |
| Packets 002–005 (2026-12-04) | The documents now describe what packets 002–005 built. SQLAlchemy 2.1, pydantic-settings, TypeScript 6.0.x, @vitejs/plugin-react, jsdom, ESLint with typescript-eslint and npm. The Nginx image and the Dex version. The Dependabot ignore rules. One `Dockerfile` for all images. The configuration variables. The Compose profiles `prod`, `dev` and `migrate`, the local origin and the Dex issuer. The worker services come with the job queue packet. All additions are P. Old text is in "Superseded by packet" notes | 3.2, 3.3, 3.4, 3.5, 12.1, 12.3, 12.8, 15.1 |
| Packets 006 and 007 (2026-12-04) | The documents now describe what packets 006 and 007 built. The Dependabot ignore rule for Node major versions. httpx2 and joserfc next to Authlib. The `__Host-login` cookie, the `login_request` table, the `X-PM-CSRF-Token` header, the `204` response of `POST /auth/logout` and `GET /auth/signed-out`. The API discards the ID token while Okta sign-out is not required. The `admin_audit` table and the `suspended` column. The `admin-bootstrap`, `sessions-purge` and `dev-seed` operator commands and the `operator` profile. The sign-in, session and operator variables. No secret key for sessions or CSRF tokens. All additions are P. No C / P marker changes. Old text is in "Superseded by packet 007" notes | 3.2, 3.5, 4.1, 4.2, 5.1, 12.1, 12.3, 12.8, 14, 15.1 |
| Packets 008 and 009, DEC-32 (2026-12-04) | The documents now describe what packets 008 and 009 built. The actor holds only teams that are not retired. The built selectors. The action names of `authorize()` and deny by default. The write helper, its `503` body and the `Retry-After` header. The runtime `UPDATE` privilege for row locks. The project and team schemas per audience. The three import-linter contracts. The columns of `team`, `team_membership`, `project`, `project_access_grant` and `disclosure_revision`. The problem types, the page shape and the `archive_scope` parameter. All additions are P, except the DEC-32.1 retired-team rule and the DEC-32.2 viewer team read, which are C. No existing text replaced. No C / P marker changes | 4.5, 5.1, 10.2 |
| DEC-33 (2026-12-04) | Team retirement is an access change. JOB-04 lists it as a disclosure revision trigger (C). Section 6.4 names it as a source of `access.changed` (C). The `team` row gets a C sentence. The partial access loss condition in section 6.4 names it. That condition stays P, because it waits for AC-29. Old text is in a "Superseded by DEC-33" note | 5.1, 6.4, 7.5 |
| DEC-34 (2026-12-05) | The answers to follow-ups 2 and 7 of the ADR-0008 spike (`docs/reviews/adr-0008-spike.md`). DEC-34.1: a periodic check recovers each `running` export whose Procrastinate job is not `doing` (C). Its queue (`default`), action, period and detection query stay P. The stalled-job retry checks the JOB-02 budget (P). Dashboards read `export_job` (P). DEC-34.2: the renderer runs in a separate render container with `network_mode: none`, no secrets and input over a pipe or socket (C). The image, the transport details and the limits stay P. The namespace sandbox (bubblewrap) is superseded. New P bullets: `PR_SET_DUMPABLE` or another user for a child process, and a render that does not block the event loop. New `renderer` row in the Compose services. Question 10 closed. Context diagram: the node "Render subprocess, no database credentials, no network" is now "Render container, no network, no secrets". The edge label "input over a pipe" is now "input over a pipe or socket". Old text is in "Superseded by DEC-34" notes | 2, 7.2, 7.3, 7.6, 12.1, 13, 14, 17, 18 |
| DEC-37 (2026-12-06) | The GATE-I2 approver answers. DEC-37.3: the DEC-31.4 scope note is confirmed. The parts that waited for AC-28, AC-29, LIF-03, D-06, CF-16, EX-02, RP-09, OPS-04 or the live-update metric are C. The EX-02 maximum values, the event and control message names and the rank repair values stay P. DEC-37.5: in four C bullets the behaviour stays C, and the literal detail is P. These details are `custom_values - :keys`, the compare-and-set statement, the lock modes with 3 retries and `503`, and the `bigint` column. DEC-37.9: every protected write in Increment 2 goes through the helper, with an inventory test (C). DEC-37.10: "Ordering without a global gate" is C, with a new check of the lock wait before the Increment 2 live-update acceptance. The 50 ms value stays P. DEC-37.14: the check before send runs in READ COMMITTED, and three rules state the backend-death window (C). DEC-37.15: the access-change wait stays, and R-038 measures it. The CF-10 lifecycle check, the RT-03 editor exceptions and the AC-28 and LIF-03 checks in the section 18 table are C (DEC-37.3). The Filtering row names its P reason, the packet 008 parameter names. Old text kept in "Superseded by DEC-37" notes | 4.5, 5.2, 5.3, 5.4, 6, 6.2, 6.3, 6.4, 6.6, 6.7, 7.3, 7.4, 7.5, 10.2, 12.5, 13, 14, 16.1, 17, 18 |
| Packets 010–014 (2026-12-06) | The documents now describe what packets 010–014 built. Packet 010: the fourth import-linter contract and the `spikes/` folder. Packet 011: the database root certificate mount and `PM_DATABASE_CA_FILE`, and the browser on another computer. Packet 012: `task.create` and `task.move`, `visible_tasks()` and `counted_project_tasks()`, `lock_projects()`, the runtime grants of revision `0004`, the new `project` columns and the `task` and `activity` tables. Also the card placement, the rank library, the column lock key, the `boards` module and the demo slice routes. Also `invalid_reference`, `revision_conflict` and the FastAPI `422` body. Packet 013: the History API, plain `fetch`, one plain stylesheet, flat files in `web/src` and Vite `appType: "spa"`. The demo slice in section 16. Spike follow-ups that DEC-34 and DEC-37 did not record: the unique row as a guard, the logical backups of unlogged data and the batch mode. Also the `disclosure_changed` signal, and AT-102 and AT-88. All additions are P, except restated DEC-15, DEC-36 and DEC-37.16 rules, which are C. No C / P marker changes. Old text is in "Superseded by packet" notes | 3.3, 4.5, 5.1, 5.3, 6.2, 6.3, 6.4, 7.5, 9.1, 10.1, 10.2, 12.1, 12.3, 12.8, 14, 15.1, 16 |
| DEC-38 (2026-12-06) | Playwright (`@playwright/test`) is the browser test tool under DEC-11 (C). It is a test tool only, and it is not in an application image. Its version is pinned exactly, on the 1.65 line. The scope now is local smoke tests with Chromium only. The Playwright lines on CI, CSP and axe in sections 9.4 and 15.2 stay P. Open item OI-16 holds the questions that DEC-38 does not decide. Old text is in a "Superseded by DEC-38" note | 3.3, 3.5 |
| Packet 015 (2026-12-06) | The documents now describe what packet 015 built. The `e2e/` folder with `@playwright/test` 1.65.2. The Compose variable `PM_DEV_HTTPS_PORT`, default `8443`. The local origin, the Dex issuer and the redirect URI follow the port. `dev-seed` accepts the Dex issuer of the configured port. `make e2e-dev` and `make e2e-clean`: local only, Chromium only, with a PostgreSQL 17 test container. There is no CI job yet. All additions are P. No C / P marker changes. Old text is in "Superseded by packet 015" notes | 3.5, 9.4, 12.3, 12.8, 15.1, 15.2 |
| DEC-39 (2026-12-06) | The browser smoke test in CI and Dependabot for `e2e/` (C). The `E2E` workflow runs the Playwright smoke test on push to `main` and on manual start only. It is not a required check. Dependabot watches `e2e/` (npm and docker), with patch updates only for Playwright. Section 3.3: the Tests row gets a C (DEC-39) sentence. Section 3.5: a new C bullet, and the packet 015 bullet no longer says that Dependabot does not cover `e2e/`. Sections 9.4 and 15.2: the CI part of the Playwright lines is C. The CSP and axe parts stay P. Other browsers stay in open item OI-16. The workflow details of packet 016 wait for a later architecture sync. Old text is in "Superseded by DEC-39" notes | 3.3, 3.5, 9.4, 15.2 |
| Packet 016 (2026-12-07) | The documents now describe what packet 016 built. The `E2E` workflow runs `make e2e-dev` on push to `main` and on manual start (C, DEC-39). P: the runner, the timeout, the permissions, the concurrency, the action pins, the failure artifact and the cleanup with `make e2e-clean`. The artifact holds no Playwright traces. Section 9.4: the CI job is built, and it checks no CSP violation report yet. Section 15.1: `make e2e-dev` runs in the `E2E` workflow. Old text is in "Superseded by packet 016" notes | 9.4, 15.1, 15.2 |
| Packet 019, DEC-42, DEC-43 (2026-12-07) | The documents now describe what packet 019 built. The actions `task.update`, `task.assign` and `task.unassign` and the selector `eligible_assignees()`. The packet 019 writes in the write helper. The runtime grants of revision `0006`, with `DELETE` on `task_assignment` as an exception to the `0004` rule. The `task_assignment` and `notification` tables. The new activity actions and the activity read route. The `ETag` and `If-Match` of the task, the `428 if_match_required` problem type and the task detail routes. The `notifications` module. All additions are P, except two C sentences. DEC-42.4: a team change puts the card at the bottom of its current column. DEC-43: the service refuses to move a task of a retired team out of Done. Packet 023 builds that check. No C / P marker changes. Old text is in "Superseded by packet 019" notes | 4.5, 5.1, 5.3, 5.4, 10.1, 10.2 |
| Packet 024, DEC-44 (2026-12-08) | The documents now describe what packet 024 built. The selector `eligible_project_people()` and the action `my_tasks.read`. The filter digest of the column cursor, and the column change check on the filtered column. The flat web files of the filter bar and My tasks. `modules/boards/filters.py` and the module `modules/my_tasks/`. The board filter parameters, the people route and the My tasks routes, with their problem types. The routing row keeps the board text term out of the URL. All additions are P, except the C sentences of DEC-44.2, DEC-44.3, DEC-44.4, DEC-44.6, DEC-44.7 and DEC-44.8. No C / P marker changes. Old text is in a "Superseded by packet 024 and DEC-44" note | 3.3, 4.5, 5.3, 9.1, 10.1, 10.2 |
| DEC-45 (2026-12-08) | The live updates design of spec 025, decided by David Tidey ("all A"). Section 3.2: the `websockets` library, pinned exactly as 17.4 (DEC-45.2). Section 4.3: the classes of the notification routes (item 4, DEC-45.11), and the session-end closure, the timer and the delivery guard (item 7, DEC-45.8). Section 5.1: the `task.change_revision` counter (DEC-45.9). Section 5.5: outbox retention and the purges in the API process (DEC-45.10, DEC-45.17). Section 6: the diagram without the worker relay (DEC-45.3). Section 6.1: the first bullet is C (DEC-45.1). New text gives the Increment 2 topics (DEC-45.14), the handshake (DEC-45.5), the subprotocol, the board event shape (DEC-45.6) and the control frames. Section 6.2: the live path in the API process, with no live consumer (DEC-45.3, DEC-45.4). Section 6.3: the session row lock and the bounded hand-off. Section 6.4: the `session_ended` signal. Section 6.6: the 60-second poll (DEC-45.7). Section 12.1: the `worker` row no longer runs the live relay. Section 13: the summary log line (DEC-45.13). Other design detail stays P. Names that spec 025 marks New are marked "New (packet 0nn)". Section 17 gets no new question. Old text is in "Superseded by DEC-45" notes | 3.2, 4.3, 5.1, 5.5, 6, 6.1, 6.2, 6.3, 6.4, 6.6, 12.1, 13 |
| Packets 036 and 037, DEC-46 (2026-12-09) | The documents now describe what packets 036 and 037 built. Packet 036: a task update with another team restarts once as an access change and increments the disclosure revision (sections 4.5 and 7.5). Packet 037: the search route `GET /api/v1/search` and its selectors with no action check. Also the query branches, the indexes and the web files. New C sentences:<br>- DEC-46.1: indexed text matching waits for `pg_trgm`.<br>- DEC-46.2: a canonical UUID term matches nothing.<br>- DEC-46.3: "contains".<br>- DEC-46.4: the archive switch in Increment 4.<br>- DEC-46.5: the access check on every search request.<br>- DEC-46.6: operator writes that change access are access changes.<br>- DEC-45.16 and AC-25 rule 20: a team change is an access change.<br>- AC-25 rule 20: a project-link change increments the disclosure revision.<br>- AC-29 rule 7: a sign-out, an account switch and a session expiry drop the search.<br>- Also C: DEC-29.4, DEC-29.5, DEC-42.2, D-06 (DEC-37.3), POL-01 and FND-01.<br>The other additions are P. No C / P marker changes. Section 4.5: an ordinary protected write takes `disclosure_revision` `FOR SHARE`. An access change takes it `FOR UPDATE` as its first lock, then increments it. Section 7.5: the packet 038 operator commands. Old text is in "Superseded by packet 036" and "Superseded by packet 036 and packet 038" notes | 4.5, 7.5, 8, 9.1, 10.2 |
| Packet 051, DEC-48 (2026-12-14) | Session-bound reads. Section 4.1: the CSRF token goes on every API request, reads included. A read with a missing or wrong token gets `401 session_changed`. `GET /api/v1/me` is exempt. Section 10.2: the `session_changed` problem type. All additions are P. No C / P marker changes. Old text is in a "Superseded by DEC-48" note | 4.1, 10.2 |
| Packet 066, DEC-51 (2026-12-19) | The optional public origin of the `dev` profile for a demo behind an access gate. LOCAL-01 gets a C (DEC-51) sentence. Section 12.3: the variables `PM_DEV_PUBLIC_ORIGIN`, `PM_DEV_PUBLIC_HOST` and `PM_DEV_BIND_ADDRESS`, and a C (DEC-51) production start-up check. Section 12.8: two C (DEC-51) bullets and the P implementation of packet 066. No C / P marker changes. Old text is in a "Superseded by packet 066" note | 12.3, 12.8 |
| DEC-52 (2026-12-20) | The Increment 3 design answers of David Tidey (spec 065). C (DEC-52.1, DEC-52.2): ADR-0008 is Accepted, and Procrastinate is pinned as `procrastinate==3.12.0`. C (DEC-52.3, DEC-52.13): the comment rules and the comment limit. C (DEC-52.14): the grouped live event of the CF-10 job. C (DEC-52.15): the session-bound position store of KX-07. P (spec 065, DEC-52.16): the comment, field and job tables and the lock step of field definitions. Also the team board topic, the `comments` change, the outbox purge cursor and the `worker` design. Section 6.1: the client purge of a `comments` change. The cursor condition of the outbox purge applies only when the jobs consumer exists. The CF-10 first job is P. Section 7.2: the CF-10 retry rules, and the purge rows name the API process and, when it exists, the cursor of the jobs consumer. The documents describe the decided design, not built behaviour. Section 7: the introduction and a separate row for the notification retention purge name the API process. Section 5.1 (`outbox`) and section 16.1 (N-009): when the jobs consumer exists, the purge keeps the rows after its cursor. Old text of sections 5.1, 7.2 and 16.1 is in "Superseded by DEC-52.16" notes. No existing C / P marker changes | 3.2, 4.5, 5.1, 5.2, 5.5, 6.1, 6.6, 7.2, 12.1, 16.1 |
| Packets 073–102, DEC-53 (2026-12-24) | The documents now describe what packets 073–102 built. Section 4.5: the comment, field, audit and people actions, the runtime grants of revisions `0011` and `0012`, the built field locks and the bulk timeouts. Section 5.1: revisions `0011`, `0012` and `0013`, the status and comment notifications and the DEC-53.1 retirement rule (C). Sections 5.2 and 5.3: the built definitions, values, person values, card fields, team board order and custom field filters and sort. Section 6: the team board topic, the `fields` change value, the payload keys of packets 087 and 088, the position store and the client purges. Sections 9.1 and 10.1: the web files and the modules. Section 10.2: the new problem types and the team board, comment, field, bulk and administration routes. Section 12.3: `PM_COMMENTS_ENABLED`. Nothing to record for packets 069, 070, 071, 072, 074, 078, 080, 083, 090 and 092. The worker, the CF-10 job and their tables stay design. All additions are P, except the DEC-53.1 sentence, which is C. No C / P marker changes. Old text is in "Superseded by packet" notes | 4.5, 5.1, 5.2, 5.3, 6.1, 6.2, 6.6, 9.1, 10.1, 10.2, 12.3 |
| DEC-62 (2026-12-29) | The Increment 4 design answers of David Tidey (spec 147), all option A. New C sentences cite DEC-62.n:<br>- section 4.5: the `Timeouts` (DEC-62.15), the one-transaction restore (DEC-62.13), the measurement targets (DEC-62.16) and the responsible person (DEC-62.10)<br>- section 5.1: the content limits (DEC-62.11), the risk/issue corrections (DEC-62.2) and the project history (DEC-62.12)<br>- section 5.2: the CF-11 project limit (DEC-62.9), the CF-05 RAG exemption (DEC-62.14) and the viewer field labels (DEC-62.17)<br>- sections 6.1 and 8: the grouped `project.archive_changed` event (DEC-62.8) and the archive switch (DEC-62.5).<br>P (spec 147, DEC-62.18):<br>- the `Actor` before-state fields, the new actions and their rules<br>- the new tables, columns, checks, indexes and grants of migrations `0016`–`0023`<br>- the record adapters, the `project:` topic and its `change` values.<br> The documents describe the decided design, not built behaviour. Sections 5.3 and 6.3 do not change. No C / P marker changes. No old text replaced | 4.5, 5.1, 5.2, 6.1, 8 |

### v0.7 (2026-12-02)

Applies decision DEC-30 (07-decision-register). The requester accepted the recommendations on OI-09 and OI-10. This document adds no requirement IDs. Status line and C-source statement now cite DEC-15–DEC-30.

| Item | Change | Sections |
|---|---|---|
| DEC-30.2, OI-10 | Redis dropped. PostgreSQL `LISTEN/NOTIFY` is the live-event fan-out, as the question 9 proposal describes. Redis node and edges removed from the context diagram. Redis participant removed from the sequence diagram | 2, 3.4, 6 |
| DEC-30.2 | Real-time fan-out row: Redis 7 (or Valkey), pub/sub only, replaced by PostgreSQL `LISTEN/NOTIFY`. Alternatives row now records Redis pub/sub as dropped | 3.4, 3.6 |
| DEC-30.2 | Live consumer sends `NOTIFY` with the internal message. Crash point after a Redis publish now after a `NOTIFY`. "Redis messages" are now internal live messages. Gap reads after a lost `LISTEN` connection instead of a lost Redis subscription | 5.3, 6.2, 6.4, 6.5 |
| DEC-30.2 | Redis removed from the RT-01 latency budget. A second replica also listens on PostgreSQL, which is the shared fan-out | 6.7 |
| DEC-30.2 | Degraded mode without Redis removed: `live.degraded`, `live.restored` and the outbox read when Redis returns. `/readyz` still checks PostgreSQL only. Old text in a "Superseded by DEC-30" note | 6.1, 6.8 |
| DEC-30.2 | `redis` container removed from the Compose services. Redis removed from the HTTPS row, network exposure, the Redis backup row ("Not backed up. It holds no durable data") and the local development stack. Health row: Redis status metric and live-degraded alert removed | 12.1, 12.4, 12.5, 12.8, 13 |
| DEC-30.2 | Summary decision 8: fan-out through PostgreSQL `LISTEN/NOTIFY` (C, DEC-30.2) | 18 |
| DEC-30.1, OI-09 | OI-09 closed: the High findings R-001–R-015, N-001, N-002, N-005, N-007, N-008 and N-017 join GATE-I2. Their foundation evidence added to the work before GATE-I2 | 16, 17 |
| Question 9 | Closed by DEC-30.2 | 17 |
| ADR-0008 | Live consumer, validation 2, 4 and 9 revised for DEC-30.2 | ADR-0008 |

### v0.6 (2026-12-02)

Applies the re-check of the independent review (`work/openai-recheck-raw.md`) as triaged in `work/openai-recheck-triage.md`, and decision DEC-29 (07-decision-register). The requester approved the triage in full. This document adds no requirement IDs. It refers to the new open items OI-09 and OI-10.

Status line and C-source statement now cite DEC-15–DEC-29. External document review is closed (DEC-29.7). The STE-based (advisory) pass came after this entry. Refer to the section "STE-based (advisory) language pass, 2026-12-02".

| Item | Change | Sections |
|---|---|---|
| DEC-29.1 (S1) | Live events are invalidation-only: identifiers and a coarse change type, never field values. Sent only to recipients entitled to read the task in its old or new scope. The client refetches through REST. Field filtering in the hub, delivered sets, resume tokens, replay, the resync rule and the replay-to-live handoff are removed. After a reconnect, the client refetches its open views | 1, 3.3, 4.5, 5.3, 6, 9.1, 10.1, 10.2, 12.1, 12.5, 13, 16, 18 |
| DEC-29.2 (S2) | Export files stored in the unlogged `export_file` table. Publication is one transaction with the attempt and revision checks. Expiry is a `DELETE`. Export volume, rename step, per-attempt volume paths, orphan clean-up and the `export-files` queue removed | 2, 3.4, 5.1, 5.5, 7, 12.1, 12.5, 13, 17, 18, ADR-0008 |
| DEC-29.3, N-001, R-003 | Check against committed access state immediately before each frame is handed to the socket, ordered by the `disclosure_revision` row lock. Accepted in-flight boundary. "Observed revision" release boundary removed. Closure deadline kept for subscriptions only | 6.3, 6.4 |
| DEC-29.4, N-002 | One lock order, stated once (section 4.5). No lock upgrades. Sections 5.3 and 7.5 refer to it | 4.5, 5.3, 7.5, 18 |
| DEC-29.5, N-017 | URLs and return state hold IDs only. Browser state cleared on sign-out or account switch before the client renders anything. `no-store` | 3.3, 4.1, 6.6 |
| DEC-29.6, R-033 | Hourly display-ID high-water mark in the off-host security log. Restore sets each sequence to the mark plus 1,000 | 5.4, 7.2, 12.5, 13, 18 |
| DEC-29.7 | New section 16.1 lists the engineering items R-017, R-021, R-022, R-023, R-034, R-038, N-004, N-006 and N-009 for the foundation spike | 16.1 |
| N-003 | Global access signals stay inside the server. `view.refetch` only for affected authorised views, also for Portfolio viewers | 6.4, 6.6 |
| N-005, N-022 | No longer apply: no delivered sets and no resume. The client does not deduplicate by event ID | 6.3, 6.5 |
| N-007, N-008 | Removed with the volume (DEC-29.2). Attempt claim made monotonic. Failure updates fenced by attempt | 7.3 |
| N-009 | No longer applies: there is no replay consumer. The outbox purge deletes only rows that both relay consumers passed. Remaining test in section 16.1 | 5.1, 5.5, 7.2, 16.1 |
| N-013 | Test range in section 6.5 corrected to AT-100–AT-111 | 6.5 |
| N-018 | Container and process counts stated separately. The export worker runs one worker process | 12.1 |
| N-019 | Three export milestones: feasibility before Increment 2, resource budgets before Increment 6, supported maxima from the Increment 6 tests before release | 7.4, 16 |
| R-014 | "Never discard unsaved text" removed where it conflicts with AC-29 | 6.6 |
| R-050 | Live message schema reduced to identifiers and change types | 6.1, 10.2 |
| Question 9, OI-10 | Redis optional. Proposal: PostgreSQL `LISTEN/NOTIFY` as the fan-out, and drop Redis (P, OI-10). Question 4 closed by DEC-29.2. OI-09 added | 3.4, 3.6, 6.7, 12.1, 17 |

### v0.5 (2026-12-02)

Applies the independent review (`work/openai-review-raw.md`) as triaged in `work/openai-review-triage.md`, and decision DEC-28. Where the triage differs from the raw recommendation, the triage applies. This document adds no requirement IDs. It refers to the new IDs owned by the requirement documents: LIF-03, D-06, CF-16, CF-17, RCF-07, EX-02, RP-09, AC-28, AC-29, OPS-03, OPS-04, DEC-28 and AR-01. Status line and C-source statement now cite DEC-15–DEC-28.

| Finding | Change | Sections |
|---|---|---|
| R-001 | `pos` (formerly `seq`) stays inside the server. Opaque, session-bound resume tokens, refreshed on each heartbeat. Resync rule that hidden events cannot change. Replay test with and without hidden traffic | 6.2, 6.5 |
| R-002 | `task.left_board` only for task IDs in the subscription's delivered set. Otherwise a counts-only update, never an event that names the task | 6.3, 6.5 |
| R-003 | Release boundary: revision check before each frame is released. Access-change signal through PostgreSQL, independent of the relay. Closure deadline of 5 seconds. Fail closed | 6.3, 6.4, 7.5, 13 |
| R-004 | RAG history uses an owner-and-administrators audience, evaluated against the current owner. Corrects the v0.4 entry, which gave it a project-readers audience | 5.1 |
| R-005 | Ranks are server-only: no rank in responses, cursors or events. Reorder events carry the recipient's readable predecessor and are sent only when that position changes. No rerank event | 5.1, 5.3, 6.3, 6.6, 10.2 |
| R-006 | JOB-04 triggers add promotion and project/task archive or restore, including parent effects (AC-25 is authoritative). Revision checked at request, snapshot, publication (under lock, with the actor) and download | 5.2, 7.3, 7.5 |
| R-007 | DEC-28.1: a project move removes the old project's custom values from the task. Administrator audit only (CF-17) | 5.2 |
| R-009 | AC-28: authority re-read and checked inside the write transaction, ordered against access and lifecycle changes by the disclosure-revision row lock | 4.5, 5.1 |
| R-010 | `xmin` gate removed. `pos` allocated just before commit under a short advisory lock. Trade-off stated. Read-only export snapshots cannot delay live events | 6.2, 13, ADR-0008 |
| R-011 | DEC-28.2: supported maximum per report and mode (EX-02). Refused at request with a clear message. Never a partial file | 7.4, 7.5 |
| R-012 | DEC-28.5: restore runbook run by the development operational lead. Access-administration events replayed from the off-host security log. Fresh sign-in (OPS-03) | 4.3, 12.5, 13, 14 |
| R-013 | OPS-02 automation option checks user status and app assignment separately, with alerting | 4.4 |
| R-014 | Client purge on access loss, sign-out and account switch (AC-29) | 6.6 |
| R-015 | Render subprocess with no database credentials, no network and input over a pipe. Separate container only as a fallback | 2, 7.6, 12.1, 14, 17 |
| R-016 | DEC-28.7: `portfolio` topic and dashboard hint removed (RP-08 withdrawn) | 6.1, 6.6 |
| R-017 | Stable event IDs. Two relay consumers with persisted cursors. Job creation and cursor commit together. Crash points defined. Replay-to-live handoff | 5.1, 6.2, 6.5, 7.1, ADR-0008 |
| R-018 | Export file clean-up runs in the export worker, which has the mount. API mount read-only. Expiry enforced at download | 2, 3.4, 5.5, 7.2, 7.5, 12.1 |
| R-019 | Procrastinate is the only retry owner. Application lease check removed. Per-attempt paths and orphan clean-up | 5.1, 7, 7.2, 7.3 |
| R-020 | Bounded snapshot: time limits, streamed staging, byte limit, clean-up on cancellation, measured separately | 7.5, 13 |
| R-021 | Reorder carries the intended column. `409` if the task left it | 5.3, 10.2 |
| R-022 | Opaque cursors bound to their context. Paging guarantee for unchanged data. Loaded-window refetch | 5.3, 6.6, 10.2 |
| R-023 | Server returns the sorted slice. One collation. The client never sorts | 5.2, 5.3, 6.6 |
| R-024 | Non-drag reorder actions off while sorted. Sorted cross-column drop goes to the bottom on both boards | 5.3, 9.2 |
| R-025 | Server-only rank generation. npm rank library and shared fixture dropped. Column lock order and retry. Repair only if measured | 5.3, 7.2, 9.2, 16 |
| R-026 | LIF-03 checked inside write transactions, including reorders | 4.5, 5.3 |
| R-027 | CF-10 conversion and option remap in one transaction. No mixed state | 5.2 |
| R-030 | DEC-28.3: person field cardinality (at most 20) and picker projection without email (CF-16) | 5.2 |
| R-032 | DEC-28.4: sequential display-ID inference recorded as AR-01 | 5.4, 17, 18 |
| R-033 | Display-ID sequences advance by 1,000 after a restore (OPS-03) | 5.4, 12.5 |
| R-034 | CSV formatter applies RP-09 | 7.5, 14 |
| R-035 | SES-01 idle tolerance, multi-tab behaviour and the meaning of the marker | 4.3 |
| R-036 | Bootstrap command as an operator-only exception, with last-administrator recovery (AC-16) | 4.2 |
| R-037 | `/auth` routes, single origin, proxy trust, local HTTPS origin with the production routes | 2, 4.1, 12.1, 12.8 |
| R-038 | WebSocket limits, bounded queues and slow-client handling | 6.1, 6.8, 13, 14 |
| R-039 | Telemetry redaction (OPS-04) in proxy, application and error logs. `no-store` on authenticated responses | 10.2, 12.1, 13, 14 |
| R-040 | `/readyz` depends on PostgreSQL only. Live-degraded mode without Redis. Start-up catch-up | 6.2, 6.8, 7.2, 12.1, 13 |
| R-041 | One live-update pass metric (04). Commit-to-send is a component timing | 6.7, 13 |
| R-043 | DEC-28.6: one API replica. Activity partitioning, Helm, rolling-deploy automation and extra observability services deferred | 3.6, 5.1, 5.5, 6.7, 7.2, 12.1, 12.2, 12.7, 13, 17, 18 |
| R-044 | Section 16 separates the design proof before GATE-I2 from the Increment 2 build | 16 |
| R-045 | DEC-27 items shown as C: multi-person sort and `P-`/`RI-` prefixes. OI-05 scope points to 07 | 5.3, 5.4, 17, 18 |
| R-049 | Display-ID lookup follows FND-01. API uses canonical UUIDs | 5.4, 8 |
| R-050 | DEC-19 interpreted as one documented service boundary. Versioned `live/v1` message schema | 6.1, 10.1, 10.2 |
| R-055 | JOB-02 prerequisite named as "before Increment 6 starts" | 7.4 |

### v0.4 (2026-12-02)

| Area | Change |
|---|---|
| Decisions | Revised for DEC-20–DEC-26. Status line and C-source statement now cite DEC-15–DEC-26 |
| Build vs buy | Section 1, section 3.6 and decision 0: build is C (DEC-20). ADR-0000 is Accepted: build. Its evaluation plan is withdrawn history |
| Migration | Remaining "replaces Monday.com" statement replaced by DEC-25 (no migration). Kept as a history note |
| Scope | Section 1 lists manual card order, board Sort by, the manual RAG rating and display IDs |
| Data model | `project` gains `rag`, `rag_reason`, `rag_set_at` and `rag_set_by`. RAG changes go to `activity` as project history, with a project-readers audience. `task` gains `project_board_rank` and `team_board_rank`. ER label renamed to "project custom fields" |
| Ordering | Section 5.3 rewritten: fractional-index ranks per board and column (`COLLATE "C"`, `id` tie-break, one pinned algorithm in Python and npm with a shared fixture), rank reset rules, reorder endpoint (no revision check, last write wins, live event), Move to top/bottom on the server, nightly rebalancing (DEC-23). Board Sort by with per-column keyset pagination and CF-15 sort keys (DEC-24) |
| Custom fields | DEC-21 note: custom date and select fields have no system behaviour. Report-table sorting by custom fields withdrawn, because DEC-24 limits custom-field sorting to boards |
| Display IDs | Task format `T-` is C (DEC-26). Project `P-` and risk/issue `RI-` prefixes proposed. Search accepts IDs with or without the prefix |
| Real-time | `task.reordered` and `board.column_reranked` events. Per-recipient check applies to reorders (AT-92) |
| Background work | Nightly rank rebalancing job added (also in ADR-0008) |
| API | Reorder and board sort conventions added to section 10.2 |
| Open questions | OI-01, OI-02, OI-03, OI-06, OI-07 and OI-08 closed. OI-05 extended. New architecture questions on display-ID prefixes, cross-board rank placement and multi-person sort |

### v0.3 (2026-12-02)

| Area | Change |
|---|---|
| Document set | Architecture became document 05 of the document set split from specification v1.11. It absorbs specification sections 13 and 14 (technical parts) and the section 36 engineering contracts. Requirement IDs that live in requirement documents are referenced, not restated |
| Scope | Aligned with DEC-18. Removed calendar, timeline, automations, attachments, object storage, ClamAV, SMTP, Monday.com import, saved views, PWA, presence, recurring items, reminders, formula/relation fields and undo. Monday.com replacement statement recorded as OI-01 |
| Stack | DEC-15 recorded as C with a superseded note for the specification's Django/HTMX stack. Python 3.13 → 3.14. Added WeasyPrint, Jinja2 and import-linter. Removed Tiptap. Version and maintenance policy added |
| Identity | Adopted the specification model. It has the org authorization server, scopes `openid profile email`, no groups claim and no refresh token. It also has the ID-01 issuer/subject key with Authlib, Portfolio viewer at first sign-in, local roles and explicit administrator bootstrap. Removed the Okta-group-to-role mapping |
| Authorisation | Removed the workspace/board role model. The AC catalogue in 03-access-control is the permission model. Added POL-01–POL-03 with field-level response filtering and an import-linter boundary |
| Sessions | Moved from Redis to PostgreSQL. SES-01 implementation with two clocks, an explicit client interaction marker and server activity classes |
| Leavers | Hourly Okta status sync changed from a phase-1 feature to an unapproved automation option for OPS-02 (OI-04). Refresh-token check removed |
| Data model | Replaced workspace/board/group/item/view/automation/attachment/dependency entities with the model of 01-work-management. Added field definitions, JSONB custom values on project, task and risk_issue, protected revisions, export jobs, disclosure revision and sessions. "Custom columns" renamed "custom fields" |
| Ordering | KX-04 entry-time order. Fractional indexing kept only as a conditional note for OI-03 |
| Concurrency | Per-field last-write-wins replaced by CON-01 revisions |
| Real-time | Rewritten for DEC-17. The new text covers subscriptions, a relay that reads only committed transactions, relay-assigned `seq` and per-recipient authorisation (AC-27). It also covers access-change handling, outbox-based catch-up and Redis loss recovery, and client rules RT-02–RT-07 |
| Background work | Procrastinate implements JOB-01–JOB-04. Added export worker, JOB-01–JOB-05 text, all jobs created through the outbox. Removed reminders, automations, imports, attachment processing |
| API | Section 10 now holds the API-first internal conventions (DEC-19). Section 11 kept as a later design. PATs, service accounts, webhooks and the Python client removed from the plans |
| CSP | CSP-01 revised for a React SPA. HTMX settings removed |
| Deployment | Single VM with the specification's starting resources. Separate database VM is an option. Redis pub/sub only. Export volume. Network exposure moved to section 12.4. LOCAL-01/LOCAL-02 with Dex replace `mock-oauth2-server` |
| Recovery | Targets aligned with the specification: RPO 24 hours and RTO 4 business hours (C). pgBackRest kept as a P design that exceeds them. Restore runbook adds session deletion and access reconciliation |
| Quality goals | Aligned with the specification. Kept "feels instant" for optimistic UI and the 1-second collaboration goal |
| Delivery | Phases 0–4 replaced by a pointer to the increments in 06-delivery-and-acceptance |
| Open questions | Rewritten. References OI-01–OI-05 in 07-decision-register |

### v0.2 (2026-12-02)

| Area | Change |
|---|---|
| Build vs buy | Added section 1 "Build vs buy" and decision 0, pointing to the new ADR-0000 |
| Job queue | arq (maintenance-only since October 2025) replaced by Procrastinate on PostgreSQL. Separate scheduler process removed (ADR-0008). psycopg 3 chosen as the database driver |
| Real-time | Events now go through the transactional outbox and a single relay, so they are published in order and survive crashes. Reconnect catch-up replays activity by sequence number and does not refetch the board (section 6) |
| Data model | JSONB per-key update rule, column delete/type-change jobs, cursor pagination on custom columns, time zones, subitems as open question (5.2). Clarified the difference between `version`/`ETag` and per-field last-write-wins (5.4). Added undo scope (5.5). Activity partitioning and retention, and the `outbox` entity (5.1) |
| Ordering | `COLLATE "C"`, `id` tie-break and library compatibility test for fractional indexes (5.3) |
| Security | Leaver handling before SCIM: hourly Okta status sync and refresh check on session renewal (4.1, 11.2). Upload quarantine before ClamAV scan (14). Rate limiting moved into the application (11.5, 14) |
| Okta | Noted that client credentials need API Access Management (11.2, open question 11) |
| Storage | MinIO no longer the default (open-source edition in maintenance mode). Prefer the organisation's S3-compatible service. Files served through the proxy at `/files` so presigned URLs work while storage stays internal |
| Operations | Redis needs no persistence or backup. ClamAV container and RAM added. Deployment and expand/contract migration rules (12.6). GlitchTip preferred over self-hosted Sentry. Job and outbox metrics (13). PostgreSQL 17 → 18 |
| Consistency | SCIM is phase 3 everywhere. WebSockets run inside the API process. Webhooks consistently phase 3 |
| Phasing | Phase 1 API slimmed: service accounts, `admin` scope and the Python client moved to phase 2 |
| Scope | Added data-volume design target (section 1) and open questions 10–13 |

### STE-based (advisory) language pass, 2026-12-02

This pass changes the form of the text, not its content. The result is STE-based (advisory), against ASD-STE100 Issue 9. It is **not STE-compliant**.

- **Level and mode:** advisory level. The checker ran in descriptive mode (`ste_check.py --mode descriptive`) with the shared technical-term list of the STE brief. The procedural blocks (restore runbook steps in section 12.5, engineering tasks in section 16.1) were examined by hand against the 20-word limit.
- **Checker counts (errors / review findings):** before the pass, 74 / 309. After the pass, 2 / 231. The "after" counts do not include this section.
- **Remaining errors:** 2 false positives. "each have `custom_values …`" (section 5.2) is not a perfect tense. "fractional-indexing" (section 5.3) is a hyphenated technical noun.
- **Remaining review findings:** each was examined and accepted. Most are of these types:
  - passive voice where the text does not state the actor (rule 3.6)
  - "-ing" words used as nouns, labels or headings (rule 3.5)
  - noun uses of "check", "test" and "last" (rule 1.2).
- **Integrity check (script):** requirement IDs, C/P/O markers and revision markers are the same before and after the pass. Headings, table rows and columns, code blocks, mermaid diagrams and code spans are also the same. Line endings stay CRLF.

**Kept technical nouns and verbs (TN/TV).** These are in addition to the list of the STE brief:

- live updates: refetch, invalidation, debounce, live hub, relay consumer, fan-out
- order and paging: reorder, rank, cursor, keyset, rollback
- exports: render, renderer, snapshot, sandbox, `tmpfs`, compare-and-set, purge
- other terms: idempotent, deprovision, allowlist, build-vs-buy, Django admin (product name)
- UI labels: Sort by, Move to, Return to board, Refresh.

**Deliberate deviations:**

- British spelling (organisation, authorisation, behaviour, colour) stays, because the requester's organisation uses British English.
- Each requirement statement stays as one paragraph, also when it has more than 6 sentences. This applies to ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, CSP-01 and LOCAL-01. Thus the scope of each ID stays clear. In JOB-04, only the long trigger enumeration moved to a vertical list.
- The paragraph "Supported maximum (C, DEC-28.2. Detail P)" in section 7.4 stays as one paragraph (8 sentences), because it mixes C and P text.
- C text received structural changes only. Thus some words that STE does not approve stay in C text: "get" (sections 5.4 and 6.1), "above" (section 7.4) and "checks" as a verb (section 6.3).
- The heading "Build vs buy" stays, because headings are cross-referenced. The term "build-vs-buy" stays as one hyphenated term.
- Text in quotation marks in "Superseded" notes is not changed. Outside the quotation marks, these notes received structural changes only.
- In prose, "sign-out" replaces "logout" (sections 4.1, 4.3 and 12.8), and "administration" or "administrator" replaces "admin". Routes, commands, scopes and code (`/auth/logout`, `pm admin bootstrap`, `admin`) are not changed.
- References to locations use "refer to", "previous item", "next item" or "later in this section" in place of "see", "above" and "below".

**Changed C statements (structural changes only).** The approver must check each row.

| ID | Before | After |
|---|---|---|
| Section 1, first-release scope (C, DEC-18) | Not in the first release (DEC-18): calendar, timeline/Gantt and other view types, automations, formula and relation fields, task dependencies, file attachments, recurring items, time tracking, forms, email notifications, a PWA, saved personal views and Monday.com import. | The same 12 items as a vertical list after "Not in the first release (DEC-18):". No item changed. |
| Section 1, quality goal 2 (C, DEC-17, RT-01) | … appear for other users viewing the same board, task or project … | … appear for other users who view the same board, task or project … |
| Section 1, Build vs buy (C, DEC-20) | Its evaluation plan is withdrawn and kept only as history. | Its evaluation plan is withdrawn. It stays only as history. |
| Section 5.4, display numbers (C, DEC-26, DEC-27(7)) | … is a short number from a PostgreSQL sequence, shown with the prefix `T-`, for example `T-1042`. | … is a short number from a PostgreSQL sequence. It is shown with the prefix `T-`, for example `T-1042`. |
| Section 5.4, display numbers after a restore (C, DEC-29.6) | … plus 1,000 before the service reopens, so a number that users already saw is not issued again (C, DEC-29.6, …). | … plus 1,000 before the service reopens. Thus a number that users already saw is not issued again (C, DEC-29.6, …). |
| Section 6.3, entitlement rule (C, DEC-29.1) | The hub sends an event to a recipient only if the recipient is entitled to read the task in its old or its new scope at send time. | The hub sends an event to a recipient only if the recipient is entitled to read the task at send time. This entitlement can be in the task's old scope or in its new scope. |
| Section 6.3, entitlement rule (C, DEC-29.1) | Naming such a record is not a disclosure, even if the recipient never loaded it (03-access-control AC-27). | When an event names such a record, this is not a disclosure, even if the recipient never loaded it (03-access-control AC-27). |
| Section 6.3, check before send (C, DEC-29.3) | … or it waits until the frame has been handed over. | … or it waits until the writer hands over the frame. |
| Section 6.3, accepted boundary (C, DEC-29.3) | … based on a revision that the hub has observed. | … based on a revision that the hub observed. |
| Section 6.6, browser state (C, DEC-29.5) | … until the client has confirmed the current session. If the session has ended or belongs to another user, … | … until the client confirms the current session. If the session ended or belongs to another user, … |
| Section 7.3, publication (C, DEC-29.2) | A slow attempt that Procrastinate has replaced fails the compare-and-set, because `attempt` has moved on. | A slow attempt that Procrastinate replaced fails the compare-and-set, because `attempt` changed. |
| Section 18, decision 2 (C, DEC-15) | FastAPI + React, keeping Python, Tailwind CSS, PostgreSQL and Docker Compose | FastAPI + React. Python, Tailwind CSS, PostgreSQL and Docker Compose stay |

The "Superseded by DEC-15" note in section 3.1 is now two paragraphs. Its quotation did not change.

**Modal verbs.** The pass mapped each modal verb by the table of the STE brief:

- "may read", "may build" (section 4.5): permission, now "can".
- "may not change" (section 4.5) and "may not edit" (section 5.2): prohibition, now "must not". The requester must check these two. The source possibly means "is not permitted to", which STE can also write as "cannot".
- "may have lost part of it" (section 6.4): possibility, now "possibly lost part of it".
- "would show" (section 6.6, AC-29): now "can show". The requester must check this condition.
- "would need", "would also listen" (sections 6.7 and 17): now a condition with "will" ("If there is a second replica, it will …").
- "would use" (section 11.2): now "will use".
- "would otherwise make" (section 12.7): now "where, without it, a change can make".
- "could reveal" and "could … be released" (Superseded notes in sections 6.3 and 6.5): possibility, now "can possibly". The requester must check these two, because they describe a design that is no longer in use.
- The mermaid diagram in section 6 keeps "may this recipient read". Diagrams are not in the scope of this pass.

---

## 20. Changes from specification v1.11

### Content moved here

| Specification v1.11 section | Moved to |
|---|---|
| §13 Application architecture and technology | Sections 3.1 (stack decision, superseded note), 3.2–3.6 |
| §14 Linux deployment and maintenance (technical parts) | Sections 12.1, 12.3, 12.7. Operations ownership and policy are in 04-non-functional-and-operations |
| §36 ID-01 | Section 4.2 |
| §36 SES-01 (implementation) | Section 4.3. The policy level is in 04-non-functional-and-operations |
| §36 POL-01, POL-02, POL-03 | Section 4.5 |
| §36 CON-01 | Section 5.4 |
| §36 JOB-01–JOB-05 | Sections 7.3–7.6 |
| §36 CSP-01 | Section 9.4 |
| §36 LOCAL-01, LOCAL-02 | Section 12.8 |

### Requirements revised or added

| ID | Change | Decision |
|---|---|---|
| §13 stack (C) | Superseded: FastAPI + React instead of Django, templates, HTMX and Gunicorn. Old text kept in a superseded note | DEC-15 |
| ID-01 | Authlib instead of mozilla-django-oidc. Application code owns lookup and creation | DEC-15 |
| SES-01 (implementation) | Explicit client interaction marker and server activity classes. Live traffic never counts as activity. Live connections close at session end | DEC-15, DEC-17 |
| POL-01 | "HTMX fragment" replaced by API endpoint. Added field-level response filtering, custom fields and live events | DEC-15, DEC-16, DEC-17 |
| POL-02 | Generic Django admin wording replaced by a rule against bypassing administration tools. Live events added to negative tests | DEC-15 |
| POL-03 | Custom field filters and groupings use the same selectors | DEC-16 |
| CON-01 | Unchanged. Implementation note added (ETag, `If-Match`, `409`) | — |
| JOB-01 | Implemented with Procrastinate. Django image wording replaced. Redis not used for jobs | DEC-15 |
| JOB-02 | Unchanged. Implementation note added | — |
| JOB-03 | Unchanged. Implementation note added | — |
| JOB-04 | Mutation list extended with custom field "Contributors only", retire and restore changes | DEC-16 |
| JOB-05 | Unchanged. Implementation note added | — |
| CSP-01 | HTMX settings removed. SPA rules added | DEC-15 |
| LOCAL-01 | Authlib flow named. Same rules otherwise | DEC-15 |
| LOCAL-02 | Unchanged | — |
| §13 build by the internal team (C) | Confirmed as a decision. ADR-0000 Accepted: build. Evaluation plan withdrawn | DEC-20 |
| KX-04, KX-10, KX-11, CF-15 (01-work-management) | Implemented by rank columns per board, the reorder endpoint, nightly rebalancing and board Sort by (section 5.3). Requirement text is in 01-work-management | DEC-23, DEC-24 |
| PR-05 (01-work-management), M-09 (02-reporting) | Implemented by RAG columns on `project` and project history in `activity` (sections 5.1, 5.4) | DEC-22 |
| KX-02, FND-01 display ID | Task display ID `T-` from a sequence. Project and risk/issue prefixes proposed (section 5.4) | DEC-26 |
| SC-01 (01-work-management) | Monday.com replacement statement removed. No migration | DEC-25 |
| JOB-02 | Supported maximum per report and mode by reference to EX-02. Prerequisite named as Increment 6 (added 2026-12-02) | R-011, R-055, DEC-28 |
| JOB-02 | Three export milestones: design feasibility before Increment 2, resource budgets before Increment 6, supported maxima from the Increment 6 tests before release (added 2026-12-02) | N-019 |
| JOB-01, JOB-03 implementation | Export files stored in PostgreSQL and published in one transaction with the attempt check. Monotonic attempt claim. Contract texts unchanged (added 2026-12-02) | N-007, N-008, DEC-29 |
| JOB-04 | Trigger list extended with promotion and archive or restore, including parent effects. Revision captured at request (added 2026-12-02) | R-006 |
| SES-01 (implementation), POL-01–POL-02 implementation, JOB-01, JOB-03, JOB-05 implementation notes | Revised for the independent review. Contract texts unchanged (added 2026-12-02) | R-009, R-012, R-015, R-018–R-020, R-035 |
