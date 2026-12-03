# Changelog 2026-12-03: packet 002, the api/ and web/ skeleton

Packet: `docs/specs/002-api-web-skeleton.md`

## Layout: one root pyproject.toml

- The `pm` package lives in `api/src/pm/` (ARCHITECTURE.md section 10.1). The root `pyproject.toml` builds it with `uv_build` and `module-root = "api/src"`.
- We did not use a uv workspace with `api/pyproject.toml`, for these reasons:
  - A Dependabot uv update then changes `api/pyproject.toml`. The Dependabot allowlist and the `validate_pr.py` exemption accept only the root uv files. CI then fails for such a PR.
  - `make sync` stays `uv sync --locked`, with no `--all-packages` flag.
  - One `uv.lock` holds the backend and the tooling.
- The cost: the root project is now a package. `uv sync` builds it in editable mode, so `import pm` works everywhere without path settings.
- Ruff gets `src = [".", "api/src", "api/tests"]`, so it sorts `pm` and the test helpers as first-party imports.

## Version pins (DEC-11)

- Python: `.python-version` pins 3.14.10, the newest 3.14 release that uv provides. `requires-python = ">=3.14,<3.15"`. The machine has a system Python 3.14.4. uv uses the pinned managed 3.14.10 instead.
- Node: `web/.nvmrc` pins 22.23.5, the newest 22 release on the npm mirror. CI installs it through `actions/setup-node@v7`. The local machine has Node 22.22.1, so `engines.node` is `^22.13.0`, not the exact patch.
- jsdom: version 30 and later need Node 22.22.2 or later. jsdom 29.1.1 works on the local Node 22.22.1 and on CI.
- SQLAlchemy: the resolver picks 2.1.9. ARCHITECTURE.md section 3.2 and the brief name SQLAlchemy 2.0, so the packet pins 2.0.58. The move to 2.1 is a follow-up.
- TypeScript: 7.0.2 is the newest release. It is the native compiler. `tsc --noEmit` works with the `tsconfig.json` of this packet. A later library can possibly need TypeScript 6. Then the pin moves back.
- The runtime Python libraries use exact `==` pins in `pyproject.toml`. The dev tools stay unpinned there and are locked in `uv.lock`, like the packet 001 tools.
- `web/.npmrc` sets `save-exact=true`, so `npm install` writes exact versions.

## Libraries that ARCHITECTURE.md 3.2 and 3.3 do not name

- No `httpx`. FastAPI's `TestClient` needs it. The tests call the ASGI application through `api/tests/asgi_client.py` (about 40 lines) instead.
- `pydantic-settings`: the brief requires it. ARCHITECTURE.md 10.1 and 12.3 name it.
- `@vitejs/plugin-react`: the official React plugin of the Vite project. It gives the automatic JSX runtime and Fast Refresh.
- `jsdom`: Testing Library needs a DOM in Vitest. happy-dom is not named either. Vitest browser mode needs Playwright browsers in CI.
- `@types/react`, `@types/react-dom`: type declarations. TypeScript strict needs them.
- `test_adversarial_python_pin_drift_detected` fails if a runtime Python dependency outside the agreed set arrives. `tests/test_web_config.py` does the same for npm.

## npm, not pnpm

- ARCHITECTURE.md section 15.1 says pnpm. That section is P, because the document marks technical design P unless it says C.
- The brief selects npm with `package-lock.json`. This is not a conflict with a C requirement. The spec lists the document change as a follow-up.

## Settings

