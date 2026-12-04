## Summary
- Adds sign-in with OIDC in the BFF pattern (ARCHITECTURE.md 4.1). The API is the client. Dex and Okta use one code path. Only the configuration differs.
  - Authlib builds the code flow with S256 PKCE, the state and the nonce, and exchanges the code.
  - joserfc verifies the signature. Authlib validates the claims. Explicit ID-01 checks repeat the issuer, audience, expiry, `iat`, nonce and subject checks.
- Adds the `user` profile, found or created only by the exact (issuer, subject) pair in one `INSERT ... ON CONFLICT ... RETURNING` statement. A new profile is a Portfolio viewer (AC-01). A suspended profile gets no session.
- Adds server-side sessions in PostgreSQL with the two SES-01 clocks: 30 minutes idle and 8 hours absolute (DEC-09). The sessions use these parts:
  - database time, the 30-second tolerance and the 30-second write gate
  - `greatest(...)`, the `X-PM-Interaction: user` marker and activity classes.
- Adds `GET /api/v1/me`, CSRF and `Origin` checks on every state-changing request, `POST /auth/logout`, the signed-out page and `Cache-Control: no-store`.
- Adds the operator commands `admin-bootstrap` (AC-16), `sessions-purge` (SES-01 item 9) and `dev-seed` (development only), through the image entry point and a new Compose profile `operator`.
- Adds the LOCAL-01 production start-up checks. The API refuses development identity mode, the Dex issuer and secret, and missing identity values in production.
- The dev stack: `api-dev` gets the Dex values and trusts the mkcert root certificate. A developer signs in through Dex as each synthetic role.
- The front end shows a sign-in link, the signed-in user and a sign-out button. Sign-out clears the browser state before the signed-out page (DEC-29.5).
- Review round 2 (8 Codex findings):
  - Discovered endpoints must be `https`. The algorithm list is never empty.
  - All engines hide bound parameters. OIDC errors drop their exception chain. Secret holders have a safe `repr()`.
  - `python -m pm` turns the Uvicorn access log off.
  - Sign-out checks the logout response and shows an error on failure.
  - The `Origin` check compares canonical origins.
  - Compose forwards `PM_RUNTIME_DATABASE_ROLE` to `migrate` and the session limits to both APIs. A test keeps every service in line with the settings classes.

## Spec
- Spec: `docs/specs/007-identity-sessions.md`
- Test plan: `docs/test-plans/007-identity-sessions.md`
- PR draft path: `.ai/pr-description/007-identity-sessions.md`
- Requirements covered:
  - AU-01 (C, part), AU-02 (C), ID-01 (C / P), AC-01 (C), AC-16 (C / P)
  - SES-01 policy (C), SES-01 implementation (C, items 1-6, 8 without the event, 9, 10 and the check for item 7)
  - OPS-02 (C, part), OPS-04 (P, part), LOCAL-01 (C / P), LOCAL-02 (C / P, part)
  - DEC-06 (C), DEC-09 (C), DEC-11 (C, pins), DEC-29.5 (C, part), OI-12 (O, part)
  - AT-20 (C), AT-21 (P), AT-22 (C / P), AT-23 (C / P, part), AT-24 (P, part)
  - AT-35 (C / P, Increment 1 part), AT-110 (C / P), AT-111 (C / P, part), AT-134 (C, Increment 1 part).

