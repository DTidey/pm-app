# Add sign-in, the user profile and server-side sessions

**Spec file:** `docs/specs/007-identity-sessions.md`  
**Spec slug:** identity-sessions  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-04

## Problem statement
- Problem: packets 002 and 003 added the API, the web skeleton and the Compose stack with Dex. Nobody can sign in. The API has no user profile, no session and no protected route. The API answers 404 on `/auth`.
- Goal: a developer starts the dev stack, signs in through Dex as a synthetic user, sees who is signed in, and signs out. Every protected API request checks the session.
- Affected area:
  - the `pm` package: settings, a new `auth/` package, a `users` module, an operator command package and Alembic revision `0002`
  - `pyproject.toml` and `uv.lock` (Authlib, httpx2 and joserfc)
  - `web/src`: the sign-in link, the signed-in user, sign-out and the request marker
  - `deploy/app/entrypoint.sh`, `deploy/compose/compose.yaml` and the `make dev-certs` target
  - the tests, `README.md`, `CHANGELOG.md`, `.env.example` and `log/changelog-2026-12-04.md`.
- Expected outcome:
  - This is the identity and session part of Increment 1 (06-delivery-and-acceptance, section 2.3, row 1). The parts are the Okta adapter, the explicit administrator bootstrap and server-side sessions with the two SES-01 clocks. The identity-key deny cases pass.
  - Dex and Okta use one code path. Only the configuration differs.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AU-01 | C | 04-non-functional-and-operations.md, section 1 | Part: sign-in through OIDC with the authorization code flow. Okta in production, Dex in development. No local passwords |
| AU-02 | C | 04-non-functional-and-operations.md, section 1 | The first successful sign-in creates a profile and admits the user. There is no invitation step |
| ID-01 | C / P | ARCHITECTURE.md 4.2 | C: find or create the profile only by the exact validated (issuer, subject) pair, with a unique constraint. No email path. Explicit checks of signature, issuer, audience, expiry and nonce. P: Authlib, the columns `okta_issuer` and `okta_subject`, and `INSERT ... ON CONFLICT ... RETURNING` |
| AC-01 | C | 03-access-control.md, section 2 | A new profile gets the Portfolio viewer role and nothing else |
| AC-16 | C / P | 03-access-control.md, sections 2 and 2.7 | The operator command for the first administrator and for recovery (rules 1, 2, 3, 5, 6, 8 and 10 C). P parts: rule 3 issuer check, rule 7 refusal of a suspended profile, rule 8 audit fields. No administration screens |
| SES-01 (policy) | C | 04-non-functional-and-operations.md, section 4 | Two clocks, 30 minutes idle and 8 hours absolute (DEC-09), the 30-second tolerance, background traffic never counts |
| SES-01 (implementation) | C | ARCHITECTURE.md 4.3 | Items 1-6, 9 and 10. Item 8 without the access-change event. Item 7: the session check that a later live hub can call |
| OPS-02 | C | 04-non-functional-and-operations.md, section 7.2 | Part: local suspension revokes all sessions. The next protected request fails. A later sign-in does not reactivate the profile |
| OPS-04 | P | 04-non-functional-and-operations.md, section 7.2 | Part: no tokens, codes or cookies in logs. The callback query string is not logged |
| LOCAL-01 | C / P | ARCHITECTURE.md 12.8 and 12.3 | C: the same flow for Dex and Okta, no sign-in bypass, roles seeded by (issuer, subject), the production start-up checks. P: Authlib |
| LOCAL-02 | C / P | ARCHITECTURE.md 12.8 | Part: a newcomer signs in as each synthetic role. The README documents the steps |
| DEC-06 | C | 07-decision-register.md | ID-01 and LOCAL-01 as above |
| DEC-09 | C | 07-decision-register.md | The session limits are configuration with the DEC-09 values as defaults |
| DEC-11 | C (by DEC-31.1) | 07-decision-register.md | Part: pins Authlib, httpx2 and joserfc. "Pinned versions" lists each pin |
| DEC-29.5 | C | 07-decision-register.md, ARCHITECTURE.md 6.6 | Part: sign-out clears browser state before the signed-out page renders. Authenticated responses get `Cache-Control: no-store` |
| OI-12 | O | 07-decision-register.md | Part: Alembic can grant the runtime role the table privileges that it needs. The role design stays open |
| ARCHITECTURE.md 4.1 | P | docs/ARCHITECTURE.md | The BFF routes, the `__Host-` session cookie, PKCE, state and nonce, the scopes, CSRF and the `Origin` check |
| ARCHITECTURE.md 5.1 | C / P | docs/ARCHITECTURE.md | The `user` and `session` rows (refer to "Data model") |
| AT-20 | C | 03-access-control.md, section 5.1 | First sign-in creates a profile and admits the user |
| AT-21 | P | 03-access-control.md, section 5.1 | Repeated and concurrent first sign-ins resolve to one profile. An email change creates no second identity |
| AT-22 | C / P | 03-access-control.md, section 5.1 | C: first-time admission creates a Portfolio viewer. P: no administrator privilege. Teams and grants come with packet 008 |
| AT-23 | C / P | 03-access-control.md, section 5.1 | Part: invalid, expired or mismatched authentication responses do not admit a user. Okta assignment is an Okta setting |
| AT-24 | P | 03-access-control.md, section 5.1 | Part: a suspended user cannot start a session or use an existing session. Sign-in does not reactivate the user |
| AT-35 | C / P | 06-delivery-and-acceptance.md, section 5.6 | Part (final in Increment 7): idle and absolute limits, denial after suspension, background refresh does not keep a session alive. P: the sign-out scope |
| AT-110 | C / P | 03-access-control.md, section 5.5 | The first sign-in is a viewer. The command makes an administrator, writes the audit and creates no second profile. P: a wrong issuer is refused |
| AT-111 | C / P | 03-access-control.md, section 5.5 | Part: after the last administrator is suspended, a first sign-in is a viewer and the command restores access for another person. P: the command refuses the suspended profile. No suspension screen |
| AT-134 | C | 06-delivery-and-acceptance.md, section 5.14 | Increment 1 part: idle tolerance, deadlines, concurrent requests, background routes with the marker, two tabs on one session |

