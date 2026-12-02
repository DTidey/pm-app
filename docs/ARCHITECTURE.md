# Project and Portfolio Management Service — Architecture

| | |
|---|---|
| **Document** | ARCHITECTURE.md — part of the Project and Portfolio Management Service document set (number 05 in the document map) |
| **Status** | Draft v0.4 — for review (revised for decisions DEC-15–DEC-26) |
| **Date** | 2026-12-02 |
| **Owner role** | Technical lead |
| **Changes** | See section 19 (change log) and section 20 (changes from specification v1.11) |
| **Scope** | Technical architecture, technology choices and the engineering contracts ID-01, POL-01–POL-03, CON-01, JOB-01–JOB-05, SES-01 (implementation), CSP-01, LOCAL-01 and LOCAL-02. Functional and policy requirements live in the requirement documents `requirements/00`–`07`. This document refers to their IDs and does not restate them. |

**Requirement status in this document.** C, P and O have the meanings defined in 00-overview. Technical design in this document is **P** (proposed for review) unless it is marked C. C items come from confirmed specification rules or from decisions DEC-15–DEC-26 (07-decision-register).

---

## 1. Context and goals

We are building an internal web service for one organisation to capture projects, manage project and operational tasks on Kanban boards, and report on the portfolio. The requirements are in the document set that was split from the Requirements and Functional Specification v1.11 (see 00-overview).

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

Not in the first release (DEC-18): calendar, timeline/Gantt and other view types, automations, formula and relation fields, task dependencies, file attachments, recurring items, time tracking, forms, email notifications, a PWA, saved personal views and Monday.com import. External API access is deferred (DEC-19, section 11).

### Constraints

| Constraint | Value |
|---|---|
| Users | C: about 50 contributors and 200–300 portfolio readers, with 20–30 active users combined (04-non-functional-and-operations) |
| Design workload | P: 350 accounts, 30 mixed active users, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board (04-non-functional-and-operations, 06-delivery-and-acceptance FIX-02). This is a test workload, not a business limit |
| Identity | C: Okta sign-in (04-non-functional-and-operations, AU-01) |
| Hosting | C: Linux with Docker Compose. Access only from the organisational network or VPN |
| Languages | C: Python and PostgreSQL. TypeScript for the web client (DEC-15) |
| Team | C: The internal development team builds the service with AI tools and operates it (DEC-15 retains this) |

### Quality goals (in priority order)

1. **Feels instant.** The UI shows the result of a user action at once (optimistic update) and does not wait for the server. Local feedback appears in under 100 ms. The server targets for saved acknowledgement and page loads are in 04-non-functional-and-operations.
2. **Collaborative.** Changes made by one user appear for other users viewing the same board, task or project within about 1 second (C, DEC-17, RT-01).
3. **Secure by default.** Okta sign-in only. One server policy boundary for every request, response field and live event (POL-01, 03-access-control AC-27). Auditable changes.
4. **Recoverable.** C: recovery point objective (RPO) 24 hours and recovery time objective (RTO) 4 business hours (04-non-functional-and-operations). The proposed backup design exceeds these targets (section 12.5).
5. **Simple to operate.** A small team can run the service on one VM with Docker Compose.
6. **Easy to extend.** New custom field types need no database schema change. One documented API serves the UI now and other programs later (DEC-19).

### Non-goals (for now)

- Multi-tenant SaaS. The service is for one organisation.
- Native mobile apps and a PWA (DEC-18). The web UI is responsive (04-non-functional-and-operations).
- Offline editing.
- Access for other programs (DEC-19). Section 11 keeps the design for later.

### Build vs buy

C (DEC-20): build the service. There is no build-vs-buy evaluation. ADR-0000 is **Accepted: build**. Its evaluation plan is withdrawn and kept only as history. This document is the plan of record for the build.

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
        PG[(PostgreSQL 18<br/>data, sessions, jobs, outbox)]
        RD[(Redis 7<br/>pub/sub only)]
        EV[(Private export volume<br/>temporary files)]
    end

    OKTA[Okta<br/>org authorization server]

    B -- HTTPS --> RP
    RP -- /api/v1 --> API
    RP -- /api/v1/live WebSocket --> API
    RP -- static assets --> B
    API <--> PG
    API <--> RD
    API -- authenticated downloads --> EV
    WK <--> PG
    WK -- publishes events --> RD
    EW <--> PG
    EW --> EV
    API <-- OIDC code flow --> OKTA
    WK -. optional OPS-02 automation, not approved .-> OKTA