- Two classes, `RuntimeSettings` and `MigrationSettings`. The API loads only `RuntimeSettings`, which has no migration field. A test scans `api/src/pm/` and allows the migration names only in `config.py` and `db/migrations/env.py`.
- Both URLs use the `PM_` prefix. `extra="ignore"` lets each class ignore the other URL.
- `hide_input_in_errors=True`. Without it, a pydantic validation error repeats the URL with the password.
- No `env_file`. A `.env` file in the working directory has no effect. A test covers this.
- `PM_ENVIRONMENT` defaults to `production`, so a missing value fails closed.
- Accepted `sslmode` values: `require`, `verify-ca` and `verify-full`. The brief names `require` and `verify-full`. `verify-ca` is stronger than `require`. A rejection of `verify-ca` gives no security gain.
- A repeated `sslmode` fails. SQLAlchemy gives a tuple for a repeated query key, and libpq uses only one of the values.
- The test-only TLS setting needs `PM_ENVIRONMENT=test`. The brief requires that production refuses it. Development refuses it too, because development connects to the central instance with TLS.

## Readiness probe

- `/readyz` catches `SQLAlchemyError`, `OSError` and `TimeoutError` only. A programming error still raises and gives a 500. A test covers this, so the probe does not hide bugs.
- A 5-second time-out wraps the check. psycopg also gets `connect_timeout=5`.
- The log line has the exception class name only. psycopg messages can hold the host, the user and the database name.

## Tests on PostgreSQL 17

- The test container starts PostgreSQL with `ssl=on` and the Debian snakeoil certificate from the `postgres:17` image. The tests connect with `sslmode=require` and check `pg_stat_ssl`.
- The container superuser stands for the migration role. The fixture creates a `pm_runtime` login role for the runtime URL. PostgreSQL 15 and later give no `CREATE` on `public` to other roles. A test shows that the runtime role cannot create a table.
- The Docker rule: `"CI" in os.environ`, with any value, means "fail without Docker". An empty or `false` value still counts. This fails closed.
- testcontainers 4.15 moved the class to `testcontainers.community.postgres`. The old import path gives a deprecation warning.

## Alembic

- `alembic.ini` has no `sqlalchemy.url`. `env.py` reads `MigrationSettings`.
- `env.py` sets `search_path` to `public` and `version_table_schema="public"`. The owner role on the central instance can possibly have its own schema first in `search_path`.
- The `SET` statement starts a transaction. Alembic then does not commit by itself, so `env.py` commits explicitly.
- `fileConfig(..., disable_existing_loggers=False)` keeps the loggers of the caller, for example pytest.

## Frontend eval check

- The pattern finds `eval(` and `Function(`, with or without `new`. CSP-01 blocks both.
- The check fails for an empty or missing `dist/` folder, so a skipped build cannot pass.
- `make test` runs the check directly after `npm run build`. A test checks this order.

## Formatting on Python 3.14

- With `target-version = "py314"`, `ruff format` rewrites `except (A, B):` to the PEP 758 form `except A, B:`. That form is valid on 3.14, but it reads like Python 2 and other tools possibly cannot parse it. `docker_gate.py` uses a named tuple, `UNAVAILABLE_ERRORS`, instead.

## Workflow files

- The Dependabot script keeps the name `allowedRootFiles`, although two entries are now in `web/`. The tests parse that name. A comment says that the set holds exact paths.
- `CLAUDE.md` and `AGENTS.md` also describe the Dependabot allowlist. This packet changes the allowlist, so the two lines now name the web files too.
- The Dependabot `docker` ecosystem waits for the first Dockerfile. Without a Dockerfile, it has nothing to watch.

## Local environment

- `make sync` created a new `.venv/` in this worktree with Python 3.14.10. The worktree has no shared `.venv/`.
- The database tests ran on the local Docker 29.10 host. They did not skip.

## Follow-up round 2 (Codex review)

### Database URL parser errors

- SQLAlchemy `make_url` raises `ValueError`, not only `ArgumentError`, for a bad port. An unencoded `@` and `:` in a password make such a port. The error text held password and host fragments, for example `gh@host:5432`.
- `check_database_url` now catches any exception from `make_url`. It raises the fixed message after the `except` block, so the new error has no `__context__`.
- After a successful parse, the checks use `url.drivername` and `url.query` only. These do not raise.
- A password with only `@` still parses. SQLAlchemy then reads `ss@host` as the host. The connection fails later, and `/readyz` hides the text.
- pydantic `ValidationError.errors()` returns the raw input unless `include_input=False`. `hide_input_in_errors` changes only `str()` and `repr()`. The application never logs `errors()`.