## Scope
In scope:
- Alembic revision `0002`: the tables `user`, `session`, `login_request` and `admin_audit`.
- The OIDC client with Authlib: `GET /auth/login`, `GET /auth/callback`, `POST /auth/logout`, `GET /auth/signed-out`.
- The profile lookup by (issuer, subject), the viewer default, and the refusal of suspended users.
- Sessions: SES-01 items 1-6, 8 (without the event), 9 and 10, and the check function for item 7.
- `GET /api/v1/me`, the session dependency with activity classes, CSRF and the `Origin` check.
- The suspension function.
- Operator commands `admin-bootstrap`, `sessions-purge` and the development-only `dev-seed`.
- The LOCAL-01 production start-up checks.
- The dev stack: the identity settings of `api-dev`, the mkcert root certificate, and an `operator` Compose profile.
- The minimal front end: sign-in link, signed-in user, sign-out, and the `X-PM-Interaction` marker rule.
- Tests, `README.md`, `CHANGELOG.md`, `.env.example` and the log.

Out of scope / non-goals:
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists the document changes.
- Teams, projects, memberships, project roles and the POL-01 and POL-02 selectors (packet 008).
- Administration screens, the live hub, the WebSocket endpoint, the access-change event (ARCHITECTURE.md 6.4), workers and the job queue.
- A real Okta tenant. The Okta configuration is tested by configuration only.
- Okta sign-out (RP-initiated logout). The API does not keep the ID token (refer to "Assumptions").
- UserInfo calls. The API uses only the ID token claims.
- Python, Node or TypeScript version changes.

## Assumptions
- The organisation does not require Okta sign-out (04-non-functional-and-operations, section 3.1, P: "Leave the broader Okta session unchanged"). ARCHITECTURE.md 4.1 keeps the ID token only when Okta sign-out is necessary. This packet therefore discards all tokens after validation.
- 03-access-control, section 2.7, rule 7 (P) says that the command refuses a suspended profile. Rule 10 (C) says that the command restores access "for a named person". The brief asks the command to "recover a suspended last administrator". We read this as: when the last administrator is suspended, the command makes another named person an administrator. The command does not lift a suspension.
- "Approved issuer and callback configuration" (ARCHITECTURE.md 12.3) means configured values that pass the checks in "Production start-up checks". There is no separate approval list.
- The Dex `sub` claim is not the Dex `userID`. Dex encodes the user ID and the connector ID `local`. The seed uses the encoded values, and a Docker test compares them with real Dex tokens.
- A request "succeeds" (SES-01 item 4) when the endpoint function returns without an exception. Endpoints report errors with `HTTPException`.
- ARCHITECTURE.md 4.1 names the cookie `__Host-session`. The packet uses this name.
- The session table uses the column names in SES-01 item 1. These names are C. The other names in this packet are P.

## Proposed behavior / API
### Public interface
- Modules (ARCHITECTURE.md 10.1):
  - `pm.config`: `IdentitySettings`, `IdentityMode`, `OperatorSettings`. `MigrationSettings` gets `runtime_database_role`.
  - `pm.auth.models`: the SQLAlchemy Core tables.
  - `pm.auth.oidc`: `OidcClient` (discovery, JWKS, authorization URL, code exchange, ID token validation).
  - `pm.auth.identity`: `sign_in_profile()` and `ensure_profile()`, keyed by (issuer, subject) only.
  - `pm.auth.sessions`: create, check, refresh, delete, `suspend_user()`, `purge_sessions()`, the token hashes.
  - `pm.auth.csrf`: the CSRF and `Origin` middleware and the token function.
  - `pm.auth.dependencies`: `background_session`, `interactive_session` and `unprotected_api_routes()`.
  - `pm.auth.router`: the `/auth` routes.
  - `pm.auth.bootstrap`: `bootstrap_administrator()` and the audit entry.
  - `pm.modules.users.router`: `GET /api/v1/me`.
  - `pm.common.problems` and `pm.common.no_store`: fixed error bodies and the `Cache-Control` middleware.
  - `pm.operator`: `python -m pm.operator <command>`.