```

**Shape:** a **modular monolith**. There is one Python codebase and one deployable image. It runs as three kinds of process:

- the API, which also serves the WebSocket endpoint
- the worker, which also runs periodic tasks and the outbox relay
- the export worker, which renders PDFs and CSVs one at a time (JOB-01).

At this scale, microservices add operating cost and no benefit. Internal modules have clear boundaries.

There is no object storage, no virus scanner and no SMTP relay. Attachments and email notifications are out of scope (DEC-18).

---

## 3. Technology stack

### 3.1 Stack decision (C, DEC-15)

C: Use **FastAPI + React**. Retained from the specification: Python, Tailwind CSS, PostgreSQL, Docker Compose on Linux, one application with shared business rules, built and maintained by the internal team with AI tools.

> **Superseded by DEC-15.** Specification v1.11 section 13 (C): "Adopt Python/Django, Django templates with HTMX, Tailwind CSS, PostgreSQL, Gunicorn and Docker Compose on Linux. Keep one application with shared business rules." The decision table in specification section 18 recorded the same stack. DEC-15 replaces Django, Django templates, HTMX and Gunicorn. The other items stay.

Accepted cost (DEC-15): the team must build the administration screens, because there is no Django admin. The team maintains a TypeScript front end and its build toolchain.

### 3.2 Backend

| Concern | Choice | Why |
|---|---|---|
| Language | **Python 3.14** (P) | Team preference, mature ecosystem |
| Web framework | **FastAPI** | Async, typed with Pydantic, generates OpenAPI, native WebSockets |
| ASGI server | **Uvicorn** (standalone workers, or under Gunicorn as a process manager) | Production-proven. Gunicorn is optional after DEC-15 |
| ORM / SQL | **SQLAlchemy 2.0** (async) | Mature and explicit. Works well with PostgreSQL features such as JSONB |
| Migrations | **Alembic** | Standard partner to SQLAlchemy |
| Validation | **Pydantic v2** | Request and response schemas, per-field-type validation of custom field values |
| OIDC client | **Authlib** | Maintained OIDC library. ID-01 adds the identity rules (section 4.2) |
| Background jobs | **Procrastinate** (PostgreSQL-backed, async) | Implements JOB-01–JOB-04 with durable jobs in the main database and no broker. See ADR-0008 |
| PostgreSQL driver | **psycopg 3** (async) | Required by Procrastinate. One driver for the application and the job queue |
| PDF rendering | **WeasyPrint** (pinned, patched release) | Under JOB-05 (section 7.6) |
| Templates for PDF | **Jinja2** with autoescape | Trusted application templates only (JOB-05) |
| Packaging | **uv** | Reproducible, locked dependencies |
| Lint / format / types | **Ruff**, **mypy** (or pyright), **import-linter** | import-linter enforces the policy boundary (POL-02) |
| Tests | **pytest**, **pytest-asyncio**, **testcontainers** (real PostgreSQL) | |

### 3.3 Frontend

| Concern | Choice | Why |
|---|---|---|
| Language | **TypeScript** (strict) | Type-safe end to end with the generated API client |
| Framework | **React 19** | Largest ecosystem for rich interactive UIs |
| Build | **Vite** | Fast development server. Production build has no `eval` (CSP-01) |
| Routing | **TanStack Router** | Type-safe routes. Board filters live in the URL, so Return to board restores them (01-work-management, KX-07). These are not saved personal views |
| Server state | **TanStack Query** | Caching, optimistic updates, live-event cache updates |
| Client state | **Zustand** | Small UI-only state (selection, panels, drag state) |
| Styling | **Tailwind CSS v4** (C) | Consistent, easy to theme, static CSS output |
| Components | **shadcn/ui** (on Radix primitives) | Accessible and owned by us, so it can have its own visual identity |
| Tables | **TanStack Table + TanStack Virtual** | Report tables, lists and administration screens |
| Drag and drop | **dnd-kit** | Kanban card moves. Always paired with a Move to control (01-work-management, KX-08) |
| Animation | **Motion** | Small transitions. Respects `prefers-reduced-motion` |
| Charts | **Recharts** or **ECharts** | Dashboards. The chosen library must work under CSP-01 |
| Dates | **date-fns** with time zone support | Display in Europe/London by default (04-non-functional-and-operations) |
| API client | **Generated from OpenAPI** (`openapi-typescript` + `openapi-fetch`, or Orval) | Backend and frontend contracts cannot drift |
| Tests | **Vitest**, **Testing Library**, **Playwright**, **axe** | |

Rich text is not used. Comments, descriptions and long-text custom fields are plain text (01-work-management, CO-01 P and CF-11).

### 3.4 Data and infrastructure

| Concern | Choice |
|---|---|
| Database | **PostgreSQL 18** (C: PostgreSQL. P: version 18). Holds business data, sessions, jobs, the outbox and export job state |
| Real-time fan-out | **Redis 7** (or Valkey), **pub/sub only**. No persistence and no backups. It holds no data that must survive a restart |
| Temporary export files | A **private volume** mounted only in the API and export worker. Storing files in PostgreSQL is the alternative (JOB-03, section 7.5) |
| Reverse proxy | The organisation's HTTPS proxy where available, otherwise **Nginx** (TLS, static files, WebSocket upgrade) |
| Containers | **Docker** images. **Docker Compose** for deployment (C) |
| Development identity provider | **Dex**, development profile only (LOCAL-01) |

### 3.5 Version and maintenance policy (P)

- Pin supported patch releases and lock all Python and npm dependencies.
- Name an upgrade owner. Review published support dates of Python, PostgreSQL, FastAPI, React, Procrastinate, WeasyPrint and the base image at least quarterly. Upgrade before support ends.
- FastAPI uses 0.x version numbers and has no long-term-support line. Review its release notes at each monthly dependency review.
- Confirm the complete version set before use (DEC-11).

### 3.6 Alternatives considered

| Option | Decision |
|---|---|
| Django + Django templates + HTMX (specification v1.11 stack) | Superseded by DEC-15. It suits forms and CRUD. It makes drag and drop, optimistic updates and live updates harder, and it does not give one documented API that the UI and later integrations share |
| Django + DRF / Django Ninja with a React client | Viable. Not chosen because async WebSockets are simpler in FastAPI and its typed OpenAPI output is cleaner |
| Python UI frameworks (Reflex, NiceGUI, Streamlit) | Not suitable for a polished, interactive collaborative app |
| Next.js | Server rendering is not needed behind sign-in. A static SPA is simpler on-prem |
| arq | Original choice in v0.1. Rejected: maintenance-only since October 2025 (ADR-0008) |
| Celery | Needs a broker. JOB-01 proposes no broker. Rejected (ADR-0008) |
| PostgreSQL LISTEN/NOTIFY instead of Redis pub/sub | Already used to wake the relay and the job workers. Redis stays for browser fan-out across API replicas. Revisit if removing Redis becomes attractive. Redis is not a job broker, so it does not conflict with JOB-01 |
| Adopting an existing product (Plane, OpenProject, ...) | Not evaluated. DEC-20 decided to build. See ADR-0000 (evaluation plan withdrawn, kept as history) |

---

## 4. Identity, sessions and authorisation

The identity and session **policy** is in 04-non-functional-and-operations (AU-01–AU-03, Okta settings, session and offboarding policy, SES-01 policy, OPS-02). The permission model is the AC catalogue in 03-access-control. This section describes the implementation.

### 4.1 Okta sign-in — backend-for-frontend (BFF) pattern

The **backend** is the OIDC client. The browser never holds Okta tokens. It holds only an `HttpOnly`, `Secure`, `SameSite=Lax` session cookie with the `__Host-` prefix.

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
- **Tokens:** the API discards Okta tokens after validation. It keeps the ID token only if the organisation requires Okta logout, because Okta needs it as `id_token_hint`. The ID token is stored in the session row and never sent to the browser.
- **Roles:** the API never derives roles or teams from Okta. Roles, teams and memberships are local (03-access-control, AC-01 and AC-16).
- **Logout:** deletes the session row and shows a signed-out page. The broader Okta session stays unchanged unless policy requires otherwise (04-non-functional-and-operations).
- **CSRF:** `SameSite=Lax` cookie, a session-bound CSRF token in a request header on every state-changing request, and an `Origin` check.
- **WebSockets:** the upgrade request must carry the session cookie and an allowed `Origin`.

### 4.2 Identity key — ID-01

**ID-01  P.** Find or create a profile exclusively by the exact validated (issuer, subject) pair, protected by a database uniqueness constraint and transaction-safe creation. Email, display name and username are mutable attributes. They are never lookup, fallback, linking or recovery keys. Different subjects with the same reused email remain different people with no transferred roles or history. Authlib validates tokens but does not look up or create users. The application code owns lookup and creation, and must not add an email-based path. Review the Authlib integration's validation and add explicit checks for any of signature, issuer, audience, expiry and nonce that it does not enforce. If the service calls UserInfo, validate that the UserInfo subject equals the ID-token subject. (revised 2026-12-02, DEC-15)

Implementation notes (P):

- `user` has a unique constraint on `(okta_issuer, okta_subject)`.
- Creation uses `INSERT ... ON CONFLICT (okta_issuer, okta_subject) DO UPDATE SET name = ..., email = ... RETURNING id`. Concurrent first sign-ins therefore resolve to one profile (03-access-control, AT-21).
- A new profile gets the Portfolio viewer role and nothing else (03-access-control, AC-01).
- The initial service administrator is created by an operator command, for example `pm admin bootstrap --issuer ... --subject ...`. The first person to sign in never becomes an administrator (04-non-functional-and-operations).

### 4.3 Sessions — SES-01 implementation

The SES-01 policy (two clocks, proposed 30 minutes idle and 8 hours absolute, which requests count as user activity) is in 04-non-functional-and-operations. The implementation is as follows.

**SES-01 (implementation)  P.** (revised 2026-12-02, DEC-15, DEC-17)

1. **Storage.** Sessions are rows in PostgreSQL table `session`: `id`, hash of the session token, `user_id`, `authenticated_at`, `last_user_activity_at`, `absolute_expires_at`, `revoked_at`, `created_at`. Redis holds no sessions. The cookie carries only the random token. The database stores only its hash.
2. **Check on every protected request.** The API rejects the request when the idle deadline or the absolute deadline has passed, when the session is revoked, or when the user is suspended. It uses database server time.
3. **Client marker.** In a single-page application, the server cannot tell a user action from a background request. The client must therefore mark requests that come directly from a user action with the header `X-PM-Interaction: user`. These are navigation to a view, explicit filter or search actions and interactive form submissions. TanStack Query refetches, polling, live-update recovery, export-status checks and prefetches must not send the marker.
4. **Server classification.** Each endpoint declares an activity class: `interactive` or `background`. The default is `background`. A request refreshes `last_user_activity_at` only when it has the marker, the endpoint is `interactive` and the request succeeds. The notification poll, export-status, heartbeat and WebSocket endpoints are always `background`, even with the marker.
5. **No backwards movement.** The update is `SET last_user_activity_at = greatest(last_user_activity_at, now())`. The absolute clock is never reset by any request.
6. **Write rate.** The API writes `last_user_activity_at` at most once every 30 seconds per session. The idle limit is therefore accurate to about 30 seconds.
7. **Live connections.** WebSocket messages, received events and heartbeats are never user activity (01-work-management, RT-05). The live hub closes a connection when its session reaches either deadline, is revoked, or its user is suspended (03-access-control, AC-27). The hub re-reads the session deadlines from the database before it closes a connection, because HTTP activity in another tab can extend the idle deadline.
8. **Suspension and logout.** Suspending a user revokes all of the user's sessions in the same transaction and publishes an access-change event (section 6.4). The next protected request fails.
9. **Restore.** After a database restore, all session rows are deleted before the service reopens (section 12.5).
10. **Logging.** Never log session tokens, CSRF tokens or Okta tokens.

The marker is not a security control. A user's own script can send it, but only with that user's valid session. Its purpose is to keep the client's background traffic from extending the idle clock.

### 4.4 Leavers (OPS-02)

The OPS-02 manual process stays the plan of record (04-non-functional-and-operations): Okta unassignment plus local suspension. Local suspension revokes sessions at once (section 4.3).

**Automation option (P, not approved).** If the manual process cannot meet the approved revocation window, an hourly worker job can read user status from the Okta Users API and suspend users who are deactivated or deprovisioned in Okta. It needs an Okta API service app on the org authorization server with `private_key_jwt` client authentication and a read-only user scope (`okta.users.read`). Whether this app is allowed is open item **OI-04**. SCIM provisioning is not proposed for the first release.

### 4.5 Authorisation — POL-01, POL-02, POL-03

The AC catalogue in 03-access-control is the only permission model. That includes AC-23–AC-26 for custom fields and AC-27 for live events. Architecture v0.2's workspace and board roles and its Okta-group-to-role mapping are removed.

**POL-01  P.** One explicit-actor application policy module implements the permission catalogue (03-access-control, AC-01–AC-27). Protected selectors return only authorised records and fields. Every API endpoint, list, count, search, autocomplete, board, My tasks, notification, report, export, live event and worker uses those selectors before aggregation, pagination or serialisation. Responses contain only the fields the actor may read. This includes custom field values (01-work-management, CF-07), hidden comment bodies and retained revisions. Missing actor or unsupported action denies access. Do not rely on browser controls, or on thread-local or context-variable identity. Entry points must not query protected models without the policy boundary. Document and review narrow migration and operator exceptions. (revised 2026-12-02, DEC-15, DEC-16, DEC-17)

**POL-02  P.** Mutations retrieve authorised current state, check the specific action and commit atomically. Visibility does not imply project-field, project-link or lifecycle authority. Recheck scope under concurrency. Do not add generic administration tools that bypass the service's intended boundary (for example a database-backed admin site), unless they are subject to the explicit administrator policy. Test negative direct requests across every protected surface, including nested labels, filter choices, output metadata, counts and live events. Architecture review must check for unscoped ORM use. (revised 2026-12-02, DEC-15)

**POL-03  P.** Start with direct indexed PostgreSQL report queries and a consistent current-data read. Do not implement an application report-result cache initially. Load-test before claiming the target is met. Add caching only after a measured need and a reviewed permission/withdrawal invalidation design. Reader-dependent team totals are intentional and labelled Work you can access. No count of inaccessible records is exposed. Custom field filters and groupings use the same selectors and the same rules. (revised 2026-12-02, DEC-16)

Implementation (P):

- An `Actor` object (user ID, role, enabled state, team IDs, current disclosure revision) is built once per request by a FastAPI dependency. It is passed explicitly to every service and selector call.
- Selectors return SQLAlchemy `Select` objects, for example `visible_projects(actor)`, `visible_tasks(actor)`, `team_board_tasks(actor, team_id)`, `readable_fields(actor, record_type, project_id)`. Services add filters, ordering and pagination to them. Counts are computed from the same selectors before pagination.
- Action checks are explicit functions, for example `authorize(actor, "task.move", task)`. Unknown actions deny.
- **Field-level response filtering.** Response models are chosen per audience. For example, a Portfolio viewer receives a viewer project schema without task fields. Custom field values pass through `readable_fields(...)`, which removes fields marked "Contributors only" for viewers and all task fields for viewers (CF-07). The viewer project schema includes the RAG rating and its reason (DEC-22, 03-access-control AC-10 and AC-02). The same serialiser is used for REST responses, live events (section 6), report datasets and exports.
- **Boundary enforcement.** import-linter contracts forbid route modules, the live hub and job code from importing ORM models directly. Only `policy/` and module `service.py` files may build queries on protected tables. CI fails on a violation.
- Denials of records the actor cannot see return `404`, so responses do not confirm that a record exists. Denials of visible records the actor may not change return `403`.

---

## 5. Domain and data model

### 5.1 Core entities

The conceptual model and its integrity rules are in 01-work-management. The physical model below implements them.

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
    USER ||--o{ SESSION : ""
```