### Version tests

- The tests held fixed patch versions. Every Dependabot bump, also a security fix, failed the required `test` check.
- The tests now hold the agreed library names and a supported version line only. They read the exact pins from the manifests and compare them with the lock files.
- The supported line is the major version. For SQLAlchemy it is 2.0, because ARCHITECTURE.md 3.2 names 2.0. A major or minor jump past the line needs a spec change.
- `.python-version` must be an exact 3.14.x release. `web/.nvmrc` must be an exact 22.x.y release.

## Follow-up round 3 (Codex review)

### Query keys and hosts that can lower TLS

- The check read only `sslmode`. libpq maps the deprecated `requiressl` key to `sslmode`, and the later key wins. `sslmode=require&requiressl=0` therefore allowed a plaintext fallback.
- We chose an allowlist of query keys, not a denylist. libpq has many keys that can change the transport. An allowlist cannot miss a new or rare key.
- The allowed keys are `sslmode`, `sslrootcert`, `sslcert`, `sslkey` and `application_name`. `sslrootcert` is necessary for `verify-full` with a private CA.
- These keys are refused, with the reason:
  - `requiressl`: it overrides `sslmode`.
  - `service`: it loads other values from a `pg_service.conf` file.
  - `host` and `hostaddr`: a socket path as the host gives a Unix socket, which has no TLS.
  - `sslnegotiation`, `gssencmode` and `options`: they change the negotiation or the server options. This packet does not need them.
- The URL host must contain only letters, digits, dots, hyphens and colons. An empty host makes libpq use the default Unix socket. SQLAlchemy keeps `%2F` in the host encoded, so the rule refuses it too.
- The test-only TLS setting lifts the query-key and host rules, as it lifts the `sslmode` rule.

### Wider eval detection

- The old pattern missed `(0,eval)(`, `eval?.(` and `Function?.(`.
- The new pattern finds the word `eval` or `Function`, then optional whitespace or block comments, then a call. The call can be direct, optional (`?.(`), through `.call` or `.apply`, or indirect after a closing parenthesis.
- The pattern can possibly flag code that passes `eval` as an argument and then calls the result, for example `f(eval)(x)`. That fails closed, and the build has no such code.
- Names that only contain the text do not match, because of the word boundaries.

## Follow-up round 4 (Codex review)

### GSSAPI encryption instead of TLS

- With Kerberos credentials, libpq tries GSSAPI encryption before TLS, whatever `sslmode` says. Then TLS and the certificate check do not happen.
- `driver_connect_args()` in `pm/db/engine.py` sets `gssencmode=disable` when TLS is required. The runtime engine and the Alembic engine both use it.
- Connect arguments override the URL query and the `PGGSSENCMODE` environment variable. The tests read the effective value from libpq (`PGconn.connect_start(...).info`), with `PGGSSENCMODE=prefer` set.
- The query-key allowlist still refuses `gssencmode` in the URL.
- The test-only TLS setting does not force the key, because the TLS rules do not apply then.

### Driver logs during the readiness check

- psycopg logs the host and the driver error text at DEBUG for every connection attempt. It logs at WARNING when a query cancellation or a rollback fails. The WARNING text can hold the host or the connection repr.
- psycopg sets its own logger to WARNING. The DEBUG records appear only when an operator lowers that level.
- We use a log-record factory, not a logger filter. A filter on the `sqlalchemy` logger does not run for records of child loggers such as `sqlalchemy.pool.impl.AsyncAdaptedQueuePool`.
- The factory acts only while a context variable marks the readiness check. It keeps the logger name and the level, and replaces the text with a fixed text. It drops the exception and the stack.
- `create_app()` installs the factory once. The factory chains the factory that was set before.
- The health message is now "Database readiness check failed: <exception class>".

### Eval check

