# Changelog 2026-12-04: packet 005, the Dependabot rule for the Python base image

Packet: `docs/specs/005-dependabot-python-line.md`

## Why a configuration rule

- Dependabot PR #10 proposes `python:3.15.2-slim-trixie`. David keeps Python on 3.14.
- A `@dependabot ignore this minor version` comment did not close PR #10. A comment also leaves no record in the repository.
- A rule in `.github/dependabot.yml` is reviewed, tested and visible. Hermes closes PR #10 after the merge.

## Update types, not a version range

- The rule ignores `version-update:semver-major` and `version-update:semver-minor` for the `python` image.
- A `versions` range, for example `>=3.15`, also works. But it names a version number, and the TypeScript rule of packet 003 uses update types. One form for both rules is easier to read.
- Patch updates and digest updates of `3.14.10-slim-trixie` still arrive. They carry the CPython and Debian security fixes.
- The `node` and `nginxinc/nginx-unprivileged` images keep all updates. The rule names only `python`.

## Tests

- The ignore assertions moved into `_assert_dependabot_ignores`. The assertions did not change, except one detail: the helper reads the `ignore` key with `get`.
- Without `get`, a removed rule raised `KeyError`. The test then failed for the wrong reason. Now every adversarial case fails with an assertion.
- The adversarial test changes an in-memory copy of the configuration. It covers a removed rule, a narrowed or widened rule, a version range, another image, and an ignore rule on each other ecosystem.
- A manual run with the rule deleted from `.github/dependabot.yml` failed `test_dependabot_config`. We then restored the file.

## Assumption

- Dependabot reads `3.14.10-slim-trixie` as version 3.14.10 with a suffix. A move to 3.15 is then a minor update. The tests cannot show this. If a 3.15 PR still arrives, a `versions` rule is the second option.

# Packet 006: the Dependabot rule for the Node base image

Packet: `docs/specs/006-dependabot-node-line.md`

## Why a configuration rule

- Dependabot PR #9 proposed Node 26. A `@dependabot ignore` comment closed it. The comment stops one version only.
- Dependabot PR #20 then proposed `node` 25.9.0 for the `Dockerfile` `web-deps` stage. David keeps Node on 22.
- A rule in `.github/dependabot.yml` stops every major update. It is reviewed, tested and visible. Hermes closes PR #20 after the merge.

## Major updates only

- The Python rule of packet 005 ignores minor and major updates. A Python minor version is a new language line.
- Node uses semver. A Node major version is a new line, and Node 22 ships its security releases as minor and patch versions.
- The `node` rule therefore ignores `version-update:semver-major` only. Minor, patch and digest updates still arrive.
- The rule uses update types, not a `versions` range. The TypeScript and Python rules use the same form.

## Where Dependabot watches a Node version

- `docker` ecosystem: the `node` image in the `Dockerfile`. This is the only rule.
- `docker-compose` ecosystem: `compose.yaml` names no `node` image.
- `npm` ecosystem: `package.json` has no `node` or `@types/node` dependency. `@types/node` is only an optional peer dependency of `vite` and `vitest` in the lock file. Dependabot does not change `engines.node`.
- `github-actions` ecosystem: `actions/setup-node` reads `web/.nvmrc`. Dependabot does not update `.nvmrc` files.

## Tests

- `_assert_dependabot_ignores` checks the `node` rule after the `python` rule.
- The new adversarial test finds the `node` rule by name, not by position. A case that removes or moves the rule then still changes the correct rule.
- The `moved-to-npm` case is important. The npm registry has a package called `node`, so a rule there looks correct but does not stop the image updates.
- A manual run with the `node` rule deleted from `.github/dependabot.yml` failed `test_dependabot_config`. We then restored the file.

# Packet 007: sign-in, the user profile and server-side sessions

Packet: `docs/specs/007-identity-sessions.md`

## Authlib, httpx2 and joserfc

- ARCHITECTURE.md 3.2 names Authlib (P). We pinned 1.9.11, the newest release.
- Since Authlib 1.8.0, its httpx integration runs on httpx2. Without httpx2, Authlib falls back to httpx and warns that the fallback goes away. We therefore pinned httpx2 2.18.0, not httpx.
- `authlib.jose` is deprecated in favour of joserfc. The API imports joserfc directly for the signature check, so we pinned joserfc 1.8.0 too.
- We read the installed source of the three libraries for the option names. The joserfc documentation site returned 404.

## One code path, explicit checks

