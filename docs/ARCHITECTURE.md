# Project Management App — Architecture

| | |
|---|---|
| **Status** | Draft v0.2 — for review |
| **Date** | 2026-12-02 |
| **Changes** | See section 19 (change log) |
| **Scope** | Technical architecture and technology choices. Functional requirements live in the separate product specification. |

---

## 1. Context and goals

We are building an internal project management application to replace Monday.com (and, previously, ClickUp). It should feel as **modern, fast, colourful and collaborative** as those tools without copying either of them.

### Constraints

| Constraint | Value |
|---|---|
| Users | ~200 named users, ~20 concurrent |
| Identity | Okta single sign-on |
| Hosting | On-premises |
| Preferred languages | Python (backend), PostgreSQL (database) |
| Data volume (design target) | Up to 5,000 items per board, about 1 million items in total. To be confirmed (open question 12) |

### Quality goals (in priority order)

1. **Feels instant.** UI interactions respond in under 100 ms. The UI never waits for the server before showing the result of a user action.
2. **Collaborative.** Changes made by one user appear for everyone else viewing the same board within about 1 second.
3. **Secure by default.** SSO only, least-privilege access, auditable changes.
4. **Simple to operate.** A small team can run it on-prem without specialist knowledge.
5. **Easy to extend.** New column types, views and automations can be added without schema rewrites.

### Non-goals (for now)

- Multi-tenant SaaS. This is a single organisation, though the data model leaves room for it.
- Native mobile apps. The web UI is responsive, and a PWA is enough.
- Offline editing.

### Build vs buy

Whether to build this application or adopt an existing self-hosted product is recorded in **ADR-0000**. This document describes the build option and assumes it is chosen.

---

## 2. Architecture at a glance

```mermaid
flowchart LR
    subgraph Client
        B[Browser<br/>React SPA]
    end

    subgraph On-prem host
        RP[Reverse proxy<br/>Nginx / Traefik<br/>TLS termination]
        API[API service<br/>FastAPI + Uvicorn]
        WS[Realtime<br/>WebSocket endpoint<br/>in the API process]
        WK[Worker<br/>Procrastinate jobs, cron,<br/>outbox relay]
        AV[ClamAV]
        PG[(PostgreSQL 18)]
        RD[(Redis 7)]
        OBJ[(Object storage<br/>S3-compatible)]
    end

    OKTA[Okta<br/>OIDC]
    SMTP[Internal SMTP relay]

    B -- HTTPS --> RP
    RP -- /api --> API
    RP -- /ws --> WS
    RP -- /files presigned --> OBJ
    RP -- static assets --> B
    API <--> PG
    API <--> RD
    API -- signs URLs --> OBJ
    WS <--> RD
    WK <--> PG
    WK -- publishes events --> RD
    WK --> OBJ
    WK --> AV
    WK --> SMTP
    WK -- user status sync --> OKTA
    API <-- OIDC code flow --> OKTA
```

**Shape:** a **modular monolith**. There is one Python codebase and one deployable image, run as two kinds of process: the API (which also serves WebSockets) and the worker (which also runs scheduled jobs and the outbox relay). At 20 concurrent users, microservices would add operational cost with no benefit. Internal modules have clear boundaries, so a module can be split out later if needed.

---

## 3. Technology stack

### 3.1 Backend

| Concern | Choice | Why |
|---|---|---|
| Language | **Python 3.13** | Team preference, mature ecosystem |
| Web framework | **FastAPI** | Async, typed with Pydantic, auto-generated OpenAPI, native WebSockets |
| ASGI server | **Uvicorn** (under Gunicorn or as standalone workers) | Production-proven |
| ORM / SQL | **SQLAlchemy 2.0** (async) | Mature, explicit, works well with Postgres-specific features |
| Migrations | **Alembic** | Standard partner to SQLAlchemy |
| Validation | **Pydantic v2** | Shared request/response schemas and per-column-type validation |
| OIDC client | **Authlib** | Well-maintained OIDC/OAuth2 library |
| Background jobs | **Procrastinate** (PostgreSQL-backed, async) | Jobs are rows in the main database: durable, covered by the database backup, inspectable with SQL. Has periodic (cron) tasks. See ADR-0008 |
| Postgres driver | **psycopg 3** (async) | Required by Procrastinate; one driver for the app and the job queue |
| Packaging | **uv** | Fast, reproducible dependency management |
| Lint / format / types | **Ruff**, **mypy** (or pyright) | |
| Tests | **pytest**, **pytest-asyncio**, **testcontainers** (real Postgres in tests) | |

### 3.2 Frontend

| Concern | Choice | Why |
|---|---|---|
| Language | **TypeScript** (strict) | Type-safe end to end with the generated API client |
| Framework | **React 19** | Largest ecosystem for rich interactive UIs |
| Build | **Vite** | Fast development server and builds |
| Routing | **TanStack Router** | Type-safe routes and search params, which suit saved views and filters |
| Server state | **TanStack Query** | Caching, **optimistic updates**, background refetch |
| Client state | **Zustand** | Small and simple for UI-only state (selection, panels) |
| Styling | **Tailwind CSS v4** | Fast, consistent, easy to theme |
| Components | **shadcn/ui** (on Radix primitives) | Accessible and fully owned, so it can be given a distinct visual identity |
| Tables | **TanStack Table + TanStack Virtual** | Headless, handles thousands of rows smoothly |
| Drag and drop | **dnd-kit** | Kanban, row reordering, group moves |
| Animation | **Motion** (Framer Motion) | Micro-interactions and layout transitions |
| Rich text | **Tiptap** | Comments, descriptions, @mentions |
| Charts | **Recharts** or **ECharts** | Dashboards |
| Dates | **date-fns** | |
| API client | **Generated from OpenAPI** (`openapi-typescript` + `openapi-fetch`, or Orval) | Backend and frontend contracts cannot silently drift |
| Tests | **Vitest**, **Testing Library**, **Playwright** (end to end) | |