- The gap between the name and the call now also allows line comments. One or more closing parentheses can come before the call, as in `((0,eval))(`.
- A text pattern check cannot find every form of dynamic evaluation. The CSP header (CSP-01) is the real control.

### Text search for the migration URL

- The AST scan did not look for the name `PM_MIGRATION_DATABASE_URL`. A new test searches the plain text of `api/src/pm/`, without `db/migrations/`, and ignores case.
- Only `config.py` can name the variable or `MigrationSettings` there.

### STE

- The spec decision log entry of round 3 had 26 words in one sentence. It is now two sentences.

## Follow-up round 5 (Codex review and decision D2)

### asyncio resolver records

- In event-loop debug mode, asyncio logs "Get address info <host>:<port>" before each resolution. It logs "Getting address info ... took ...: <addresses>" after a success.
- asyncio runs the resolution in an executor thread. The readiness context variable does not reach that thread, so the round 4 hook did not act.
- We chose a match on the two message templates, at any time. The other option was a process-wide flag or counter. A template match works across threads and needs no shared state between concurrent requests.
- The records hold only resolver details, so a fixed text loses nothing useful. Other asyncio records, for example "Task exception was never retrieved", keep their text.
- TLS hostname verification does not change. The hook changes only log records.

### ESLint (decision D2)

- ARCHITECTURE.md 15.2 names ESLint for CI step 1. ESLint 10.16.0 runs in `make lint` on `web/src` and `web/scripts`.
- The rules `no-eval`, `no-implied-eval` and `no-new-func` are errors.
- typescript-eslint cannot run with the TypeScript 7.0.2 pin:
  - TypeScript 7 has no JavaScript compiler API. `require("typescript")` gives two exports and no `createSourceFile`.
  - typescript-eslint 8.74.0 accepts only `typescript` below 6.1.0 as a peer.
  - npm 9 refuses an alias override and a scoped override to a second `typescript` version.
- `@babel/eslint-parser` with `@babel/core` (8.1.5) parses TS and TSX without the `typescript` package. The three rules need no type information.
- The config sets the Babel parser plugins directly. `@babel/preset-typescript` did not enable them for ESLint, and it is not installed.
- `no-implied-eval` checks only references to global `setTimeout`, `setInterval`, `execScript` and `window`. Without declared globals, ESLint does not see them, and the rule finds nothing. The config declares these four. We did not add the `globals` package.
- The fixture `web/scripts/fixtures/eval-fixture.ts` holds `eval`. The config ignores its folder. A Vitest test lints it on purpose and shows that the normal run ignores it.
- The pytest test asks ESLint for the effective rules of a TSX, a TS and an MJS file. Mutated copies of the config show that a removed rule or a weaker severity fails.
- `web/scripts/check-no-eval.mjs` stays unchanged. It is now an interim best-effort check of the built bundle, until the Playwright CSP test (CSP-01).

# Packet 003: the container image and the Compose stack

Packet: `docs/specs/003-local-stack.md`

## Profiles: `prod`, `dev` and `migrate`

- The brief named the production services "default" services, with no profile. Compose always starts a service that has no `profiles` key.
- Then `docker compose --profile dev up` also starts the production proxy and API. The production proxy then fails, because it has no production certificate.
- The production services therefore have the profile `prod`. ARCHITECTURE.md 15.1 names "dev and prod profiles". With no profile, Compose selects no service.
- David can choose the other option: a second Compose file for development. Then `--profile dev` is not the command.

## Required variables

- Compose resolves every `${VAR:?}` in the file for every command, also for services of other profiles. We tested this with Compose v5.8.
- A required production-only variable therefore also stops the dev stack. Only the two database URLs are required variables. A developer has both URLs in `dev.env`.
- `PM_SERVICE_HOST` has an empty default in Compose. A start-up script in the production proxy image refuses an empty or unsafe value.
- `env_file:` is not used. It passes every variable of the file into the container, so the API gets the migration URL (OI-12). Each service lists its variables in `environment:` instead.

