# Project Management App — Architecture

| | |
|---|---|
| **Status** | Draft v0.1 — for review |
| **Date** | 2026-12-01 |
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
        WS[Realtime<br/>FastAPI WebSockets]
        WK[Worker<br/>arq]
        SCH[Scheduler<br/>arq cron]
        PG[(PostgreSQL 17)]
        RD[(Redis 7)]
        OBJ[(Object storage<br/>MinIO / S3-compatible)]
    end

    OKTA[Okta<br/>OIDC]
    SMTP[Internal SMTP relay]

    B -- HTTPS --> RP
    RP -- /api --> API
    RP -- /ws --> WS
    RP -- static assets --> B
    API <--> PG
    API <--> RD
    API -- presigned URLs --> OBJ
    WS <--> RD
    WK <--> PG
    WK <--> RD
    WK --> SMTP
    SCH --> RD
    API <-- OIDC code flow --> OKTA
```

**Shape:** a **modular monolith**. There is one Python codebase and one deployable image, run as several processes (API, worker, scheduler). At 20 concurrent users, microservices would add operational cost with no benefit. Internal modules have clear boundaries, so a module can be split out later if needed.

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
| Background jobs | **arq** (Redis-backed, async) | Lightweight, async-native, has cron. Celery is the fallback if needs grow |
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
| Database | **PostgreSQL 17** |
| Cache, pub/sub, job queue, sessions | **Redis 7** (or Valkey) |
| File attachments | **MinIO** (S3-compatible, on-prem). A local volume is acceptable for v1 if MinIO is not wanted |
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
| Celery | Heavier than arq. Kept as the fallback. |
| Postgres LISTEN/NOTIFY instead of Redis | Could work at this scale, but Redis is needed anyway for jobs and sessions. |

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
- **Scopes:** `openid profile email groups` (plus `offline_access` if refresh is needed).
- **Groups claim:** configure Okta to send group membership. Map Okta groups to app roles (for example `pm-app-admins` → system admin, `pm-app-users` → member).
- **Session lifetime:** sliding idle timeout (for example 8 hours) with an absolute maximum (for example 7 days). Sessions are stored server-side in Redis, so they can be revoked immediately.
- **Logout:** clears the local session and redirects to Okta's end-session endpoint (single logout).
- **CSRF:** `SameSite=Lax` cookie plus a CSRF token header on state-changing requests.
- **WebSockets:** authenticated with the same session cookie during the upgrade handshake, with an `Origin` check.
- **User provisioning:** just-in-time on first login. **SCIM** (phase 2) lets Okta push joiners, leavers and deactivations, so departed staff disappear from people pickers automatically.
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
| `activity` | Append-only event log, used for the update feed, history and undo |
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

Initial column types: text, long text, status/label, people, date, date range (timeline), number, checkbox, dropdown, tags, link, file, priority, progress (computed), dependency, formula (phase 2), relation/mirror (phase 2).

### 5.3 Ordering

Items, groups and columns use **fractional indexing** (sortable string keys such as `"a0"`, `"a0V"`). Moving an item between two others writes **one row**, with no renumbering. Libraries: `fractional-indexing` on both the Python and npm side. A periodic job rebalances keys if they grow long.

### 5.4 Conventions

- Primary keys: **UUIDv7** (time-ordered, good index locality, safe to generate on the client).
- Every table: `created_at`, `updated_at`, `created_by`. Soft delete (`deleted_at`) for boards, items and comments so they can be restored from a trash bin.
- Optimistic concurrency: a `version` integer on `item`. Updates are applied **per field**, so two people editing different cells of the same row never conflict.

---

## 6. Real-time collaboration

```mermaid
sequenceDiagram
    participant A as User A (browser)
    participant API as API
    participant PG as Postgres
    participant R as Redis pub/sub
    participant WS as WebSocket hub
    participant B as User B (browser)

    A->>A: Optimistic update (UI changes instantly)
    A->>API: PATCH /items/{id} {column, value, client_op_id}
    API->>PG: Write item + activity in one transaction
    API->>R: Publish event on channel board:{id}
    API-->>A: 200 (confirms; client reconciles)
    R-->>WS: Event
    WS-->>B: {type: item.updated, ...}
    B->>B: Patch TanStack Query cache
