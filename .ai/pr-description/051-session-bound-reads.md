## Summary
- Packet 051 builds DEC-48 (session-bound reads), David's answer 2026-12-14.
- Problem: packet 029 (live board, parked) found a new cross-tab session race on reads in each of six review rounds. A tab of user A sends a read after user B signed in from another tab. The server checks only the cookie, so the tab shows the data of B under the user bar of A.
- Server: every safe-method request under `/api/v1` needs exactly one `X-PM-CSRF-Token` equal to the token of the session cookie. A missing or wrong token gets `401 session_changed`. No cookie and an expired session stay `401 unauthenticated`. Writes, the live WebSocket and `/auth/*` do not change.
- Web: `api.ts` sends the token of the last applied `/me` answer on every request under `/api/v1`, except `/me`. Without a token, no protected request goes out. After `session_changed`, the app closes the screens, runs the purge and reads `/me` again. An account change runs the existing purge (AT-108).
- Documents: DEC-48 in the decision register, the ARCHITECTURE.md "CSRF" bullet and "Errors" row, the README token sentence, CHANGELOG and the log.
- No migration, no new dependency, no `.github/` change, no ADR.

### Round 2 (Codex review of `58c1114`)
- Web: each applied token gets a session handle. A multi-request operation keeps the handle of its start.
- The operations are the paging loops, the inbox refetch, the board column reads and every Load more.
- After an account change, no later request goes out with the new token, and the operation fails.
- Web: a `session_changed` answer marks the handle of its own request. The global flag is gone, so an answer of an older session never makes a later plain `401` read `/me`.
- Web: from `session_changed` until a `/me` answer applies, every `/me` read fails closed. A resume, focus or restore during the recovery can no longer leave "Loading." for ever.
- Server: the route walk also sees plain Starlette routes and mounted sub-applications. The exempt list holds (method, path) pairs, so only `GET /api/v1/me` is exempt.
- Server: OpenAPI lists the header as a required string on each checked read only. No write mentions `session_changed`.
- Tests: the AC3 cases send no token where they say so, revoke with `revoked_at` and check that an invalid cookie is cleared. The E2E account-switch case asserts the `401 session_changed` answer of the old read of A.
- Documents: the risk text names the credentials of one request. SES-01 (implementation) stays C in section 4.3. The new section 4.1 detail has the marker P.

### Round 3 (Codex review of `23ca706`)
- Web: every `401` records its reason on the handle of its request. A `401` of a handle that is no longer current gives a retryable failure.
- Web: the App ends the session only when the current handle holds a `401`. A late answer to the old token of the same user no longer signs out the new session.
- Web: the fail-closed mark is set when a session end starts, before the purge. A failed replacement `/me` read during the purge now gives the sign-in link.
- Web: every write keeps the session of its start. Its follow-up reads run only while that session is current. The write result still shows.
- Web: an explicit CSRF token applies to writes only. A protected GET always follows the session rule.
- Server: the route walk compares path patterns segment by segment. A parameter mount or route that can serve `/api/v1` now fails the walk.
- E2E: the old read of A must carry exactly the token of A, read from its `/me` answer. The test compares the token values and never prints them.
- Documents: the versioning row of ARCHITECTURE.md records DEC-48 as an exception.
- Changed rule: a `401` of the old session during an account switch no longer stops the switch. The packet 034 test now expects the switch to finish.

### Round 4 (final, Codex review of `43f8661`, David's answer 2026-12-14, option B)
- Web: each 401 replaces the reason on its session handle. A discarded response no longer decides how a later 401 ends the session.
- Server: the route walk covers a `:path` converter with a literal suffix, and the routes under a Starlette `Host`.
- Server: the OpenAPI header uses the normalised FastAPI path, so `{id:int}` keeps its required header.
- Documents: the spec lists the patterns that the route walk covers. Beyond them, the walk is best-effort.
- Not fixed, by decision: findings 2, 4 and 5 of the review. "Open Risks" gives the reason for each.