## The proxy image

- The brief offered two options: web assets in the Python image, or a separate stage that the proxy image copies from. We chose the separate stage.
- Nginx serves files from its own file system, so no shared volume is necessary. The `app` image stays free of web assets. The production Nginx configuration is part of the immutable release image.
- The development proxy is a second small target, so the Nginx pin is in the `Dockerfile` only. Dependabot `docker` and `docker-compose` make separate PRs. One pin in two files breaks the agreement between them.
- `nginxinc/nginx-unprivileged` runs as UID 101 on unprivileged ports. The official `nginx` image starts its master process as root.
- The image default `nginx.conf` logs `$request`, which holds the query string. The packet replaces `nginx.conf`. The log format uses `$request_uri` up to the first `?`, through a `map`.
- Nginx error lines include the request line with the query string. The `/api/` and `/auth` locations log errors at level `crit` only. The API logs its own failures.
- An `add_header` in a location drops the `add_header` lines of the server block. Each production location therefore includes the security header file.

## Fixed proxy addresses

- Uvicorn `--forwarded-allow-ips` accepts addresses and networks, not host names. The proxy starts after the API, so the API cannot look up the proxy address at start-up.
- The Compose network has a fixed subnet, `172.30.103.0/24` by default. The `prod` proxy is `.10` and the `dev` proxy is `.11`. Both can run at the same time.
- The subnet can overlap a local or VPN network. `PM_COMPOSE_NETWORK_PREFIX` changes it.

## Dex issuer

- The issuer is `https://pm.localhost:8443/dex`. The development proxy routes `/dex/` to Dex.
- Browsers resolve `*.localhost` to the loopback address. The containers reach the same name through a network alias on the development proxy. No hosts file change is necessary for a browser.
- This machine's resolver does not map `pm.localhost`. Command-line tools here need a hosts entry. The README says so.
- The API container does not trust the mkcert root yet. The identity packet mounts it, when the API fetches the discovery document.
- The synthetic users follow the roles in 03-access-control: Service administrator, Contributor and Portfolio viewer, and a Contributor who owns a project. The brief named "project manager" and "member" as examples. 03 has no such roles.
- The bcrypt hashes come from `htpasswd -B -C 10` in a throwaway `httpd:2.4-alpine` container. We removed that image afterwards.

## Development certificate

- `make dev-certs` writes the mkcert certificate into `.dev-certs/`, with mode 700 on the folder.
- The key gets mode 644. The Nginx user (UID 101) reads the bind-mounted file. Inside the container, the mode of the host folder does not apply to a file mount.
- The target does not run `mkcert -install`, because that changes the system trust stores. The README lists it as a one-time step.
- mkcert is not installed on this machine. The manual dev stack check used an `openssl` certificate in its place.

## Pins (DEC-11)

- We read the tags and digests with `docker buildx imagetools inspect`. Each digest is the digest of the multi-platform index.
- Python `3.14.10-slim-trixie`: the `.python-version` release, on Debian 13.
- Node `22.23.5-trixie-slim`: the `web/.nvmrc` release.
- uv `0.13.9`: the release that made `uv.lock`. Only the build stage has it.
- Nginx: `nginxinc/nginx-unprivileged` has no 1.31 or 1.30.7 tag yet. `1.30.6-alpine` is the newest stable image.
- Dex `v2.46.1`: the newest release tag in the Dex repository.

## Dependabot

- The GitHub documentation lists `docker` and `docker-compose` as `package-ecosystem` values. Docker Compose support follows the Docker support.
- The pages that we read do not say how Dependabot updates an image pinned by tag and digest. The first Dependabot PR shows it. If Dependabot updates only the tag, the digest test fails, and the PR needs a manual digest update.
- The allowlist adds exactly `Dockerfile` and `deploy/compose/compose.yaml`. The Nginx and Dex files stay out.

## CI