- Image entry point commands (next to `api`, `api-dev` and `migrate`):
  - `admin-bootstrap --issuer <issuer> --subject <subject>`
  - `sessions-purge`
  - `dev-seed` (development only).

### Data model (Alembic revision `0002`)

| Table | Columns | Rules |
|---|---|---|
| `user` | `id` (UUIDv7), `okta_issuer`, `okta_subject`, `name`, `email`, `role`, `suspended`, `created_at`, `updated_at` | Unique (`okta_issuer`, `okta_subject`). Issuer and subject not empty. `role` is `portfolio_viewer` (default), `contributor` or `service_administrator`. `suspended` defaults to false. No row is ever deleted |
| `session` | `id`, `token_hash`, `user_id`, `authenticated_at`, `last_user_activity_at`, `absolute_expires_at`, `revoked_at`, `created_at` | SES-01 item 1. `token_hash` is unique. Index on `user_id` |
| `login_request` | `handle_hash`, `state`, `nonce`, `code_verifier`, `created_at` | One row for each started sign-in. The callback deletes it. Rows older than 10 minutes are invalid |
| `admin_audit` | `id`, `occurred_at`, `action`, `operator_account`, `target_user_id`, `details` (JSONB) | Append-only. The runtime role gets no privilege on it |

- The `user` column names, `login_request` and `admin_audit` are P.
- With `PM_RUNTIME_DATABASE_ROLE` set, the migration grants that role these privileges, and no others:
  - `user`: `SELECT`, `INSERT`, `UPDATE`
  - `session`: `SELECT`, `INSERT`, `UPDATE`, `DELETE`
  - `login_request`: `SELECT`, `INSERT`, `DELETE`.
- Without the variable, the migration grants nothing. The operator then grants the same privileges by hand.

### Settings (environment variables, prefix `PM_`)

| Variable | Read by | Default | Use |
|---|---|---|---|
| `PM_OIDC_ISSUER` | API, operator | none | The exact issuer. Must be `https` |
| `PM_OIDC_CLIENT_ID` | API | none | The client ID |
| `PM_OIDC_CLIENT_SECRET` | API | none | The client secret. Kept in `SecretStr` |
| `PM_OIDC_REDIRECT_URI` | API | none | `https://<service-host>/auth/callback`. Its origin is also the allowed `Origin` |
| `PM_OIDC_CA_FILE` | API | none | Extra trusted root certificate. Only with `PM_IDENTITY_MODE=development` |
| `PM_IDENTITY_MODE` | API | `okta` | `okta` or `development` |
| `PM_SESSION_IDLE_SECONDS` | API | `1800` | Idle limit (DEC-09). At least 60 |
| `PM_SESSION_ABSOLUTE_SECONDS` | API | `28800` | Absolute limit (DEC-09). At least the idle limit |
| `PM_RUNTIME_DATABASE_ROLE` | Alembic | none | The runtime role for the grants above |
| `PM_OPERATOR_ACCOUNT` | operator | the process user | The host account in the audit entry |

- An empty value of `PM_OIDC_CA_FILE`, `PM_RUNTIME_DATABASE_ROLE` or `PM_OPERATOR_ACCOUNT` means "not set". Compose forwards an unset optional variable as an empty value.
- Compose forwards each setting to every service that reads it. `migrate` gets `PM_RUNTIME_DATABASE_ROLE`. `api` and `api-dev` get the two session limits with the DEC-09 defaults.
- A service leaves a setting out only for a listed reason, for example `PM_IDENTITY_MODE` in `prod`. A test compares the settings classes with each service, `.env.example` and the README.

### Production start-up checks (LOCAL-01, ARCHITECTURE.md 12.3)
`IdentitySettings` refuses these values, so the API does not start:
- In every environment:
  - a missing or empty issuer, client ID, client secret or redirect URI
  - an issuer or redirect URI that is not `https`, has no host, or has user information, a query or a fragment
  - a redirect URI with a path other than `/auth/callback`
  - `PM_OIDC_CA_FILE` without development identity mode
  - development identity mode outside the `development` and `test` environments
  - in `okta` mode, a known development issuer or client secret.
- In the `production` environment also:
  - development identity mode
  - a known development issuer or client secret
  - an issuer or redirect URI host that is `localhost` or ends with `.localhost`.
- The known development values are the Dex values in `deploy/dex/config.dev.yaml`: the issuer `https://pm.localhost:8443/dex` and the client secret `dev-only-client-secret`. A test keeps the two lists equal.
- The error messages name the variable. They never show the secret.