### Round 5 (final, Codex review of `8ebc298`, David's answer 2026-12-14, PM-120 B)
- Merged local `main` (`acf4390`, packet 052). The conflicts in `CHANGELOG.md` and the log keep the entries of `main` first.
- Server: the route walk gives the children of a Starlette `Host` the path of the route context.
- Server (hand fix after the round 5 review): the route walk also takes the routes of a `Host` from its route context. Then a `Host` in a router included with `include_router(prefix="/api/v1")` is reported. New test: `test_adversarial_host_under_include_prefix`.
- Server: the OpenAPI step uses the `path_format` of FastAPI for the routes of the schema. It never joins mount paths, and it computes before it changes the cached schema.
- Documents: the accepted-risk note now gives both outcomes of the 401 reason.

### Route inventory
Checked (the session dependency with the binding), 18 routes:
- `GET /api/v1/projects`, `/projects/{project_id}`, `/projects/{project_id}/board`, `/projects/{project_id}/board/columns/{status}`, `/projects/{project_id}/board/people`
- `GET /api/v1/teams`, `/teams/{team_id}`, `/teams/{team_id}/memberships`, `/users`
- `GET /api/v1/tasks/{task_id}`, `/tasks/{task_id}/activity`, `/tasks/{task_id}/assignee-candidates`, `/tasks/{task_id}/project-link-options`
- `GET /api/v1/my-tasks`, `/my-tasks/filter-options`, `/search`, `/me/notifications`, `/me/notifications/unread-count`

Exempt under `/api/v1` (`SESSION_BINDING_EXEMPT`):
- `GET /api/v1/me`. It hands out the token, so it must answer without one. It returns only the profile of the session user and the token of that session. A stale tab that reads it sees the account change and runs the purge.

Outside `/api/v1` (the check does not apply):
- `GET /auth/login`, `/auth/callback`, `/auth/signed-out`: browser navigations before a session exists or after it ends. No application data.
- `GET /healthz`, `/readyz`: container health checks. No session, no application data.
- WebSocket `/api/v1/live`: not a read route. Its `hello` message carries the token (packet 027, DEC-45.5).

Browser navigations: the web app opens no `/api/v1` route by navigation, link, `<img>` or `<a download>`. There is no CSV export yet. The E2E helper `openJson()` navigated, and now reads in the page with the token.

### Problem body
```json
{"type": "session_changed", "title": "The session changed. Read /api/v1/me again.", "status": 401}
```
- Fixed, `application/problem+json`, never depends on the request. The answer does not clear the cookie, because the cookie belongs to a valid session.

### DEC-48 (summary of the register text)
- Question: the cross-tab read race of packet 029. Answer (2026-12-14): A, "the server binds every read to the session".
- Every authenticated API request carries the CSRF token, reads included. A read with a missing or wrong token gets `401 session_changed`. Exempt: `GET /api/v1/me`. Writes and the live `hello` keep their checks.
- Consequence for packet 029: on a `401` or a session signal, close the screens and read `/me`. No `BroadcastChannel` logic is necessary to protect reads.

### E2E changes
- `support.ts`: `openJson()` reads in the page with the token of `/me`. The new `navigateToApi()` opens an API address by navigation.
- `sign-in.spec.ts`: a new step checks that a navigation to `/api/v1/projects` gets `401 session_changed`.
- `browser-state.ts` (`visibleData()`, `ownTaskOpening()`) and `back-after-sign-out.spec.ts` (`sessionData()`): the in-page reads send the token of `/me`.
- `at108-account-switch.spec.ts` (`warehouseAnswer()`): the real read forwards the token of the held read.

## Spec
- Spec: `docs/specs/051-session-bound-reads.md`
- Test plan: `docs/test-plans/051-session-bound-reads.md`
- PR draft path: `.ai/pr-description/051-session-bound-reads.md`
- Requirements covered:
  - DEC-48 (C): recorded and built
  - AC-29 and AT-108 (C): server control for "no data from A appears", in the other direction too
  - DEC-29.5 (C): `session_changed` runs the existing account-change purge
  - DEC-19 (C): OpenAPI documents the header and the problem type
  - SES-01 (implementation), ARCHITECTURE.md section 4.3 (C): item 2 now also checks the token of a read. The C text does not change.
  - ARCHITECTURE.md section 4.1, the "CSRF" detail, and section 10.2 (P).