- The `test` job runs `docker build --tag pm-app:ci .` before `make test`. The container tests then reuse the local BuildKit cache.
- We did not add the GitHub Actions cache for BuildKit. It needs the `docker-container` driver and more actions. The tests build with the default driver, so they do not see that cache.

## Other

- `engines.node` is `^22.18.0`. Babel 8 needed it first. Babel is now gone (refer to "TypeScript 6"), but the floor stays. The local Node is 22.22.1.
- This worktree had no `web/node_modules`. `npm --prefix web ci` installed a separate copy here. David's copy is unchanged.

## TypeScript 6 (David's decision, 2026-12-03)

- David decided to pin TypeScript 6, because TypeScript 7 has compatibility problems. typescript-eslint does not support TypeScript 7.
- `typescript` moves from 7.0.2 to 6.0.3, the newest 6.0 release on npm.
- ESLint now uses the `typescript-eslint` 8.74.0 parser for `.ts` and `.tsx`. Its peer ranges accept `typescript >=4.8.4 <6.1.0` and ESLint 10.
- The pin is exact 6.0.x, not 6.x. TypeScript 6.1 is outside the typescript-eslint peer range. A test refuses any version outside 6.0.x.
- `@babel/eslint-parser` and `@babel/core` are removed. The lock still holds `@babel/code-frame`, `@babel/helper-validator-identifier` and `@babel/runtime` for other packages.
- The config uses `tseslint.parser` only. The typed rule sets (`recommendedTypeChecked`) need `parserOptions.projectService`. They are a follow-up.
- `ecmaFeatures.jsx` is on for both `.ts` and `.tsx`. The parser decides by file extension, so `.ts` files keep the TypeScript type assertion syntax.
- The four declared globals stay. `no-implied-eval` still finds nothing without them.
- `tsconfig.json` needs no change. `tsc --noEmit`, `vite build` and the eval check pass with 6.0.3.
- `engines.node` stays `^22.18.0`. A new test checks Node 22.18.0 and the `.nvmrc` release against every locked `engines.node` range. It uses `semver`, which typescript-eslint installs.
- Dependabot ignores `typescript` major updates for `/web`. Minor and patch updates still arrive. A 6.1 PR fails the pin test until typescript-eslint accepts 6.1.
- This completes the packet 002 follow-up "move ESLint to typescript-eslint". The packet 002 spec stays unchanged, because it is merged history.
- `npm --prefix web install` changed the worktree copy of `node_modules`. David's checkout needs `npm --prefix web ci` after the merge.

## Review round 2 (Codex review of 8879996)

### Upstream names resolved at run time

- Before: `proxy_pass http://api:8000` and the other plain names. Nginx resolves such a name once, at start-up. A recreated backend with a new address then failed until the proxy restarted.
- After: one `upstream` group for each backend, with a `zone` and `server <name>:<port> resolve`. `resolver 127.0.0.11 valid=10s ipv6=off` in `nginx.conf` points at the Docker DNS server.
- The Nginx documentation says that open-source Nginx supports `resolve` since 1.27.3. Before that version, only the commercial subscription had it. The image is 1.30.6.
- `resolve` needs the group in shared memory (`zone`) and a `resolver` in the http or upstream block.
- `valid=10s` overrides the DNS time to live. `ipv6=off`, because the Compose network has IPv4 addresses only.
- The documentation does not say what happens when a name does not resolve at start-up. We tested it:
  - `nginx -t` passes without `--add-host`.
  - A proxy without its backend starts and keeps running. It logs `api could not be resolved`.
- We chose upstream groups, not a variable in `proxy_pass`. A variable changes how Nginx builds the request URI, so every route needs a review. An upstream name keeps every route as it was.
- `proxy_set_header Host $host` was already in the proxy snippet, so the API does not see the group name as the host.
- The proxies keep their fixed addresses. The API trusts the forwarded headers from these addresses only. The backends have no fixed addresses.
- Other places: the health check uses `127.0.0.1`. psycopg resolves the database host for each new connection. Vite and Dex proxy to no other service. The entry point uses no host names.