| Entity | Notes |
|---|---|
| `user` | Unique `(okta_issuer, okta_subject)` (ID-01). Name, email, role (Portfolio viewer, Contributor, Service administrator) and enabled/suspended state. Never deleted, so historical references stay |
| `team` | Name, optional description, retired flag. Retired rather than deleted |
| `team_membership` | Unique (user, team) pair. Maintained locally |
| `project` | Name, description, owner, start and target dates (date only), priority, lifecycle status, visibility, archive flag, revision and actor/time metadata, display number, `custom_values JSONB`, `card_field_keys` (CF-06). RAG rating (DEC-22, PR-05): `rag` (enum `red`, `amber`, `green`, nullable; null means Not rated), `rag_reason`, `rag_set_at`, `rag_set_by`. These columns hold the current entry. Each RAG change also writes an `activity` entry (project history) in the same transaction |
| `project_access_grant` | Project plus exactly one grantee: user or team. A check constraint enforces exactly one. Partial unique indexes prevent duplicate grants |
| `task` | Title, description, responsible team (required), project (optional), workflow state, archive flag, `detail_revision`, `workflow_revision`, `scope_revision` (CON-01), `state_entered_at`, display number, `custom_values JSONB`, `project_board_rank` and `team_board_rank` (manual order, DEC-23, section 5.3) |
| `task_assignment` | Unique (task, user) pair. No lead flag |
| `task_comment` | Plain-text body, author, revision, created and edited times, hidden flag, moderation actor and time |
| `progress_update` | Project, author, immutable `progress_published_at`, current text, `edited_at`, withdrawn state. Revisions in `progress_update_revision`, readable by administrators only (01-work-management, PUB-01–PUB-03) |
| `risk_issue` | Project (immutable), kind, title, description, optional responsible person, status, action notes, metadata, withdrawn state, display number, `custom_values JSONB`. Revisions in `risk_issue_revision` |
| `field_definition` | Custom field definitions (section 5.2) |
| `activity` | Append-only task activity (01-work-management, ACT-01), project history entries for RAG changes (PR-05) and administrator audit entries, with an audience column (task readers, project readers or administrators only). Partitioned by month. Entries are never changed |
| `outbox` | Events written in the same transaction as each change (section 6). Kept for 24 hours after publication as the replay log for reconnect catch-up |
| `notification` | Per-user in-app inbox entries. Unique (recipient, event) pair (01-work-management, NT-02) |
| `export_job` | Export request and state: actor, report, mode, filters, state, attempts, lease expiry, disclosure revision, file reference, safe error (JOB-01–JOB-04) |
| `disclosure_revision` | Single-row organisation-wide counter (JOB-04) |
| `session` | Server-side sessions (SES-01, section 4.3) |

Removed from v0.2: `workspace`, `board`, `group`, `view`, `automation`, `attachment`, `item_dependency`, subitems and the generic `item`. A board is not a table. A project board and a team board are queries over `task` (01-work-management, D-01).

### 5.2 Custom fields

The rules are in 01-work-management (CF-01–CF-14), 02-reporting (RCF-01–RCF-06) and 03-access-control (AC-23–AC-26). This section describes only the storage and processing design.

**Definitions.** `field_definition` has:

- `id` (UUIDv7) and `key`. The key is generated, immutable and unique across both tiers, so promotion of a project custom field to an organisation field (CF-14) keeps it.
- `tier` (organisation or project), `record_type` (project, task or risk_issue) and `project_id`. A check constraint requires `project_id` for project custom fields, forbids it for organisation fields, and allows project custom fields only on tasks and risks/issues (CF-02).
- `label`, `help_text`, `type`, `settings JSONB`, `display_order`, `state` (active or retired) and `revision`.
- Flags: `required_on_create`, `show_on_cards`, `contributors_only`, `show_in_summary`.

Select options in `settings` have stable option IDs, so renaming an option changes no stored values.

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

Encoding: text, long text and URL as strings. Number as a JSON number (PostgreSQL stores JSONB numbers as exact `numeric`). Date as `YYYY-MM-DD`. Single-select as one option ID. Multi-select as an array of option IDs. Person as an array of user IDs. Checkbox as a boolean. An absent key means empty.

**No system behaviour (C, DEC-21).** Custom date, single-select and multi-select fields can hold task dates, priority, labels and similar data. No job, query or notification treats them as due dates, priorities or labels. They create no attention flags, reminders or notifications (02-reporting RCF-05, 06-delivery-and-acceptance AT-99).

**Field type registry.** Each field type is a Python class with: a Pydantic value schema and the limits of CF-11, normalisation, a sort-key SQL expression for board Sort by (CF-15, section 5.3) and range filters, filter operators (CF-13), a CSV formatter (RCF-03), a PDF formatter and a display-text function. The frontend has a matching folder per type with card display, editor and filter components. A new type needs a backend class and frontend components, but no database migration.

**Writing values.**

- Edits are detail edits. They carry the expected detail revision and follow the conflict rule of 01-work-management, D-05 and CON-01.
- A save sends only the changed keys. The SQL updates only those keys: `custom_values = custom_values || :patch` or `jsonb_set(...)`. Code never reads the whole object into Python, changes it and writes it back. A code-review rule and a concurrency test in CI enforce this.
- The server validates every value against the current definition and rejects values for retired fields, unknown keys and fields the actor may not edit (CF-07).

**Definition changes.**

- Retiring and restoring a field change only its `state` (CF-09). They increment the disclosure revision (JOB-04).
- Changing the "Contributors only" flag increments the disclosure revision.
- Safe type conversions and option removal (CF-10) run as worker jobs in batches. Each batch updates the affected key with SQL and increments the record's `detail_revision`. Open editors therefore get a conflict instead of overwriting the converted value. The job writes one activity event per changed record (CF-12). The field is read-only while the job runs.
- Definition changes write administrator audit entries (CF-12).

**Indexes and queries.**

- A GIN index (`jsonb_path_ops`) on each `custom_values` column serves equality and containment filters (select, multi-select, person, checkbox).
- Range filters on number and date fields use the type's sort-key expression. Add expression indexes for measured hot paths only.
- Report filters and groupings (RCF-01, RCF-02) use the same expressions inside the POL-01 selectors.
- Sorting by custom fields applies only to boards (C, DEC-24, section 5.3). Report tables, dashboards, My tasks and search keep their existing sort rules (02-reporting DB-01, RP-01). (revised in v0.4, DEC-24: v0.3 proposed report-table sorting by custom fields and no board sorting)
- Board queries return only the fields that are shown on cards for that board (CF-06). Task detail loads all readable fields.
- Search does not index custom field text (CF-13).

### 5.3 Card order and board sorting

The behaviour is in 01-work-management: KX-04 (revised, DEC-23), KX-10 (manual reorder), KX-11 (board Sort by, DEC-24) and CF-15 (sortable field types). The authority rule is 03-access-control AC-08. This section describes the design (P). (revised in v0.4, DEC-23, DEC-24)

> History. v0.3 implemented the earlier KX-04 rule: each column ordered by `(state_entered_at, id)`, with no manual ranking. Fractional indexing was kept only as a conditional note for open item OI-03. DEC-23 closed OI-03 and reinstates fractional indexing.

#### Manual order (DEC-23)

**Rank columns.** `task` has two rank columns. Each board has its own order, so a reorder on one board never changes the other.

| Column | Present on | Scope of the order |
|---|---|---|
| `project_board_rank` | Project tasks only. Null for operational tasks | `(project_id, workflow_state)` |
| `team_board_rank` | All tasks | `(team_id, workflow_state)` |

- Ranks are fractional-indexing keys: sortable strings, so a reorder writes one row.
- Both columns are declared `COLLATE "C"`, so PostgreSQL compares keys byte by byte, as the libraries do.
- Every ordered query sorts by `(rank, id)`. The `id` tie-break gives one stable order when concurrent writes produce equal keys.
- Board indexes: `(project_id, workflow_state, project_board_rank, id)` and `(team_id, workflow_state, team_board_rank, id)`. The pagination cursor holds `(rank, id)`.
- `state_entered_at` stays. It feeds the "time entered the current column" sort option (KX-11) and reporting.

**One algorithm.** Use one fractional-indexing algorithm, pinned in Python and in npm. A shared fixture file of neighbour keys and expected results runs in both test suites in CI. The server computes every stored rank. The client uses the npm library only to place the card optimistically before the server responds.