### 3.3 Data and infrastructure

| Concern | Choice |
|---|---|
| Database | **PostgreSQL 18** |
| Pub/sub, sessions, presence, rate-limit counters | **Redis 7** (or Valkey). Holds no data that must survive a restart (section 12.4) |
| File attachments | **S3-compatible object storage**: the organisation's existing service if there is one, otherwise a self-hosted store (e.g. SeaweedFS or Garage). The MinIO open-source edition is in maintenance mode, so it is not the default. A local volume behind the same storage interface is acceptable for v1 |
| Virus scanning | **ClamAV** (`clamd` container) |
| Reverse proxy | **Nginx** or **Traefik** (TLS, static files, WebSocket upgrade) |
| Containers | **Docker** images; **Docker Compose** for v1 deployment |
| Email | Internal **SMTP** relay |

### 3.4 Alternatives considered

| Option | Decision |
|---|---|
| Django + DRF / Django Ninja | Viable. Rejected mainly because async WebSockets are simpler in FastAPI and its typed OpenAPI output is cleaner. Revisit if a built-in admin site becomes important. |
| Server-rendered HTML + HTMX | Excellent for forms and CRUD, but it struggles to match Monday-style inline editing, drag and drop and optimistic UI. |
| Python UI frameworks (Reflex, NiceGUI, Streamlit) | Not suitable for a polished, highly interactive collaborative app. |
| Next.js | Server rendering and SEO are not needed behind SSO. A plain SPA served as static files is simpler on-prem. |
| arq | Original choice in v0.1. Rejected: in maintenance-only mode since October 2025 (ADR-0008). |
| Celery | Needs a separate broker and is heavier than needed. Rejected (ADR-0008). |
| Postgres LISTEN/NOTIFY instead of Redis pub/sub | Used to wake the outbox relay and job workers. Redis is kept for browser fan-out, presence and rate limits, where TTL keys are simpler. Revisit if removing Redis entirely becomes attractive. |
| Adopting an existing product (Plane, OpenProject, ...) | See ADR-0000. |

---

## 4. Authentication and authorisation

### 4.1 Okta SSO — Backend-for-Frontend (BFF) pattern

The **backend** is the OIDC client. The browser never holds Okta tokens. It holds only an `HttpOnly`, `Secure`, `SameSite=Lax` session cookie. This is the current recommended pattern for browser apps and avoids storing tokens in browser storage.

```mermaid
sequenceDiagram
    participant U as Browser
    participant A as API (FastAPI)
    participant O as Okta
    participant R as Redis (sessions)

    U->>A: GET /auth/login
    A->>U: 302 to Okta /authorize (code + PKCE, state, nonce)
    U->>O: Authenticate (MFA per Okta policy)
    O->>U: 302 to /auth/callback?code=...
    U->>A: GET /auth/callback?code=...
    A->>O: Exchange code for tokens (back channel)
    O-->>A: id_token, access_token, refresh_token
    A->>A: Validate id_token, upsert user, map groups to roles
    A->>R: Store session (user id, roles, token refs)
    A->>U: Set-Cookie: session=...; HttpOnly; Secure; SameSite=Lax
    U->>A: API calls and WebSocket with cookie
```

**Details**

- **Okta app type:** OIDC *Web Application* (confidential client), Authorization Code flow with PKCE.
- **Scopes:** `openid profile email groups offline_access`. The refresh token is used for the session-renewal check under *Leavers* below.
- **Groups claim:** configure Okta to send group membership. Map Okta groups to app roles (for example `pm-app-admins` → system admin, `pm-app-users` → member).
- **Session lifetime:** sliding idle timeout (for example 8 hours) with an absolute maximum (for example 7 days). Sessions are stored server-side in Redis, so they can be revoked immediately.
- **Logout:** clears the local session and redirects to Okta's end-session endpoint (single logout).
- **CSRF:** `SameSite=Lax` cookie plus a CSRF token header on state-changing requests.
- **WebSockets:** authenticated with the same session cookie during the upgrade handshake, with an `Origin` check.
- **User provisioning:** just-in-time on first login. **SCIM** (phase 3) lets Okta push joiners, leavers and deactivations, so departed staff disappear from people pickers automatically.
- **Leavers before SCIM:** just-in-time provisioning alone never tells the app that someone has left. From phase 1:
  - an hourly job reads user status from the Okta Users API (through an Okta API service app with read-only user access) and deactivates users who are suspended or deprovisioned in Okta. Deactivation deletes their sessions and invalidates their personal access tokens at once;
  - when a sliding session is renewed, the API uses the refresh token with Okta. If Okta refuses it, the session ends.

  Together these limit a leaver's remaining access to about one hour, instead of up to 7 days (sessions) or 90 days (tokens).
- **Access for other programs** (integrations, scripts): personal access tokens and Okta client credentials, scoped and revocable. See section 11.

### 4.2 Authorisation model

Role-based at the workspace and board level, enforced on the server for every request:

| Level | Roles |
|---|---|
| System | `admin`, `member`, `guest` (guests see only boards shared with them) |
| Workspace | `owner`, `member`, `viewer` |
| Board | `owner`, `editor`, `commenter`, `viewer`; boards can be *open* (inherit workspace) or *private* |

Permission checks sit in one service layer (`can(user, action, resource)`), not in route handlers, and the rules are covered by tests. Postgres row-level security is **not** needed for single-tenant use. It stays an option if multi-tenancy ever arrives.

---

## 5. Domain and data model

### 5.1 Core entities

