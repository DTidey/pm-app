## Summary
- Implements David's decision of 2026-12-06. A later docs packet records this decision as DEC-38: Playwright as a test tool under DEC-11. A docs packet records DEC-37 in parallel.
- `make e2e-dev` runs a browser smoke test with Playwright 1.65.2 and the full Chromium in new headless mode. It tests these items in a real browser:
  - the clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6.1, steps 5-9, for `admin`, `owner`, `contributor` and `viewer`
  - the README "Demo walk-through" (DEC-36 slice) as `contributor`, and the limits of `viewer`
  - Back after sign-out (N-017, DEC-29.5, AC-29 C part), with the back-forward cache on.
- Isolation from a running dev stack:
  - its own Compose project `pm-app-e2e-<id>`, image tag `e2e-<id>`, Compose network and free loopback port, never 8443
  - a throwaway PostgreSQL 17 test container with TLS. `migrate` and `dev-seed` use `sslmode=verify-full` and `PM_DATABASE_CA_FILE`
  - a throwaway CA. The browser trusts it through a temporary NSS database. No certificate check is turned off
  - the run never reads `dev.env`. The cleanup removes every container, network, volume, image tag and folder of the run. Each cleanup step is independent, and signals wait until the cleanup ends. The run fails when something remains or a step failed. `make e2e-clean` removes what an interrupted run left, lists again and fails when something remains.
- Playwright runs in a runner image (`e2e/Dockerfile`, pinned Node 22 base). The development host lacks the Chromium system libraries, and installing them needs root. The host needs Docker, make, uv and openssl only.
- The runner joins the network of the run's Compose project. A TCP pass-through (`e2e/forward.mjs`) forwards `127.0.0.1:<port>` in the container to `proxy-dev`. TLS stays between Chromium and Nginx.
- New Compose variable `PM_DEV_HTTPS_PORT`, default `8443`. The proxy listen and publish port, the Dex issuer and redirect URI, and the API issuer and redirect URI follow it. With the default, the `dev` model does not change. The port uses the long Compose syntax, so a range or other text stops Compose. A `proxy-dev` start-up check refuses 0, 65536 and a leading zero. `deploy/nginx/dev.conf` is now `deploy/nginx/dev.conf.template`.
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
- [x] AC1: `PM_DEV_HTTPS_PORT` unset gives the same `dev` model as before. A custom port changes the published port, the container port, the issuer and the redirect URI, and nothing else. A value that is not one port stops `docker compose config`, for example a range, a colon or a space. The `proxy-dev` start-up check refuses 0, 65536 and a leading zero. No other profile gets the variable.
- [x] AC2: The Dex configuration and the `proxy-dev` image follow `PM_DEV_HTTPS_PORT`, default `8443`. A Dex container with a custom port shows that issuer. The Nginx template has no other variable.
- [x] AC3: `dev-seed` maps the synthetic users under the Dex issuer of any valid port, and refuses every near miss of the issuer form.
- [x] AC4: Project `pm-app-e2e-<id>`, a unique image tag, a port that is not 8443 and a child environment without shell `PM_*` values. No developer file is read. The database is a PostgreSQL 17 test container with TLS and `verify-full`.
- [x] AC5: After a pass, a failure or an interrupt, the run removes everything of the run, the folder included. Then it lists what remains. A failed step, a second signal or a Docker error does not stop the later steps. `make e2e-clean` lists again after the removal, fails when something remains and touches no other Compose project.
- [x] AC6: The browser trusts the throwaway CA through a temporary NSS database. No file of the smoke test turns off a certificate check.
- [x] AC7: The sign-in test passes for the four synthetic users.
- [x] AC8: The walk-through test passes as `contributor` and as `viewer`.
- [x] AC9: The Back test passes with the back-forward cache on. No page text after the first Back holds a project name, a card title or a signed-in text of the user bar. A static negative control proves that a frame with only the user bar fails. The test records the restore path of each Back step. It fails when the first Back neither restores from the cache nor names a page reason.
- [x] AC10: `make test` and CI do not run the Playwright tests. A test in `make test` proves this.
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
  - Input: Compose refuses a `PM_DEV_HTTPS_PORT` value that is not one port, for example a range. The `proxy-dev` start-up check refuses 0, 65536 and a leading zero. No other text reaches the Nginx template or the Dex configuration. The Nginx template fills in this one variable only.
  - Secrets: random database passwords for each run, only in a mode 600 env file of a temporary folder that the cleanup deletes. The runtime role password goes to `psql` on standard input. The run never reads `dev.env`.
  - Network: the stack publishes one loopback port. The runner container joins only the network of the run's project. It cannot reach the host loopback or port 8443.
  - Dependencies: one new npm package, `@playwright/test` 1.65.2, outside the application images and outside `web/`. `make security` audits its lock file. The runner image installs unpinned Debian packages from the release of the pinned base image.

