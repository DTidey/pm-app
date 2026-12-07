# Changelog

This file records intentionally published project milestones.

Release policy:
- Development packet numbers like `001-adopt-spec-first-workflow` are not release numbers.
- Release versions use `MAJOR.MINOR.PATCH` formatting, for example `0.1.0`.
- A new release section is created only when a release is explicitly requested.
- Changes accumulate under `Unreleased` until a release is intentionally cut.

## Unreleased

### Added
- The spec-first workflow from aidev, with three-digit packet prefixes and links to the requirement set (packet `001-adopt-spec-first-workflow`):
  - `AGENTS.md` and `CLAUDE.md`, with new sections for product requirements, decisions and documentation style
  - the five roles and the templates in `.ai/`
  - the PR validator, the PR template and CODEOWNERS
  - the workflows `CI`, `CodeQL`, `PR Title Check`, `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs`
  - uv tooling (`pyproject.toml`, `uv.lock`, `Makefile`) and Dependabot for `uv` and GitHub Actions.
- The application skeleton (packet `002-api-web-skeleton`):
  - `api/`: FastAPI on Python 3.14, separate runtime and migration settings, TLS to PostgreSQL by default, `/healthz` and `/readyz`, and an empty Alembic baseline
  - `web/`: Vite, React 19 and TypeScript strict, with one placeholder page
  - tests on PostgreSQL 17 in testcontainers, mypy strict, Vitest, and a check that the web bundle has no `eval`
  - CodeQL for Python and TypeScript, and Dependabot for npm in `web/`.
- The container image and the Compose stack (packet `003-local-stack`):
  - a multi-stage `Dockerfile`: the application image runs as a non-root user with a health check and the entry point commands `api`, `api-dev` and `migrate`
  - `deploy/compose/compose.yaml` with the profiles `prod`, `dev` and `migrate`, and no database service
  - Nginx for production (TLS, the SPA, the API routes, the CSP-01 header) and for development (`https://pm.localhost:8443`)
  - Dex as the development-only identity provider, with four synthetic users
  - `make dev-certs`, Dependabot for `docker` and `docker-compose`, and the image build in CI.
- Sign-in, the user profile and server-side sessions (packet `007-identity-sessions`):
  - OIDC sign-in in the BFF pattern with Authlib, for Okta and Dex: `/auth/login`, `/auth/callback`, `/auth/logout` and the signed-out page
  - profiles found or created only by the (issuer, subject) pair. A new profile is a Portfolio viewer
  - sessions in PostgreSQL with the two SES-01 clocks (30 minutes idle, 8 hours absolute), the interaction marker and activity classes
  - `GET /api/v1/me`, CSRF and `Origin` checks, and `Cache-Control: no-store`
  - the operator commands `admin-bootstrap`, `sessions-purge` and `dev-seed`, and the Compose profile `operator`
  - the production start-up checks of LOCAL-01
  - a sign-in link, the signed-in user and sign-out in the web application.
- The access model and the central permission layer (packet `008-access-model`):
  - Alembic revision `0003`: teams, team memberships, projects (access columns), project access grants, the disclosure revision and the project display-number sequence
  - the `pm.policy` package: the actor, the project and team selectors, `authorize()` with deny by default, and the write-transaction helper with the DEC-29.4 lock order
  - `GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`, `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}`
  - the access fixture in `dev-seed`
  - import-linter contracts for the policy boundary in `make lint`.