**When a rank is set.**

| Event | New rank on the affected board |
|---|---|
| Task created | Bottom of To Do on every board where the task appears (KX-04) |
| Drag within a column (reorder) | Between the drop neighbours (KX-10) |
| Drag to another column | At the drop position on the board where the drag happened (KX-04). On the other board, the bottom of the destination column |
| **Move to** control (non-drag path) | Bottom of the destination column on both boards (KX-04) |
| Task enters a board again (team change, project-link change, restore) | Bottom of its column on that board (KX-04) |
| Comment, detail edit, assignee change | No change (KX-04) |

"Bottom" is a key after the current last key of the column, computed in the same transaction as the change.

**Reorder endpoint.** `POST /api/v1/tasks/{id}/reorder` with body `{board: project|team, before_id?, after_id?}`. Move to top and Move to bottom (KX-10) use `{board, to: top|bottom}`.

- Authority is the same as a card move (AC-08). The task must be on that board and in the column of its neighbours.
- It is a narrow operation. It changes only that board's rank. It does not check or change `detail_revision`, `workflow_revision` or `scope_revision` (CON-01), so it never conflicts with detail edits or workflow moves.
- Last write wins for rank. Two concurrent reorders both succeed.
- The server reads the neighbour keys with `FOR SHARE` and computes the new key between them. With filters active, the client sends its visible neighbours (KX-10).
- If a neighbour has left the column, the server places the card relative to the remaining neighbour. If neither neighbour is still in the column, it returns `409` with the current column, and the client reloads that column.
- If the neighbour keys are equal (duplicates from concurrent writes), the server respaces that run of equal keys in the same transaction before it places the card.
- Move to top and Move to bottom compute the key on the server from the first or last key of the **whole column**, including cards that are not loaded and cards that the actor cannot read. The order is therefore the same for every reader.
- The API never returns rank keys of tasks the actor cannot read.
- A reorder writes no activity entry (KX-10). It writes an outbox event `task.reordered {id, board, rank}`. Other viewers see the new order live (RT-01). The hub sends it only to subscribers of that board who can read the task (AC-27, 03-access-control AT-92).

**Nightly rebalancing.** A nightly worker job (section 7.2, ADR-0008) finds columns with duplicate keys or keys longer than a configured length. For each such column it rewrites evenly spaced keys in the current `(rank, id)` order, in one short transaction that locks that column's rows. The visible order does not change. The job changes no revisions and writes no activity. It publishes one `board.column_reranked` event per changed column, so open boards reload the keys of that column.

#### Board Sort by (DEC-24)

- The sort is a request parameter on the board column endpoints: `sort` (field or built-in option) and `dir` (`asc` or `desc`). The server stores nothing. The client keeps the choice in the page address and in the KX-07 return-to-board state (KX-11).
- Options: manual order (default), task ID (display number), title, time entered the current column (`state_entered_at`), last updated (`updated_at`), and the active custom fields of a sortable type available on that board: organisation task fields, plus the project's custom fields on its project board (KX-11).
- The server offers and accepts only fields that the actor can read on that board (POL-01). It ignores a retired or unreadable field in the address and returns the manual order with a notice.
- Sort keys come from the field type registry (section 5.2). Text and URL sort case-insensitively. Number, date and checkbox use their typed values. Single-select sorts by the option's position in the field definition, not by label. Person sorts by display name. When a person field holds several people, the key is the first of their display names in alphabetical order (P, to confirm under OI-05). Long text and multi-select are not sortable (CF-15).
- Empty values come last in both directions. Ties break on `id`.
- Pagination is per column and keyset-based. The cursor holds `(sort key, id)`. The keyset predicate handles empty values explicitly, because they come last in both directions.
- No expression indexes are created up front. Add them only for hot paths after measurement with the scale fixture (06-delivery-and-acceptance FIX-02).
- While a sort is active, the client turns off drag-to-reorder within a column and shows the notice of KX-11. The reorder endpoint is not called. Moves to another column still work, and the moved card goes to the bottom of the destination column in the manual order.
- Live events while sorted: the client places changed cards by the same sort key. A card whose new key falls beyond the loaded pages leaves the visible list until the user loads more.

### 5.4 Conventions

- **Primary keys:** UUIDv7, generated by PostgreSQL 18 `uuidv7()` or in Python. The client can supply the ID of a new task, so the optimistic UI can refer to it at once. The server checks that the ID is a valid UUIDv7 with a timestamp close to the current time. It returns `409 Conflict` if the ID exists.
- **Display numbers (C for tasks, DEC-26. P for projects and risks/issues):** the stable task ID shown on cards and found by search (01-work-management, KX-02 and FND-01) is a short number from a PostgreSQL sequence, shown with the prefix `T-`, for example `T-1042`. P: projects use their own sequence with the prefix `P-`, and risks/issues use their own sequence with the prefix `RI-`. Each table stores the number as a unique `bigint`. The prefix is added for display and is accepted, case-insensitively, in search. A number is never reused or changed, also after archive or withdrawal. Sequence gaps (for example after a rolled-back transaction) are allowed. (revised in v0.4, DEC-26)
- **Metadata:** every business table has `created_at`, `created_by`, `updated_at` and `updated_by`. Timestamps are stored in UTC.
- **No deletion of business records.** Projects and tasks are archived, not deleted (01-work-management, D-04). Comments are hidden, not deleted. Progress updates and risks/issues are withdrawn (PUB-01). There is no trash bin.
- **Concurrency:** CON-01 below.
- **RAG rating (P, DEC-22):** setting or changing the RAG rating is a project edit under AC-10 (01-work-management PR-05). It carries the project's detail revision in `If-Match` (CON-01). One transaction updates the four `rag` columns, writes the project history entry to `activity` and writes the outbox event. Changing RAG never changes lifecycle status, priority or dates, and task changes never change RAG (PR-05). Portfolio counts by RAG (02-reporting M-09) read the current `rag` column through the POL-01 selectors.

**CON-01  P.** Keep optimistic revisions for detail replacement. Give task moves a monotonic workflow revision, plus a scope revision changed by project/team/archive changes. A narrow move compares these revisions and current project lifecycle/permission before saving only workflow fields. Unrelated description edits can coexist. Competing moves, a move away and back, or changed scope reject a stale board action without lost updates. Save the activity event in the same transaction.

Implementation (P): the API exposes the detail revision as the `ETag` of a record. Detail edits send it in `If-Match`. A stale revision returns `409` with the current state, so the client can show the reload message (01-work-management, KX-07 and RT-03). The move endpoint takes the expected workflow and scope revisions in its body. Architecture v0.2's per-field last-write-wins rule for the web UI is withdrawn, because it conflicts with D-05 and CON-01.

Architecture v0.2's undo feature is removed. It is not in the specification.

### 5.5 Retention

Retention policy is in 04-non-functional-and-operations. The implementation follows it:

- Business records and protected revisions: no automatic deletion.
- `activity`: monthly partitions for maintenance only. No partition is dropped unless the information owner approves a retention period.
- `notification`: purged after the approved period (proposed 90 days, 01-work-management NT-03).
- Export files: deleted 60 minutes after publication (JOB-03). `export_job` metadata kept under the approved audit policy.
- `outbox`: deleted 24 hours after publication.
- `session`: deleted after expiry or revocation.
- Procrastinate job rows: finished jobs after 14 days, failed jobs after 30 days (ADR-0008).

---

## 6. Real-time collaboration

The behaviour is in 01-work-management (RT-01–RT-07, C for RT-01 by DEC-17). The access rule for live events is 03-access-control AC-27. This section describes the design.

```mermaid
sequenceDiagram
    participant A as User A (browser)
    participant API as API
    participant PG as PostgreSQL
    participant RL as Outbox relay (worker)
    participant R as Redis pub/sub
    participant H as Live hub (in each API process)
    participant B as User B (browser)

    A->>A: Optimistic update (UI changes at once)
    A->>API: POST /api/v1/tasks/{id}/move {destination, workflow_rev, scope_rev}
    API->>PG: Write task + activity + notifications + outbox row in one transaction
    API-->>A: 200 (new revisions; client reconciles)
    PG-->>RL: NOTIFY outbox
    RL->>PG: Read committed outbox rows in order, assign seq
    RL->>R: Publish {seq, type, ids, old/new scope}
    R-->>H: Event
    H->>PG: Load current record once
    H->>H: For each subscribed recipient: check access (POL-01, AC-27), filter fields
    H-->>B: {seq, type: task.moved, task: {...readable fields}}
    B->>B: Update TanStack Query cache
```

### 6.1 Transport and subscriptions

- One WebSocket per browser tab at `/api/v1/live`, served inside the API process.
- After connecting, the client subscribes to topics for what it shows: `project-board:{id}`, `team-board:{id}`, `task:{id}`, `project:{id}`, `portfolio` (dashboard hints) and its own `user:{id}` (notifications and access changes).
- Each subscribe request passes the same policy check as the matching REST read (POL-01). A denied subscription returns a non-disclosing error.
- The server sends a heartbeat every 25 seconds. Heartbeats never count as user activity (SES-01, RT-05).

### 6.2 Publishing: transactional outbox and relay