## Validation
- `make e2e-dev`, twice in a row on the development host after review round 2, while David's `pm-app` stack ran:

| Test | Run 1 | Run 2 |
|---|---|---|
| sign-in: `admin` | pass, 2.2 s | pass, 2.3 s |
| sign-in: `owner` | pass, 1.7 s | pass, 1.8 s |
| sign-in: `contributor` | pass, 1.8 s | pass, 1.7 s |
| sign-in: `viewer` | pass, 1.8 s | pass, 1.8 s |
| Back after sign-out (N-017) | pass, 2.8 s | pass, 4.3 s |
| walk-through: `contributor` | pass, 2.4 s | pass, 3.2 s |
| walk-through: `viewer` | pass, 1.6 s | pass, 1.5 s |
| Playwright total | 7 passed, 16.3 s | 7 passed, 20.9 s |
| Whole run, with build, stack and cleanup | 50 s, exit 0 | 55 s, exit 0 |

- Back restore paths, the same in both runs:
  - `/projects`: from the back-forward cache (`pageshow` with `persisted` true)
  - `/projects/<id>`: from the back-forward cache
  - `/`: a `pushState` entry of the restored document.
- `make e2e-clean` after the two runs: exit 0, nothing of a run remained.
- Isolation evidence, recorded before and after each run:
  - `docker ps --filter label=com.docker.compose.project=pm-app` showed the same four containers with the same IDs, all up: `74e0c9c4bfa7` proxy-dev, `4a9c4f79e07c` dex, `881c65b2c87f` web-dev, `4fca55b943cd` api-dev (healthy).
  - The network `pm-app_pm` (`2fa17fb12005`) and the images `pm-app:local` (`c32aac01f460`), `pm-app-web-dev:local` (`54307f6eef52`) and `pm-app-proxy-dev:local` (`a094cd34de87`) did not change.
  - After each run: no container, network, volume, image tag `e2e-<id>` or temporary folder of the smoke test remained.
  - The runs never used port 8443 (ports 49391 and 49455) and never read `dev.env`, so they did not connect to `pm_app_dev`.
- Negative controls of review round 2:
  - Control A, the Playwright switch `--disable-back-forward-cache` back on: the Back test failed with `BackForwardCacheDisabledByCommandLine`.
  - Control B, the `pageshow` handler of the app off: the test passed, because the `visibilitychange` resume of the app also hides the content. With both off, the test failed: the restored page kept the signed-in content.
  - The faults were local edits and are gone. `web/src` has no change.
- Review round 4 (Codex review of `7001178`, David chose option 1), one blocker and one note fixed:
  - The N-017 leak check now also forbids the user bar of the user under test. That covers "Signed in as", the name, the e-mail address and the role label. It also covers "Sign out", the sign-out error and three screen controls. The list comes from the constants of the sign-in steps.
  - A new Playwright project `leak-check` serves static pages without the stack. A page with only the user bar fails, a page that clears it after one frame fails, and the signed-out shell passes. The Back test depends on it.
  - README: a port change of the `dev` profile needs a fresh database, because the synthetic users get new identities. `make e2e-dev` always uses a fresh throwaway database.