- Team reads for Portfolio viewers (packet `009-viewer-team-read`, David's decision of 2026-12-04, to be recorded as DEC-32):
  - `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` give a Portfolio viewer the teams that are not retired, with `id`, `name` and `retired` only
  - a retired team gives a viewer the same 404 as a missing team
  - team boards, members, memberships and team administration stay denied to viewers.
- The ADR-0008 job queue validation spike (packet `010-job-queue-spike`). It is evidence for GATE-I2, not the production job system:
  - `spikes/adr-0008/`: an outbox writer, a relay with two consumers, a minimal live hub, Procrastinate tasks, export attempts, a stand-in renderer and a sandbox probe
  - one test module for each of the 10 validation points, on PostgreSQL 17 in testcontainers, with real process kills
  - `make spike-0008` and the dependency group `spike` with `procrastinate==3.12.0`. `make test`, CI and the production image do not use them
  - an import-linter contract: `pm` imports no spike code
  - the results record `docs/reviews/adr-0008-spike.md`.
- The demo slice API (packet `012-demo-write-api`, David's decision of 2026-12-05, to be recorded as DEC-36). It comes before GATE-I2 and has no live updates:
  - Alembic revision `0004`: the `task` table with the CON-01 revisions, server-only ranks and the display numbers `T-`
  - the project fields description, start date, target date and priority
  - `POST /api/v1/projects`, `POST /api/v1/tasks`, `GET /api/v1/projects/{project_id}/board` and `POST /api/v1/tasks/{task_id}/move`
  - the project list and detail show the four task counts, also to Portfolio viewers
  - a stale move gives `409` with the current card. Viewers get no board and no write
  - each create and each move writes one task activity event in the same transaction (ACT-01, revised DEC-36). The append-only `activity` table has no read route yet
  - `dev-seed` writes two demo projects with tasks in all four columns and their activity history
  - the runtime dependency `fractional-indexing==0.1.3` for the ranks (ARCHITECTURE.md 5.3)
  - client text with a NUL character or an unpaired surrogate gives 422, not 500. The 422 body no longer echoes the client value.
- Point 11 of the spike: the "check before send" of ARCHITECTURE.md 6.3 (packet `014-check-before-send-spike`). It is evidence for R-003 and N-001 before GATE-I2, not the production live hub:
  - `spikes/adr-0008/spike0008/sendcheck.py`: a per-connection writer and a hub that extends the packet 010 hub. The writer holds the `disclosure_revision` row `FOR SHARE` from the check to the hand-off. It confirms its session immediately before the hand-off
  - `spikes/adr-0008/spike0008/entitlement.py`: the real `pm` board read check, called read-only. It is the only spike module that imports `pm`
  - `spikes/adr-0008/tests/test_v11_check_before_send.py`: cases a-h and five adversarial cases on the `pm` schema at Alembic head. Case h is Partial: a writer backend that dies after the confirmation still lets one frame out, and the writer then closes the connection's subscriptions. The race loop rejects counts that leave no revocation or no control user, and its waits are bounded
  - `make spike-0008-v11` runs point 11 alone. `make test` and CI do not run it
  - the results record `docs/reviews/check-before-send-spike.md`.
- The demo slice screens (packet `013-demo-web`, DEC-36). A user can do the whole slice in a browser, without live updates:
  - the project list at `/projects` with the status and the four task counts, and Create project
  - the project board at `/projects/<project_id>` with the four columns, the Done window with the exact UTC cutoff, Create task and Move to buttons on each card
  - a reload keeps the open screen. Every write reloads the data from the server. A stale move shows "This task changed. The board is reloaded."
  - a pending create keeps its form open, and a late answer never changes a newer screen or undoes a sign-out
  - an account switch in another tab clears all data of the old user. A resumed tab shows nothing until `/me` confirms the session
  - Portfolio viewers get the list without create, board or move controls. The server still checks every request
  - no new dependency. One packaged stylesheet keeps the CSP unchanged
  - the README section "Demo walk-through".
- The browser smoke test (packet `015-e2e-smoke`, David's decision of 2026-12-06. A later docs packet records it as DEC-38):
  - `make e2e-dev` runs Playwright (`@playwright/test` 1.65.2, the full Chromium only) in a runner image against a throwaway stack. The stack has its own Compose project `pm-app-e2e-<id>`, image tag, free port and PostgreSQL 17 test container with TLS
  - the tests sign in as each synthetic user through Dex and compare the project and team lists. They do the demo walk-through as `contributor` and `viewer`, and test Back after sign-out (N-017) with the back-forward cache on. After Back, the test fails when a frame shows the user bar or session data. A control on static pages proves that the leak check fails a user-bar-only frame
  - the run removes every container, network, volume, image tag and folder that it made. Each cleanup step is independent, and signals wait until the cleanup ends. The run fails when something remains or a step failed. `make e2e-clean` removes what an interrupted run left, lists again and fails when something remains
  - the run never reads `dev.env`, never uses port 8443 and never touches a running dev stack. `make test` and CI do not run it
  - each run writes its traces, screenshots and `stack.log` into its own folder, `e2e/test-results/<run id>/`. The folders stay after the run
  - the README section "Browser smoke test".
- The browser smoke test in CI and Dependabot for `e2e/` (packet `016-e2e-ci`, David's decision of 2026-12-06. A later docs packet records it as DEC-39):
  - the new workflow `E2E` runs `make e2e-dev` on push to `main` and on manual start, never on pull requests. It is not a required check. After a failure, it keeps `run.log`, `stack.log` and the screenshots as an artifact for 7 days. The Playwright traces stay out
  - Dependabot watches `npm` and `docker` in `/e2e`. `@playwright/test` gets patch updates only (DEC-38), and the runner image stays on Node 22
  - the Dependabot file list of `validate_pr.py`, the auto-management workflow and AGENTS.md includes `e2e/package.json`, `e2e/package-lock.json` and `e2e/Dockerfile`
  - the runtime role step of the smoke test never writes the role password into a log.

### Changed
- `make sync`, `make lint`, `make test` and `make security` cover `api/` and `web/`. The tooling requires Python 3.14 (packet `002-api-web-skeleton`).
- `engines.node` in `web/package.json` is `^22.18.0` (packet `003-local-stack`).
- The proxies resolve the backend names at run time through the Docker DNS server, so a recreated backend works without a proxy restart (packet `003-local-stack`).
- The Dockerfile frontend and the PostgreSQL and Ryuk test images are pinned by version tag and digest. The production proxy sets the security headers on early errors too (packet `003-local-stack`).
- TypeScript is pinned to 6.0.3 instead of 7.0.2. ESLint parses TS and TSX with `typescript-eslint` instead of the Babel parser. Dependabot ignores TypeScript major updates (packet `003-local-stack`, David's decision).
- SQLAlchemy moves to the 2.1 line (2.1.9, was 2.0.58). The pytest settings turn SQLAlchemy deprecation warnings into errors (packet `004-dependency-lines`, David's decision).
- The settings refuse `%` in the database name of `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL`. SQLAlchemy 2.1 decodes such a name, so the same URL selects another database than on 2.0 (packet `004-dependency-lines`).
- jsdom moves to the 31 line (31.0.1, was 29.1.1). `engines.node` in `web/package.json` is `^22.22.2`, the jsdom 31 floor (packet `004-dependency-lines`, David's decision).
- Dependabot ignores minor and major updates of the `python` base image, so it offers no Python 3.15 or later images. Python 3.14 patch updates still arrive (packet `005-dependabot-python-line`, David's decision).
- Dependabot ignores major updates of the `node` base image, so it offers no Node 23 or later images. Node 22 minor and patch updates still arrive (packet `006-dependabot-node-line`, David's decision).
- `make security` audits the locked dependencies of every dependency group, so pip-audit also checks the `spike` group (packet `010-job-queue-spike`).
- Breaking for the local stack: Compose requires `PM_DATABASE_CA_FILE`, the absolute host path of the database root certificate. `api`, `api-dev`, `migrate` and `operator` get the file read-only at the same path, so one `dev.env` with `sslmode=verify-full&sslrootcert=<path>` works on the host and in Compose. The README names `make` and `libnss3-tools` as prerequisites, and tells how to use a browser on another computer (packet `011-compose-db-ca`).
- The port of the local origin is the Compose variable `PM_DEV_HTTPS_PORT`, default `8443`. The development proxy, the Dex issuer, the redirect URI and the API settings follow it. With the default, the `dev` profile does not change. The port uses the long Compose syntax, so a range or other text stops Compose. A start-up check of `proxy-dev` refuses 0, 65536 and a leading zero. `deploy/nginx/dev.conf` is now `deploy/nginx/dev.conf.template`. `dev-seed` accepts the Dex issuer of any port, `https://pm.localhost:<port>/dex` (packet `015-e2e-smoke`).
- The workflow tests accept any full `astral-sh/setup-uv` tag on the 10 line, for example `v10.4.2`. A v11 tag still fails. `ci.yml` and `e2e.yml` must use the same tag. Dependabot patch and minor updates of setup-uv then pass CI (packet `020-setup-uv-line`, David's decision of 2026-12-07).
- `make e2e-dev` pulls the images that it does not build (PostgreSQL 17 and Dex) by tag and digest, after the image build. It refuses an image without a digest and never pulls an image that it builds. The stack start keeps `--pull never`. Before this change, every `E2E` run on a new runner failed, because the Dex image was missing (packet `022-e2e-image-pull`, David's decision of 2026-12-07).
- `.gitattributes` normalises text files to LF. The requirement documents, the architecture, the ADRs, the reviews, the STE checklist and `history/` stay unchanged (packet `001-adopt-spec-first-workflow`).