- Every change writes its event to the `outbox` table in the same transaction as the data. A rolled-back change never produces an event. A committed change never loses one.
- Each outbox row records `txid xid8 DEFAULT pg_current_xact_id()`.
- One **outbox relay** runs in the worker process. A PostgreSQL advisory lock keeps exactly one relay active. `LISTEN/NOTIFY` wakes it.
- The relay reads only rows whose transaction is older than the oldest running transaction (`txid < pg_snapshot_xmin(pg_current_snapshot())`). It reads them in `(txid, id)` order. A row from a slower, still-open transaction is therefore never skipped.
- The relay assigns each event a gap-free, increasing `seq` as it publishes. Clients and catch-up use `seq`.
- The relay publishes to Redis. It also creates the jobs that react to events (section 7). If the relay or Redis is down, events wait in the outbox and are published when it recovers.
- Redis messages carry only the event type, `seq`, record IDs, changed field keys and the old and new scope (project and team). They carry no titles, text or field values.

### 6.3 Per-recipient authorisation (AC-27)

- For each event, the hub in each API process finds the local connections whose topics match.
- It loads the current record once through the policy-scoped selectors. For each recipient it then checks current access and serialises only the fields that recipient may read (POL-01 field-level filtering).
- Operational-task and restricted-project rules apply as for REST reads (03-access-control, AC-17 and AC-04).
- **Scope changes.** When a task leaves a board (team change, project-link change, archive), subscribers of the old board receive a content-free `task.left_board {id}` notice. The hub sends it only to recipients who could read the task in its old scope. It evaluates this against the old scope recorded in the event.
- Withdrawn and hidden content follows the same rules as REST responses, because the hub reads current state.
- Reorder events (`task.reordered`, section 5.3) follow the same check. A reorder on a restricted project's board, or of an operational task on a team board, reaches only recipients who can read that task (03-access-control AT-92).
- At 30 active users, one access check per recipient per event is cheap. If measurement shows a need, cache access results per event, never across events.

### 6.4 Access changes and session end

- Changes to roles, suspension, project grants, team membership, ownership, visibility, and every disclosure-revision increment (JOB-04) publish an `access.changed` event. The event names the affected users, or all users for organisation-wide changes.
- The hub re-checks every open subscription of the affected connections. It closes subscriptions the user can no longer read with `subscription.closed {reason: access}`. The client then reloads that view and gets the normal denial.
- Session expiry, revocation or suspension closes the whole connection (section 4.3).

### 6.5 Ordering, gaps and reconnect catch-up (RT-07)

- A single relay publishes events in `seq` order. Each event carries its `seq`. The client records the last `seq` it received.
- On reconnect, the client sends `resume {after: N}` with its subscriptions. The server replays matching events with `seq > N` from the outbox. Each replayed event passes the same per-recipient check as a live event.
- If more than 1,000 events are missing, or the gap is older than the 24-hour replay window, the server sends `resync_required`. The client then reloads the affected views.
- If an API process loses its Redis subscription, it replays the outbox from the last `seq` it delivered to each connection when Redis returns. Redis pub/sub can drop messages, so this step matters.

### 6.6 Client behaviour

- Incoming events update the TanStack Query cache. Cards and column counts change in place (RT-02).
- A card that the user is dragging does not move until the drop ends. Events for it are buffered (RT-02).
- Reorder events move the card to its new position in place (KX-10). While a board Sort by is active, the client places changed cards by the sort key instead (section 5.3).
- A task that no longer matches the board filter leaves with a short notice (RT-02).
- The board shows a connection indicator: Live, or Reconnecting with the time of the last update received (RT-02). This replaces KX-01's last-refresh time.
- An open editor shows "Changed by <name>" and the new values. It never discards unsaved text. CON-01 still applies on save (RT-03).
- Notifications and the unread count arrive on the `user:{id}` topic. When the connection is down, the client polls at most every 60 seconds, without the activity marker (RT-04).
- Dashboards and reports do not update live (RT-06). The `portfolio` topic sends a content-free "new changes available" hint, at most once every 30 seconds per connection, and only for changes to projects the recipient can read.
- Presence ("who is viewing") is not in the first release (RT-07).

### 6.7 Latency and scale

- Budget for RT-01 (about 1 second): commit, NOTIFY wake-up, relay read and publish (target p95 under 100 ms, ADR-0008 validation), Redis, hub access check and send.
- Live delivery latency is measured from commit to send (section 13).
- A single API process can hold hundreds of WebSocket connections. Redis pub/sub lets two API replicas run behind the proxy without sticky sessions.

---

## 7. Background work

**Procrastinate** workers run all background work, with jobs stored in PostgreSQL (ADR-0008). Procrastinate implements the durable-job parts of JOB-01–JOB-04: jobs are rows in the main database, workers claim them with `FOR UPDATE SKIP LOCKED`, there is no broker, retries are bounded and stalled jobs are detected. The application adds the export lease, the disclosure revision and the file handling.

### 7.1 How jobs are created

- Request handlers never enqueue jobs directly. They write data and an `outbox` row in one transaction.
- The outbox relay creates the job from the event, with a `queueing_lock` derived from the event ID. A job is therefore never created for a rolled-back change and never lost for a committed one.
- This also applies to jobs that users start, such as exports. The export request writes `export_job` and its outbox event in one transaction.
- Jobs must be idempotent, because the relay creates them at least once.

Notifications are not jobs. They are written in the same transaction as the business event (01-work-management, NT-02) and delivered live through the outbox.

### 7.2 Jobs and queues

| Job | Trigger | Queue |
|---|---|---|
| PDF and CSV exports (JOB-01–JOB-05) | User request | `exports` (export worker only, one at a time) |
| Custom field option removal and safe type conversion (CF-10) | Definition change | `default` |
| Expired export file and failed-job file clean-up (JOB-03) | Every 5 minutes | `default` |
| Outbox purge (24-hour replay window), expired session purge | Hourly | `default` |
| Notification retention purge, Procrastinate job-table clean-up, activity partition creation | Nightly | `default` |
| Rank rebalancing: rewrite duplicate and long manual-order keys per board column (DEC-23, section 5.3) | Nightly | `default` |
| Okta user-status check (OPS-02 automation option, not approved, OI-04) | Hourly, only if approved | `default` |

Removed from v0.2: due-date reminders, recurring items, automations, attachment processing, Monday.com and ClickUp import, email digests and Excel export. Fractional-index rebalancing was removed in v0.3 and is reinstated in v0.4 for manual card order (DEC-23).

### 7.3 JOB-01

**JOB-01  P.** Generate PDFs asynchronously. The API request validates filters and scope, creates a durable PostgreSQL job and returns the job status promptly. Procrastinate provides the durable job. A separate Compose worker service uses the same versioned application image, serves only the `exports` queue and starts with one render at a time. PostgreSQL stores actor, report/mode/filters, state, attempts, lease/expiry and safe error information in `export_job`. Use short lease transactions and recover expired leases after crashes. Rendering never holds a database lock or transaction open. Duplicate attempts must not publish obsolete or duplicate results. No additional broker is proposed. Redis is not used for jobs. (revised 2026-12-02, DEC-15)

Implementation (P):

- The export worker sets `state = running`, increments `attempts` and sets `lease_expires_at` in one short transaction.
- Publication is a compare-and-set: `UPDATE export_job SET state = 'completed', file_ref = ... WHERE id = :id AND attempts = :attempt AND state = 'running'`. A later attempt or a cancelled job therefore never receives an obsolete file.
- Procrastinate's worker heartbeats and stalled-job detection re-queue jobs of dead workers. A periodic check also marks jobs with an expired lease as retryable.
- Job status is available at `GET /api/v1/exports/{id}` (a `background` endpoint) and as a live event on the user's topic.

### 7.4 JOB-02

**JOB-02  P.** Propose at most one queued/running export per user and 20 queued jobs overall. Explicitly configure render wall-time, memory/CPU, input/page/output-size and temporary-disk limits after a representative benchmark. Before the reporting build, approve numeric limits and maximum supported scopes for every report/mode. Before reporting release, prove full-volume, crash/restart and saturation behaviour. Export all matching authorised records or return a clear limit/failure response. Never label a truncated result complete. Queue/status polling does not renew session activity. Approve a bounded maximum attempt count and retry backoff. Validation, permission and disclosure-revision failures are terminal. Retryable infrastructure failures stop at the attempt budget and become a visible failed job. A repeatedly crashing render cannot monopolise the worker indefinitely.

Implementation (P): a partial unique index on `export_job (user_id) WHERE state IN ('queued', 'running')` enforces one export per user. The overall limit of 20 is checked in the request transaction under an advisory lock. The Procrastinate retry strategy sets the attempt budget and exponential backoff. The numbers need approval (DEC-08). Terminal failures raise an exception type that the retry strategy does not retry.

### 7.5 JOB-03 and JOB-04

**JOB-03  P.** Use the same job path for CSV initially. Take a short consistent authorised data snapshot with its disclosure revision, then render outside the transaction. Retain completed files privately for 60 minutes from publication. Serve them only through authenticated downloads by the requesting user only, subject to current authorisation. No public/static file URLs, permanent report history or ordinary backup of generated files. Remove expired/failed files and monitor cleanup/disk failures. Retain only safe job metadata under the approved audit policy.

Implementation (P):

- The snapshot is a `REPEATABLE READ, READ ONLY` transaction through the POL-01 selectors. It reads the disclosure revision in the same transaction.
- Files go to a private volume (for example `/var/lib/pm/exports`) mounted only in the API and export-worker containers, owned by the application user with mode `0700`. The volume is excluded from backups. Storing the file as `bytea` in a separate PostgreSQL table is the alternative. It would then need exclusion from logical backups.
- Downloads use `GET /api/v1/exports/{id}/file` with `Content-Disposition: attachment` and `Cache-Control: no-store`. The proxy never serves the volume directly.
- CSV content rules, including formula protection, are in 02-reporting (RP-02, RCF-03).

