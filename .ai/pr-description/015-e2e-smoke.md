## Summary
- Implements David's decision 2026-12-06 (to be recorded as DEC-38: Playwright as a test tool under DEC-11). A docs packet records DEC-37 in parallel.
- `make e2e-dev` runs a browser smoke test with Playwright 1.65.2 and the Chromium headless shell. It checks these items in a real browser:
  - the clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6.1, steps 5-9, for `admin`, `owner`, `contributor` and `viewer`
  - the README "Demo walk-through" (DEC-36 slice) as `contributor`, and the limits of `viewer`
  - Back after sign-out (N-017, DEC-29.5, AC-29 C part).
- Isolation from a running dev stack:
  - its own Compose project `pm-app-e2e-<id>`, image tag `e2e-<id>`, Compose network and free loopback port, never 8443
  - a throwaway PostgreSQL 17 test container with TLS. `migrate` and `dev-seed` use `sslmode=verify-full` and `PM_DATABASE_CA_FILE`
  - a throwaway CA. The browser trusts it through a temporary NSS database. No certificate check is turned off
  - the run never reads `dev.env`. A `finally` block removes every container, network, volume and image tag of the run, and the run fails when something remains. `make e2e-clean` removes what an interrupted run left.
- Playwright runs in a runner image (`e2e/Dockerfile`, pinned Node 22 base). The development host lacks the Chromium system libraries, and installing them needs root. The host needs Docker, make, uv and openssl only.
- New Compose variable `PM_DEV_HTTPS_PORT`, default `8443`. The proxy listen and publish port, the Dex issuer and redirect URI, and the API issuer and redirect URI follow it. With the default, the `dev` model does not change. `deploy/nginx/dev.conf` is now `deploy/nginx/dev.conf.template`.
- `dev-seed` accepts the exact Dex issuer `https://pm.localhost:<port>/dex` of any port. It still refuses every other issuer and every environment other than development.
- `make test` and CI do not run the smoke test. `make security` audits `e2e/package-lock.json`.
- No API, migration or screen behaviour change. No change under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` or `docs/reviews/`.

## Spec
- Spec: `docs/specs/015-e2e-smoke.md`
- Test plan: `docs/test-plans/015-e2e-smoke.md`
- PR draft path: `.ai/pr-description/015-e2e-smoke.md`
- Requirements covered:
  - DEC-11 (C, part: the exact pin of the test tool)
  - LOCAL-01, LOCAL-02 (C / P, parts)
  - GATE-I2.P (C / P, part: item 3 and the N-017 row, as browser evidence)
  - DEC-29.5 (C, part: Back after sign-out)
  - DEC-36 (C, part: the slice in a browser)
  - DEC-31.5 (C, part: a test container only)
  - AT-40 (P, part).

## Acceptance Criteria
- [x] AC1: `PM_DEV_HTTPS_PORT` unset gives the same `dev` model as before. A custom port changes the published port, the container port, the issuer and the redirect URI, and nothing else. A value that is not a port stops `docker compose config`. No other profile gets the variable.
- [x] AC2: The Dex configuration and the `proxy-dev` image follow `PM_DEV_HTTPS_PORT`, default `8443`. A Dex container with a custom port shows that issuer. The Nginx template has no other variable.
- [x] AC3: `dev-seed` maps the synthetic users under the Dex issuer of any valid port, and refuses every near miss of the issuer form.
- [x] AC4: Project `pm-app-e2e-<id>`, a unique image tag, a port that is not 8443 and a child environment without shell `PM_*` values. No developer file is read. The database is a PostgreSQL 17 test container with TLS and `verify-full`.
- [x] AC5: After a pass, a failure or an interrupt, the run removes everything of the run and checks it. `make e2e-clean` touches no other Compose project.
- [x] AC6: The browser trusts the throwaway CA through a temporary NSS database. No file of the smoke test turns off a certificate check.
- [x] AC7: The sign-in test passes for the four synthetic users.
- [x] AC8: The walk-through test passes as `contributor` and as `viewer`.
- [x] AC9: The Back test passes. No page text after the first Back holds a project name or a card title.
- [x] AC10: `make test` and CI do not run the Playwright tests. A test in `make test` checks this.
- [x] AC11: One result line for each test with its time. On a failure, the run prints where the trace, the screenshot and `stack.log` are. The folders are git-ignored.
- [x] AC12: README "Browser smoke test" and the variable `PM_DEV_HTTPS_PORT` in "Profiles and optional variables".
- [x] AC13: The test plan, this PR draft, `CHANGELOG.md` and `log/changelog-2026-12-06.md`. The spec lists the follow-ups.
- [x] AC14: `@playwright/test` 1.65.2 pinned exactly, with `playwright` and `playwright-core` 1.65.2 in the lock file. Chromium only. The runner image uses only base images that the root `Dockerfile` pins.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - Auth: `dev-seed` accepts the Dex issuer of any port, by its exact form, in development only. The production start-up checks do not change and still refuse every `localhost` issuer.
  - Input: Compose refuses a `PM_DEV_HTTPS_PORT` value that is not a port, so no other text reaches the Nginx template or the Dex configuration. The Nginx template fills in this one variable only.
  - Secrets: random database passwords for each run, only in a mode 600 env file of a temporary folder that the cleanup deletes. The runtime role password goes to `psql` on standard input. The run never reads `dev.env`.
  - Network: the stack publishes one loopback port. The runner container uses the host network, because Chromium resolves `*.localhost` to its own loopback address. The tests use only the run's base URL.
  - Dependencies: one new npm package, `@playwright/test` 1.65.2, outside the application images and outside `web/`. `make security` audits its lock file. The runner image installs unpinned Debian packages from the release of the pinned base image.

## Validation
- `make e2e-dev`, twice in a row on the development host, while David's `pm-app` stack ran:

| Test | Run 1 | Run 2 |
|---|---|---|
| sign-in: `admin` | pass, 1.3 s | pass, 1.3 s |
| sign-in: `owner` | pass, 1.1 s | pass, 1.1 s |
| sign-in: `contributor` | pass, 1.1 s | pass, 1.1 s |
| sign-in: `viewer` | pass, 1.1 s | pass, 1.1 s |
| Back after sign-out (N-017) | pass, 1.4 s | pass, 1.4 s |
| walk-through: `contributor` | pass, 1.7 s | pass, 1.6 s |
| walk-through: `viewer` | pass, 1.1 s | pass, 1.1 s |
| Playwright total | 7 passed, 10.5 s | 7 passed, 10.5 s |
| Whole run, with build, stack and cleanup | 52 s, exit 0 | 44 s, exit 0 |

- Isolation evidence, recorded before and after each run:
  - `docker ps --filter label=com.docker.compose.project=pm-app` showed the same four containers with the same IDs, all up: `74e0c9c4bfa7` proxy-dev, `4a9c4f79e07c` dex, `881c65b2c87f` web-dev, `4fca55b943cd` api-dev (healthy).
  - The network `pm-app_pm` (`2fa17fb12005`) and the images `pm-app:local` (`c32aac01f460`), `pm-app-web-dev:local` (`54307f6eef52`) and `pm-app-proxy-dev:local` (`a094cd34de87`) did not change.
  - After each run: no container, network, volume, image tag `e2e-<id>` or temporary folder of the smoke test remained.
  - The run never used port 8443 (ports 44501 and 35673) and never read `dev.env`, so it did not connect to `pm_app_dev`.
- Earlier runs during the work:
  - A run with a wrong Playwright output folder failed. Its cleanup still left nothing.
  - A negative control with two deliberate faults in the tests failed as expected:
    - four list mismatches
    - 108 recorded page texts with session data
    - the walk-through did not run.
  - The failure files of that run were in `e2e/test-results/`, and the cleanup left nothing.
- `make test`: pytest 1653 passed, 0 skipped. Every Docker test ran:
  - the PostgreSQL 17 testcontainers tests, including `dev-seed` with a custom port issuer
  - the Compose model tests, including the custom port, the e2e override model and the e2e database service
  - the image and proxy tests, including `nginx -T` of `proxy-dev` on 8443 and on 18443
  - the Dex container tests, including the discovery document with `PM_DEV_HTTPS_PORT=18443`
  - the database CA test of packet 011.
- Vitest: 12 files, 186 tests passed. The web build passed `check:no-eval`.
- `make lint`, `make security` (no known vulnerabilities, 0 npm vulnerabilities in `web/` and `e2e/`) and `make precommit` passed.
- `.github/scripts/validate_pr.py` passed on this draft.
- The TypeScript of `e2e/` passed `tsc --noEmit --strict` with the TypeScript 6.0.3 of `web/` (a manual check, not a make target).
- The tests ran in a private virtual environment and a worktree `node_modules`. The shared `.venv` did not change.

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
- CI does not run the smoke test yet. A local run before the demo is the check. The spec names the CI job under "Follow-ups".
- The runner container uses the host network. It can reach other loopback services of the host. The tests reach only the run's URL.
- The Debian packages of the runner image are not pinned. A Debian update can change them between builds.
- The first run downloads about 700 MB: Debian packages, npm packages and the Chromium headless shell.
- Section 6.2 of the gate record does not list the demo projects of packet 012. The test expects section 6.2 plus Website relaunch (every user) and Data warehouse (`admin`, `owner`, `contributor`). The docs packet can add them.
- The Back test covers one tab and Back only. Two tabs, Forward, a restored tab and an account switch (AT-108) stay without browser evidence.
- No application bug was found.
