# Add the container image and the Compose stack

**Spec file:** `docs/specs/003-local-stack.md`  
**Spec slug:** local-stack  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-03

## Problem statement
- Problem: packet 002 added the API and the web skeleton. They run only as local processes. There is no container image, no Compose stack, no proxy and no development identity provider.
- Goal: a developer starts the application from a clean checkout with one documented command. The image that the stack runs is the image that later runs in test and production.
- Affected area:
  - new `Dockerfile` and `.dockerignore` at the repository root
  - new `deploy/` folder: `deploy/compose/compose.yaml`, `deploy/nginx/`, `deploy/dex/` and `deploy/app/entrypoint.sh`
  - `Makefile` (a new `dev-certs` target), `.gitignore`, `.github/dependabot.yml`, `.github/workflows/ci.yml`
  - the Dependabot allowlist in `.github/workflows/auto-manage-dependabot-prs.yml` and `.github/scripts/validate_pr.py`
  - `web/package.json`, `web/package-lock.json` and `web/eslint.config.js` (`engines.node`, the TypeScript 6 pin and the ESLint parser)
  - `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md` and `log/changelog-2026-12-03.md`.
- Expected outcome:
  - `docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build` starts Dex, the API with hot reload, the Vite development server and the development proxy.
  - The browser uses one local HTTPS origin, `https://pm.localhost:8443`.
  - The production profile starts the proxy and the API from the same image. Migrations run only as a one-off step.
  - This is the "local stack" part of Increment 1 (06-delivery-and-acceptance section 2.3, row 1).

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-31.5 | C | docs/requirements/07-decision-register.md | Part: no database service in any Compose profile. The API and the migration step connect to the existing PostgreSQL 17 instance with TLS |
| DEC-28.6 | C | docs/requirements/07-decision-register.md | Part: one `api` replica in Compose |
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: pins the base images, Dex and Nginx by version tag and digest. "Pinned versions" lists each pin with its reason |
| OI-12 | O | docs/requirements/07-decision-register.md | Part: the `api` service never receives the migration URL. Only the `migrate` service receives it |
| OI-14 | O | docs/requirements/07-decision-register.md | Part: the personal development-only credentials stay in a file outside the repository |
| DEV-02 | P | docs/requirements/06-delivery-and-acceptance.md | Part: a clean checkout starts the application and Dex through documented Compose configuration. No fixtures |
| LOCAL-01 | P | ARCHITECTURE.md section 12.8 | Part: a pinned Dex container in the `dev` profile only, with synthetic users, stable subjects and one documented issuer. No sign-in flow and no production start-up checks yet |
| LOCAL-02 | P | ARCHITECTURE.md section 12.8 | Part: the stack part. The sign-in as each synthetic role needs the identity packet |
| CSP-01 | P | ARCHITECTURE.md section 9.4 | Part: the production proxy sets the proposed header and the other headers. The Playwright check of the policy is a follow-up |
| AT-40 | P | docs/requirements/06-delivery-and-acceptance.md | Part: the README tells a newcomer how to start the local stack |
| ARCHITECTURE.md 4.1, 12.1, 12.3, 12.7, 13, 15.1 | P | docs/ARCHITECTURE.md | These parts:<br>- the proxy routes and `--forwarded-allow-ips`<br>- the container table rows `proxy`, `api` and `dex`<br>- non-root containers and restart policies<br>- configuration from the environment<br>- migrations as a one-off step<br>- access logs without the query string<br>- the `deploy/` layout |