**JOB-04  P.** For this deployment, propose one organisation-wide disclosure revision. Increment it in the same transaction as changes to grants, project ownership, membership, roles, suspension, visibility, task scope, published-text correction/withdrawal/restoration, and custom field "Contributors only" flag changes, retirement or restoration. Capture the revision with report data. Recheck requesting actor state, role, current scope and revision before publication and on each download. Refuse obsolete results and invite regeneration. This deliberately invalidates more files than necessary. Maintain and test a complete mutation list, including bulk/admin paths. An already-started authorised response or downloaded copy cannot be recalled. (revised 2026-12-02, DEC-16)

Implementation (P): one service-layer function, `policy.bump_disclosure(tx)`, increments the counter and writes an `access.changed` outbox event (section 6.4). A test enumerates every mutation in the list and checks that it calls the function.

### 7.6 JOB-05

**JOB-05  P.** Select a maintained, pinned and security-patched WeasyPrint release. Render trusted application templates with all user text escaped. No user HTML/CSS/SVG or file attachments. Permit only fixed packaged fonts/images/styles through the selected release's supported fetcher API. Deny all other network/filesystem URLs, redirects, path traversal and symlink escape. Never fall back to a general fetcher. Limit the render subprocess's privileges, filesystem, runtime and memory. A container alone is not a network-fetch prohibition. Test malicious references and long text.

Implementation (P): Jinja2 templates with autoescape. Custom field values are formatted by the field type registry and escaped (section 5.2). The render runs in a child process with `setrlimit` limits on CPU time and address space and a wall-clock timeout. The export-worker container runs as a non-root user with a read-only root file system, a writable directory only for its output, and no outbound network route except to PostgreSQL.

---

## 8. Search

Search behaviour is 01-work-management FND-01. PostgreSQL is enough at this scale:

- Case-insensitive exact and prefix matching on display IDs, with or without the prefix (DEC-26, section 5.4). Title and name matching uses `pg_trgm` GIN indexes.
- No search of comments, retained revisions, withdrawn text or custom field text (FND-01, CF-13).
- Results come from the POL-01 selectors. Authorisation applies before matching, suggestions, totals and pagination.
- A command palette (⌘K / Ctrl+K) offers search and navigation.

A separate search engine is not needed.

---

## 9. Frontend architecture

### 9.1 Structure

```
web/src/
  app/              # router, providers, layout shell
  api/              # generated client + TanStack Query hooks
  live/             # WebSocket client, resume/catch-up, event → cache reducers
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

The `admin/` area replaces the Django admin site that DEC-15 gives up.

### 9.2 What makes it feel fast

- **Optimistic edits.** Moves and saves update the TanStack Query cache at once. On failure the client restores the server state and announces the reason (01-work-management, KX-08).
- **Drag and drop with an equivalent control.** dnd-kit for dragging, and a Move to control usable by keyboard and simple tap (KX-08, 04-non-functional-and-operations accessibility).
- **Reorder without dragging.** The card menu offers Move up, Move down, Move to top and Move to bottom, usable by keyboard and simple tap (KX-10, WCAG 2.5.7). Drag-to-reorder within a column is off while a board Sort by is active (KX-11).
- **Task detail** opens in a side panel on desktop and as a full page on narrow screens (KX-07).
- **Command palette** and keyboard shortcuts.
- **Live updates** without refresh (section 6).
- **Skeleton loaders** and route-level code splitting.
- **Responsive layouts** with a column selector on phones (KX-09). No PWA (DEC-18).
- **Small animations** that respect `prefers-reduced-motion`.

### 9.3 Visual design system

- **Design tokens** (CSS variables through Tailwind v4 `@theme`) for colour, radius, spacing and elevation.
- **Option colour palette** of about 20 accessible colours for single-select and multi-select options (CF-04). Each colour has a tested foreground and background pair that meets WCAG AA contrast.
- **Distinct identity:** our own colours, typography, icons (Lucide) and illustration style.
- **Accessibility target:** WCAG 2.2 AA (04-non-functional-and-operations). Radix primitives provide focus management and ARIA. Playwright runs axe checks.

### 9.4 Content Security Policy — CSP-01

**CSP-01  P.** Enforce a tested Content Security Policy with same-origin packaged scripts, styles and assets. Deny objects, framing and inline or eval scripts. Serve the SPA as packaged static files. Load no runtime CDN scripts, fonts or styles. Render all user text as text. Do not use `dangerouslySetInnerHTML` or any other HTML injection for user content. Render URL custom field values as links only for `http` and `https` schemes, with `rel="noopener noreferrer"`. Prefer components that do not inject `<style>` elements. If one is needed, allow it by hash or nonce, never by `'unsafe-inline'`. Verify the actual Okta redirect, the drag library, the chart library and every interactive screen with the policy enforced. Do not weaken it just to silence component failures. (revised 2026-12-02, DEC-15)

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
- CI runs the Playwright suite with the policy enforced and fails on any violation report.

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
    exports/            # export requests, downloads, renderers (JOB-01–JOB-05)
  live/                 # WebSocket endpoint, subscriptions, per-recipient filtering, Redis
  worker/               # Procrastinate app, jobs, periodic tasks, outbox relay
  common/               # errors, pagination, ids (UUIDv7), activity classes
```

Each module has `router.py` (HTTP), `schemas.py` (Pydantic), `models.py` (SQLAlchemy), `service.py` (business rules and policy calls) and `events.py` (outbox events it writes). Route handlers stay thin. Services are tested directly. The reporting module is the single current-reporting layer of 02-reporting.

### 10.2 API-first internal API (C, DEC-19)

C: the web UI uses only the documented, versioned JSON API (OpenAPI). The service layer enforces all rules. There are no private UI-only endpoints for business operations.

Conventions (P):

| Concern | Convention |
|---|---|
| Base path and versioning | `/api/v1`. Within a version, only backward-compatible changes. The UI and API deploy together in the first release |
| Format | JSON, `snake_case` field names, ISO 8601 UTC timestamps, date-only values as `YYYY-MM-DD` |
| Errors | RFC 9457 problem details with a stable `type` code and per-field validation errors. Distinguish validation failures, revision conflicts (`409`) and denials |
| Pagination | Cursor-based. Default 50, maximum 200 per request (limits in 01-work-management). Totals are computed before pagination |
| Filtering | Board and report filters as query parameters, including custom fields (CF-13, RCF-01) |
| Custom fields | Values keyed by field key. Definitions available from the custom field endpoints, filtered by the actor's readable fields |
| Partial updates | `PATCH` with only the fields to change, plus `If-Match` with the detail revision (CON-01) |
| Moves | A narrow move operation with expected workflow and scope revisions (CON-01, KX-08). A drag can add its drop neighbours for the board where the drag happened (section 5.3) |
| Reorder | `POST /api/v1/tasks/{id}/reorder` with `{board, before_id?, after_id?}` or `{board, to: top\|bottom}`. No revision check. Last write wins for rank (KX-10, section 5.3) |
| Board sort | `sort` and `dir` query parameters on board column endpoints. Nothing is stored (KX-11, section 5.3) |
| Bulk actions | Selected-task operations of at most 100 IDs, in one transaction (01-work-management, BK-01 and BK-02) |
| Idempotency | `Idempotency-Key` header on create requests, so a retried submit never creates duplicates (KX-06) |
| Activity class | Every endpoint declares `interactive` or `background` for SES-01 (section 4.3) |
| Correlation | Every response has an `X-Request-Id`, which also appears in server logs |

The OpenAPI schema is generated in CI. The TypeScript client is regenerated from it. CI compares the schema with the last release (for example with `oasdiff`) and reports breaking changes. This prepares for external access later (section 11).

---

## 11. API for external programs — later design (deferred, DEC-19)

C: access for other programs (personal access tokens, service accounts, scopes, webhooks, published client libraries) is **deferred until after the first release**. The design must not prevent it. This section keeps the v0.2 design as the starting point for that later work. **Nothing in this section is in the first release.**

### 11.1 What the first release must do so that this stays possible

- Every business operation is available through `/api/v1` (section 10.2).
- The policy module works with an `Actor`, not a browser session. A later service-account principal can use the same selectors.
- Outbox events are typed and versioned. Webhooks can later be fed from the same outbox without a change to how data is written.
- Stable public IDs, idempotency keys and revision-based concurrency already exist.
- CSRF protection applies only to cookie sessions, so bearer-token callers can be added without change.

### 11.2 Authentication for programs (later)

| Caller | Credential | Acts as |
|---|---|---|
| A person's own scripts | Personal access token (PAT), sent as `Authorization: Bearer ...` | That user, limited to the token's scopes |
| Another system | Okta OAuth 2.0 client credentials. The API validates the JWT signature, issuer, audience and expiry locally against cached signing keys | A service account registered in the service |

- PATs: name, scopes, optional expiry (default 90 days, maximum set by administrators), hash-only storage, shown once, `pat_` prefix for secret scanning.
- Service accounts: created by administrators, mapped to an Okta client ID, given access through the same AC rules as people.
- Suspension or deactivation stops all tokens of a user at once.
- **Okta licensing:** client credentials for our own API need an Okta custom authorization server, which comes with API Access Management. Org authorization server access tokens are for Okta's own APIs. See open item **OI-04**. Without it, service accounts would use service-issued tokens.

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

Programs must run inside the organisational network or connect through the VPN (section 12.4). If outside access is ever needed, expose only `/api` through the organisation's perimeter with a web application firewall, require client credentials and apply stricter rate limits.

### 11.8 Governance (later)

Every call is attributed to a principal and token in activity. Administrators can see and revoke tokens and service accounts. Per-token usage metrics go to Prometheus.

---

## 12. Deployment (on-prem)