### Sign-in flow (ARCHITECTURE.md 4.1)
- `GET /auth/login`:
  - Makes a random state, nonce, PKCE code verifier and login handle.
  - Stores them in `login_request`. The table holds the hash of the handle, not the handle.
  - Sets the cookie `__Host-login` (the handle) with `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/` and `Max-Age=600`.
  - Redirects (302) to the provider with `response_type=code`, `scope=openid profile email`, `code_challenge_method=S256`, the state and the nonce.
  - Deletes the login requests that are older than 10 minutes.
- `GET /auth/callback`:
  1. Deletes and reads the login request of the `__Host-login` cookie. A missing, unknown or old request fails.
  2. Compares the `state` parameter with the stored state in constant time.
  3. Fails on an `error` parameter or a missing `code`.
  4. Exchanges the code at the token endpoint with the client secret (`client_secret_basic`) and the code verifier.
  5. Validates the ID token. Refer to "ID token validation".
  6. Finds or creates the profile by (issuer, subject) in one statement. Name and email are updated. Role and suspension do not change.
  7. Refuses a suspended profile with status 403. No session row is made.
  8. Deletes the session of an existing `__Host-session` cookie (session fixation).
  9. Creates the session row and sets `__Host-session` with `HttpOnly`, `Secure`, `SameSite=Lax` and `Path=/`. There is no `Max-Age`, because the server ends the session.
  10. Redirects (303) to `/`. There is no return URL parameter, so there is no open redirect.
- Every failure returns a fixed HTML page with status 400 (403 for a suspended profile, 502 when the provider does not answer). The log gets one fixed reason code.
- Secret values stay out of exception text and logs:
  - Every database engine sets `hide_parameters=True`, so a database error shows no bound value.
  - The OIDC client raises its errors without the original exception chain (`from None`).
  - `repr()` of a login request and of the current session shows no state, nonce, verifier or CSRF token.
  - `python -m pm` and the entry point start Uvicorn without the access log, which holds the callback query string.
- `POST /auth/logout`: needs the CSRF token and the `Origin` check. Deletes the session row and clears the cookie. Returns 204.
- `GET /auth/signed-out`: a fixed HTML page with a sign-in link. It needs no session.

### ID token validation (ID-01)
- Authlib does the authorization URL, the PKCE challenge and the code exchange.
- joserfc verifies the signature with the provider JWK set. The allowed algorithms are `RS256`, `RS384`, `RS512`, `PS256` and `ES256`, limited to those in the discovery document. `none` and `HS*` are never allowed.
- Authlib `CodeIDToken` validates the claims.
- The API then checks explicitly:
  - `iss` equals the configured issuer exactly
  - `aud` is the client ID or a list that holds it. With more than one audience, `azp` must be the client ID
  - `exp` is in the future, with 60 seconds leeway
  - `iat` is present and not more than 60 seconds in the future
  - `nonce` is present and equals the stored nonce (constant time)
  - `sub` is a non-empty string of at most 255 characters.
- The discovery document must name the configured issuer exactly. An unknown key ID loads the JWK set again, once.
- Each discovered endpoint (`authorization_endpoint`, `token_endpoint`, `jwks_uri`) must pass the issuer URL rule: `https`, a host, no user information and no fragment. A query is allowed. Otherwise the sign-in stops with `provider_document_invalid` (502).
- The algorithm list is our allowlist limited to `id_token_signing_alg_values_supported`:
  - A missing or empty list means `RS256` (OIDC Discovery 1.0, section 3).
  - A list without one of our algorithms, or a value that is not a list, stops the sign-in with `provider_document_invalid`.
  - The signature check refuses an empty list before it calls joserfc, because joserfc then uses its own default set.

### Sessions (SES-01)
- The session token has 256 random bits. The database stores `sha256("pm-session:" + token)`.
- The CSRF token is `sha256("pm-csrf:" + token)`, base64url. It is bound to the session and needs no storage.
- The check on every protected request is one query with database server time. The request fails with 401 when one of these is true:
  - there is no cookie, or no row for its hash
  - `revoked_at` is set
  - the user is suspended
  - `now() >= absolute_expires_at`
  - `now() >= last_user_activity_at + idle limit + 30 seconds`.
- Activity classes: `background_session` (the default) and `interactive_session`. `GET /api/v1/me` is interactive.
- After a successful interactive request with the header `X-PM-Interaction: user`, the API runs:
  `UPDATE session SET last_user_activity_at = greatest(last_user_activity_at, now())` for the session, only when the session is still valid and `last_user_activity_at <= now() - 30 seconds`.
- No request changes `authenticated_at` or `absolute_expires_at`.
- `check_session(connection, token_hash, idle)` is the check. A later live hub can call it without an HTTP request (SES-01 item 7).
- `suspend_user(connection, user_id)` sets `suspended` and revokes all sessions of the user in the same transaction.
- `purge_sessions(connection)` deletes all session and login request rows.
- 401 body (`application/problem+json`): `{"type": "unauthenticated", "title": "Sign-in required.", "status": 401}`. An invalid cookie is also cleared.