## Acceptance Criteria
- [x] AC1: Alembic revision `0002` creates the four tables with the unique (issuer, subject) constraint and the role check. Upgrade and downgrade pass. `PM_RUNTIME_DATABASE_ROLE` gives exactly the listed privileges.
- [x] AC2: `IdentitySettings` reads the identity and session variables with the DEC-09 defaults, and refuses each LOCAL-01 case. `create_app()` then does not start. No message shows the secret.
- [x] AC3: `GET /auth/login` stores a login request, sets `__Host-login` and redirects with the code flow, the scopes, S256 PKCE, the state and the nonce.
- [x] AC4: The callback admits a user only after all checks. Each invalid response gives the fixed page and no session row.
- [x] AC5: Find or create by (issuer, subject) only, in one statement. Email changes keep one profile. Another subject with the same email is another profile. Concurrent first sign-ins make one profile. New profiles are viewers.
- [x] AC6: A suspended profile gets 403 at the callback and no session row. It stays suspended.
- [x] AC7: The callback creates one session row with database times and the token hash. The cookie is `__Host-session` with `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`. A previous session of the browser is deleted.
- [x] AC8: Every protected request checks the session with database time. Each invalid case gives 401 with the fixed body. The idle deadline includes the 30-second tolerance.
- [x] AC9: Only a successful interactive request with the marker refreshes the idle clock, with `greatest(...)` and at most every 30 seconds. Background routes never refresh it. The absolute deadline never changes.
- [x] AC10: `GET /api/v1/me` returns the ID, name, email, role and CSRF token. OpenAPI lists it and the `/auth` routes. `/api/` and `/auth/` responses have `Cache-Control: no-store`.
- [x] AC11: Every state-changing request needs the allowed `Origin` and the session-bound CSRF token. Otherwise 403 with the fixed body.
- [x] AC12: `POST /auth/logout` deletes the session row and clears the cookie. `GET /auth/signed-out` returns the fixed page.
- [x] AC13: `suspend_user()` revokes all sessions in the same transaction. `check_session()` works without HTTP.
- [x] AC14: `admin-bootstrap` checks the issuer, creates or promotes, and changes nothing on a rerun. It refuses a suspended profile and recovers for another person. It audits each run and changes no other profile.
- [x] AC15: `sessions-purge` deletes all session and login request rows.
- [x] AC16: `dev-seed` maps the four Dex users to their roles by (issuer, subject), only in development with the Dex issuer.
- [x] AC17: The entry point runs the operator commands with their arguments. The `operator` profile, the `api-dev` Dex values and root certificate, the `api` identity variables and `make dev-certs` are in place.
- [x] AC18: No log record holds a session or CSRF token, or an ID or access token. No record holds the code, the state, the nonce, the verifier or the client secret.
- [x] AC19: The front end shows the sign-in link or the user and role. The marker goes only with user actions. Sign-out posts the CSRF token, clears the browser state and then shows the signed-out page.
- [x] AC20: Every `/api/v1` route has the session dependency and one activity class. A test finds a route without it.
- [x] AC21: A Docker test signs in each synthetic user through the pinned Dex image, with `dev-seed`, the callback, the cookie and `/api/v1/me`.
- [x] AC22: The README, `.env.example`, `CHANGELOG.md` and the log record the packet.
- [x] AC23: Discovered endpoints must be `https` with a host and without user information or a fragment. The algorithm list is never empty.
- [x] AC24: No database error, OIDC error, traceback or `repr()` shows a secret value. Every engine sets `hide_parameters=True`.
- [x] AC25: The `Origin` check compares canonical origins.
- [x] AC26: `migrate` gets the optional runtime role. An empty optional setting means "not set".
- [x] AC27: Both APIs get the session limits. Every service, `.env.example` and the README match the settings classes.
- [x] AC28: Every Uvicorn start path turns the access log off.
- [x] AC29: Sign-out clears state only after a successful or 401 response. Otherwise it shows an error and keeps the user signed in.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [x] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `api/src/pm/auth/oidc.py`: the signature algorithms, the explicit claim checks and the discovery issuer check.
  - `api/src/pm/auth/identity.py`: no email path. `api/tests/test_identity.py` scans the source for one.
  - `api/src/pm/auth/sessions.py`: the validity conditions and the refresh statement.
  - `api/src/pm/auth/csrf.py`: the middleware covers every unsafe method on every path.
  - `api/src/pm/config.py`: the LOCAL-01 checks, and that `prod` in Compose gets no development value.
  - The runtime role has no `DELETE` on `user` and no privilege on `admin_audit`.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- Results:
  - pytest: 958 passed, 0 skipped (review round 2). The PostgreSQL 17, Dex, image and proxy Docker tests ran.
  - The Dex end-to-end tests ran and passed: `test_sign_in_through_dex_as_each_role` and `test_wrong_password_gives_no_session`.
  - Vitest: 4 files, 54 tests passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment, so the shared `.venv` did not change. `make sync` installs the three new packages.
- Not checked:
  - A sign-in on the dev stack in a real browser. mkcert is not installed on the build host, and the run needs migration `0002` on the shared development database. We did not change that database without approval.
  - `api/tests/test_dex_sign_in.py` runs the same flow against the pinned Dex image: the login form, PKCE, the real signed ID tokens, the callback, the cookie and `/api/v1/me`.
  - A real Okta tenant (Increment 7).

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The runtime grants depend on `PM_RUNTIME_DATABASE_ROLE` at migration time. Without it, the operator grants the privileges by hand (OI-12 stays open).
- The `X-PM-Interaction` marker is not a security control. A user's own script can send it, but only with that user's session (ARCHITECTURE.md 4.3).
- Expired session and login request rows stay until `sessions-purge` or a later periodic job (Follow-up).
- Developers with a `.dev-certs/` folder from packet 003 must run `make dev-certs` again. Without `rootCA.pem`, Compose does not start `api-dev`.
- Authlib ships no type information. mypy ignores its imports, and `pm.auth.oidc` wraps it.