- Authlib does the authorization URL with S256 PKCE and the code exchange. joserfc verifies the signature with an allowlist of asymmetric algorithms. HS256 is never allowed, because with HS256 the client secret is the key.
- Authlib `CodeIDToken` checks the nonce only when the expected nonce is not empty. ID-01 asks for explicit checks, so `_explicit_checks` repeats the issuer, audience, `azp`, expiry, `iat`, nonce and subject checks. A test switches the Authlib check off and the explicit checks still refuse the tokens.
- The discovery document must name the configured issuer exactly. An unknown key ID loads the JWK set again, once, for key rotation.

## Where the login state lives

- The state, nonce and PKCE verifier are in a `login_request` table. The `__Host-login` cookie holds only a random handle, and the table holds its hash.
- A signed cookie needs a signing key, which is one more secret. The table needs no key. The callback deletes the row, so a request works once.
- Binding the state to the browser cookie stops login CSRF: an attacker's code and state in another browser find no login request.

## CSRF token

- The CSRF token is `sha256("pm-csrf:" + session token)`. It is bound to the session, needs no column and no key, and does not reveal the session token.
- A middleware checks every unsafe method on every path, so a new route cannot forget the check.

## Activity refresh after success

- The session dependency uses `Depends(..., scope="function")`. The code after `yield` runs after the route function and before the response.
- An exception in the route goes up through the `yield`, so the activity write does not run. "Success" therefore means "the route function returned".
- The refresh statement repeats the validity conditions. A request that passed the check just before the deadline cannot revive the session.

## FastAPI 0.165 included routers

- `app.routes` holds lazy included-router entries in FastAPI 0.165. The route guard uses the public `fastapi.routing.iter_route_contexts()` to flatten them. A test covers a session dependency on the including router.

## The audit table

- ARCHITECTURE.md 5.1 puts administrator audit entries in `activity`. That table also holds task activity and RAG history, which later packets design.
- A minimal `admin_audit` table avoids a design decision for those packets. A Follow-up moves the entries into `activity` when it exists.
- Each entry also goes to the `pm.audit` logger as one JSON line, for the off-host security log (DEC-28.5).

## Operator commands and the database URL

- The commands use `PM_MIGRATION_DATABASE_URL`, like `migrate`. They run as one-off steps on the host. The API never holds that URL, and the entry point still refuses it for `api` and `api-dev`.
- A separate operator URL is one more secret with the same reach. The packet 002 scan test now allows `operator/database.py` as the one more reader.
- `admin-bootstrap` refuses a suspended profile (section 2.7, rule 7, P). "Recovers a suspended last administrator" in the brief means: the command makes another named person an administrator (rule 10, C). It never lifts a suspension.

## Runtime grants (OI-12)

- The API needs privileges on the new tables. OI-12 keeps the role design open.
- Revision 0002 grants them when `PM_RUNTIME_DATABASE_ROLE` is set, and grants nothing otherwise. The README lists the GRANT statements for the manual way.
- The role name goes into SQL, so the settings accept only `[a-z_][a-z0-9_]{0,62}`.

## Dex subjects

- The Dex `sub` claim is not the static `userID`. Dex encodes the user ID and the connector ID `local` as a protobuf message, then base64url without padding.
- `dev-seed` builds the same value. The Docker test signs in through the real Dex image after `dev-seed`. With a wrong subject, the sign-in makes a new viewer profile, and the role check fails.

## Tests without network

- The fake issuer signs real RS256 tokens. The API reaches it through an httpx2 `MockTransport`.
- The Dex test reaches the container through a transport that sends `https://pm.localhost:8443/dex` to the container on loopback. The discovery document, the keys and the tokens are the real ones.
- The session tests move the stored times relative to the database `now()`. A test moves the API clock 10 days ahead and the session stays valid.

## Not done in this run

- No sign-in on the dev stack in a browser. mkcert is not installed on the build host, and the run needs migration 0002 on the shared development database.

## Packet 007, review round 2

A Codex review of tip 341a759 found 8 problems. All 8 were valid.