### CSRF and `Origin` (ARCHITECTURE.md 4.1)
- The middleware covers every request with a method other than `GET`, `HEAD`, `OPTIONS` and `TRACE`, on every path.
- The request needs both:
  - an `Origin` header with the same canonical origin as `PM_OIDC_REDIRECT_URI`
  - an `X-PM-CSRF-Token` header equal to the CSRF token of the session cookie (constant time).
- Otherwise: status 403 with `{"type": "csrf_rejected", "title": "The request was refused.", "status": 403}`.
- The canonical origin has a lower-case scheme and host and no default port (443 for `https`, 80 for `http`). Other ports stay. An IPv6 host keeps its brackets.
- The middleware brings the request `Origin` to the same canonical form before the comparison. A value that is not an origin, for example `null` or a value with a path, fails.

### `GET /api/v1/me`
- Status 200: `{"id", "name", "email", "role", "csrf_token"}`. `email` can be null.
- OpenAPI lists the route with the 200 and 401 responses. It also lists the `/auth` routes.
- Every response under `/api/` and `/auth/` gets `Cache-Control: no-store`.

### Operator commands
- They use `PM_MIGRATION_DATABASE_URL`, the migration (owner) role. Reasons:
  - They are one-off operator steps, like `migrate`, and run only from the host.
  - The API never holds this URL (OI-12, packet 003). The entry point still refuses it for `api` and `api-dev`.
  - No new secret is necessary.
- `admin-bootstrap --issuer I --subject S` (AC-16, section 2.7):
  - Refuses an issuer that is not `PM_OIDC_ISSUER` (exit status 2). Nothing is written.
  - In one transaction: finds or creates the profile by (I, S) and locks it. Creates it with the `service_administrator` role, or gives an existing enabled profile that role. A profile that is already an administrator does not change.
  - Refuses a suspended profile (exit status 1). The suspension stays.
  - Writes one `admin_audit` row for each run that reaches the database. The row holds the action `admin_bootstrap`, the outcome (`created`, `promoted`, `unchanged` or `refused_suspended`), the operator account, the time, the issuer and the subject.
  - Logs the same entry on logger `pm.audit` for the off-host security log (DEC-28.5).
  - Changes no other profile.
- `sessions-purge` (SES-01 item 9): deletes all rows of `session` and `login_request`, and prints the counts.
- `dev-seed` (LOCAL-01): only with `PM_ENVIRONMENT=development` and the Dex issuer. It maps the synthetic Dex subjects to roles. `admin` goes through `admin-bootstrap`. `owner` and `contributor` become Contributors. `viewer` stays a Portfolio viewer. It uses (issuer, subject) only, never email.

### Development stack
- `make dev-certs` also copies the mkcert root certificate (not its key) to `.dev-certs/rootCA.pem`.
- `api-dev` gets the Dex values, `PM_IDENTITY_MODE=development` and `PM_OIDC_CA_FILE=/etc/pm-app/dev-ca.pem` (the read-only mounted root certificate).
- `api` (`prod`) gets `PM_OIDC_*` from the environment with empty defaults. Empty values stop the API at start-up.
- A new profile `operator` holds the service `operator` (the app image, no default command). It gets the migration URL, `PM_OIDC_ISSUER`, `PM_ENVIRONMENT` (default `production`) and `PM_OPERATOR_ACCOUNT`.

### Front end
- On load, the page calls `GET /api/v1/me` with `X-PM-Interaction: user`, because the load is a navigation.
- With 200, it shows the name and the role, and a sign-out button. With 401, it shows a sign-in link to `/auth/login`.
- A background refresh (when the window gets focus) calls `/api/v1/me` without the marker.
- Sign-out:
  1. posts `/auth/logout` with `X-PM-CSRF-Token` and the marker
  2. clears the in-memory user, `localStorage`, `sessionStorage`, the Cache Storage and the history state
  3. then replaces the location with `/auth/signed-out`.
- Steps 2 and 3 run only when the logout response is a success or 401. With 401 the server session is already gone.
- Any other status, or a network error, means the session can still be active. Then the page clears nothing, stays on the signed-in view and shows "Sign-out failed. Try again."

### Examples
```text
GET  /auth/login                      -> 302 Location: https://<issuer>/authorize?...&code_challenge_method=S256
GET  /auth/callback?code=...&state=... -> 303 Location: /   Set-Cookie: __Host-session=...; HttpOnly; Path=/; SameSite=Lax; Secure
GET  /api/v1/me  (X-PM-Interaction: user) -> 200 {"id": "...", "name": "Viewer", "email": "viewer@example.invalid", "role": "portfolio_viewer", "csrf_token": "..."}
POST /auth/logout (Origin, X-PM-CSRF-Token) -> 204
```

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm operator dev-seed
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/prod.env run --rm operator \
  admin-bootstrap --issuer https://example.okta.com --subject 00u1abcd