```mermaid
erDiagram
    USER ||--o{ WORKSPACE_MEMBER : ""
    WORKSPACE ||--o{ WORKSPACE_MEMBER : ""
    WORKSPACE ||--o{ BOARD : contains
    BOARD ||--o{ BOARD_MEMBER : ""
    BOARD ||--o{ COLUMN : defines
    BOARD ||--o{ GROUP : has
    BOARD ||--o{ VIEW : "saved views"
    GROUP ||--o{ ITEM : contains
    ITEM ||--o{ ITEM : subitems
    ITEM ||--o{ COMMENT : ""
    ITEM ||--o{ ATTACHMENT : ""
    ITEM ||--o{ ITEM_DEPENDENCY : ""
    BOARD ||--o{ AUTOMATION : ""
    BOARD ||--o{ ACTIVITY : "audit log"
    USER ||--o{ NOTIFICATION : ""
```

| Entity | Notes |
|---|---|
| `workspace` | Top-level container, typically a team or department |
| `board` | A project or process. Has columns, groups, views and members |
| `column` | Typed field definition: `type`, `title`, `settings` (JSONB, e.g. status labels and colours), `position` |
| `group` | Coloured section within a board (e.g. "This sprint", "Backlog") |
| `item` | A task or row. Core fields as real columns; custom values in `values JSONB` |
| `view` | Saved presentation: `type` (table, kanban, calendar, timeline, chart) + `config JSONB` (filters, sort, grouping, visible columns) |
| `activity` | Append-only event log, used for the update feed, history, real-time catch-up (section 6) and undo (5.5). Partitioned by month. Partitions older than the retention period (configurable, default 2 years) are exported to archive storage and then dropped. Entries are never changed |
| `outbox` | Events waiting to be published (section 6). Rows are deleted shortly after publishing |
| `comment` | Rich text (Tiptap JSON), with @mentions |
| `attachment` | Metadata in Postgres; bytes in object storage |
| `automation` | Trigger → condition → action rules (JSONB definition) |
| `notification` | Per-user inbox entries |

### 5.2 Custom columns using JSONB

Flexible, user-defined columns are the central feature of a Monday-style tool. Approach:

- `column` rows define the **schema** of a board.
- `item.values` is a JSONB object keyed by **column id**:

  ```json
  {
    "c_8f2a": {"label_id": "done"},
    "c_19bd": {"user_ids": ["u_12", "u_40"]},
    "c_77e1": {"date": "2027-01-15"},
    "c_a03c": {"number": 42.5}
  }
  ```