- Discovered endpoints: the token endpoint receives the client secret, the code and the PKCE verifier. An `http` endpoint sends them in clear text. The endpoints now pass the issuer URL rule. A query stays allowed, because some providers use one on the authorization endpoint.
- Algorithms: an empty intersection gave joserfc an empty list, and joserfc then uses its own defaults. A missing or empty offered list now means `RS256`, as OIDC Discovery 1.0 says. A list without a common algorithm stops the sign-in. The signature check also refuses an empty list.
- Bound parameters: SQLAlchemy prints them in the text of a database error, and Uvicorn logs uncaught errors. All three engines now set `hide_parameters=True`, and an AST scan keeps it so.
- Exception chains: the OIDC client now raises with `from None`. The original errors can hold URLs or provider text, and a traceback prints the whole chain.
- Access log: `python -m pm` now passes `access_log=False`, the same as the entry point. A scan checks every start path.
- Sign-out: the client ignored the logout response. Now only a success or 401 clears the state. With 401 the server session is already gone.
- Origin: browsers send a lower-case host without the default port. The allowed origin is now canonical, and the middleware brings the header to the same form. We chose to normalise, not to refuse other spellings, because the result for browsers is the same.
- Compose: `migrate` did not get the runtime role, and the APIs did not get the session limits. Compose cannot leave a variable out, so it forwards an empty value, and the settings read an empty optional value as "not set". A new test compares the settings classes with each Compose service, `.env.example` and the README. It found two more gaps: `PM_OIDC_CA_FILE` and `PM_OPERATOR_ACCOUNT` were missing from `.env.example`, and `PM_OPERATOR_ACCOUNT` from the README.

# Packet 008, the access model and the central permission layer

Packet: `docs/specs/008-access-model.md`

## Visibility is decided once, in SQL

- `visible_projects()` holds the only visibility rule. `authorize()` gets records that a selector returned, so it decides only the role, ownership and lifecycle parts.
- A Python copy of the visibility rule can drift from the SQL rule. With one rule, a test of the selector covers every caller.
- Each `EXISTS` correlates only `project`. `project_grants()` selects from `project_access_grant` too. Automatic correlation then ties the subquery to the outer grant row.

## Retired teams and viewers

- The documents say only that a retired team blocks new assignments and keeps its records. We deny: a retired team gives no access. `load_actor()` leaves its memberships out, and the selector checks the team row again, so a stale actor cannot use it.
- AC-02 does not list teams in the viewer read scope. Deny by default gives a viewer 403 on the team list and 404 on a team.
- The spec lists both points under "Follow-ups" for the decision register.

## Runtime privileges

- `SELECT ... FOR SHARE` needs `UPDATE` in PostgreSQL. The helper therefore needs `UPDATE` on `project` and `disclosure_revision`, although the packet writes nothing. The other new tables are read-only for the runtime role.
- The helper tests run on the runtime role, so a missing privilege fails them.

## The lock order

- The helper locks one project row for each statement, in ID order. One statement for each row makes the order explicit and easy to check.
- Python orders `uuid.UUID` by its 128-bit value. PostgreSQL compares `uuid` bytes in the same order.
- The test of the order records the SQL statements. A second test shows that the helper waits for an access change and then sees the new state. A control test shows the wait that the wrong order makes.

## Counts and pages

- The count and the page run in one read-only `REPEATABLE READ` transaction. In `READ COMMITTED`, a commit between the two statements can make the total and the rows differ (FL-01).
- The cursor holds the sort key of the last row and the archive scope. It is not signed, because the actor already saw that row and a changed key only moves the start.

## The fixture

- `rowcount` was -1 for `INSERT ... ON CONFLICT DO NOTHING` through the async psycopg driver, so the first count of new teams was wrong. The fixture now counts the rows of `RETURNING`.
- The fixture inserts a project only when its ID is missing. `ON CONFLICT` evaluates the sequence default first, so a rerun then takes display numbers.

## Import-linter

- import-linter 2.17 reads `[tool.importlinter]` in `pyproject.toml`. External packages, for example `sqlalchemy`, need `include_external_packages = true` and can only be top-level names.
- The contracts check direct imports (`allow_indirect_imports = true`). A route imports a service, which imports the tables, and that is the intended path.
- `make lint` uses `--no-cache`, so the run writes no cache folder.

## Other test changes

- `tests/test_proxy_image.py` used `/api/v1/projects` as a path without a route. It now uses `/api/v1/no-such-route`, and a new case checks the 401 of `/api/v1/projects` through the proxy.
- `test_dev_seed_rerun` expects the extra `fixture` line. `test_alembic_upgrade_and_downgrade` expects head `0003`.

## Packet 008, review round 2

A Codex review of tip c3c483c found 6 problems. All 6 were valid.