```

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| Authlib | 1.9.11 | Newest release. ARCHITECTURE.md 3.2 names Authlib (P, DEC-06). Its httpx integration needs httpx2 since 1.8.0 |
| httpx2 | 2.18.0 | Newest release. Authlib 1.9 uses it for `AsyncOAuth2Client`. Without it, Authlib falls back to httpx with a deprecation warning |
| joserfc | 1.8.0 | Newest release. An Authlib dependency, pinned because the API imports it directly for the JWS signature check |

The other new packages are locked in `uv.lock` as dependencies of these three.

## Acceptance criteria
- AC1: Alembic revision `0002` creates `user`, `session`, `login_request` and `admin_audit` as in "Data model", including the unique (issuer, subject) constraint and the role check. `upgrade head` and `downgrade base` pass on PostgreSQL 17. With `PM_RUNTIME_DATABASE_ROLE`, the runtime role gets exactly the listed privileges.
- AC2: `IdentitySettings` reads the identity and session variables, with 1800 and 28800 seconds as defaults. It refuses each case in "Production start-up checks", and `create_app()` then does not start. The messages do not show the secret.
- AC3: `GET /auth/login` stores a login request and sets `__Host-login`. It redirects to the authorization endpoint with the code flow, `openid profile email`, S256 PKCE, the state and the nonce.
- AC4: `GET /auth/callback` admits a user only after the checks in "Sign-in flow" and "ID token validation". These cases each give the fixed failure page and no session row:
  - a wrong issuer, audience, nonce or state
  - an expired token, a bad signature or a disallowed algorithm
  - a replayed or old login request
  - a provider error.
- AC5: The profile is found or created only by the exact (issuer, subject) pair, in one `INSERT ... ON CONFLICT ... RETURNING` statement. A changed email keeps one profile. The same email with another subject makes a second profile with no role transfer. Concurrent first sign-ins make one profile. A new profile is a Portfolio viewer.
- AC6: A suspended profile is refused at the callback with status 403, and no session row is made. The sign-in does not clear the suspension.
- AC7: A successful callback creates one session row with `authenticated_at`, `last_user_activity_at` and `absolute_expires_at` from database time. The row holds the token hash, not the token. The cookie is `__Host-session` with `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, no `Domain` and no `Max-Age`. A previous session of the same browser is deleted.
- AC8: Every protected request checks the session with database time. A missing, unknown, revoked, idle-expired or absolute-expired session, or a suspended user, gives 401 with the fixed body. The idle deadline includes the 30-second tolerance.
- AC9: Only a successful request to an `interactive` endpoint with `X-PM-Interaction: user` refreshes `last_user_activity_at`, with `greatest(...)` and at most once every 30 seconds. Background endpoints never refresh it, also with the marker. No request changes the absolute deadline. A refresh never extends an expired session.
- AC10: `GET /api/v1/me` returns the ID, name, email, role and CSRF token of the signed-in user. OpenAPI lists it and the `/auth` routes. Responses under `/api/` and `/auth/` have `Cache-Control: no-store`.
- AC11: Every state-changing request needs the allowed `Origin` and the session-bound CSRF token in `X-PM-CSRF-Token`. Otherwise it gets 403 with the fixed body.
- AC12: `POST /auth/logout` deletes the session row and clears the cookie. The old cookie then gives 401. `GET /auth/signed-out` returns the fixed page.
- AC13: `suspend_user()` revokes all sessions of the user in the same transaction. The next protected request of each session gets 401. `check_session()` works without an HTTP request.
- AC14: `admin-bootstrap` behaves as in "Operator commands". The tests cover these parts:
  - the issuer check, creation, promotion and no change on a rerun
  - the refusal of a suspended profile, and recovery for another person
  - one audit row for each run, and no change to other profiles.
- AC15: `sessions-purge` deletes all session and login request rows. Every old cookie then gives 401.
- AC16: `dev-seed` maps the four synthetic Dex users to their roles by (issuer, subject). It refuses to run outside development or with another issuer. A rerun changes nothing.
- AC17: The entry point runs `admin-bootstrap`, `sessions-purge` and `dev-seed` through `python -m pm.operator` with their arguments. The other commands still refuse extra arguments. The Compose `operator` profile has only the `operator` service. `api-dev` gets the Dex values and the mounted root certificate. `api` gets the identity variables from the environment. `make dev-certs` copies the root certificate.
- AC18: No log record during sign-in, requests and sign-out contains one of these values:
  - a session token or a CSRF token
  - an ID token or an access token
  - the authorization code, the state, the nonce or the code verifier
  - the client secret.