### Clean environment for docker compose in the tests

- Compose takes a shell variable before a value from `--env-file`. `COMPOSE_PROFILES`, `COMPOSE_FILE` and `COMPOSE_PROJECT_NAME` change the result too.
- The child process now gets only `PATH`, `HOME`, `CI` and the Docker connection settings. An allowlist also drops variables that we do not know about.
- The other Docker commands in the tests read no `PM_*` or `COMPOSE_*` variable, so they keep the normal environment.

## Review round 3 (Codex review of dd2e332)

### Dockerfile frontend

- `# syntax=docker/dockerfile:1` named a moving tag without a digest. Docker updates that tag automatically.
- We kept the directive and pinned `docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183`.
  - 1.29.0 is the newest stable `dockerfile/1.*` tag in the BuildKit repository.
  - Its index digest was the same as the digest of `docker/dockerfile:1` on 2026-12-03.
- We did not remove the directive. The file uses `RUN --mount` and `COPY --chmod`. Without the directive, the result depends on the frontend that the local Docker has built in.
- Dependabot cannot update the directive. The parser and the updater in dependabot-core match `FROM` lines only. A person must update the pin.

### Every pulled image

- The list of external images and remote build inputs:
  - the `# syntax=` frontend, and the `FROM` and `COPY --from` images in the `Dockerfile` (Node, Nginx, Python, uv)
  - the Dex image in the Compose file
  - the PostgreSQL 17 test image and the testcontainers Ryuk image.
- The PostgreSQL test image was `postgres:17`, a moving tag from packet 002. It is now `postgres:17.12@sha256:...`, the release that `postgres:17` named on 2026-12-03.
- Ryuk came from the default of testcontainers, `testcontainers/ryuk:0.8.1`, without a digest. `api/tests/conftest.py` now sets `testcontainers_config.ryuk_image` to the same version with its digest.
- The Docker SDK pulls a `name:tag@sha256:...` reference without a problem. We tested both images.
- Exempt: the images that the tests and Compose build from this `Dockerfile`, for example the stub backends, which run in the `app` image. Nothing pulls them.
- A version tag must now name at least major.minor in all three checks. A digest with a moving tag such as `:1` does not show which release the digest is.

### Security headers on early errors

- The headers were only in the `location` blocks. Nginx makes some errors before it selects a location. These errors used the server scope and got no headers.
- The production server block now includes the header file at server scope too. The locations keep their includes, because an `add_header` in a location drops the inherited ones.
- We tested these requests against the new image, and each response had all four headers:
  - an invalid Host header, a malformed request line, a bad method and two Host headers (400)
  - an oversized header (400), an oversized URI (414) and plain HTTP on the TLS port (400).
- The development server already set its two headers at server scope, and its locations add no headers.
- There is no other server block, so no catch-all server needs the headers.
- Nginx sends no HTTP response after a failed TLS handshake, a client header time-out or an HTTP/2 protocol error. The spec lists these cases as exceptions.

# Packet 004: the SQLAlchemy 2.1 and jsdom 31 lines

David decided to adopt both lines that Dependabot PRs #7 and #8 propose.

## SQLAlchemy 2.1 review

- The docs site URL for "What's New in SQLAlchemy 2.1" redirected to a "not found" page. We read `migration_21.rst` and `changelog_21.rst` from the 2.1.9 source distribution instead. Its SHA-256 matches `uv.lock`.
- greenlet is now only in the `asyncio` extra. The pin keeps the extra, so greenlet 3.5.6 stays in the lock. The lock entry moved from a platform marker on SQLAlchemy to the `asyncio` extra.
- No API that the code uses changed. The spec has the full table.
- `make_url` now unescapes the database part of a URL. The first review said that the check does not change. That was wrong. Refer to "Review round 2".
- The async pool is still `sqlalchemy.pool.impl.AsyncAdaptedQueuePool`. The redaction filter matches the `sqlalchemy` prefix, so it still covers the pool logger.

## Deprecation warnings as errors