## Acceptance Criteria
- [x] AC1: A `GET` under `/api/v1` with a valid session gets its normal answer. It carries exactly one `X-PM-CSRF-Token`, equal to the token of that session.
- [x] AC2: A checked `GET` with a valid session gets `401` with the fixed `session_changed` body in each of these cases:
  - The header is missing, empty or wrong.
  - The request sends the header twice.
  - The header holds the token of another live session.
  - The answer holds no data of the route. It does not clear the cookie, and it counts as no user activity.
- [x] AC3: A checked `GET` without a valid session gets `401 unauthenticated` as today, with or without a token. No session cookie, an expired session, a revoked session and an unknown session count as no valid session. The answer clears an invalid cookie.
- [x] AC4: Two sessions A and B exist. A board read with the token of A and the cookie of B gets `401 session_changed` and no board data. The same read with the token of B gets the board of B.
- [x] AC5: `GET /api/v1/me` works with no token, and the `/auth/*` and health routes do not check the token.
- [x] AC6: A test walks `app.routes`. It fails when a safe-method route under `/api/v1` has no binding and is not on the named exempt list. It also fails when an exempt entry is not a route.
  - The walk covers plain Starlette routes and mounted sub-applications.
  - It checks each safe method of a path on its own, so an unbound `HEAD /api/v1/me` fails.
  - A route or mount whose path parameters can match a path under `/api/v1` counts as a possible API route.
  - The walk covers a `:path` converter with a literal prefix or suffix, and the routes under a Starlette `Host`.
  - Beyond the patterns in "Route walk coverage", the walk is best-effort.
- [x] AC7: Writes keep the current checks unchanged. A write with a wrong token gets `403 csrf_rejected`. A write with a valid token and `Origin` succeeds.
- [x] AC8: OpenAPI documents `X-PM-CSRF-Token` as a required string header and the `session_changed` example of `401` on every checked route. `GET /api/v1/me` documents neither. No write route documents the header or `session_changed`.
- [x] AC9: The web client sends `X-PM-CSRF-Token` with the token of the last applied `/me` answer on every request under `/api/v1`, except `GET /api/v1/me`. Before the first `/me` answer, it sends no request under `/api/v1` other than `/me`. An explicit token applies to writes only.
- [x] AC10: A `401 session_changed` answer closes the protected screens and reads `/me` again. A `/me` answer of another user runs the existing account-change purge and opens the screens of that user. A plain `401 unauthenticated` still shows the sign-in link without a new `/me` read.
- [x] AC11: The E2E helpers that call the API directly send the token, and `make e2e-dev` passes. The old read of A in the account-switch case carries exactly the token of A, and the server answers it with `401 session_changed`.
- [x] AC12: DEC-48 is in `docs/requirements/07-decision-register.md` with its record fields. `docs/ARCHITECTURE.md` has the revised "CSRF" bullet and the `session_changed` error. Both keep CRLF line endings.
- [x] AC13: A multi-request operation of the web client keeps the session of its start. After the tab applied another token, no later request of the operation goes out, and the operation gets a failure. A `/me` answer with the same token changes nothing. The follow-up reads of a write run only while the session of the write is current.
- [x] AC14: A `401` answer to a request of an older session never decides for the current session:
  - A later plain `401` of the current session shows the sign-in link without a new `/me` read.
  - With the same user and a new token, a late `401` to the old token keeps the new session signed in.
- [x] AC15: From the start of a session end until a `/me` answer applies, every `/me` read fails closed. A resume, focus or restore that replaces the decision, also during the purge, and then fails, gives the sign-in link.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The check runs in the session dependency after the session check (`api/src/pm/auth/dependencies.py`). The compare is constant-time (`same()`), and two headers fail.
  - `GET /api/v1/me` is the only exempt route. `session_binding_problems()` and its test fail on any new unbound safe route.
  - The client takes the token from the last applied `/me` answer, and clears it when an account change starts. No read of an old screen carries the token of the new user.
  - The CSRF token is not a secret from the tab. It is a hash of the session token with its own prefix, and the log never records it.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- [x] `make e2e-dev`, then `make e2e-clean`