- AC19: The front end shows a sign-in link without a session, and the name and role with a session. It sends `X-PM-Interaction: user` on user actions only, never on background refreshes. Sign-out posts the CSRF token, clears the browser state and then shows the signed-out page.
- AC20: Every route under `/api/v1` has the session dependency and declares one activity class. A test fails when a route has no session dependency.
- AC21: A Docker test signs in through the pinned Dex image: the Dex login form, the callback, the session cookie and `/api/v1/me`. It also checks the `dev-seed` subjects against the real Dex tokens.
- AC22: `README.md` tells how to sign in locally as each synthetic role and how to run the operator commands. `.env.example`, `CHANGELOG.md` and `log/changelog-2026-12-04.md` record the packet.
- AC23: Each discovered endpoint must be `https` with a host, without user information or a fragment. The algorithm list is never empty. A missing or empty offered list means `RS256`. Other invalid lists stop the sign-in.
- AC24: No database error, OIDC client error, traceback or `repr()` shows a state, nonce, code verifier, code, CSRF token or client secret. Every engine in `api/src/pm` sets `hide_parameters=True`.
- AC25: The `Origin` check compares canonical origins. An upper-case host or a default port in the configuration or in the header passes. Another host, port or scheme fails.
- AC26: `migrate` gets the optional `PM_RUNTIME_DATABASE_ROLE`. An empty value of an optional setting means "not set", and revision 0002 then grants nothing.
- AC27: `api` and `api-dev` get the two session limits with the DEC-09 defaults. Every service gets each setting that its code reads, unless a listed reason excludes it. `.env.example` and the README name every setting.
- AC28: Every Uvicorn start path turns the access log off: `python -m pm` and the entry point.
- AC29: Sign-out clears the browser state and shows the signed-out page only after a successful or 401 logout response. After another status or a network error, the page keeps the user signed in and shows an error.

## Security considerations
- Auth/authz impact:
  - The packet adds sign-in and sessions. `/api/v1/me` is the only protected business route. Roles come only from the local profile, never from the provider (AC-01, ARCHITECTURE.md 4.1).
  - The operator command is the only way to make an administrator. Sign-in never makes one.
  - There is no sign-in bypass in any mode. Dex uses the same code path.
- Input handling or injection risk:
  - All SQL uses bound parameters. The runtime role name for the grants must match `[a-z_][a-z0-9_]{0,62}`.
  - The callback accepts only `code`, `state` and `error`. The redirect after sign-in is always `/`.
  - The ID token is validated before the claims are used.
- Secrets or credential handling:
  - The client secret is in `SecretStr` and never in a log or an error message.
  - The session token is in an `HttpOnly` cookie. The database holds its hash only.
  - The API discards the ID token and the access token after validation. It requests no refresh token.
  - The development values are public and refused in production.
- Data exposure or privacy impact:
  - `/api/v1/me` returns only the caller's own profile.
  - The logs get fixed reason codes and profile IDs. They never get tokens, codes, state, nonces or cookies. The callback query string is not logged.
  - The audit entry holds the issuer and the subject of the target, and the operator account.
- File system access impact: the API reads `PM_OIDC_CA_FILE` in development only.
- Network or external service impact:
  - The API calls the provider discovery, JWKS and token endpoints over HTTPS only.
  - In development the API trusts the mkcert root certificate in addition to the system trust store.
- Dependency or supply-chain impact: Authlib, httpx2 and joserfc and their locked dependencies. pip-audit and Dependabot cover them.
- Security notes for reviewers/testers:
  - Check that no code path looks up a profile by email.
  - Check that every unsafe method passes the CSRF middleware.
  - Check that the runtime role has no `DELETE` on `user` and no privilege on `admin_audit`.
  - Check that `prod` gets no development value.

## Edge cases
- A callback without the `__Host-login` cookie, with a second use of the same login request, or after 10 minutes.
- A callback with `error=access_denied` (for example a user that Okta does not assign).
- An ID token with `aud` as a list with a second audience and no `azp`.
- An ID token signed with `HS256` with the client secret as the key, or with `alg: none`.
- An ID token with an unknown `kid` after a key rotation.
- A discovery document with an `http` token endpoint or JWK set URL, or with only `HS256` or `none` as algorithms.
- A callback URL with an upper-case host or `:443`.
- A sign-out that gets 403, 500 or a network error.
- A sign-in at the same time as a suspension of the same user.
- A request at the exact idle or absolute deadline, and concurrent requests at the idle deadline.
- An interactive request with the marker that fails with an error.
- A marker with another value, for example `X-PM-Interaction: User` or `true`.
- Two tabs on one session: one sends user actions, the other only background requests.
- A state-changing request without an `Origin`, with `Origin: null`, or with the origin of another port.
- `admin-bootstrap` with an issuer that differs only by a trailing slash.

