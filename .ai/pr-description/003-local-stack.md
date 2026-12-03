## Summary
- Adds one multi-stage `Dockerfile`. The default target `app` is the application image:
  - Python 3.14.10 slim with the locked runtime dependencies
  - a non-root user (UID 10001) and a `/healthz` health check
  - the entry point commands `api`, `api-dev` and `migrate`.
- Adds `deploy/compose/compose.yaml` with three profiles. `prod` has `proxy` and `api`. `dev` has `dex`, `api-dev`, `web-dev` and `proxy-dev`. `migrate` has the one-off `migrate` service. No profile has a database service (DEC-31.5).
- Adds Nginx for production (TLS, the SPA, `/api/v1`, `/api/v1/live`, `/auth`, the CSP-01 header and the other headers) and for development (`https://pm.localhost:8443`).
- Adds Dex as the development-only identity provider, with the issuer `https://pm.localhost:8443/dex` and four synthetic users.
- Adds `make dev-certs`, Dependabot `docker` and `docker-compose`, and the image build in CI. The Dependabot allowlist adds exactly `Dockerfile` and `deploy/compose/compose.yaml`.
- Raises `engines.node` to `^22.18.0`.
- Both proxies resolve the backend names at run time through the Docker DNS server. A recreated backend with a new address works without a proxy restart (review round 2).
- Pins the Dockerfile frontend (`# syntax=docker/dockerfile:1.29.0@sha256:...`) and the PostgreSQL and Ryuk test images by tag and digest. The production proxy sets the security headers at server scope too, so early errors carry them (review round 3).
- Pins TypeScript to 6.0.3 instead of 7.0.2 (David's decision: TypeScript 7 compatibility). ESLint parses TS and TSX with `typescript-eslint` 8.74.0. The Babel parser packages are gone. Dependabot ignores TypeScript major updates.

## Spec
- Spec: `docs/specs/003-local-stack.md`
- Test plan: `docs/test-plans/003-local-stack.md`
- PR draft path: `.ai/pr-description/003-local-stack.md`
- Requirements covered:
  - DEC-31.5 (C, part), DEC-28.6 (C, part), DEC-11 (C, version pins)
  - OI-12 (O, part), OI-14 (O, part)
  - DEV-02 (P, part), LOCAL-01 (P, part), LOCAL-02 (P, part), CSP-01 (P, part)
  - supports AT-40 (P) in part.

## Acceptance Criteria
- [x] AC1: `docker build .` builds the `app` image from pinned base images, with the locked runtime dependencies and no uv. It runs as UID 10001 and holds no `.env`, tests, `web/` or `node_modules`. `.dockerignore` is an allowlist.
- [x] AC2: The entry point runs `api` with 1 worker, `--proxy-headers` and the proxy address only, and `migrate` as `alembic upgrade head`. It refuses unknown commands and unsafe settings with exit status 64.
- [x] AC3: The image health check calls `/healthz`. Without a database, the container is healthy, `/healthz` returns 200 and `/readyz` returns 503 with the fixed body.
- [x] AC4: Each profile has exactly its services. No profile selects no service.
- [x] AC5: No profile has a database image, service or port. Dex is only in `dev`, and `prod` does not refer to it.
- [x] AC6: Every pulled image and every external `FROM` is pinned by tag and digest. Built images never use `latest`. The Python and Node tags agree with the repository pins.
- [x] AC7: Only `migrate` gets the migration URL. `api` has one replica and no published port. Each API trusts its proxy address only.
- [x] AC8: Every service has a restart policy and a fixed non-root user. A missing database URL stops Compose with a message that names it.
- [x] AC9: The production configuration passes `nginx -t`. Through the proxy, the tests check the CSP-01 header, HSTS, `nosniff` and `Referrer-Policy`. They also check the cache rules, the API routes and the access log without the query string.
- [x] AC10: The development configuration passes `nginx -t` and routes `/`, the API paths and `/dex/`. `make dev-certs` writes into the git-ignored `.dev-certs/`. No key or certificate is tracked.
- [x] AC11: The pinned Dex image with the repository config has the documented issuer. Each synthetic user signs in with the README password.
- [x] AC12: Dependabot watches `docker` in `/` and `docker-compose` in `/deploy/compose`. The allowlist is exact in the workflow and in `validate_pr.py`. Mutation tests catch a wider allowlist.
- [x] AC13: CI builds the image before `make test`. The job name and the `pull_request` types do not change.
- [x] AC14: `engines.node` is `^22.18.0` in `web/package.json` and in `web/package-lock.json`.
- [x] AC15: `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md` and the log are updated.
- [x] AC16: The container tests skip outside CI and fail in CI without Docker. Every test resource has a unique name and the tests remove it.
- [x] AC17: `typescript` is an exact 6.0.x pin in `package.json` and the lock file. A test refuses a 7.x version. Dependabot ignores TypeScript major updates. `tsc --noEmit` and `vite build` pass.
- [x] AC18: ESLint parses TS and TSX with the `typescript-eslint` parser. The three rules stay errors. The Babel packages are gone, and `engines.node` agrees with every locked package.
- [x] AC19: Every `proxy_pass` targets an upstream group whose servers use `resolve`, with the Docker `resolver`. A replaced backend at a new address gets the next requests.
- [x] AC20: Each server block sets the security headers at server scope, and every `add_header` uses `always`. Errors before the location selection carry the headers.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [x] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `deploy/compose/compose.yaml`: the `environment` of `api`, `api-dev` and `migrate`, the `prod` profile without Dex, and the published ports.
  - `deploy/app/entrypoint.sh`: the refusal of the migration URL and of `*` in `PM_FORWARDED_ALLOW_IPS`.
  - `deploy/nginx/`: the CSP header, the `add_header` includes in each location, the log format and `X-Forwarded-For`.
  - `deploy/nginx/05-pm-check-service-host.sh`: the host name check before the value goes into the CSP header.
  - `deploy/dex/config.dev.yaml`: development-only values, `.invalid` emails.
  - `.dockerignore` and the Dependabot allowlist.
  - The `# syntax=` line of the `Dockerfile` and the image pins in `api/tests/conftest.py`.
  - The server-scope include in `deploy/nginx/templates/pm.conf.template`.
  - `deploy/nginx/nginx.conf` (`resolver`) and the `upstream` groups in both proxy configurations.
  - `web/eslint.config.js`, `web/package.json` and the `typescript` ignore rule in `.github/dependabot.yml`.

## Validation
- [x] `make lint`:
  - ruff check "All checks passed!", ruff format "84 files already formatted".
  - mypy "Success: no issues found in 19 source files".
  - `tsc --noEmit` and ESLint pass.
- [x] `make test`:
  - pytest: 639 passed, 0 skipped. That is 494 in `tests/` and 145 in `api/tests/`.
  - The 83 Compose, image, proxy and Dex tests ran on local Docker 29.10 with Compose v5.8. They did not skip.
  - Vitest: 3 files, 36 tests passed. The build passed. The check printed "No eval or Function constructor in dist."
- [x] `make security`: Bandit reports no issues. pip-audit reports "No known vulnerabilities found". `npm audit --omit=dev --audit-level=high` reports 0 vulnerabilities.
- [x] `npm --prefix web audit` with the dev dependencies (TypeScript 6.0.3, typescript-eslint 8.74.0): 0 vulnerabilities.
- [x] TypeScript 6.0.3: `tsc --noEmit`, ESLint, Vitest (36 tests) and `vite build` pass without a `tsconfig.json` change.
- [x] `make precommit`: the `ruff` and `ruff-format` hooks pass.
- [x] Docker rule with a missing Docker socket (`DOCKER_HOST=unix:///nonexistent/d.sock`):
  - Without `CI`: 35 container tests skip with "Docker is not available, so the image, proxy and Dex container tests are skipped."
  - With `CI=true`: the tests fail with "Docker is not available, but CI is set."
- [x] `docker compose config` validates for the profiles `prod`, `dev` and `migrate`, and for no profile.
- [x] Manual start of the `dev` stack with `--profile dev up --build --wait`, under a separate project name and network prefix:
  - All four services started. `api-dev` reported healthy.
  - Through `https://pm.localhost:8443`: `/` and `/src/main.tsx` came from Vite, and the Vite HMR WebSocket upgrade returned 101.
  - `/api/v1/nothing` and `/auth/callback` returned the API 404 JSON. `/dex/.well-known/openid-configuration` returned the issuer `https://pm.localhost:8443/dex`.
  - The access log had no query string. From inside `api-dev`, `pm.localhost` resolved to the development proxy.
  - `down --rmi local` removed the containers, the network and the images.
- [x] Review round 2:
  - Against the proxy image of commit 8879996, the new replacement test failed with "timed out after 60 s waiting for the new stub". With `resolve`, it passes.
  - With the old Compose test helper, the new shell-variable tests failed. With the clean child environment, they pass.
  - No other part resolves a service name once at start-up. The health check uses `127.0.0.1`. psycopg resolves the database host for each new connection. The entry point uses fixed proxy addresses.
- [x] Review round 3:
  - `docker/dockerfile:1.29.0` had the same index digest as `docker/dockerfile:1` on 2026-12-03 (`docker buildx imagetools inspect`).
  - `postgres:17.12` had the same digest as `postgres:17`. The database tests ran with the pinned PostgreSQL and Ryuk images.
  - With the server-scope include, these requests each got the headers:
    - an invalid Host header, a malformed request line and two Host headers
    - an oversized header, an oversized URI (414) and plain HTTP on the TLS port.
  - Against the proxy image of commit dd2e332, the 400 responses had no CSP header.
- [x] `validate_pr.py` with this draft as the PR body: "PR validation passed.", exit status 0.
- Not checked:
  - mkcert is not installed on this machine. The manual check used an `openssl` certificate. Browser trust of the mkcert root was not checked.
  - No real development database was available. `/readyz` returned 503, as expected.
  - The `prod` profile did not start with Compose, because it publishes host port 443. The tests ran the same `proxy` and `app` images on random ports.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- The `test` job now builds the image. The first run pulls the base images and takes longer.

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.

## Open Risks
- Dependabot updates only `FROM` lines. It does not update the `# syntax=` frontend pin or the PostgreSQL and Ryuk test images. A person must update these pins.
- Nginx sends no HTTP response, so no headers, after a failed TLS handshake, a client header time-out or an HTTP/2 protocol error. The spec lists these exceptions.
- The Docker DNS server `127.0.0.11` exists only on user-defined networks. Compose always uses one (`pm`), but a proxy on the default bridge network cannot resolve the backends.
- The production services use the profile `prod`, not "no profile". Compose always starts services without a profile, so `--profile dev up` then also starts the production services. The log explains the choice.
- The fixed Compose subnet `172.30.103.0/24` can overlap a local or VPN network. `PM_COMPOSE_NETWORK_PREFIX` changes it.
- The documentation does not say how Dependabot updates an image pinned by tag and digest. The first Docker Dependabot PR shows it.
- The development proxy sets no CSP header, because Vite injects an inline script. The Playwright CSP test (a follow-up) covers production.
- Nginx error lines hold the query string. The API locations log errors at level `crit` only, so the proxy hides most upstream errors.
- The API container does not trust the mkcert root yet. The identity packet adds it, when the API fetches the Dex discovery document.
- TypeScript 6.1 is outside the typescript-eslint peer range. A Dependabot 6.1 PR fails the pin test until typescript-eslint accepts 6.1.
- David's checkout needs `npm --prefix web ci` after the merge, because the web dependencies changed.
- ARCHITECTURE.md 12.8 and 15.1 need the profile names, the origin and the issuer. The spec lists these follow-ups.