## Scope
In scope:
- A multi-stage `Dockerfile`. The default target `app` is the application image. Other targets build the production proxy image, the development proxy image and the Vite development image.
- An entry point script with the commands `api`, `api-dev` and `migrate`.
- `deploy/compose/compose.yaml` with the profiles `prod`, `dev` and `migrate`.
- Nginx configuration for production and for development, in `deploy/nginx/`.
- Dex configuration for development, in `deploy/dex/`.
- A `make dev-certs` target that writes a mkcert certificate into the git-ignored folder `.dev-certs/`.
- Dependabot `docker` and `docker-compose` updates. The Dependabot allowlist adds `Dockerfile` and `deploy/compose/compose.yaml`.
- CI builds the image in the `test` job.
- `engines.node` in `web/package.json` changes to `^22.18.0`.
- TypeScript moves from 7.0.2 to the newest 6.0 release (David's decision, 2026-12-03). Dependabot ignores TypeScript major updates.
- ESLint parses TS and TSX with the `typescript-eslint` parser. The Babel parser packages go.
- Tests, documentation, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- The sign-in flow: Authlib, `/auth/login`, `/auth/callback`, sessions and a user model. The next packet adds them. The API answers 404 on `/auth` for now.
- The production start-up checks of LOCAL-01 (development identity mode, development issuers and secrets). They need the identity settings of the next packet.
- The `worker` and `export-worker` services and Procrastinate. They need the job queue (ADR-0008, still Proposed).
- A database container, and connections to a real database in tests.
- An image registry push, Trivy and Playwright.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists the document changes that this packet makes necessary.
- GitHub ruleset and repository settings.
- The typed rule sets of typescript-eslint, for example `recommendedTypeChecked`. This packet changes only the parser.

## Assumptions
- Compose always starts a service that has no `profiles` key. The production services therefore get the profile `prod`. Without it, `--profile dev up` also starts the production proxy and API. ARCHITECTURE.md section 15.1 names "dev and prod profiles". The packet brief called the production services "default" services.
- Compose resolves every `${VAR:?}` in the file for every command, also for services of other profiles. Only the two database URLs are therefore required variables. Production-only values use other checks (refer to "Inputs / outputs").
- Uvicorn `--forwarded-allow-ips` accepts addresses and networks, not host names. The proxy therefore gets a fixed address on the Compose network.
- `*.localhost` names resolve to the loopback address in current browsers and in curl. Vite accepts `*.localhost` host names by default.
- The roles in 03-access-control are Service administrator, Contributor and Portfolio viewer. Project owner is a relationship, not a role. The synthetic users follow these names. This packet assigns no role. The identity packet maps the users to roles.
- GitHub-hosted Ubuntu runners have Docker with Compose v2 and `openssl`.

## Proposed behavior / API
### Public interface
- `Dockerfile` targets:
  - `app` (default, last stage): Python 3.14.10 slim, the locked runtime dependencies from `uv sync --locked --no-dev`, the `pm` package and the entry point. No uv, no build tools, no web assets, no tests and no `.env` files.
  - `proxy`: the pinned Nginx image with the production configuration and the built web bundle.
  - `proxy-dev`: the pinned Nginx image with the development configuration.
  - `web-dev`: Node 22 with the locked web dependencies, for the Vite development server.
- Entry point `pm-entrypoint` (from `deploy/app/entrypoint.sh`) in the `app` image:
  - `api`: Uvicorn with the factory `pm.main:create_app`, port 8000, 1 worker, `--proxy-headers`, `--forwarded-allow-ips "$PM_FORWARDED_ALLOW_IPS"` and no Uvicorn access log.
  - `api-dev`: the same server with `--reload` on `/app/api/src`. Only `PM_ENVIRONMENT=development` accepts it.
  - `migrate`: `alembic -c /app/api/alembic.ini upgrade head`. Alembic reads `PM_MIGRATION_DATABASE_URL` (packet 002).
  - The structure accepts a later `worker` command as one more `case` branch.
- Compose profiles and services:

| Profile | Services | Use |
|---|---|---|
| `prod` | `proxy`, `api` | Production-like stack |
| `dev` | `dex`, `api-dev`, `web-dev`, `proxy-dev` | Development stack |
| `migrate` | `migrate` | One-off migration step. `docker compose run --rm migrate` selects it |

- Make target: `make dev-certs` writes `.dev-certs/cert.pem` and `.dev-certs/key.pem` for `pm.localhost` with mkcert.
- Local origin: `https://pm.localhost:8443`. Dex issuer: `https://pm.localhost:8443/dex`.

### Inputs / outputs
- Compose variables (from the file that `--env-file` names, or from the shell):

| Variable | Required | Use |
|---|---|---|
| `PM_DATABASE_URL` | Yes | Runtime role. `api` and `api-dev` only |
| `PM_MIGRATION_DATABASE_URL` | Yes | Migration role. `migrate` only |
| `PM_SERVICE_HOST` | `prod` only | Service host name for the production proxy and the CSP `connect-src` |
| `PM_TLS_CERT_DIR` | No, default `/etc/pm-app/tls` | Host folder with `cert.pem` and `key.pem` for the production proxy |
| `PM_IMAGE_TAG` | No, default `local` | Tag of the images that Compose builds |
| `PM_COMPOSE_NETWORK_PREFIX` | No, default `172.30.103` | First three octets of the Compose network. Change it if the network overlaps a local network |

- Fixed addresses: the `prod` proxy is `<prefix>.10`. The `dev` proxy is `<prefix>.11`. The API trusts the forwarded headers from this one address only.
- Errors:
  - A missing database URL stops every Compose command with "required variable PM_DATABASE_URL is missing a value", followed by a pointer to the env file. There is no default credential.
  - The production proxy refuses to start without a valid `PM_SERVICE_HOST`.
  - A missing certificate file stops `up`. Compose does not create the host path.
  - The entry point stops with exit status 64 and a message for these cases:
    - an unknown or missing command
    - extra arguments
    - `PM_FORWARDED_ALLOW_IPS` that is not set or that contains `*`
    - `PM_MIGRATION_DATABASE_URL` in the environment of `api` or `api-dev`
    - `api-dev` without `PM_ENVIRONMENT=development`.
- Image `HEALTHCHECK`: `GET http://127.0.0.1:8000/healthz` from Python. The `migrate` service turns it off.
- Production proxy (`deploy/nginx/templates/pm.conf.template`):
  - TLS 1.2 and 1.3 on container port 8443. Compose publishes it on host port 443.
  - `/` serves the SPA. An unknown path gets `index.html`. `index.html` gets `Cache-Control: no-store`. `/assets/` files get `Cache-Control: public, max-age=31536000, immutable`.
  - `/api/v1`, `/api/v1/live` (with the WebSocket upgrade) and `/auth` go to `api:8000`.
  - Every HTTP response gets the CSP-01 proposed header from ARCHITECTURE.md 9.4, with `wss://$PM_SERVICE_HOST` in `connect-src`. Every HTTP response also gets `Strict-Transport-Security: max-age=31536000`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: same-origin`.
  - This includes the errors that Nginx makes before it selects a location, for example 400 for a malformed request line or Host header, and 414. The server block includes the headers for these responses.
  - Exceptions: Nginx sends no HTTP response, so no headers, in these cases:
    - a failed TLS handshake
    - a connection that Nginx closes without a response, for example after a client header time-out (408)
    - an HTTP/2 protocol error, which ends the stream or the connection.
  - The proxy sets `X-Forwarded-For` to the client address and `X-Forwarded-Proto` to `https`. It replaces a client value. It does not append to it.
- Upstream names (both proxies):
  - Each backend is an `upstream` group with a shared-memory `zone` and one `server <name>:<port> resolve` line.
  - `resolver 127.0.0.11 valid=10s ipv6=off` in `nginx.conf` points at the embedded DNS server of Docker.
  - Nginx resolves the names again at run time, at least every 10 seconds. A recreated backend with a new address gets requests without a proxy restart.
- Development proxy (`deploy/nginx/dev.conf`):
  - `pm.localhost` on port 8443, published on `127.0.0.1:8443` only.
  - `/` goes to `web-dev:5173` with the WebSocket upgrade, for Vite HMR. `/api/v1`, `/api/v1/live` and `/auth` go to `api-dev:8000`, as in production. `/dex/` goes to `dex:5556`.
  - No CSP header. Vite injects an inline script in development. `nosniff` and `Referrer-Policy` stay.
- Logs: the access log of both proxies records the method, the path without the query string, the status, the size and the time. The API runs without the Uvicorn access log. The `/api/` and `/auth` locations log Nginx errors at level `crit` only, because Nginx error lines hold the full request line.
- Dex (`deploy/dex/config.dev.yaml`): in-memory storage, the password database, no approval screen, one static client `pm-app-dev` with the redirect URI `https://pm.localhost:8443/auth/callback`, and four static users:

| User | Email | Intended role | Password |
|---|---|---|---|
| `admin` | `admin@example.invalid` | Service administrator | `dev-only-admin-password` |
| `owner` | `owner@example.invalid` | Contributor who owns a project | `dev-only-owner-password` |
| `contributor` | `contributor@example.invalid` | Contributor | `dev-only-contributor-password` |
| `viewer` | `viewer@example.invalid` | Portfolio viewer | `dev-only-viewer-password` |

- The client secret is `dev-only-client-secret`. The passwords and the client secret are development-only values. The file and the README mark them as such.

### Examples
```bash
make dev-certs
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev down
```

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| Python base image | `python:3.14.10-slim-trixie@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604` | Same patch release as `.python-version`. Slim Debian 13 (trixie), the current Debian stable |
| Node base image | `node:22.23.5-trixie-slim@sha256:f0960f8dc047f358e3fb428f36ccba21732194fa5f0cac849f401e63e62fb9e6` | Same release as `web/.nvmrc`. Build stage and Vite development image only |
| uv | `ghcr.io/astral-sh/uv:0.13.9@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d` | The uv release that made `uv.lock`. Build stage only |
| Nginx | `nginxinc/nginx-unprivileged:1.30.6-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03` | Newest image of the 1.30 stable line. Runs as UID 101 on unprivileged ports |
| Dex | `ghcr.io/dexidp/dex:v2.46.1@sha256:65b72ca0f4b0bf6d4ada84ec21da8851782563404ac7b8f926923d27ceced9ab` | Newest Dex release. Runs as UID 1001 |
| Dockerfile frontend (`# syntax=`) | `docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183` | Newest stable frontend. The same digest as `docker/dockerfile:1` on 2026-12-03. The build does not depend on the frontend that the local Docker has built in. Dependabot cannot update this line |
| PostgreSQL test image | `postgres:17.12@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9` (was `postgres:17`) | The release that `postgres:17` named on 2026-12-03. Tests only (DEC-31.5) |
| testcontainers Ryuk | `testcontainers/ryuk:0.8.1@sha256:bf3f74a47dee0acda89aba4b2fc9c7fdcf994a084db02a2d06566f07baae022e` | The version that testcontainers names. Tests only. It removes the test containers |
| TypeScript | 6.0.3 (was 7.0.2) | David's decision: TypeScript 7 compatibility. typescript-eslint does not support TypeScript 7. 6.0.3 is the newest 6.0 release |
| typescript-eslint | 8.74.0 (replaces `@babel/eslint-parser` 8.1.5 and `@babel/core` 8.1.5) | Newest release. Its peer ranges accept TypeScript `>=4.8.4 <6.1.0` and ESLint 10 |

Each digest is the digest of the multi-platform image index. The images that Compose builds use the tag `${PM_IMAGE_TAG:-local}`, never `latest`.

## Acceptance criteria
- AC1: `docker build .` builds the `app` target from pinned base images. The final stage has the locked runtime dependencies (`uv sync --locked --no-dev`) and no uv binary. It runs as UID and GID 10001. It holds no `.env` file, no test folder, no `web/` folder and no `node_modules`. `.dockerignore` admits listed paths only.
- AC2: The entry point runs `api` as Uvicorn with 1 worker, `--proxy-headers` and `--forwarded-allow-ips` from `PM_FORWARDED_ALLOW_IPS`. It runs `migrate` as `alembic upgrade head`. It refuses the cases in "Inputs / outputs" with exit status 64 and a clear message.
- AC3: The image `HEALTHCHECK` calls `/healthz`. With no reachable database, the running `api` container reports healthy, `/healthz` returns 200, and `/readyz` returns 503 with exactly `{"status": "unavailable"}`.
- AC4: `docker compose config` gives exactly these services: `prod` gives `proxy` and `api`. `dev` gives `dex`, `api-dev`, `web-dev` and `proxy-dev`. `migrate` gives `migrate`. No profile gives no service.
- AC5: No profile has a database image, a database service or a published database port. Dex is only in `dev`. The `prod` profile does not refer to Dex or to its configuration.
- AC6: Every pulled image is pinned by version tag and digest. This includes the Dockerfile `FROM` and `COPY --from` images, the `# syntax=` frontend, the Compose images and the images that the tests pull. Every built image has a tag that is not `latest`. The Python and Node tags agree with `.python-version` and `web/.nvmrc`.
- AC7: `api` and `api-dev` get `PM_DATABASE_URL` and never `PM_MIGRATION_DATABASE_URL`. Only `migrate` gets the migration URL, and it does not get the runtime URL. `api` has one replica and no published port. Each API service trusts the forwarded headers from its proxy address only.
- AC8: Every service sets a restart policy (`unless-stopped`, and `no` for `migrate`) and a non-root user. A missing database URL stops `docker compose config` with a message that names the variable.
- AC9: The production Nginx configuration passes `nginx -t` in the pinned image. Through the proxy, `/` returns `index.html` with the CSP-01 proposed header, HSTS, `nosniff`, `Referrer-Policy: same-origin` and `Cache-Control: no-store`. A hashed asset returns `immutable`. `/api/v1/...` and `/auth/...` reach the API. The access log has no query string.
- AC10: The development Nginx configuration passes `nginx -t`. It serves `pm.localhost` on port 8443 and routes `/` (with the upgrade), `/api/v1`, `/api/v1/live`, `/auth` and `/dex/` to the services in "Inputs / outputs". `make dev-certs` writes the certificate into `.dev-certs/`, which git ignores. The repository holds no private key or certificate.
- AC11: The pinned Dex image starts with `deploy/dex/config.dev.yaml`. Its discovery document has the issuer `https://pm.localhost:8443/dex`, the value in the README. Each synthetic user signs in with the README password and gets a code for the static client. The users have `@example.invalid` emails only.
- AC12: Dependabot watches `docker` in `/` and `docker-compose` in `/deploy/compose`. The Dependabot filter in the workflow and in `validate_pr.py` allows exactly the packet 002 files plus `Dockerfile` and `deploy/compose/compose.yaml`. Mutation tests catch an extra allowed path and a wider pattern.
- AC13: CI builds the image in the `test` job before `make test`. The job name stays `test`, and the `pull_request` types stay `[opened, edited, synchronize, reopened]`.
- AC14: `web/package.json` has `engines.node` `^22.18.0`, and `web/package-lock.json` agrees.
- AC15: `README.md` names the prerequisites, the credentials file, the certificate step and the start command. It also names the local origin, the Dex issuer, the synthetic users and their development-only passwords, the migration command and the stop command. `CLAUDE.md` and `AGENTS.md` no longer describe the Dockerfile as future work. `CHANGELOG.md` and the log record the packet.
- AC16: The Docker tests skip with a clear reason when Docker is missing and `CI` is not set. They fail when `CI` is set. Every container, network and image tag that a test starts has a unique name, and the test removes it.
- AC17: `web/package.json` pins `typescript` to an exact 6.0.x release, and `web/package-lock.json` agrees. A test fails when the pin allows a 7.x version. Dependabot ignores `typescript` major updates for `/web` and keeps minor and patch updates. `tsc --noEmit` and `vite build` pass.
- AC18: ESLint parses `.ts` and `.tsx` files with the `typescript-eslint` parser. `no-eval`, `no-implied-eval` and `no-new-func` stay errors for TSX, TS and MJS files. `@babel/eslint-parser` and `@babel/core` are not in `web/package.json`. `engines.node` agrees with every locked package.
- AC19: Every `proxy_pass` in both Nginx configurations targets an `upstream` group. Every `server` line in these groups has `resolve`, and `nginx.conf` sets the Docker `resolver`. When a backend container is replaced by a container with another address, the running proxy sends the next requests to the new container.
- AC20: Each Nginx server block sets the security headers at server scope, and every `add_header` uses `always`. Nginx can refuse a request before it selects a location, for example for a malformed request line or Host header. That response gets the CSP-01 header, HSTS, `nosniff` and `Referrer-Policy`.

## Security considerations
- Auth/authz impact: none in the application. Dex is a development-only identity provider in the `dev` profile. Its passwords and client secret are public development values. The production profile has no Dex. The production start-up checks of LOCAL-01 arrive with the identity packet.
- Input handling or injection risk:
  - The production proxy accepts only a host name of lowercase letters, digits, dots and hyphens in `PM_SERVICE_HOST`. The value goes into the CSP header.
  - The entry point passes no user input to a shell. It refuses unknown commands and extra arguments.
- Secrets or credential handling:
  - The image holds no secrets and no `.env` files. `.dockerignore` admits listed paths only.
  - Compose reads the database URLs from a file outside the repository. A missing URL stops Compose. There is no default credential.
  - The `api` service never receives the migration URL. The entry point refuses to start the API when the migration URL is in its environment (OI-12).
  - The development certificate and key go to `.dev-certs/`, which git ignores. The folder has mode 700. The key has mode 644, so the Nginx user (UID 101) can read the bind-mounted file.
- Data exposure or privacy impact:
  - The proxy access log has no query string (ARCHITECTURE.md section 13). The API runs without the Uvicorn access log.
  - The `/api/` and `/auth` locations log Nginx errors at level `crit` only, because Nginx error lines include the request line with the query string.
  - The synthetic users have `@example.invalid` emails and synthetic names.
- File system access impact: the application code in the image belongs to root and is read-only for the application user. `api-dev` mounts `api/src` read-only. `web-dev` mounts `web/src` and `web/index.html` read-only.
- Network or external service impact:
  - The production proxy publishes port 443. The development proxy publishes `127.0.0.1:8443` only. The API, Dex and Vite publish no port.
  - The API trusts `X-Forwarded-For` and `X-Forwarded-Proto` from the proxy address only. The proxy replaces a client `X-Forwarded-For` value.
  - The production proxy sets the CSP-01 header, HSTS, `nosniff` and `Referrer-Policy: same-origin`.
- Dependency or supply-chain impact: new base images (Python, Node, uv, Nginx), the Dockerfile frontend and Dex, pinned by tag and digest. Dependabot watches the Dockerfile and the Compose file. CI builds the image on every PR.
- Security notes for reviewers/testers:
  - Check that `api` and `api-dev` have no migration URL.
  - Check that the `prod` profile has no Dex.
  - Check the CSP header against ARCHITECTURE.md 9.4.
  - Check that the access log format holds no `$request`, `$request_uri`, `$args` or `$query_string`.

## Edge cases
- No profile: Compose selects no service.
- Both `prod` and `dev` profiles: the two proxies use different addresses and different host ports.
- `PM_DATABASE_URL` or `PM_MIGRATION_DATABASE_URL` missing or empty.
- `PM_SERVICE_HOST` empty, with upper case letters, with a newline, with a semicolon or with a leading dot.
- `.dev-certs/` missing when the `dev` profile starts.
- `PM_FORWARDED_ALLOW_IPS` empty or `*`.
- The entry point with no command, an unknown command, extra arguments or a command in upper case.
- A request to `/api/v1foo` or `/authx`. These paths do not go to the API.
- A query string on `/auth/callback`. The access log does not record it.
- A wrong Dex password. Dex gives no code.

## Test guidance
- AC1 -> `tests/test_container_image.py` (`test_image_user_is_not_root`, `test_image_contents`), `tests/test_dockerfile.py`
- AC2 -> `tests/test_entrypoint.py`
- AC3 -> `tests/test_container_image.py` (`test_api_health_without_database`, `test_image_healthcheck_reports_healthy`)
- AC4 -> `tests/test_compose_config.py::test_services_per_profile`
- AC5 -> `tests/test_compose_config.py` (`test_no_database_anywhere`, `test_dex_only_in_dev`)
- AC6 -> `tests/test_compose_config.py::test_images_pinned`, `tests/test_dockerfile.py` (also the `# syntax=` directive and the test images)
- AC7 -> `tests/test_compose_config.py` (`test_api_environment`, `test_forwarded_ips_match_proxy`)
- AC8 -> `tests/test_compose_config.py` (`test_restart_and_user`, `test_missing_url_fails`)
- AC9 -> `tests/test_nginx_config.py`, `tests/test_proxy_image.py`
- AC10 -> `tests/test_nginx_config.py`, `tests/test_proxy_image.py`, `tests/test_repo_config.py::test_makefile_targets`, `tests/test_web_config.py::test_no_key_or_certificate_tracked`
- AC11 -> `tests/test_dex_config.py`
- AC12 -> `tests/test_dependabot_filter.py`, `tests/test_repo_config.py::test_dependabot_config`, `tests/test_validate_pr.py::test_dependabot_allowed_root_files_are_exact`
- AC13 -> `tests/test_repo_config.py::test_ci_workflow_shape`
- AC14 -> `tests/test_web_config.py`
- AC15 -> `tests/test_workflow_docs.py`
- AC16 -> `tests/test_container_support.py`
- AC17 -> `tests/test_web_config.py` (`test_web_dependencies_are_exact_and_agreed`, `test_typescript_pin_excludes_version_7`, `test_engines_node_agrees_with_lock`), `tests/test_repo_config.py::test_dependabot_config`, the `make lint` and `make test` runs
- AC18 -> `tests/test_web_config.py` (`test_eslint_rules_are_errors`, `test_eslint_uses_typescript_eslint_parser`, `test_adversarial_eslint_rule_mutation_detected`), `web/scripts/eslint-config.test.mjs`
- AC19 -> `tests/test_nginx_config.py` (`test_proxy_pass_targets_resolving_upstreams`, `test_adversarial_static_upstream_detected`), `tests/test_proxy_image.py::test_adversarial_replaced_upstream_reached`
- AC20 -> `tests/test_nginx_config.py` (`test_server_scope_headers`, `test_adversarial_server_scope_headers_removed`), `tests/test_proxy_image.py::test_adversarial_early_error_has_headers`

## Follow-ups
- Add the `worker` and `export-worker` services and the `worker` entry point command with the job queue packet (ADR-0008).
- The identity packet:
  - Authlib, `/auth/login`, `/auth/callback`, sessions and the user model
  - the LOCAL-01 production start-up checks
  - mount the mkcert root certificate into `api-dev`, so the API can fetch the Dex discovery document over `https://pm.localhost:8443`
  - map the synthetic Dex users to roles.
- Image registry push and Trivy scan (ARCHITECTURE.md 15.2, step 4).
- Playwright tests against the Compose stack with CSP enforced (CSP-01, ARCHITECTURE.md 15.2, step 5).
- The CSP header on API responses (ARCHITECTURE.md 9.4 says that the API also sets it).
- Run the API with a read-only root file system, and drop Linux capabilities in Compose.
- Enable the typed rule sets of typescript-eslint, for example `recommendedTypeChecked`. They need `parserOptions.projectService`.
- Move to TypeScript 7 only after typescript-eslint supports it, and with a new decision.
These document changes need a separate packet, because this packet must not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- ARCHITECTURE.md 12.8 and 15.1: record the profile names `prod`, `dev` and `migrate`, the local origin `https://pm.localhost:8443` and the Dex issuer `https://pm.localhost:8443/dex`.
- ARCHITECTURE.md 12.3: record the Compose variables in "Inputs / outputs".
- ARCHITECTURE.md 3.4: record the Nginx image `nginxinc/nginx-unprivileged` and the Dex version.
- ARCHITECTURE.md 12.1: record that the proxy and the Vite development server are images built from the one `Dockerfile`.
- ARCHITECTURE.md 12.8 says that `--profile dev up` also starts the worker and the export worker. This packet has no workers yet.

## Decision log
- 2026-12-03 (David's decision): pin TypeScript 6, because TypeScript 7 has compatibility problems. ESLint now uses the `typescript-eslint` parser. This completes the packet 002 follow-up "move ESLint to typescript-eslint when it supports TypeScript 7, or when the project moves TypeScript back to 6.x". ARCHITECTURE.md 3.3 names no TypeScript version, so it needs no change.
- 2026-12-03: production services use the profile `prod`, because Compose always starts services without a profile.
- 2026-12-03: the proxy image is a `Dockerfile` target that copies the web bundle from the build stage. The `app` image holds no web assets.
- 2026-12-03: the Dex issuer goes through the development proxy at `https://pm.localhost:8443/dex`. The browser and the containers reach one host name, and no hosts file change is necessary.
- 2026-12-03: the proxies have fixed addresses, because Uvicorn trusts addresses and networks only, not host names. The backends have no fixed addresses.
- 2026-12-03 (review round 3): the `# syntax=` directive pins `docker/dockerfile:1.29.0` by digest. We kept the directive, because `RUN --mount` and `COPY --chmod` need a recent frontend. Dependabot does not update it.
- 2026-12-03 (review round 3): the PostgreSQL and Ryuk test images are pinned by tag and digest too. The rule covers every image that the repository pulls.
- 2026-12-03 (review round 3): the production server block includes the security headers at server scope. Errors before the location selection then also get them.
- 2026-12-03 (review round 2): Nginx resolves the backend names at run time through the Docker DNS server. Before this change, Nginx resolved them once at start-up. A recreated backend with a new address then failed until the proxy restarted.