## Test guidance
- AC1 -> `api/tests/test_identity_migration.py`, `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`
- AC2 -> `api/tests/test_identity_settings.py`
- AC3 -> `api/tests/test_sign_in.py::test_login_redirects_with_pkce_state_and_nonce`
- AC4 -> `api/tests/test_sign_in.py` (the `test_callback_refuses_*` tests)
- AC5 -> `api/tests/test_identity.py`
- AC6 -> `api/tests/test_sign_in.py::test_suspended_user_refused_without_session`
- AC7 -> `api/tests/test_sign_in.py` (`test_callback_creates_session_and_cookie`, `test_callback_replaces_previous_session`)
- AC8 -> `api/tests/test_sessions.py`
- AC9 -> `api/tests/test_session_activity.py`
- AC10 -> `api/tests/test_me.py`
- AC11 -> `api/tests/test_csrf.py`
- AC12 -> `api/tests/test_sign_out.py`
- AC13 -> `api/tests/test_sessions.py` (`test_suspension_*`, `test_check_session_without_http`)
- AC14 -> `api/tests/test_operator.py` (the `test_bootstrap_*` tests)
- AC15 -> `api/tests/test_operator.py::test_sessions_purge`
- AC16 -> `api/tests/test_operator.py` (the `test_dev_seed_*` tests)
- AC17 -> `tests/test_entrypoint.py`, `tests/test_compose_config.py`, `tests/test_repo_config.py::test_makefile_targets`, `tests/test_container_image.py`, `tests/test_proxy_image.py`
- AC18 -> `api/tests/test_token_logging.py`
- AC19 -> `web/src/api.test.ts`, `web/src/App.test.tsx`
- AC20 -> `api/tests/test_route_protection.py`
- AC21 -> `api/tests/test_dex_sign_in.py`
- AC22 -> `tests/test_workflow_docs.py::test_readme_sign_in_and_operator_commands`, `tests/test_web_config.py::test_env_example_has_placeholders_only`
- AC23 -> `api/tests/test_provider_document.py`
- AC24 -> `api/tests/test_secret_exposure.py`
- AC25 -> `api/tests/test_origin.py`, `api/tests/test_csrf.py`
- AC26 -> `api/tests/test_identity_settings.py` (`test_empty_optional_values_*`), `tests/test_compose_config.py::test_runtime_role_forwarded_to_migrate`
- AC27 -> `tests/test_compose_config.py` (`test_session_limits_forwarded`, `test_service_environment_matches_settings`, `test_documents_name_every_setting`)
- AC28 -> `tests/test_access_log.py`, `api/tests/test_app.py::test_main_module_runs_uvicorn_factory`
- AC29 -> `web/src/api.test.ts`, `web/src/App.test.tsx`

## Follow-ups
- SES-01 item 7: the live hub calls `check_session()` and closes connections at a deadline, on revocation and on suspension (Increment 2).
- SES-01 item 8 and ARCHITECTURE.md 6.4: publish the `access.changed` event in the suspension transaction (Increment 2).
- Administration screens for roles and suspension, with their audit entries (Increment 2, AT-111 P parts).
- A periodic job that deletes expired session and login request rows (Increment 2, the OPS-01 session-purge catch-up).
- Okta sign-out with `id_token_hint`, only if the organisation requires it (ARCHITECTURE.md 4.1).
- Real-Okta staging verification (Increment 7, LOCAL-02).
- Teams, memberships, project roles and the POL-01 and POL-02 selectors (packet 008).
- Playwright tests of the sign-in in a browser, with the CSP enforced (CSP-01).
- Move `admin_audit` into the `activity` table when that table exists (ARCHITECTURE.md 5.1 and 14).
- Close OI-12: decide the role design and who grants the runtime privileges.
These document changes need a separate packet, because this packet must not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- ARCHITECTURE.md 3.2: record httpx2 and joserfc next to Authlib.
- ARCHITECTURE.md 4.1: record the paths `/auth/signed-out`, the cookie `__Host-login`, the header `X-PM-CSRF-Token` and the 204 response of `POST /auth/logout`.
- ARCHITECTURE.md 4.1: record that the API discards the ID token while Okta sign-out is not required.
- ARCHITECTURE.md 5.1: record the `login_request` table, the `admin_audit` table and the `suspended` column.
- ARCHITECTURE.md 12.3: record the `PM_OIDC_*`, `PM_IDENTITY_MODE`, `PM_SESSION_*`, `PM_RUNTIME_DATABASE_ROLE` and `PM_OPERATOR_ACCOUNT` variables.
- ARCHITECTURE.md 12.8 and 15.1: record the `operator` Compose profile.
- ARCHITECTURE.md 4.2: the command name is `admin-bootstrap` through the image entry point, not `pm admin bootstrap`.

## Decision log
- 2026-12-04: the login state, nonce and PKCE verifier are in a `login_request` table, not in a signed cookie. The cookie holds only a random handle. No signing key is necessary, and each request is single use.
- 2026-12-04: the CSRF token is a hash of the session token with its own prefix. It is bound to the session and needs no column or key.
- 2026-12-04: a minimal `admin_audit` table, not the `activity` table. `activity` also holds task and project history, which later packets design.
- 2026-12-04: the operator commands use the migration URL. No new secret, and the API never holds it.
- 2026-12-04: httpx2, not httpx, because Authlib 1.9 builds its httpx integration on httpx2.
- 2026-12-04 (review round 2): a missing or empty offered algorithm list means `RS256`, as OIDC Discovery 1.0 says. Only a list without a common algorithm is refused.
- 2026-12-04 (review round 2): the middleware normalises the request `Origin`, and does not refuse a non-canonical spelling. Browsers send the canonical form, so both choices give the same result for them.
- 2026-12-04 (review round 2): a 401 from `POST /auth/logout` counts as signed out, because the server session is already gone.
- 2026-12-04 (review round 2): an empty optional setting means "not set". Compose cannot leave a variable out of the environment, so it forwards an empty value.