- Migration metadata: a table registers on `metadata` only when its module is imported. `env.py` imported only the identity tables, so autogenerate saw five tables to drop. `pm.db.tables` now imports every table module, and `env.py` uses it.
- The registry test runs Alembic offline in a separate process, because only a fresh process shows which modules `env.py` loads. A spy on `EnvironmentContext.configure` records the metadata.
- Cursor keys: JSON gives values that PostgreSQL refuses, for example 2^63, a NUL or a lone surrogate. The database error became a 500. The typed key helpers refuse these values before the query.
- A display number is at least 1, so a key of 0 is refused now. The forged-cursor test starts after a real display number.
- README grants: the manual grants listed only revision 0002. A test now reads `RUNTIME_GRANTS` of every revision and compares the README SQL with their union.
- Route contract: `pm.auth.router` and `pm.health` import SQLAlchemy, and packet 007 owns them. The spec now names only the module routers. A Follow-up moves their SQL into a service.
- The spec example took a share lock before an update. DEC-29.4 forbids a lock upgrade, so the example now takes `LockMode.UPDATE`.

## Packet 008, review round 3

A Codex review of tip d0ee580 found 2 problems. Both were valid.

- Cursor length: `json.dumps` escapes non-ASCII text by default. A non-BMP character then takes 12 characters, so a valid team name gave a cursor over the limit.
- `encode_cursor()` now writes compact UTF-8 JSON. The worst valid key is a team name of 100 control characters. JSON escapes each one as 6 bytes, which gives 882 base64 characters.
- We kept the limit at 1024, because the margin covers the worst case. A test builds the worst key of every list context.
- The bad-cursor tests used `encode_cursor()` to forge a lone surrogate. The UTF-8 encoder refuses it, so the tests now forge cursors with ASCII JSON escapes, as a client can.
- Retry rollback: the earlier retry tests raised made-up errors. A new test updates a row, waits on a lock that a second connection holds, and times out. The retry then commits only its own change.

# Packet 009, team reads for Portfolio viewers

Packet: `docs/specs/009-viewer-team-read.md`

## The two decisions

- David decided on 2026-12-04 (to be recorded as DEC-32): a retired team gives no access, and a Portfolio viewer can list and read teams.
- Packet 008 already denies retired teams. This packet adds tests for each path, for a viewer and a Contributor. It changes no code for that decision.
- AC-02 (C) denies team boards and team detail reports. A list of team names is neither, so the viewer change does not touch a confirmed requirement.

## The viewer schema

- `TeamViewerView` has `id`, `name` and `retired`. David asked for the name and the status. Teams have no status column except `retired`.
- `retired` is always false for a viewer. We kept it, so the viewer schema stays a subset of `TeamView` and a client can use one shape.
- `description` stays out. It is free text, and it can name members or describe work.
- The service gives `TeamView` only to an enabled Contributor or administrator. Every other actor gets the smaller schema, so a new role fails closed.
- We added no action for the schema choice. A new action changes the action catalogue beyond the decision.

## Two schemas on one route

- The routes return `TeamPage | TeamViewerPage` and `TeamView | TeamViewerView`. FastAPI 0.165 validates the returned model instance against the union (`serialize_response` in `fastapi/routing.py`). It does not dump the model first.
- In the smart union mode of Pydantic, an exact instance of a member class stays that class. The service output therefore keeps its schema.
- Both schemas also forbid extra fields, and `TeamView` requires `description`. A dictionary of one schema therefore never matches the other schema.
- The exact key tests check the result on the wire.
- OpenAPI shows both schemas as `anyOf`. A test checks the properties of `TeamViewerView`.

## The 403 on the list

- `team.list` now allows every enabled actor. A suspended user has no session, so a real request does not reach the 403.
- We kept the `authorize()` call and the documented 403. Deny by default stays in place if the rule changes.

## Tests that used the old 403

- `test_dependency_uses_current_role` and `test_downgrade_applies_next_request` used the viewer 403 as the sign of the role. They now use the team schema, which also changes with the role.

## The route walk

- `test_viewer_route_walk` calls every API GET route as a viewer, with every fixture record and a missing one. It looks for member, grant and board keys, and for the name of the retired team.
- `test_route_inventory` lists every route of the application. A new route fails it until somebody adds the route to the walk.

## Mutation checks

- We broke the code in three ways and ran the new tests. Each fault made tests fail, and we restored the code after each run:
  - the full schema for every actor: 6 tests failed
  - no retired filter: 22 tests failed
  - a count of the page: 3 tests failed.

## The shared virtual environment

- A plain `uv run` in this worktree rebuilt the editable `pm-app` in the shared `.venv` and pointed it at this worktree. The other runs used a private environment in `/dev/shm`.
- The `.pth` file in the shared `.venv` is a hard link into the uv cache. Our fix of the pointer changed two cache entries. We restored both and checked each cache entry against the hash in its `RECORD`.