- Results (round 5, final, after the merge of `main` at `acf4390`):
  - `make lint`: ruff, ruff format (584 files), mypy (329 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3564 passed, 0 skipped. Vitest 716 passed in 33 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `make e2e-dev`: Playwright 40 passed (2.6 minutes). `make e2e-clean` left nothing.
  - `.github/scripts/validate_pr.py` passes on this draft.
- Round 4 results: pytest 3562 passed, Vitest 716 passed in 33 files, Playwright 40 passed.
- Round 3 results: pytest 3559 passed, Vitest 714 passed in 33 files, Playwright 40 passed.
- Round 2 results: pytest 3557 passed, Vitest 702 passed in 33 files, Playwright 40 passed.
- Round 1 results: pytest 3551 passed, Vitest 688 passed in 32 files, Playwright 40 passed.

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
- Breaking for API clients: a read without the token gets `401 session_changed`. A tool or an extension that opens an `/api/v1` address in the browser gets this answer. The README names the header.
- The server compares the token and the session cookie that one request carries. A read of a tab of A that carries the cookie of B gets `session_changed`. The tab reads `/me` and runs the purge, so the user sees the screen reload. This is intended.
- A read that carries the cookie and the token of A can pass the check before B signs in, and finish after the switch. It returns data of A only, never data of B. The existing account-change rules of the client drop it.
- Round 2: a changed session token stops a running operation, also for the same user with a new session. Load more then shows its failure message until the page reads again.
- Round 3: a write that ends after a token change skips its follow-up reads. The screen then shows the write result on the old data until the next read.
- Round 3: the second check of the App covers a short race between an answer and its report. The check requires a `401` on the current handle. No test can schedule that race, so no test fails when only this check is removed.
- Packet 050 (docs, PR #87) runs beside this packet. The packet that merges second merges `main` and keeps both changelog entries, with `main` first.

- Round 4, accepted (finding 2): a replacement `/me` read can reopen the screens before the purge waits out Cache Storage. The answer is the same user with a new token, so no data of another user shows.
- Round 4, accepted (finding 4): the board filter captures the session again before the people read. A token change between the reads is the same user, and the server checks each token.
- Round 4, accepted (finding 5): a write of the old session can update the task page and start more reads after the check. These reads belong to the same user, and the server checks each token.
- Round 4, accepted: a discarded 401 can replace the reason of a 401 that another screen reports a moment later. Both come from the same session. Round 5 correction:
  - If `unauthenticated` wins, the app shows the sign-in link, also when the cookie still belongs to a valid session.
  - If `session_changed` wins, the app reads `/me`, and the answer decides.
- Round 5, accepted: FastAPI 0.165 serves the routes of a `Host` without the prefix of `APIRouter(prefix=...)`, but with the prefix of `include_router(prefix=...)`. Two tests pin both behaviours.
- A further route pattern that the walk does not cover is a Follow-up, not a blocker. The server token check on each route is the real control.
- Round 4: the route walk is best-effort beyond the patterns in the spec, "Route walk coverage". A new kind of route needs a new inventory test.

## Follow-ups
- Packet 029 (live board), after this packet merges:
  - Remove its client session-doubt logic and its `BroadcastChannel` session signals for reads.
  - On a `401` or a session signal, close the screens and read `/me`. The `session_changed` path of `App.tsx` already does this, so packet 029 can call the existing sign-out path.
  - The live `hello` keeps its token check. Each board read after a live event carries the token like every other read.
- 00-overview still names DEC-47 as the last decision. A docs packet updates the range, because this packet changes no other requirement document.

## Questions for David
- `docs/reviews/gate-i2-evidence.md`, section 6.1, step 8, records a manual check. The check opens `https://pm.localhost:8443/api/v1/projects` and `/api/v1/teams` in the address bar. The record describes the 2026-12-04 run, so this packet leaves it unchanged. A re-run of that step now gets `401 session_changed`. Proposed default: a later docs packet adds a note for a re-run. The re-run reads the lists on the screens, or with an in-page `fetch` that sends the token of `/me`. The E2E `openJson()` does the same.