C: deploy on Linux using Docker Compose. Access only from the organisational network or VPN. Ownership of operations is recorded in 04-non-functional-and-operations.

### 12.1 Host and topology

| Setting | Proposal |
|---|---|
| Distribution | P: the organisation's supported Linux standard. For a new host with no standard, Ubuntu Server 26.04 LTS after container and tool validation. Existing supported 24.04 hosts need not be upgraded for this project. O: actual host approval |
| Starting resources | P: one VM with 4 vCPU, 8 GB RAM and 80 GB SSD. Validate with the scale fixture (06-delivery-and-acceptance, FIX-02), allowing for logs, images, growth, export files and temporary restore space |
| Database placement | P: PostgreSQL on the same VM with a named persistent volume. A separate database VM, or an existing managed PostgreSQL service, is an option |
| Persistent storage | P: named volumes on supported storage for PostgreSQL and for export files. Container replacement must preserve them. A volume still needs independent off-host backups (except the export volume, section 7.5) |
| HTTPS | P: the organisation's proxy and certificate service where available, otherwise Nginx with a trusted certificate. Keep database and Redis access private |
| DNS and network | C: access only from the organisational network or VPN. P: the development team coordinates DNS and network rules with their owners. The host needs outbound HTTPS to the organisation's Okta domain. O: hostname and rules |

Compose services:

| Container | Replicas | Notes |
|---|---|---|
| `proxy` (Nginx, unless the organisation's proxy is used) | 1 | TLS, CSP and security headers, serves SPA static files, proxies `/api/v1` and the WebSocket upgrade |
| `api` | 1–2 | Uvicorn workers. Also serves the WebSocket endpoint. Two replicas allow restarting one at a time |
| `worker` | 1 | Procrastinate `default` queue, periodic tasks and the outbox relay (one active relay through an advisory lock) |
| `export-worker` | 1 | Same image. Serves only the `exports` queue with concurrency 1. CPU and memory limits set in Compose (JOB-01, JOB-02, JOB-05) |
| `postgres` | 1 | PostgreSQL 18. Data on a named volume |
| `redis` | 1 | Pub/sub only. Persistence disabled (`save ""`, `appendonly no`). After a restart, live connections resume through catch-up |
| `dex` | 0 | Development profile only. Never in the production profile (LOCAL-01) |

All containers run as non-root users. Restart policies and start at boot are configured.

### 12.2 Path to Kubernetes

If the organisation later runs Kubernetes or OpenShift, the same images deploy with a Helm chart. Nothing in the design depends on Compose.

### 12.3 Configuration and secrets

- All configuration comes from environment variables (`pydantic-settings`).
- Secrets (Okta client secret, database password, session and CSRF keys) come from the organisation's secret store or Docker secrets. They are never in the image or the repository.
- **Production start-up checks (LOCAL-01):** the API refuses to start in production if development identity mode is on, if the issuer or a secret matches a known development value, or if the issuer or callback URL is not in the approved configuration.

### 12.4 Network exposure

- C: the service is reachable from the organisational network or VPN only (04-non-functional-and-operations, AT-33).
- The proxy listens only on internal interfaces, with an internal DNS name and a certificate the managed browsers trust.
- Firewall rules allow HTTPS to the proxy from internal subnets only. PostgreSQL and Redis are not reachable from outside the host.
- Every call needs authentication. Being on the internal network never grants access.

### 12.5 Backups and recovery

C: RPO 24 hours and RTO 4 business hours (04-non-functional-and-operations).

| What | How (P) | Expected result |
|---|---|---|
| PostgreSQL | **pgBackRest** (or Barman): nightly full backup plus continuous WAL archiving to off-host protected storage. Alternative: the organisational backup service, or logical exports with roles and configuration, if the schedule meets the RPO | Exceeds the C targets. Point-in-time recovery to within minutes |
| Configuration | Compose files and runbook in the repository. Secrets in the secret store | Rebuilds the host within the RTO |
| Redis | Not backed up. It holds no durable data | — |
| Export volume | Not backed up (JOB-03) | — |
| Recovery-point age | Monitored continuously, with an alert before the age approaches 24 hours | — |
| Restore test | Before launch and at least quarterly (04-non-functional-and-operations). An automated monthly restore into staging is proposed | Evidence for AT-34 |

Restore runbook steps after the database is back: delete all `session` rows, delete pending export files and mark their jobs failed, reconcile suspensions, roles, grants and memberships made after the recovery point, and require fresh Okta sign-in. Clients reconnect and receive `resync_required`, because the outbox `seq` has moved.

### 12.6 Environments

`dev` (Compose on laptops with Dex) → `test`/`staging` (on-prem, separate real Okta test registration) → `production`.

### 12.7 Releases and database migrations

- One version-controlled repository, locked dependencies, migrations, a release manifest and an operator runbook. Frontend assets are built into the release image.
- Test each release in the test environment. Take a verified backup before a risky migration. Deploy an immutable release tag. Run sign-in and task-move checks after deployment.
- Migrations follow **expand/contract**, because old and new versions run side by side during a rolling deploy. A release only adds tables, columns and indexes in a backward-compatible way. Removing or renaming happens in a later release.
- Migrations run as a one-off step before the new containers start, never at application start-up.
- Rolling back the image alone cannot undo an incompatible migration. The runbook states the rollback limits.
- Compose has no built-in rolling update. A small script replaces `api` replicas one at a time, and the proxy routes only to replicas that pass `/readyz`. Until then, a deploy causes a short interruption outside working hours.
- Review dependencies and OS patches monthly. Apply urgent security fixes under organisational policy.

### 12.8 Local development — LOCAL-01 and LOCAL-02

**LOCAL-01  P.** Use a pinned Dex container as a development-only OIDC provider in an explicit Compose profile, with synthetic local users and stable issuer/subject identities. Exercise the same Authlib authorization-code flow, signed-token validation and profile mapping (ID-01) as production. There is no sign-in bypass. Document a single exact issuer hostname reachable by browser and containers. Seed roles against synthetic identity pairs, never production email. Production startup rejects development identity mode, known development issuers/secrets and unapproved issuer/callback configuration. The production profile excludes Dex. (revised 2026-12-02, DEC-15)

**LOCAL-02  P.** A newcomer must be able to start app, database and local identity from a clean checkout and sign in as each synthetic role without organisational secrets. Demonstrate this before Increment 2. Dex does not prove Okta assignments, MFA or organisational session behaviour. A separate real Okta test registration and staging verification are required before production release.

Implementation (P): `docker compose --profile dev up` starts PostgreSQL, Redis, Dex, the API with hot reload and the worker. The Vite development server proxies `/api/v1` and the WebSocket to the API, so cookies stay same-origin. `mock-oauth2-server` from v0.2 is dropped.

---

## 13. Observability

| Concern | Tooling |
|---|---|
| Logs | Structured JSON (`structlog`) with request ID and user ID, sent to the organisation's log platform. Never log passwords, tokens, session secrets, restricted comment bodies or custom field values (04-non-functional-and-operations) |
| Metrics | `prometheus-fastapi-instrumentator`, PostgreSQL and Redis exporters, Prometheus and Grafana |
| Errors | Self-hosted **GlitchTip** (Sentry-compatible), or the organisation's existing Sentry |
| Jobs and outbox | Queue length, age of the oldest waiting job, failed and stalled jobs, outbox lag. Alert if outbox lag exceeds 30 seconds. Columns rebalanced per night and the longest rank key |
| Exports | Running and queued exports, render time, limit failures, export volume disk use, clean-up failures |
| Live updates | Open connections, commit-to-send latency (p95 target under 1 second, RT-01), resyncs, closed subscriptions |
| Backups | Recovery-point age, last successful restore test |
| Host | Disk, certificate expiry, container restarts |
| Tracing | OpenTelemetry (optional) |
| Health | `/healthz` (liveness), `/readyz` (PostgreSQL and Redis) |

Architecture v0.2's optional product analytics is removed. It is not in the specification.

---

## 14. Security

- Okta sign-in only. No local passwords. MFA by Okta policy.
- TLS for browser traffic. Internal connections on the host stay on private networks.
- One policy boundary for every request, response field, live event, report and export (POL-01, POL-02, 03-access-control AC-27).
- Identity keyed only by issuer and subject (ID-01).
- Server-side sessions with two clocks and immediate revocation (SES-01).
- CSRF protection on cookie requests. `Origin` check on WebSocket upgrades.
- Content Security Policy and security headers (CSP-01).
- All user content is plain text. No HTML in comments, descriptions or custom fields (CF-11). URL fields allow only `http` and `https`.
- No file uploads (DEC-18).
- PDF rendering under JOB-05. CSV formula protection under 02-reporting RP-02.
- Rate limiting: coarse per-IP limits at the proxy, and application limits on expensive operations such as search and export creation (JOB-02).
- Leavers: OPS-02 local suspension, with the automation option of section 4.4.
- Dependency scanning (`pip-audit`, `npm audit` or Renovate) and container scanning (Trivy) in CI.
- Audit: `activity` holds task activity and administrator audit. Access administration and custom field definition changes are audited.
- The service is reachable from the internal network only (section 12.4).

---

## 15. Development workflow

### 15.1 Repository layout (monorepo)

```
/
  api/                  # Python backend (uv project)
  web/                  # React frontend (pnpm)
  deploy/
    compose/            # compose.yaml with dev and prod profiles, .env.example
    nginx/
  docs/
    ARCHITECTURE.md
    requirements/       # 00–07 requirement documents
    adr/                # Architecture Decision Records
  .github/ or .gitlab/  # CI pipelines
```

### 15.2 CI pipeline

1. Lint and type-check (Ruff, mypy, import-linter, ESLint, `tsc`).
2. Unit and integration tests (pytest with real PostgreSQL through testcontainers, Vitest). Include negative direct-request access tests for every endpoint and live topic (POL-02).
3. Generate the OpenAPI schema. Fail if the TypeScript client is out of date. Report breaking changes.
4. Build images, scan them (Trivy), push to the registry.
5. Playwright end-to-end tests against the Compose stack, with CSP enforced and axe checks.
6. Deploy to test automatically. Deploy to production manually with approval.

Human review of AI-generated changes, fixtures and the acceptance catalogue are in 06-delivery-and-acceptance (DEV-01–DEV-04, FIX-01–FIX-03, TEST-01).

### 15.3 Decision records

Significant technical decisions are short ADRs in `docs/adr/`. ADR-0000 records the build decision (DEC-20). ADR-0008 records the job queue. The decisions in section 18 become further ADRs. Product decisions are in 07-decision-register.

---

## 16. Delivery

The delivery plan is the seven-increment sequence and the GATE-I2 gate in **06-delivery-and-acceptance**. Architecture v0.2's phases 0–4 are withdrawn.

Architecture work that must finish before GATE-I2 (see 06-delivery-and-acceptance and 07-decision-register for the decisions):

- ID-01 identity and LOCAL-01/LOCAL-02 clean-checkout sign-in (DEC-06).
- POL-01–POL-03 policy module, entry-point inventory and first deny cases, and CSP-01 (DEC-07).
- Export topology and failure contract (JOB-01–JOB-04), including the ADR-0008 validation spike (DEC-08).
- CON-01 revisions (DEC-05).
- Rank columns, the reorder endpoint and the shared Python/npm fractional-indexing fixture (section 5.3), and the display-ID sequences (section 5.4). 06-delivery-and-acceptance places manual reorder, display IDs and board Sort by on standard fields in Increment 2 (DEC-23, DEC-24, DEC-26).

---

## 17. Open questions

Open items owned by 07-decision-register:

- **OI-04** — Okta API service app for leaver automation (section 4.4). API Access Management for later external access (section 11.2).
- **OI-05** — Approval of CF-04–CF-14, RCF-01–RCF-06, RT-02–RT-07 and AC-27, extended to PR-05, KX-10, KX-11, CF-15, M-09, AT-91–AT-99 and this architecture's rank and sort design (section 5.3). This architecture implements them.

Closed on 2026-12-02 (07-decision-register): OI-01 by DEC-25 (no migration), OI-02 by DEC-22 (manual RAG rating), OI-03 by DEC-23 (manual card order), OI-06 by DEC-21 (custom fields for dates, priority and labels), OI-07 by DEC-26 (display IDs) and OI-08 by DEC-20 (build).

Architecture questions (P, to confirm with the development operational lead and the service product owner):

1. Is there an existing managed PostgreSQL service or organisational backup tooling to use instead of pgBackRest?
2. Are log, metrics and error-tracking platforms already available?
3. Is the organisation's HTTPS proxy available for this service, or do we run Nginx?
4. Temporary export files: private volume or PostgreSQL (JOB-03)?
5. Does any data need special classification that affects retention or hosting?
6. ~~Display-ID prefixes for projects (`P-`) and risks/issues (`RI-`).~~ Closed: accepted by DEC-27.
7. ~~Rank placement on the other board after a drag to another column.~~ Closed: bottom of the destination column (DEC-27, KX-04).
8. ~~Sort semantics of a person field that holds several people.~~ Closed: alphabetically first display name (DEC-27, CF-15).

Closed in v0.4: the display format for tasks (DEC-26) and the build-vs-buy decision (DEC-20, ADR-0000 Accepted: build).

Resolved or removed from v0.2: Kubernetes platform (Compose is C), object storage (no attachments), Okta group mapping (roles are local), Monday.com history migration (no migration, DEC-25), integrations at launch (deferred by DEC-19), subitems (not in scope), data volume targets (now the specification workload).

---

## 18. Summary of key decisions

| # | Decision | Basis |
|---|---|---|
| 0 | Build the service. ADR-0000 Accepted: build | C, DEC-20 |
| 1 | Modular monolith: one Python codebase, run as API (with WebSockets), worker and export-worker processes | P |
| 2 | FastAPI + React, keeping Python, Tailwind CSS, PostgreSQL and Docker Compose | C, DEC-15 |
| 3 | FastAPI, SQLAlchemy 2, Alembic and Pydantic v2 on Python 3.14. PostgreSQL 18 | P |
| 4 | React + TypeScript SPA (Vite, TanStack, Tailwind, shadcn/ui) with a client generated from OpenAPI | P (React is C by DEC-15) |
| 5 | Okta OIDC through a backend-for-frontend with Authlib. Identity keyed on issuer and subject. Server-side sessions in PostgreSQL. No tokens in the browser | P (ID-01, SES-01) |
| 6 | One explicit-actor policy module for requests, fields, live events, reports and exports | P (POL-01–POL-03) |
| 7 | Custom fields as definitions plus JSONB values keyed by field key on projects, tasks and risks/issues | C feature (DEC-16), P design |
| 8 | Real-time through WebSockets and Redis pub/sub, fed in order from a transactional outbox, with per-recipient authorisation and reconnect catch-up | C target (DEC-17), P design |
| 9 | Optimistic UI with revision-checked writes (CON-01) | P |
| 10 | Procrastinate on PostgreSQL for background jobs, exports and periodic tasks. No broker | P (JOB-01–JOB-04, ADR-0008) |
| 11 | WeasyPrint for PDFs under JOB-05 | P |
| 12 | PostgreSQL search with `pg_trgm`. No search engine | P |
| 13 | One Linux VM with Docker Compose. Kubernetes-ready images | C (Compose), P (one VM) |
| 14 | API-first internally. External access deferred, design kept in section 11 | C, DEC-19 |
| 15 | Manual card order per board with fractional-index ranks (`COLLATE "C"`, `id` tie-break, nightly rebalancing). Temporary board Sort by, including custom fields, with per-column keyset pagination | C feature (DEC-23, DEC-24), P design |
| 16 | Manual project RAG rating stored on `project`, with each change in project history (`activity`) | C feature (DEC-22), P design |
| 17 | Readable display IDs from PostgreSQL sequences (`T-` for tasks) | C (DEC-26, tasks), P (project and risk/issue prefixes) |

---

## 19. Change log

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
| Identity | Adopted the specification model: org authorization server, scopes `openid profile email`, no groups claim, no refresh token, ID-01 issuer/subject key with Authlib, Portfolio viewer at first sign-in, local roles, explicit administrator bootstrap. Removed the Okta-group-to-role mapping |
| Authorisation | Removed the workspace/board role model. The AC catalogue in 03-access-control is the permission model. Added POL-01–POL-03 with field-level response filtering and an import-linter boundary |
| Sessions | Moved from Redis to PostgreSQL. SES-01 implementation with two clocks, an explicit client interaction marker and server activity classes |
| Leavers | Hourly Okta status sync changed from a phase-1 feature to an unapproved automation option for OPS-02 (OI-04). Refresh-token check removed |
| Data model | Replaced workspace/board/group/item/view/automation/attachment/dependency entities with the model of 01-work-management. Added field definitions, JSONB custom values on project, task and risk_issue, protected revisions, export jobs, disclosure revision and sessions. "Custom columns" renamed "custom fields" |
| Ordering | KX-04 entry-time order. Fractional indexing kept only as a conditional note for OI-03 |
| Concurrency | Per-field last-write-wins replaced by CON-01 revisions |
| Real-time | Rewritten for DEC-17: subscriptions, relay reading only committed transactions, relay-assigned `seq`, per-recipient authorisation (AC-27), access-change handling, outbox-based catch-up and Redis loss recovery, client rules RT-02–RT-07 |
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
| Job queue | arq (maintenance-only since October 2025) replaced by Procrastinate on PostgreSQL; separate scheduler process removed (ADR-0008). psycopg 3 chosen as the database driver |
| Real-time | Events now go through the transactional outbox and a single relay, so they are published in order and survive crashes. Reconnect catch-up replays activity by sequence number instead of refetching the board (section 6) |
| Data model | JSONB per-key update rule; column delete/type-change jobs; cursor pagination on custom columns; time zones; subitems as open question (5.2). Clarified `version`/`ETag` vs per-field last-write-wins (5.4). Added undo scope (5.5). Activity partitioning and retention; `outbox` entity (5.1) |
| Ordering | `COLLATE "C"`, `id` tie-break and library compatibility test for fractional indexes (5.3) |
| Security | Leaver handling before SCIM: hourly Okta status sync and refresh check on session renewal (4.1, 11.2). Upload quarantine before ClamAV scan (14). Rate limiting moved into the application (11.5, 14) |
| Okta | Noted that client credentials need API Access Management (11.2, open question 11) |
| Storage | MinIO no longer the default (open-source edition in maintenance mode); prefer the organisation's S3-compatible service. Files served through the proxy at `/files` so presigned URLs work while storage stays internal |
| Operations | Redis needs no persistence or backup. ClamAV container and RAM added. Deployment and expand/contract migration rules (12.6). GlitchTip preferred over self-hosted Sentry. Job and outbox metrics (13). PostgreSQL 17 → 18 |
| Consistency | SCIM is phase 3 everywhere; WebSockets run inside the API process; webhooks consistently phase 3 |
| Phasing | Phase 1 API slimmed: service accounts, `admin` scope and the Python client moved to phase 2 |
| Scope | Added data-volume design target (section 1) and open questions 10–13 |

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