```

- **Channels** per board (`board:{id}`), per user (`user:{id}` for notifications) and per item (when the item detail panel is open, for comments and typing).
- **Events** are small, typed deltas (`item.created`, `item.updated`, `item.moved`, `comment.added`, ...) defined once as Pydantic models and exported to TypeScript.
- **Ordering and gaps:** each board has a monotonically increasing sequence number. If a client sees a gap (for example after a reconnect), it refetches the board.
- **Presence:** "who's viewing" avatars and "is typing" indicators via short-TTL keys in Redis.
- **Publishing:** every change writes its event to a **transactional outbox** table in the same database transaction. Live UI updates are published straight after commit for speed, and the worker drains the outbox for guaranteed delivery to webhooks (section 11.6).
- **Conflict policy:** last write wins **per field**, which matches the behaviour of Monday and ClickUp. Real-time co-editing of long text (CRDT, e.g. Yjs) is a phase-3 option for item descriptions only.

**Scale:** 20 concurrent users is light. A single API process can hold hundreds of WebSocket connections. Redis pub/sub allows running 2+ API replicas behind the proxy without sticky sessions.

---

## 7. Background work

Run by **arq** workers, with jobs queued in Redis:

| Job | Trigger |
|---|---|
| Notifications (in-app + email digests) | Events, mentions, assignments |
| Due-date and overdue reminders | Cron (every 15 min) |
| Recurring items | Cron |
| Automations ("when status → Done, notify owner and move to Completed") | Events |
| Attachment processing (thumbnails, virus scan via ClamAV) | Upload |
| Import from Monday.com / ClickUp (CSV / API) | Admin action |
| Exports (CSV / Excel) | User action |
| Fractional index rebalancing, trash purge, activity archiving | Nightly cron |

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
  auth/                 # OIDC (Okta), sessions, CSRF, SCIM (phase 2)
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
  worker/               # arq settings, jobs, cron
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
- Leavers: when a user is deactivated (via SCIM or manually), all their personal access tokens stop working immediately.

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
| Pagination | Cursor-based (`?cursor=...&limit=...`, max 200), with `next_cursor` in the response |
| Filtering and sorting | `?filter[status]=done&filter[assignee]=me&sort=-updated_at`. Saved board views can also be queried directly (`GET /views/{id}/items`) |
| Custom columns | Item values returned both **keyed by column ID** (stable for programs) and with column **titles and types** available from `/boards/{id}/columns`. An `?expand=columns` option returns readable values |
| Partial updates | `PATCH` with only the fields to change |
| Idempotency | `Idempotency-Key` header on `POST` requests, so a retried request never creates duplicates |
| Concurrency | `ETag` / `If-Match` on items, so programs can avoid overwriting newer changes when they need to |
| Bulk operations | `POST /items:batch` for up to 500 creates or updates in one request (one transaction, per-item results) |
| Incremental sync | `?updated_since=<timestamp>` on item and comment lists, so programs can poll for changes efficiently |
| Rate limits | Per token (default e.g. 600 requests per minute, adjustable per service account), returned as `RateLimit-*` headers, `429` with `Retry-After` when exceeded |
| Correlation | Every response has an `X-Request-Id`, which also appears in server logs, making support straightforward |

### 11.6 Webhooks (push notifications to other programs)

Instead of polling, external programs can **subscribe to events**:

- Subscriptions are created through the API or the UI: target URL, event types (e.g. `item.created`, `item.updated`, `item.status_changed`, `comment.created`) and scope (a board or workspace).
- Delivery runs in the **worker** from a **transactional outbox** (events are written in the same database transaction as the change), so no event is lost if a process restarts.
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
- Firewall rules allow HTTPS (443) to the proxy from internal subnets only. Postgres, Redis and MinIO are not reachable from outside the application host.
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
- **Self-service:** personal access tokens, interactive API reference pages, a getting-started guide and the Python client let teams start without asking the app's developers for help.
- **Learn from usage:** per-token metrics (11.9) show which programs appear, which endpoints they call and how heavily. This tells us where to add convenience endpoints, higher rate limits or webhooks.
- **Webhooks are deferred to phase 3**, but the outbox table is built in phase 1 for other reasons (section 6). Adding webhooks later therefore needs no changes to how data is written.
- **Polling in the meantime:** programs that need to follow changes use `?updated_since=` (11.5), which is efficient at this scale.

---

## 12. Deployment (on-prem)

### 12.1 v1 topology — single host with Docker Compose

Comfortably sufficient for 200 users / 20 concurrent:

| Container | Replicas | Notes |
|---|---|---|
| `proxy` (Nginx/Traefik) | 1 | TLS (internal CA certificate), serves SPA static files, proxies `/api` and `/ws` |
| `api` | 2 | Uvicorn workers. Two replicas allow zero-downtime rolling restarts |
| `worker` | 1 | arq jobs |
| `scheduler` | 1 | arq cron (or combined with the worker) |
| `postgres` | 1 | Data on a dedicated volume. Ideally a **separate VM** or existing managed Postgres service |
| `redis` | 1 | Append-only persistence on |
| `minio` | 1 | Attachments |

**Suggested sizing:** application VM with 4 vCPU, 8–16 GB RAM, 50 GB disk. Database VM with 4 vCPU, 16 GB RAM, SSD storage sized for data + WAL + 30 days of backups.

### 12.2 Path to Kubernetes

If the organisation already runs Kubernetes (or OpenShift), the same images deploy with a Helm chart. Nothing in the design depends on Compose.

### 12.3 Configuration and secrets

- Twelve-factor: all configuration via environment variables (`pydantic-settings`).
- Secrets (Okta client secret, database password, session key) come from the organisation's secret store (e.g. Vault) or Docker secrets, **never** from the repository.

### 12.4 Backups and recovery

| What | How | Target |
|---|---|---|
| PostgreSQL | **pgBackRest** (or Barman): nightly full + continuous WAL archiving for point-in-time recovery | RPO ≤ 15 min, RTO ≤ 2 h |
| Object storage | Nightly MinIO mirror to secondary storage | RPO 24 h |
| Restore test | Automated monthly restore into a staging environment | — |

### 12.5 Environments

`dev` (Compose on laptops) → `staging` (on-prem, mirrors production, separate Okta app) → `production`.

---

## 13. Observability

| Concern | Tooling |
|---|---|
| Logs | Structured JSON (`structlog`) with request id and user id → organisation's log platform (e.g. ELK/Loki) |
| Metrics | `prometheus-fastapi-instrumentator`, Postgres/Redis exporters → Prometheus + Grafana |
| Errors | Self-hosted **Sentry** or **GlitchTip** (backend and frontend) |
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
- Uploads: size limits, content-type checks, ClamAV scan, served through presigned URLs with `Content-Disposition: attachment` for untrusted types.
- The app and its API are reachable from the **internal network only** (section 11.8).
- Rate limiting at the proxy, per session and per API token.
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

`docker compose up` starts Postgres, Redis, MinIO and a **mock OIDC provider** (e.g. `mock-oauth2-server`), so developers don't need Okta locally. The API runs with hot reload; Vite runs the frontend with hot module replacement.

### 15.3 CI pipeline

1. Lint and type-check (Ruff, mypy, ESLint, `tsc`).
2. Unit and integration tests (pytest with a real Postgres via testcontainers; Vitest).
3. Generate the OpenAPI schema and fail if the generated TypeScript client is out of date.
4. Build images, scan them (Trivy), push to the internal registry.
5. Playwright end-to-end tests against the Compose stack.
6. Deploy to staging automatically; deploy to production manually with approval.

### 15.4 Decision records

Significant decisions are recorded as short ADRs in `docs/adr/`. The decisions in this document become ADRs 0001–0011.

---

## 16. Delivery phases (indicative)

| Phase | Scope |
|---|---|
| **0 — Foundations** | Repository, CI, Compose stack, Okta login, users/workspaces/boards, design system and app shell, API conventions and OpenAPI contract checks |
| **1 — Core MVP** | Table view with inline editing, groups, core column types, item panel, comments + @mentions, real-time updates, notifications inbox, search, trash/restore. **Public API v1**: personal access tokens, service accounts via Okta client credentials, scopes, rate limits, API reference docs, Python client |
| **2 — Views and productivity** | Kanban, calendar, timeline/Gantt with dependencies, saved views, filters, "My Work", templates, email notifications, Monday.com import |
| **3 — Automation and insight** | Automations, recurring items, dashboards and charts, formula and relation columns, SCIM provisioning, **webhooks** |
| **4 — Polish and scale** | Time tracking, forms, PWA, collaborative description editing, performance tuning |

The product specification will refine this.

---

## 17. Open questions

1. Does the organisation have an existing **Kubernetes/OpenShift** platform, or should v1 target a VM with Compose?
2. Is there an existing **managed PostgreSQL** service and backup tooling we should use?
3. Are there **object storage** (S3/MinIO) and **log/metrics** platforms already available?
4. Which **Okta groups** should map to app admins and users? Will **SCIM** provisioning be permitted?
5. Does any data need special classification (personal, sensitive or research data) that affects retention or hosting?
6. Must existing **Monday.com** history (comments, activity, files) be migrated, or only current boards and items?
7. Integrations needed at launch (Slack/Teams notifications, calendar sync, email-to-item, Git links)?
8. ~~Which external programs will call the API first, and do any need webhooks at launch?~~ **Resolved:** no webhooks at launch (they stay in phase 3). The first API users are not yet known, so the API is designed for general use (section 11.10).
9. ~~Will external programs be on the internal network only?~~ **Resolved:** internal network only for now (section 11.8).

---

## 18. Summary of key decisions

| # | Decision |
|---|---|
| 1 | Modular monolith: one Python codebase, run as API + worker + scheduler processes |
| 2 | FastAPI + SQLAlchemy 2 + Alembic + Pydantic v2 on Python 3.13 |
| 3 | PostgreSQL 17 as the system of record; JSONB for custom column values |
| 4 | React + TypeScript SPA (Vite, TanStack, Tailwind, shadcn/ui), with an API client generated from OpenAPI |
| 5 | Okta OIDC via a backend-for-frontend; server-side sessions in Redis; no tokens in the browser |
| 6 | Real-time via WebSockets + Redis pub/sub; per-field last-write-wins; optimistic UI |
| 7 | Fractional indexing for all ordering |
| 8 | arq for background jobs and scheduled tasks |
| 9 | Postgres full-text search + `pg_trgm`; no separate search engine |
| 10 | On-prem with Docker Compose for v1; Kubernetes-ready images |
| 11 | API-first: one public, versioned REST API used by both the UI and external programs, with personal access tokens, Okta service accounts, scopes, rate limits and signed webhooks |