- `make e2e-dev` once after review round 4, while David's `pm-app` stack ran:
  - 10 passed in 22.1 s, the three new `leak-check` tests included. The whole run took 55 s, exit 0, on port 50025.
  - The Back test passed with the wider forbidden list. No application bug was found.
  - `docker ps --filter label=com.docker.compose.project=pm-app` showed the same four container IDs before the run, after the run and after `make e2e-clean`. The network and the `local` images did not change.
  - `make e2e-clean` after the run: exit 0. No container, network, volume, image tag or temporary folder of a run remained.
- Checks after review round 4:
  - `make test`: pytest 1687 passed, 0 skipped. Every Docker test ran. Vitest: 12 files, 186 tests passed. The web build passed `check:no-eval`.
  - `make lint`, `make security` (no known vulnerabilities, 0 npm vulnerabilities in `web/` and `e2e/`) and `make precommit` passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
- Review round 3 (Codex review of `81c3440`), two blockers fixed:
  - `make e2e-clean` ran its first listing without a guard. Each listing now runs in its own guard, and the folder listing needs no Docker. A failed listing makes the command exit 1 and names the listing.
  - All runs shared `e2e/test-results`, and Playwright empties its output folder at the start. Each run now writes only into `e2e/test-results/<run id>/`, and the FAILED message names that folder.
- `make e2e-dev` once after review round 3, while David's `pm-app` stack ran:
  - 7 passed in 16.2 s. The whole run took 54 s, exit 0, on port 34713.
  - The run printed its result folder at the start: `e2e/test-results/2ec3824e27ed/`.
  - The Back restore paths were the same as in round 2: two pages from the back-forward cache and one `pushState` entry.
  - `docker ps --filter label=com.docker.compose.project=pm-app` showed the same four container IDs before the run, after the run and after `make e2e-clean`. The network and the `local` images did not change.
  - `make e2e-clean` after the run: exit 0. No container, network, volume, image tag or temporary folder of a run remained.
- Checks after review round 3:
  - `make test`: pytest 1681 passed, 0 skipped. Every Docker test ran. Vitest: 12 files, 186 tests passed. The web build passed `check:no-eval`.
  - `make lint`, `make security` (no known vulnerabilities, 0 npm vulnerabilities in `web/` and `e2e/`) and `make precommit` passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
- Round 1 evidence: two passing runs at the same isolation and a failed run that still cleaned up. It also had a negative control with two faults in the tests. The test plan lists them.
- `make test` after review round 2: pytest 1676 passed, 0 skipped. Every Docker test ran:
  - the PostgreSQL 17 testcontainers tests, including `dev-seed` with a custom port issuer
  - the Compose model tests, including the custom port, the e2e override model and the e2e database service
  - the image and proxy tests, including `nginx -T` of `proxy-dev` on 8443 and on 18443
  - the `proxy-dev` check of the refused ports 0, 65536, `08443`, an empty value and `8443 1`
  - the Compose test of a range, a colon, a space and `-1` in `PM_DEV_HTTPS_PORT`
  - the cleanup tests with a fake Docker host:
    - a listing error, a timeout, an `OSError` and a log write error
    - SIGTERM and SIGINT during the cleanup, and a folder that remains
    - `make e2e-clean` with a stuck tag, a folder and a failed second listing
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
- The Debian packages of the runner image are not pinned. A Debian update can change them between builds.
- The runner image with the full Chromium is about 1.5 GB. The first run downloads its layers.
- Section 6.2 of the gate record does not list the demo projects of packet 012. The test expects section 6.2 plus Website relaunch (every user) and Data warehouse (`admin`, `owner`, `contributor`). The docs packet can add them.
- The Back test covers one tab and Back only, with restores from the back-forward cache. Two tabs, Forward and an account switch (AT-108) stay without browser evidence.
- The Back test reads the page text at the first frame after `pageshow`. A frame that the browser keeps from before the cache is not visible to the page.
- `forward.mjs` is a small TCP pass-through of the test runner. It is not in an application image.
- No application bug was found.