- Each **column type** is a Python class with a Pydantic schema, validation, sort key, filter operators and a "display as text" function. Adding a new column type means adding a backend class and a frontend cell component, with no database migration.
- **Indexes:** a GIN index on `item.values` (`jsonb_path_ops`) for containment queries such as "items assigned to me". Add expression indexes for hot paths as they appear.
- **Cross-board queries** ("My Work", dashboards) use containment queries plus a small denormalised `item_assignee` table if needed for speed.
- **Writing values:** a cell update changes only its own key, in SQL: `UPDATE item SET values = jsonb_set(values, '{c_8f2a}', :value), version = version + 1 ...` (or `values || :patch` for several keys). Never read `values` into Python, change it and write the whole object back (the default behaviour for an ORM-mapped JSONB attribute): with concurrent edits, that loses updates. This is a code-review rule, backed by a concurrency test in CI.
- **Deleting and changing columns:** deleting a column soft-deletes the `column` row, and a background job later removes its key from `item.values`. Changing a column's type (e.g. text → number) runs a background job that converts each value with the new type's parser; values that cannot be converted stay visible in the item's history. The column is read-only while the job runs.
- **Sorting and pagination on custom columns:** each column type provides a sort-key expression (e.g. `(values->'c_77e1'->>'date')::date`). The pagination cursor holds the sort-key value of the last row plus the item `id`, so cursors stay stable when values are equal or null. Nulls sort last.
- **Dates and time zones:** a date column stores either a date only (`2027-01-15`, no time zone) or a UTC timestamp, depending on the column setting. Each user has a time zone in their profile (default: the organisation's). Reminders such as "due today" are evaluated in the assignee's time zone.
- **Subitems** are rows in the same `item` table with a `parent_id`. Whether they share the parent board's columns or have their own column set is open question 10.

Initial column types: text, long text, status/label, people, date, date range (timeline), number, checkbox, dropdown, tags, link, file, priority, progress (computed), dependency, formula (phase 2), relation/mirror (phase 2).

### 5.3 Ordering

Items, groups and columns use **fractional indexing** (sortable string keys such as `"a0"`, `"a0V"`). Moving an item between two others writes **one row**, with no renumbering. Libraries: `fractional-indexing` on both the Python and npm side. A periodic job rebalances keys if they grow long.

- **Collation:** position columns are declared `COLLATE "C"`, so Postgres compares keys byte by byte, as the libraries do. With a locale collation such as `en_US.UTF-8`, mixed-case keys sort in a different order and items appear in the wrong place.
- **Ties:** two users who drop items into the same gap at the same time get the same key. Every ordered query sorts by `(position, id)`, so the order is still stable and the same for everyone. The rebalancing job removes duplicates.
- **Compatibility:** the Python and npm libraries are pinned to versions that use the same algorithm, and a shared test fixture checks that both generate and order keys identically.

### 5.4 Conventions

- Primary keys: **UUIDv7** (time-ordered, good index locality), generated with PostgreSQL 18's `uuidv7()` or in Python. Clients may supply the ID of a new object, so the optimistic UI can refer to it at once. The server checks that it is a valid UUIDv7 with a timestamp close to the current time, and returns `409 Conflict` if the ID already exists.
- Every table: `created_at`, `updated_at`, `created_by`. Soft delete (`deleted_at`) for boards, items and comments so they can be restored from a trash bin.
- Concurrency: updates are applied **per field** (section 5.2), so two people editing different cells of the same row never conflict. A `version` integer on `item` increases on every change and is exposed as the item's `ETag`. The web UI does not send `If-Match` and gets per-field last-write-wins. Programs can send `If-Match` (section 11.5) when they need the stricter rule: *any* newer change to the item, in any field, makes their update fail with `412`.

### 5.5 Undo

Undo covers **the user's own recent changes in the current session** (for example the last 20). Undo writes the previous value back as a new change. It is refused, with a message, if someone else has changed that field since. Undoing a delete restores the object from the trash. Other people's changes are reverted from the item's history, not with undo.

---

## 6. Real-time collaboration

```mermaid
sequenceDiagram
    participant A as User A (browser)
    participant API as API
    participant PG as Postgres
    participant RL as Outbox relay (worker)
    participant R as Redis pub/sub
    participant WS as WebSocket hub
    participant B as User B (browser)

    A->>A: Optimistic update (UI changes instantly)
    A->>API: PATCH /items/{id} {column, value, client_op_id}
    API->>PG: Write item + activity + outbox row in one transaction
    API-->>A: 200 (confirms; client reconciles)
    PG-->>RL: NOTIFY outbox
    RL->>PG: Read new outbox rows in order
    RL->>R: Publish event on channel board:{id}
    R-->>WS: Event
    WS-->>B: {type: item.updated, ...}
    B->>B: Patch TanStack Query cache
```

- **Channels** per board (`board:{id}`), per user (`user:{id}` for notifications) and per item (when the item detail panel is open, for comments and typing).
- **Events** are small, typed deltas (`item.created`, `item.updated`, `item.moved`, `comment.added`, ...) defined once as Pydantic models and exported to TypeScript.
- **Ordering:** each board has a sequence number, increased in the same transaction as the change (`UPDATE board SET seq = seq + 1 ... RETURNING seq`). This row lock serialises writes per board, which is acceptable at this scale. Each event carries its number.
- **Gaps and reconnects:** events reach clients in sequence order because a single relay publishes them (below). If a client sees a gap or reconnects, it calls `GET /boards/{id}/activity?after_seq=N` and applies the missing events. It refetches the whole board only if the gap is too old to replay (e.g. more than 1,000 events or 24 hours).
- **Presence:** "who's viewing" avatars and "is typing" indicators via short-TTL keys in Redis.
- **Publishing:** every change writes its event to a **transactional outbox** table in the same database transaction. An **outbox relay** in the worker process is woken by `LISTEN/NOTIFY`, reads new rows in sequence order, publishes them to Redis, and creates the jobs that react to them (notifications, automations, and webhook deliveries from phase 3). A Postgres advisory lock keeps exactly one relay active, so events stay in order even with several API replicas. If the relay or Redis is down, events wait in the outbox and are published when it recovers; nothing is lost. The relay adds a few milliseconds, well inside the 1-second goal.
- **Conflict policy:** last write wins **per field**, which matches the behaviour of Monday and ClickUp. Real-time co-editing of long text (CRDT, e.g. Yjs) is a phase-3 option for item descriptions only.

**Scale:** 20 concurrent users is light. A single API process can hold hundreds of WebSocket connections. Redis pub/sub allows running 2+ API replicas behind the proxy without sticky sessions. The WebSocket endpoint runs inside the API process; there is no separate realtime service.

---

## 7. Background work

Run by **Procrastinate** workers, with jobs stored in PostgreSQL (ADR-0008). The same worker process runs the periodic (cron) tasks and the outbox relay (section 6). Jobs that react to a change are created by the relay from the outbox, not directly by request handlers, so a job is never created for a change that was rolled back and never lost for one that was committed. Long jobs (imports, exports) run on a separate queue so they cannot delay notifications.

| Job | Trigger |
|---|---|
| Notifications (in-app + email digests) | Events, mentions, assignments |
| Due-date and overdue reminders | Cron (every 15 min) |
| Recurring items | Cron |
| Automations ("when status → Done, notify owner and move to Completed") | Events |
| Attachment processing (virus scan via ClamAV, then thumbnails; section 14) | Upload completed |
| Import from Monday.com / ClickUp (CSV / API) | Admin action |
| Exports (CSV / Excel) | User action |
| Okta user-status sync (leavers, section 4.1) | Cron (hourly) |
| Column clean-up and type conversion (section 5.2) | Column deleted or type changed |
| Fractional index rebalancing, trash purge, activity partition archiving, outbox and job-table clean-up | Nightly cron |

**Automations engine:** rules are stored as JSONB (`trigger`, `conditions[]`, `actions[]`), evaluated in the worker from activity events, with loop protection (maximum depth, and automations cannot re-trigger themselves) and an execution log visible to board owners.

---

## 8. Search

**Postgres full-text search** is enough at this scale:

- A generated `tsvector` column on items (name + text values) and comments, with a GIN index.
- `pg_trgm` for fuzzy and typo-tolerant matching in the command palette (⌘K).
- Results are filtered by permissions inside the query.

A dedicated search engine (Meilisearch / OpenSearch) is not needed unless the data grows well beyond about a million items.

---

## 9. Frontend architecture

### 9.1 Structure

```
web/src/
  app/              # router, providers, layout shell
  api/              # generated client + TanStack Query hooks
  realtime/         # WebSocket client, event → cache reducers
  features/
    boards/         # board shell, groups, toolbar
    views/
      table/        # virtualised grid, inline cell editors
      kanban/
      calendar/
      timeline/     # Gantt with dependencies
      dashboard/
    items/          # item detail side panel, comments, activity
    columns/        # one folder per column type: cell, editor, filter
    automations/
    inbox/          # notifications
    search/         # command palette
  components/ui/    # shadcn/ui components (owned and themed)
  lib/              # fractional indexing, date utilities, formatting
  styles/           # Tailwind theme tokens
```

### 9.2 What makes it feel modern and fast

- **Optimistic everything:** every edit updates the TanStack Query cache immediately and rolls back on error with a toast.
- **Virtualised table** with keyboard navigation (arrow keys, Enter to edit, Esc to cancel) and inline editors for each column type.
- **Item side panel** opens over the board, so you never lose context.
- **Command palette (⌘K)** for search and quick actions. **Keyboard shortcuts** throughout.
- **Micro-interactions:** colour transitions on status pills, spring-based drag and drop, a small celebration when an item is marked done.
- **Skeleton loaders** instead of spinners. Route-level code splitting.
- **Responsive** down to tablet and phone (kanban and item panel first). Installable as a **PWA**.

### 9.3 Visual design system

- **Design tokens** (CSS variables via Tailwind v4 `@theme`) for colour, radius, spacing and elevation. Light and dark mode from day one.
- **A vivid label palette** of about 20 accessible colours for statuses, groups and tags, each with a tested foreground and background pair that meets **WCAG AA** contrast in both themes.
- **Distinct identity:** our own colour palette, typography (e.g. Inter or Geist), iconography (Lucide) and illustration style. We follow familiar *interaction patterns* but do not copy Monday.com or ClickUp's visual design or assets.
- **Accessibility:** Radix primitives provide focus management and ARIA. Automated checks with axe in Playwright.

---

## 10. Backend structure

```
api/src/pm/
  main.py               # FastAPI app factory
  config.py             # pydantic-settings (env-driven)
  db/                   # engine, session, base model, Alembic env
  auth/                 # OIDC (Okta), sessions, CSRF, Okta user sync, SCIM (phase 3)
  permissions/          # can(user, action, resource)
  modules/
    workspaces/
    boards/
    columns/            # column type registry and per-type classes
    items/
    views/
    comments/
    attachments/
    automations/
    notifications/
    search/
    activity/
  realtime/             # WebSocket endpoint, Redis pub/sub, event models
  worker/               # Procrastinate app, jobs, periodic tasks, outbox relay
  common/               # errors, pagination, ids (UUIDv7), fractional index
```

Each module has `router.py` (HTTP), `schemas.py` (Pydantic), `models.py` (SQLAlchemy), `service.py` (business logic and permission checks) and `events.py` (real-time events it emits). Route handlers stay thin, and services are tested directly.

**API style:** REST + JSON, versioned under `/api/v1`, cursor-based pagination, RFC 9457 problem-details errors. A bulk endpoint handles multi-select edits. The OpenAPI schema is generated in CI and the TypeScript client is regenerated from it. The full contract for external callers is in section 11.

---

## 11. Public API for external programs

The API is a **first-class product**, not an internal detail of the UI. Separate programs, such as scripts, pipelines, reporting tools, other internal systems and chat bots, must be able to read and change project data safely and reliably.

### 11.1 API-first principle

- The web UI uses **exactly the same API** that external programs use. There are no private UI-only endpoints for business operations, so anything a user can do in the UI, a program can do through the API (subject to permissions).
- The same service layer enforces the same permission checks whether the caller is a browser or a program.
- The API is designed resource by resource (`/workspaces`, `/boards`, `/boards/{id}/columns`, `/items`, `/items/{id}/comments`, `/views`, `/users`, `/webhooks`, ...), using **stable public IDs** (UUIDs).

```mermaid
flowchart LR
    UI[Web UI<br/>session cookie] --> GW
    SCR[Scripts / CLIs<br/>personal access token] --> GW
    SVC[Other systems<br/>Okta client credentials] --> GW
    GW[/api/v1<br/>auth · rate limit · scopes/] --> SVC_LAYER[Service layer<br/>permissions · validation]
    SVC_LAYER --> PG[(PostgreSQL)]
    SVC_LAYER --> EV[Events] --> WH[Webhook delivery<br/>worker] --> EXT[External receivers]
```

### 11.2 Authentication for programs

The API accepts three kinds of credentials. All of them resolve to a **principal** (a user or a service account) that the normal permission rules apply to.

| Caller | Credential | Acts as | Typical use |
|---|---|---|---|
| Browser | Session cookie (section 4.1) | The signed-in user | The web UI |
| A person's own scripts | **Personal access token** (PAT), sent as `Authorization: Bearer pat_...` | That user, limited to the token's scopes | Ad-hoc scripts, spreadsheets, notebooks, CLIs |
| Another system | **Okta OAuth 2.0 client credentials**: the program gets an access token from Okta and sends it as `Authorization: Bearer <jwt>`. The API validates the JWT signature, issuer, audience and expiry | A **service account** registered in the app | Integrations owned by other teams, scheduled pipelines |

**Details**

- **Personal access tokens** are created and revoked by users in their settings. They carry a name, scopes, an optional expiry (default 90 days, maximum set by admins) and an optional board restriction. Only a hash is stored, and the token is shown once. The prefix (`pat_`) lets secret scanners detect leaked tokens.
- **Service accounts** are created by admins, mapped to an Okta client ID, and added to workspaces and boards like any other member. Their access is therefore visible and auditable in the same place as people's access.
- Okta access tokens are validated **locally** against Okta's cached signing keys (JWKS), so the API does not call Okta on every request.
- **CSRF protection applies only to cookie sessions.** Requests with bearer tokens never use cookies, so they are not vulnerable to CSRF.
- Leavers: when a user is deactivated (by the Okta sync job, SCIM or an admin; section 4.1), all their sessions and personal access tokens stop working immediately.
- **Okta licensing:** for our own API, the client credentials flow needs an Okta **custom authorization server**, which comes with Okta's API Access Management feature. Access tokens from the Org authorization server are meant for Okta's own APIs and cannot be validated by ours. If API Access Management is not available, service accounts use app-issued **service tokens** (like personal access tokens, but owned by the service account) instead (open question 11).

### 11.3 Scopes

Tokens are limited by scopes as well as by the principal's permissions. Both must allow an action.

| Scope | Grants |
|---|---|
| `boards:read` | Read workspaces, boards, columns, groups, items, views |
| `boards:write` | Create, update, move and delete items, groups and columns |
| `comments:read` / `comments:write` | Read / post comments and updates |
| `files:read` / `files:write` | Download / upload attachments |
| `users:read` | Look up users (for people columns) |
| `webhooks:manage` | Create and manage webhook subscriptions |
| `admin` | Workspace and user administration (service accounts only, admin approval required) |

Phase 1 ships every scope except `admin` (phase 2, with service accounts) and `webhooks:manage` (phase 3, with webhooks).

### 11.4 Contract and stability

- **Versioning:** the major version is in the URL (`/api/v1`). Within a version, only **backward-compatible changes** are allowed (new endpoints, new optional fields, new enum values that clients are told to tolerate).
- **Breaking changes** go into `/api/v2`, which runs alongside v1. **Deprecation policy:** at least 6 months' notice, `Deprecation` and `Sunset` response headers, and an announcement in the changelog.
- **Contract testing in CI:** the generated OpenAPI schema is compared with the last released one (e.g. with `oasdiff`), and the build fails on an unapproved breaking change.
- **Documentation:** interactive API reference at `/api/docs` (Scalar or Redoc), generated from the OpenAPI schema, plus a getting-started guide, authentication guide, examples and a changelog.
- **Client libraries:** a **Python client** (generated with `openapi-python-client` and published to the internal package index) and the existing TypeScript client. Other languages can generate their own from the published OpenAPI file.

### 11.5 Conventions that make the API pleasant to use

| Concern | Convention |
|---|---|
| Format | JSON, `snake_case` field names, ISO 8601 UTC timestamps |
| Errors | RFC 9457 problem details with a stable `type` code and per-field validation errors |
| Pagination | Cursor-based (`?cursor=...&limit=...`, max 200), with `next_cursor` in the response. Works when sorting by custom columns (section 5.2) |
| Filtering and sorting | `?filter[status]=done&filter[assignee]=me&sort=-updated_at`. Saved board views can also be queried directly (`GET /views/{id}/items`) |
| Custom columns | Item values returned both **keyed by column ID** (stable for programs) and with column **titles and types** available from `/boards/{id}/columns`. An `?expand=columns` option returns readable values |
| Partial updates | `PATCH` with only the fields to change |
| Idempotency | `Idempotency-Key` header on `POST` requests, so a retried request never creates duplicates |
| Concurrency | `ETag` (the item `version`) and optional `If-Match` on items. With `If-Match`, the update fails with `412` if the item has changed in any field since it was read. Without it, updates are per-field last-write-wins, as in the UI (section 5.4) |
| Bulk operations | `POST /items:batch` for up to 500 creates or updates in one request (one transaction, per-item results) |
| Incremental sync | `?updated_since=<timestamp>` on item and comment lists, so programs can poll for changes efficiently |
| Rate limits | Enforced in the application with counters in Redis, per token and per session (default e.g. 600 requests per minute, adjustable per service account). Returned as `RateLimit-*` headers, `429` with `Retry-After` when exceeded |
| Correlation | Every response has an `X-Request-Id`, which also appears in server logs, making support straightforward |

### 11.6 Webhooks (push notifications to other programs) — phase 3

Webhooks are designed now and delivered in phase 3 (section 11.10). Instead of polling, external programs can **subscribe to events**:

- Subscriptions are created through the API or the UI: target URL, event types (e.g. `item.created`, `item.updated`, `item.status_changed`, `comment.created`) and scope (a board or workspace).
- Delivery jobs are created by the **outbox relay** (section 6) from the **transactional outbox** (events are written in the same database transaction as the change), so no event is lost if a process restarts.
- Each delivery is **signed** (HMAC-SHA256 header with a timestamp, following the Standard Webhooks specification), so receivers can verify that it came from us and is not a replay.
- **At-least-once delivery** with exponential back-off retries for up to 24 hours. Each event has a unique ID so receivers can ignore duplicates. Subscriptions that keep failing are disabled automatically and their owners notified.
- A **delivery log** in the UI shows recent attempts, response codes and lets owners redeliver an event.
- Webhook payloads contain the event and the changed fields. Receivers call the API if they need more, so webhooks never expose data the subscriber's token couldn't read.

Webhooks also let **automations call external systems** (an automation action "send webhook").

### 11.7 Real-time streaming for programs (optional)

Programs that need live updates without exposing a public URL for webhooks can connect to the same WebSocket endpoint with a bearer token. This is optional and lower priority than webhooks.

### 11.8 Network exposure

**Decision:** the API (and the whole app) is reachable from the **internal network only**. External programs must run inside the network or connect through the organisation's VPN.

- The reverse proxy listens only on internal interfaces, with an internal DNS name (e.g. `pm.internal.example`) and a certificate from the internal certificate authority.
- Firewall rules allow HTTPS (443) to the proxy from internal subnets only. Postgres, Redis and the object store are not reachable from outside the application host; browsers reach stored files only through presigned URLs on the proxy's `/files` route.
- Authentication is still required for every call. Being on the internal network never grants access on its own.
- **Webhooks** may only be sent to internal addresses. An allow-list of permitted hosts or subnets stops webhook URLs from being used to probe other internal services (server-side request forgery).
- Calls to Okta (sign-in, token validation keys) go outbound to Okta's cloud service, so the application host needs outbound HTTPS to the organisation's Okta domain.

**If outside access is needed later**, the design does not have to change. Expose only `/api` through the organisation's existing perimeter (DMZ reverse proxy or API gateway, ideally with a web application firewall), require Okta client credentials rather than personal access tokens from outside, and apply stricter rate limits for external callers.

### 11.9 Governance

- Every API call is attributed to a principal and token in the activity log ("Updated by *Reporting pipeline* via API").
- Admins can see all service accounts, personal access tokens (metadata only), their last use and their request volume, and can revoke any of them.
- Per-token usage metrics are exported to Prometheus.

### 11.10 Launch approach (first API users not yet known)

Because we don't yet know which programs will use the API first, v1 is designed for **general-purpose use** rather than tailored to particular integrations:

- **Full coverage:** every resource the UI uses is available, with the conventions in 11.5, so no likely use case is blocked.
- **Self-service:** personal access tokens, interactive API reference pages and a getting-started guide let teams start without asking the app's developers for help. Service accounts and the published Python client follow in phase 2, when real users show what they need.
- **Learn from usage:** per-token metrics (11.9) show which programs appear, which endpoints they call and how heavily. This tells us where to add convenience endpoints, higher rate limits or webhooks.
- **Webhooks are deferred to phase 3**, but the outbox is built in phase 1 because real-time updates depend on it (section 6). Adding webhooks later therefore needs no changes to how data is written.
- **Polling in the meantime:** programs that need to follow changes use `?updated_since=` (11.5), which is efficient at this scale.

---

## 12. Deployment (on-prem)

### 12.1 v1 topology — single host with Docker Compose

Comfortably sufficient for 200 users / 20 concurrent:

| Container | Replicas | Notes |
|---|---|---|
| `proxy` (Nginx/Traefik) | 1 | TLS (internal CA certificate), serves SPA static files, proxies `/api` and `/ws` |
| `api` | 2 | Uvicorn workers; also serves the WebSocket endpoint. Two replicas allow restarting one at a time (section 12.6) |
| `worker` | 1–2 | Procrastinate jobs, periodic tasks and the outbox relay (one active relay, through an advisory lock) |
| `clamav` | 1 | Virus-scanning daemon (`clamd`). Needs a few GB of RAM for its signatures |
| `postgres` | 1 | Data on a dedicated volume. Ideally a **separate VM** or existing managed Postgres service |
| `redis` | 1 | No persistence needed: it holds only pub/sub, presence, rate-limit counters and sessions. After a restart, users go through Okta sign-in again, which is normally silent |
| `objectstore` | 0–1 | Only if no existing S3-compatible service is available (section 3.3) |

**Suggested sizing:** application VM with 4 vCPU, 16 GB RAM (ClamAV alone needs several GB), 50 GB disk. Database VM with 4 vCPU, 16 GB RAM, SSD storage sized for data + WAL + 30 days of backups.

### 12.2 Path to Kubernetes

If the organisation already runs Kubernetes (or OpenShift), the same images deploy with a Helm chart. Nothing in the design depends on Compose.

### 12.3 Configuration and secrets

- Twelve-factor: all configuration via environment variables (`pydantic-settings`).
- Secrets (Okta client secret, database password, session key) come from the organisation's secret store (e.g. Vault) or Docker secrets, **never** from the repository.

### 12.4 Backups and recovery

| What | How | Target |
|---|---|---|
| PostgreSQL | **pgBackRest** (or Barman): nightly full + continuous WAL archiving for point-in-time recovery | RPO ≤ 15 min, RTO ≤ 2 h |
| Object storage | Nightly mirror to secondary storage (or the existing service's own backup) | RPO 24 h |
| Redis | Not backed up. It holds no durable data; jobs and events live in PostgreSQL | — |
| Restore test | Automated monthly restore into a staging environment | — |

### 12.5 Environments

`dev` (Compose on laptops) → `staging` (on-prem, mirrors production, separate Okta app) → `production`.

### 12.6 Deployments and database migrations

- Docker Compose has no built-in rolling update. Deploys replace the `api` replicas one at a time with a small script (or a tool such as `docker-rollout`), and the proxy routes only to replicas that pass `/readyz`. Until that is in place, a deploy causes a few seconds of downtime, which is acceptable for an internal tool outside working hours.
- Because old and new versions run side by side during a deploy, migrations follow **expand/contract**: a release only adds tables, columns and indexes in a backward-compatible way. Removing or renaming happens in a later release, once no running code uses the old shape.
- Migrations run as a one-off step before the new containers start, never automatically at application start-up.

---

## 13. Observability

| Concern | Tooling |
|---|---|
| Logs | Structured JSON (`structlog`) with request id and user id → organisation's log platform (e.g. ELK/Loki) |
| Metrics | `prometheus-fastapi-instrumentator`, Postgres/Redis exporters → Prometheus + Grafana |
| Errors | Self-hosted **GlitchTip** (Sentry-compatible SDKs, much lighter to run than self-hosted Sentry), or the organisation's existing Sentry if there is one |
| Jobs and outbox | Queue length, age of the oldest waiting job, failed jobs and outbox lag. Alert if outbox lag exceeds 30 seconds |
| Tracing | OpenTelemetry (optional, phase 2) |
| Health | `/healthz` (liveness), `/readyz` (database + Redis) |
| Product analytics | Self-hosted, privacy-respecting (e.g. PostHog self-hosted) — optional |

---

## 14. Security

- SSO only (no local passwords). MFA enforced by Okta policy.
- TLS everywhere, including internal service connections where feasible.
- Server-side authorisation on every request and WebSocket subscription.
- Content Security Policy, HSTS, `X-Content-Type-Options`, `frame-ancestors 'none'`.
- Rich text sanitised on the server (allow-listed Tiptap node types).
- Uploads: the browser uploads with a presigned URL into a **quarantine** prefix. When the upload completes, a job checks size and content type and scans the file with ClamAV. Only clean files move to the permanent location and become downloadable; infected files are deleted and the uploader is notified. Downloads use presigned URLs through the proxy (`/files`), with `Content-Disposition: attachment` for untrusted types.
- The app and its API are reachable from the **internal network only** (section 11.8).
- Rate limiting in the application (per session and per API token, counters in Redis), plus a coarse per-IP connection limit at the proxy.
- Leavers lose access within about an hour, before SCIM is in place (section 4.1).
- Dependency scanning (`pip-audit`, `npm audit`/Renovate), container scanning (Trivy) in CI.
- The append-only `activity` table provides an audit trail. Admin actions are also logged.
- Data-protection review: personal data is limited to names, emails and work content. Retention rules for activity and trash are configurable.

---

## 15. Development workflow

### 15.1 Repository layout (monorepo)

```
/
  api/                  # Python backend (uv project)
  web/                  # React frontend (pnpm)
  deploy/
    compose/            # docker-compose.yml, .env.example
    helm/               # (later)
    nginx/
  docs/
    ARCHITECTURE.md
    adr/                # Architecture Decision Records
  .github/ or .gitlab/  # CI pipelines
```

### 15.2 Local development

`docker compose up` starts Postgres, Redis, a local S3-compatible store and a **mock OIDC provider** (e.g. `mock-oauth2-server`), so developers don't need Okta locally. The API runs with hot reload; Vite runs the frontend with hot module replacement.

### 15.3 CI pipeline

1. Lint and type-check (Ruff, mypy, ESLint, `tsc`).
2. Unit and integration tests (pytest with a real Postgres via testcontainers; Vitest).
3. Generate the OpenAPI schema and fail if the generated TypeScript client is out of date.
4. Build images, scan them (Trivy), push to the internal registry.
5. Playwright end-to-end tests against the Compose stack.
6. Deploy to staging automatically; deploy to production manually with approval.

### 15.4 Decision records

Significant decisions are recorded as short ADRs in `docs/adr/`. ADR-0000 records the build-vs-buy decision. The decisions in section 18 become ADRs 0001–0011 (ADR-0008, the job queue, is already drafted).

---

## 16. Delivery phases (indicative)

| Phase | Scope |
|---|---|
| **0 — Foundations** | Repository, CI, Compose stack, Okta login, users/workspaces/boards, design system and app shell, API conventions and OpenAPI contract checks |
| **1 — Core MVP** | Table view with inline editing, groups, core column types, item panel, comments + @mentions, real-time updates, notifications inbox, search, trash/restore. **Public API v1**: personal access tokens, scopes (except `admin` and `webhooks:manage`), rate limits, API reference docs. Outbox relay, Okta user-status sync |
| **2 — Views and productivity** | Kanban, calendar, timeline/Gantt with dependencies, saved views, filters, "My Work", templates, email notifications, Monday.com import. **API:** service accounts via Okta client credentials, `admin` scope, published Python client |
| **3 — Automation and insight** | Automations, recurring items, dashboards and charts, formula and relation columns, SCIM provisioning, **webhooks** |
| **4 — Polish and scale** | Time tracking, forms, PWA, collaborative description editing, performance tuning |

The product specification will refine this.

---

## 17. Open questions

1. Does the organisation have an existing **Kubernetes/OpenShift** platform, or should v1 target a VM with Compose?
2. Is there an existing **managed PostgreSQL** service and backup tooling we should use?
3. Are there **object storage** (S3-compatible) and **log/metrics** platforms already available?
4. Which **Okta groups** should map to app admins and users? Will **SCIM** provisioning be permitted?
5. Does any data need special classification (personal, sensitive or research data) that affects retention or hosting?
6. Must existing **Monday.com** history (comments, activity, files) be migrated, or only current boards and items?
7. Integrations needed at launch (Slack/Teams notifications, calendar sync, email-to-item, Git links)?
8. ~~Which external programs will call the API first, and do any need webhooks at launch?~~ **Resolved:** no webhooks at launch (they stay in phase 3). The first API users are not yet known, so the API is designed for general use (section 11.10).
9. ~~Will external programs be on the internal network only?~~ **Resolved:** internal network only for now (section 11.8).
10. Do **subitems** share the parent board's columns, or have their own column set? (Affects section 5.2.)
11. Does the organisation's Okta licence include **API Access Management** (custom authorization servers)? It is needed for service accounts through client credentials (section 11.2). Separately, can we have an Okta API service app with read-only user access for the leaver sync (section 4.1)?
12. Confirm the **data volume** targets in section 1 (items per board, total items).
13. ADR-0000 (build vs buy) must be accepted before phase 0 starts.

---

## 18. Summary of key decisions

| # | Decision |
|---|---|
| 0 | Build rather than adopt an existing product — **pending**, see ADR-0000 |
| 1 | Modular monolith: one Python codebase, run as API (including WebSockets) and worker processes |
| 2 | FastAPI + SQLAlchemy 2 + Alembic + Pydantic v2 on Python 3.13 |
| 3 | PostgreSQL 18 as the system of record; JSONB for custom column values |
| 4 | React + TypeScript SPA (Vite, TanStack, Tailwind, shadcn/ui), with an API client generated from OpenAPI |
| 5 | Okta OIDC via a backend-for-frontend; server-side sessions in Redis; no tokens in the browser |
| 6 | Real-time via WebSockets + Redis pub/sub, fed in order from a transactional outbox; per-field last-write-wins; optimistic UI |
| 7 | Fractional indexing for all ordering (`COLLATE "C"`, `id` as tie-break) |
| 8 | Procrastinate (PostgreSQL-backed) for background jobs and scheduled tasks (ADR-0008) |
| 9 | Postgres full-text search + `pg_trgm`; no separate search engine |
| 10 | On-prem with Docker Compose for v1; Kubernetes-ready images |
| 11 | API-first: one public, versioned REST API used by both the UI and external programs, with personal access tokens, Okta service accounts, scopes and rate limits; signed webhooks in phase 3 |

---

## 19. Change log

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