- The one-time run of `api/tests` with `SADeprecationWarning`, `SAPendingDeprecationWarning` and `SAWarning` as errors passed: 145 tests, with PostgreSQL 17.
- The permanent filter has the two deprecation classes only. `SAWarning` is not about deprecation. A future `SAWarning` must not block a patch bump without a review.
- The filter is in the root pytest settings, because the repository has one pytest configuration for `tests/` and `api/tests/`. A per-folder filter needs a conftest hook. The tests in `tests/` do not use SQLAlchemy, so the root filter costs nothing.
- A test raises each warning class and expects an error. Without the filter, the test fails.

## Alembic

- Alembic 1.20.1 requires `SQLAlchemy>=2.0` with no upper limit. Its changelog has SQLAlchemy 2.1 fixes since 1.18.0. The upgrade and downgrade test passes on 2.1.9. Alembic stays at 1.20.1.

## jsdom 31 and Node

- jsdom 31 requires Node `^22.22.2 || ^24.15.0 || >=26.0.0`. `engines.node` is now `^22.22.2`.
- `web/.nvmrc` and the `Dockerfile` already use 22.23.5. CI reads `web/.nvmrc`. None of them change.
- The local machine has Node 22.22.1. npm prints `EBADENGINE`, but installs. Vitest also passed locally. We ran Vitest and `vite build` in the pinned `node:22.23.5` image too, on a copy of `web/`, so the result does not depend on the local Node.
- The lock changes are all in the jsdom dependency tree. The CSS packages (`@asamuzakjp/*`, `@csstools/*`, `css-tree`) left with jsdom 31.
- A new test shows that Node 22.18.0 and 22.22.1 fail the engines check, at the root range and at jsdom.

## Line tests

- The SQLAlchemy 2.0 test sets the pin and `uv.lock` to the same 2.0.x version. Only the line check can then fail, so the test proves the line rule and not the lock rule.
- The old drift case `sqlalchemy[asyncio]==2.1.9` became the current pin. It is now `2.2.0`, plus a case without the `asyncio` extra.

## Review round 2 (Codex review of 3d8016d)

### Database names with % escapes

- SQLAlchemy 2.1 decodes `%` escapes in the database name (ticket 11234). A URL that ends in `/pm%2Dapp` selected `pm%2Dapp` on 2.0 and selects `pm-app` on 2.1.
- Both engines get the URL as a string, so the upgrade alone can point the API or Alembic at another database.
- Options:
  - Refuse `%` in the database name. This fails closed and needs no guess about the intended name.
  - Keep the 2.0 meaning: build the URL with `URL.create` and the raw name. This keeps a rare name working, but it hides the change and adds code to two engines.
  - Accept the 2.1 meaning. A URL that worked on 2.0 then selects another database without a warning.
- We chose to refuse. PostgreSQL database names for this service need no `%`. An operator who has one gets a clear start-up error.
- SQLAlchemy decodes the name inside `make_url`, so the parsed URL cannot show the escape. `_raw_database` escapes every `%` as `%25` first. The decoding then gives back the name as written.
- `%25` holds no `/`, `?`, `@` or `:`, so SQLAlchemy splits the URL at the same places. The check does not read escapes in the password.
- The call is in the same `try` block as `make_url`, so a parser error still gives the fixed message without URL text.
- The new tests failed before the fix: 12 of the 20 cases. Two engine tests capture the `dbname` that psycopg gets from each engine, offline. A third test records that the 2.1 dialect gives psycopg `pm-app` for `pm%2Dapp`.

### Line test for SQLAlchemy 2.2

- The `sqlalchemy[asyncio]==2.2.0` case kept the 2.1.9 lock, so the lock mismatch alone made it fail. It now sets the pin and the lock to 2.2.0 and expects exactly the line error.

### README Node release

- "Node 22 LTS" included releases below the jsdom 31 floor. The README now says "Node 22.22.2 or later within Node 22". A test reads the floor from the lock and checks the README sentence.
