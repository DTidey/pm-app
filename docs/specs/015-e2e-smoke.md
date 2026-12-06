# Browser smoke test with Playwright

**Spec file:** `docs/specs/015-e2e-smoke.md`  
**Spec slug:** e2e-smoke  
**Status:** In Progress  
**Owner:** DTidey  
**Date:** 2026-12-06

## Problem statement
- Problem: three browser checks are manual now:
  - the clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6.1, steps 5-9
  - the README "Demo walk-through" of the DEC-36 slice
  - the N-017 check: after sign-out, the browser Back button shows no signed-in content and no user data (DEC-29.5, AC-29 C part).
- David (product owner) decided on 2026-12-06 to add a Playwright browser smoke test. This decision is to be recorded as DEC-38: Playwright as a test tool under DEC-11.
- Constraint: David's demo stack runs on the development host. It uses the Compose project `pm-app`, port 8443 and the shared development database `pm_app_dev`. The smoke test must not touch any of these.
- Goal: one local command, `make e2e-dev`, runs the three checks in a real browser against a separate, throwaway stack. The command removes everything that it created.
- Affected area:
  - `e2e/`: the Playwright package, the tests, the runner image, the run script and a Compose override file
  - `deploy/compose/compose.yaml`, `deploy/dex/config.dev.yaml`, `deploy/nginx/dev.conf.template` (was `dev.conf`) and the `proxy-dev` stage of `Dockerfile`: the variable `PM_DEV_HTTPS_PORT`
  - `api/src/pm/operator/dev_seed.py` and `api/src/pm/operator/__main__.py`: `dev-seed` accepts the Dex issuer of the configured port
  - `Makefile`, `.gitignore`, `README.md`, the tests in `tests/` and `api/tests/`
  - `CHANGELOG.md` and `log/changelog-2026-12-06.md`.
- Expected outcome: `make e2e-dev` passes twice in a row on the development host while David's stack runs. David's containers, network, volumes, images and database do not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C | docs/requirements/07-decision-register.md | Part: the test tool version is pinned exactly when the tool is introduced. `@playwright/test` 1.65.2 |
| LOCAL-01 | C / P | ARCHITECTURE.md section 12.8 | Part: the browser sign-in through Dex as each synthetic user, by the issuer and subject pair. The default issuer stays `https://pm.localhost:8443/dex` |
| LOCAL-02 | C / P | ARCHITECTURE.md section 12.8 | Part: an automated, repeatable form of the sign-in as each synthetic role. It does not replace the manual demonstration of the gate record |
| GATE-I2.P | C / P | docs/requirements/06-delivery-and-acceptance.md | Part: browser evidence for item 3 (section 6.1, steps 5-9) and for the N-017 row. This packet does not edit the gate record |
| DEC-29.5 | C | docs/requirements/07-decision-register.md | Part: after sign-out, Back shows no signed-in content and no user data (03-access-control, AC-29 C part, section 2.9, items 7 and 11) |
| DEC-36 | C | docs/requirements/07-decision-register.md | Part: the demo slice of 06 section 2.4, without the live part, in a real browser |
| DEC-31.5 | C | docs/requirements/07-decision-register.md | Part: the smoke test uses a throwaway PostgreSQL 17 test container with TLS. The `dev` profile keeps no database container |
| AT-40 | P | docs/requirements/06-delivery-and-acceptance.md | Part: the README tells a newcomer how to run the browser smoke test |

## Scope
In scope:
- `e2e/`: a separate npm package with `@playwright/test` pinned exactly, its own `package-lock.json`, Chromium only.
- The runner image `e2e/Dockerfile`. It holds Playwright, the Chromium headless shell with its system libraries, and `certutil`.
- `make e2e-dev` and `make e2e-clean`.
- The run script `e2e/run_e2e.py`. It builds the images under a unique tag, starts a throwaway database and a separate stack, migrates, seeds, runs Playwright and removes everything.
- The Compose override file `e2e/compose.e2e.yaml`: the throwaway database and the throwaway certificates.
- The variable `PM_DEV_HTTPS_PORT` (default `8443`) in the `dev` profile, the Dex configuration and the development proxy.
- `dev-seed` accepts the Dex issuer `https://pm.localhost:<port>/dex` for any valid port.
- Three Playwright test files: the sign-in of each synthetic user, the demo walk-through, and Back after sign-out.
- Tests in `make test` for the configuration and the run script. They do not start the smoke test.
- README "Browser smoke test".

Out of scope / non-goals:
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` or `docs/reviews/`. A docs packet records DEC-37 in parallel. "Follow-ups" lists the document changes.
- API, migration or screen behaviour changes. If a smoke test finds a bug in the application, this packet reports it and does not fix it.
- A CI job for the smoke test. "Follow-ups" names it.
- Okta and the `prod` profile.
- Firefox and WebKit.
- Node, TypeScript or React version changes.

## Assumptions
- The developer has Docker Engine with Compose v2, `make`, uv and `openssl`, and network access for the first image build. The host needs no Node, no `certutil` and no browser libraries.
- Chromium on Linux trusts the root certificates in the NSS database `$HOME/.pki/nssdb`. The runner container gets a temporary `HOME` on tmpfs with a new NSS database. That database trusts only the throwaway CA of the run.
- Chromium resolves `pm.localhost` and every other `*.localhost` name to the loopback address by itself. The host resolver is not used. The runner container therefore uses the host network, where the proxy publishes its port on `127.0.0.1`.
- The Dex image entry point renders a configuration file that ends with `.yaml` through gomplate before Dex starts (`cmd/docker-entrypoint/main.go`, Dex v2.46.1). The file `deploy/dex/config.dev.yaml` therefore can read an environment variable with `getenv`.
- The Nginx image entry point renders `/etc/nginx/templates/*.template` into `/etc/nginx/conf.d/` with `envsubst`. It replaces only the variables that `NGINX_ENVSUBST_FILTER` selects. The production proxy already uses this (packet 003).
- Compose merges the `volumes` of an override file by the target path. The override file therefore replaces the certificate mounts of `api-dev` and `proxy-dev`.
- `pm.localhost` stays the host name. Only the port changes.

## Proposed behavior / API
### Public interface
- New Compose variable:

| Variable | Default | Use |
|---|---|---|
| `PM_DEV_HTTPS_PORT` | `8443` | The port of the local origin in the `dev` profile. The development proxy listens on this port in the container and publishes it on `127.0.0.1` of the host. The Dex issuer, the redirect URI and the API settings use it |

- With the default, the resolved `dev` model is the same as before this packet:
  - `proxy-dev` publishes `127.0.0.1:8443:8443`
  - `api-dev` gets `PM_OIDC_ISSUER=https://pm.localhost:8443/dex` and `PM_OIDC_REDIRECT_URI=https://pm.localhost:8443/auth/callback`
  - Dex has the issuer `https://pm.localhost:8443/dex` and the redirect URI `https://pm.localhost:8443/auth/callback`.
- With `PM_DEV_HTTPS_PORT=<port>`, every one of these values uses `<port>`. The container port of the proxy is also `<port>`, so the containers reach the issuer at the same URL as the browser (LOCAL-01, "a single exact issuer hostname reachable by browser and containers").
- `deploy/nginx/dev.conf` becomes `deploy/nginx/dev.conf.template` with `listen ${PM_DEV_HTTPS_PORT} ssl;`. The `proxy-dev` stage copies it to `/etc/nginx/templates/pm-dev.conf.template`, sets `PM_DEV_HTTPS_PORT=8443` and limits `NGINX_ENVSUBST_FILTER` to this one variable.
- `deploy/dex/config.dev.yaml` uses `{{ getenv "PM_DEV_HTTPS_PORT" "8443" }}` in the issuer and in the redirect URI. Nothing else changes.
- `pm.operator.dev_seed`:
  - `dex_issuer(port)` gives `https://pm.localhost:<port>/dex`. `DEX_ISSUER` stays `dex_issuer(8443)`.
  - `is_dex_issuer(issuer)` is true only when the issuer is exactly `dex_issuer(port)` for a port from 1 to 65535.
  - `seed_roles()`, `seed_fixture()` and `seed_demo()` take the issuer. `dev-seed` passes `PM_OIDC_ISSUER`.
- `dev-seed` refuses to run outside development, or when `PM_OIDC_ISSUER` is not a Dex issuer by `is_dex_issuer()`. The exit status and the message do not change.
- `pm.config` does not change. `DEVELOPMENT_ISSUERS` stays the default issuer. The production start-up check still refuses every `localhost` issuer and redirect URI.
- Make targets:

| Target | What it does |
|---|---|
| `make e2e-dev` | Runs the browser smoke test against a throwaway stack, then removes it |
| `make e2e-clean` | Removes the containers, networks, volumes and image tags of earlier smoke test runs, for example after a `kill -9` |

### The run of `make e2e-dev`
1. Check the tools: `docker`, `docker compose` and `openssl`.
2. Make the run name `pm-app-e2e-<12 hex digits>`. The Compose project, the image tag `e2e-<12 hex digits>` and the temporary folder use it. The run script refuses a project name that does not start with `pm-app-e2e-`.
3. Choose a free loopback port. The run script refuses `8443`. `PM_E2E_HTTPS_PORT` can set the port.
4. Make a temporary folder (mode 700) with:
   - a throwaway CA, a certificate for `pm.localhost` and a certificate for the database host `db`. The run script deletes the CA key after it signs the two certificates
   - an env file (mode 600) with random passwords for the database roles.
5. Build the runner image `pm-app-e2e-playwright:e2e-<id>` from `e2e/Dockerfile`. The image runs `npm ci` and `playwright install --with-deps --only-shell chromium`. The browser is in the Docker build cache, outside the repository.
6. Run every `docker compose` command with `-p <project>`, `-f deploy/compose/compose.yaml -f e2e/compose.e2e.yaml` and the temporary env file. The child process gets only `PATH`, `HOME` and the Docker connection variables, so no `PM_*` value of the shell changes the model.
7. Build the `dev` images with the unique tag `e2e-<id>`.
8. Start the database `db`: PostgreSQL 17, the pinned test image of `api/tests/conftest.py`, TLS with the throwaway certificate, data on `tmpfs`. The Compose network gets a random `/24` prefix. The run script tries another prefix when the prefix overlaps another network.
9. Create the runtime login role through `psql` on standard input.
10. Run `migrate` and `dev-seed` as in the README, with `sslmode=verify-full` and `PM_DATABASE_CA_FILE`.
11. Start the `dev` profile and wait until the proxy answers `/dex/.well-known/openid-configuration`, `/auth/signed-out` and `/` over TLS with the throwaway CA.
12. Run the runner image with `--network host`, the host user, a tmpfs `HOME`, the throwaway CA (read-only) and `PM_E2E_BASE_URL=https://pm.localhost:<port>`. Its entry point `e2e/run-tests.sh` makes the NSS database, then runs `playwright test`.
13. Always, also after a failure or an interrupt:
    - on a failure, write the Compose logs to `e2e/test-results/stack.log`
    - `docker compose down --volumes --remove-orphans`
    - remove the runner container, the image tags of the run and the temporary folder
    - check that no container, network or volume with the project label remains, and no image with the run tag. A leftover fails the run.

### Inputs / outputs
- Inputs: none from the developer's credentials. The run script never reads `~/.config/pm-app/dev.env`, `.dev-certs/` or the mkcert root.
- Outputs:
  - the Playwright `list` report: one line for each test with its result and time
  - on a failure: the trace and the screenshot under `e2e/test-results/playwright/`, and `stack.log` under `e2e/test-results/` (git-ignored). The run script prints this path.
- Error handling:
  - A missing tool stops the run before any Docker command, with the tool name.
  - An occupied port given in `PM_E2E_HTTPS_PORT`, or the port `8443`, stops the run before any Docker command.
  - A failed step stops the run with the step name and the exit status. The cleanup still runs.
  - The exit status is 0 only when every test passes and the cleanup leaves nothing.

### The tests
All tests use roles, labels and visible text (`getByRole`, `getByLabel`, `getByText`), not CSS selectors. They wait for page states, never for a fixed time. Each test uses a new browser context.

- `sign-in.spec.ts`: for each of `admin`, `owner`, `contributor` and `viewer`:
  1. Open the origin and select "Sign in". Dex shows its login form.
  2. Sign in with the README email and password.
  3. The page shows "Signed in as <user> (<role>)".
  4. In the same browser, open `/api/v1/projects` and `/api/v1/teams`. The names agree with section 6.2 of the gate record, plus the demo projects of README "Demo slice". For `viewer`, each team has only `id`, `name` and `retired`.
  5. Select "Sign out". The browser shows `/auth/signed-out` with "Signed out" and "You are signed out of the service."
- `walk-through.spec.ts`:
  - As `contributor`: create a project and open its board. Create a task with the responsible team Platform. Move it to Blocked, reload and see the same state.
  - As `viewer`: no "Create project" button and no project link. A board address shows "You do not have access to this board.", with no "Create task" and no "Move to".
- `back-after-sign-out.spec.ts`: as `contributor`, open the list and a board, then the list again. Sign out. Then select Back until the browser leaves the application. On each page:
  - no "Signed in as" and no "Sign out"
  - no project name and no card title of the session
  - empty `localStorage` and `sessionStorage`
  - `GET /api/v1/me` gives 401.
  - A recorder in the page reports the page text after every change. No report after the first Back holds a project name or a card title.

Playwright runs one worker. `walk-through` depends on `sign-in`, because the new project of the walk-through changes the lists of the sign-in test.

### Examples
```bash
make e2e-dev
PM_E2E_HTTPS_PORT=18443 make e2e-dev   # a fixed port
make e2e-clean                         # after an interrupted run
```

## Acceptance criteria
- AC1: `PM_DEV_HTTPS_PORT` unset gives the same `dev` model as before: the published port `127.0.0.1:8443:8443`, the issuer `https://pm.localhost:8443/dex` and the redirect URI `https://pm.localhost:8443/auth/callback`. A custom port changes the published port, the container port, the issuer and the redirect URI, and nothing else. A value that is not a port stops `docker compose config`. No other profile gets the variable.
- AC2: The Dex configuration gives the issuer and the redirect URI of `PM_DEV_HTTPS_PORT`, with the default `8443`. A Dex container with a custom port shows that issuer in its discovery document. The `proxy-dev` image passes `nginx -t`, and listens on the default and on a custom port. The template has no other variable.
- AC3: `dev-seed` maps the synthetic users under the Dex issuer of any valid port. It refuses an issuer with another host, scheme, path, a trailing slash, a query, user information, no port or port 0, as before.
- AC4: The run script uses these values:
  - a project name that starts with `pm-app-e2e-`
  - a unique image tag that is not `local`
  - a port that is not `8443`
  - a child environment without `PM_*` values of the shell.

  It never reads the developer's env file, `.dev-certs/` or the mkcert root. The database is a PostgreSQL 17 test container with TLS. The URLs use `sslmode=verify-full`.
- AC5: After a pass, a failure or an interrupt, the run removes its temporary folder. It also removes every container, network, volume and image tag of the run. It checks this and fails when something remains. `make e2e-clean` removes the leftovers of earlier runs and touches no other Compose project.
- AC6: The browser trusts the throwaway CA through a temporary NSS database in the runner container. No file of the smoke test turns off a certificate check: no `ignoreHTTPSErrors`, no `--ignore-certificate-errors` and no `NODE_TLS_REJECT_UNAUTHORIZED`.
- AC7: The sign-in test passes for the four synthetic users. It checks the Dex login form and the name and role on the page. It checks the project and team lists of section 6.2, plus the demo projects. It ends with sign-out to `/auth/signed-out`.
- AC8: The walk-through test passes. As `contributor`: create project, open board, create task with a team, move it, reload, same state. As `viewer`: no Create project, no board link, no Move to, and the access message on a board address.
- AC9: The Back test passes. After sign-out, Back shows no signed-in content and no user data. No page text after the first Back holds a project name or a card title.
- AC10: `make test` and CI do not run the Playwright tests. pytest does not collect `e2e/`, and the CI workflow does not name `e2e`. A test in `make test` checks this.
- AC11: `make e2e-dev` writes one result line for each test with its time. On a failure, it prints where the trace, the screenshot and `stack.log` are. `e2e/test-results/` and `e2e/playwright-report/` are git-ignored.
- AC14: Playwright is pinned exactly (`@playwright/test` 1.65.2, with `playwright` and `playwright-core` 1.65.2 in the lock file). The runner image installs Chromium only, and uses only base images that the root `Dockerfile` pins.
- AC12: README "Browser smoke test" gives the prerequisites, the command, what it checks and where the failure files are. It says that the run never touches the development database or a running development stack. README "Profiles and optional variables" names `PM_DEV_HTTPS_PORT`.
- AC13: The test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet. "Follow-ups" gives the DEC-38 wording, the ARCHITECTURE.md lines, the gate record notes and the CI job.

## Security considerations
- Auth/authz impact:
  - `dev-seed` accepts the Dex issuer of any port on `pm.localhost`. It still runs only with `PM_ENVIRONMENT=development`. It still maps users by the issuer and subject pair, never by email.
  - The production start-up checks do not change. They refuse every `localhost` issuer and redirect URI in production.
  - The API, the session rules and the access model do not change.
- Input handling or injection risk:
  - `PM_DEV_HTTPS_PORT` goes into the Nginx `listen` line and into the Dex configuration. The same value is in the Compose `ports` entry, and Compose refuses a value that is not a port. A value with a `;` or a space therefore never reaches Nginx.
  - The Nginx template replaces only `PM_DEV_HTTPS_PORT` (`NGINX_ENVSUBST_FILTER`). The Nginx variables, for example `$host`, stay.
  - The run script passes every command as an argument list, with no shell. The runtime role password goes to `psql` on standard input, not on the command line.
- Secrets or credential handling:
  - The run script makes new random database passwords for each run. They are only in the env file (mode 600) of the temporary folder, and the cleanup deletes it.
  - The run script never reads `~/.config/pm-app/dev.env`, so it cannot connect to `pm_app_dev`.
  - The Dex passwords and the client secret are the public development values of the README.
  - The throwaway CA key stays in the temporary folder. The browser trusts the CA only in the temporary NSS database. The run does not change any trust store of the host.
- Data exposure or privacy impact: none. The test data is synthetic. Traces and screenshots hold synthetic data only, in a git-ignored folder.
- File system access impact: the run writes a temporary folder under the system temporary directory and `e2e/test-results/`. The runner container writes only `e2e/test-results/`, as the host user, and its tmpfs `HOME`.
- Network or external service impact:
  - The stack publishes one port on `127.0.0.1` only.
  - The first image build downloads Debian packages, the npm packages and the Chromium headless shell from the Playwright download server.
  - The runner container uses the host network, because Chromium resolves `pm.localhost` to the loopback address itself. It reaches only the URL of the run. The tests never name port 8443.
  - The run does not stop, restart or reuse David's containers, network or volumes. It does not use port 8443.
- Dependency or supply-chain impact:
  - One new npm package, `@playwright/test` 1.65.2, with its exact lock file. It pulls `playwright` and `playwright-core` at the same version. It is not in the application images (`.dockerignore` is an allowlist). It is not a dependency of `web/`.
  - `make security` runs `npm audit` on `e2e/package-lock.json`. It reads the lock file only and installs nothing.
  - The runner image uses the pinned Node image and the pinned BuildKit frontend of the root `Dockerfile`. The Debian packages of `certutil` and of the Chromium libraries are not pinned. They come from the Debian release of the pinned base image.
- Certificate checks: the browser keeps the full certificate check. The test never sets `ignoreHTTPSErrors` and never adds `--ignore-certificate-errors`.
- Security notes for reviewers/testers:
  - Check that no command of the run script names the project `pm-app` without the `-e2e-` part.
  - Check that the cleanup removes only labelled objects of `pm-app-e2e-*` projects and image tags `e2e-*`.

## Edge cases
- The run is interrupted with Ctrl-C or `SIGTERM`: the cleanup runs. A `kill -9` leaves objects. `make e2e-clean` removes them.
- Two runs at the same time: each has its own project, tag, port, network and folder. `make e2e-clean` also removes a running run. The README says so.
- The random network prefix overlaps a network: the run tries another prefix, at most 20 times.
- The free port is taken between the choice and the start: Compose fails, the cleanup runs, and a second run picks another port.
- The developer's shell sets `PM_DEV_HTTPS_PORT=8443` or `PM_DATABASE_URL`: the child environment of Compose does not hold them.
- The runner image is not in the build cache: the first run builds it. Without network access, the build fails and the cleanup runs.
- Playwright empties its output folder at the start. The output folder is `e2e/test-results/playwright`, not the mount point itself.
- A Dex login form without a `label` element for the email field: the test finds the field by its accessible name.

## Test guidance
- AC1 -> `tests/test_compose_config.py`: `test_published_ports`, `test_api_dev_identity`, `test_dev_https_port_custom`, `test_dev_https_port_only_in_dev`, `test_adversarial_dev_https_port_not_a_port`
- AC2 -> `tests/test_dex_config.py`: `test_config_issuer_and_client`, `test_config_port_template`, `test_discovery_issuer_custom_port`. `tests/test_nginx_config.py::test_dev_routes`, `test_dev_template_has_one_variable`. `tests/test_proxy_image.py`: `test_dev_config_passes_nginx_t`, `test_dev_proxy_listens_on_custom_port`. `tests/test_dockerfile.py::test_proxy_dev_template`
- AC3 -> `api/tests/test_operator.py`: `test_dev_seed_custom_port_issuer`, `test_dev_seed_refused`, `test_is_dex_issuer`
- AC4 -> `tests/test_e2e_runner.py`: `test_project_name`, `test_refuses_main_project`, `test_image_tag`, `test_port_choice`, `test_adversarial_port_refused`, `test_child_environment`, `test_env_file`, `test_never_reads_developer_files`, `test_compose_command`, `test_runner_command`, `test_e2e_compose_model`, `test_e2e_database_service`
- AC5 -> `tests/test_e2e_runner.py`: `test_cleanup_runs_after_failure`, `test_leftover_check`, `test_clean_selects_only_e2e_projects`. The runs of `make e2e-dev` in the PR draft
- AC6 -> `tests/test_e2e_runner.py`: `test_no_certificate_bypass`, `test_adversarial_certificate_bypass_detected`. The runs of `make e2e-dev`
- AC7 -> `e2e/tests/sign-in.spec.ts`. `tests/test_e2e_runner.py`: `test_playwright_projects`, `test_tests_use_roles_and_no_sleep`
- AC8 -> `e2e/tests/walk-through.spec.ts`
- AC9 -> `e2e/tests/back-after-sign-out.spec.ts`
- AC10 -> `tests/test_e2e_runner.py::test_e2e_not_in_make_test_or_ci`
- AC11 -> `tests/test_e2e_runner.py::test_report_and_failure_files`, `test_failure_paths_are_ignored`
- AC12 -> `tests/test_workflow_docs.py::test_readme_browser_smoke_test`
- AC13 -> review of the documents, and `.github/scripts/validate_pr.py` on the PR draft
- AC14 -> `tests/test_e2e_runner.py::test_playwright_pinned_exactly`

## Follow-ups
- DEC-38 wording for the docs packet (07-decision-register): "DEC-38 · Browser test tool. Selected (C) by David on 2026-12-06. Playwright (`@playwright/test`) is the browser test tool under DEC-11. The version is pinned exactly, 1.65.x line from packet 015. Scope: local smoke tests of the sign-in, the demo slice and the browser state after sign-out, with Chromium only. CI and other browsers need a later packet."
- ARCHITECTURE.md lines for the docs packet:
  - section 3 (technology): Playwright 1.65.2, test tool only, in `e2e/`, not in an image (DEC-38)
  - section 12.8, "Local values": the port of the local origin is `PM_DEV_HTTPS_PORT`, default 8443. The issuer and the redirect URI follow it
  - section 12.8, "Operator commands": `dev-seed` needs the Dex issuer of the configured port.
- Gate record notes for the docs packet (`docs/reviews/gate-i2-evidence.md`):
  - section 6.2 does not list the demo projects of packet 012. Every user also sees Website relaunch. `admin`, `owner` and `contributor` also see Data warehouse
  - the N-017 row can cite the result of `back-after-sign-out.spec.ts` as browser evidence for Back after sign-out. Two tabs, Forward and an account switch stay without browser evidence.
- A CI job for `make e2e-dev`. It needs Docker for the PostgreSQL 17 test container and the runner image. The browser adds about 300 MB to the runner image. A run takes several minutes without a cache. A Docker layer cache keyed on `e2e/package-lock.json` is recommended.
- Dependabot for `npm` in `/e2e`, and the matching file list in the Dependabot exception of `.github/scripts/validate_pr.py` and `AGENTS.md`.
- Possibly, Playwright tests for two tabs, Forward and an account switch (AT-108).

## Decision log
- 2026-12-06: David's decision 2026-12-06 (to be recorded as DEC-38: Playwright as a test tool under DEC-11) selects Playwright.
- 2026-12-06: `e2e/` is a separate npm package, not a part of `web/`. Reasons:
  - `web/package.json` holds the agreed library list of DEC-11, and `tests/test_web_config.py` checks it. A browser tool is not a part of the web bundle.
  - The web image build runs `npm ci` on `web/package-lock.json`. A Playwright entry there grows the image build.
  - `make sync` and CI install `web/` only. They need no Playwright.
- 2026-12-06: the issuer follows the port. The browser and the containers must use one exact issuer (LOCAL-01). A different host port with the issuer of port 8443 sends the browser to David's Dex.
- 2026-12-06: `dev-seed` accepts the Dex issuer of any port, by its exact form. Rejected: a new operator setting for the port. The form check is simpler, and the issuer is already a setting.
- 2026-12-06: `pm.config.DEVELOPMENT_ISSUERS` does not change. In production, the `localhost` rule already refuses every port. A change there changes an API start-up check, which is out of scope.
- 2026-12-06: the throwaway database is a service of the e2e Compose project in `e2e/compose.e2e.yaml`, not a testcontainers container. One `docker compose down --volumes` then removes it with the stack. It is a test container, as in the packet 011 Docker test, so DEC-31.5 holds for the `dev` profile.
- 2026-12-06: a throwaway CA for each run, not the mkcert root. The run then needs no `make dev-certs`, does not read `.dev-certs/` and does not change a trust store of the host.
- 2026-12-06: the run script is Python with the standard library only, run through `uv run`. A `finally` block cleans up after every exit, and pytest can test its functions without Docker.
- 2026-12-06: Playwright runs in a runner image, not on the host. The development host is a server without the GTK and audio libraries of Chromium (`libatk-1.0`, `libatk-bridge-2.0`, `libatspi`, `libXdamage`, `libasound`). `playwright install-deps` needs root. The runner image installs them at build time, so every Docker host can run the smoke test. It also removes Node and `certutil` from the host prerequisites, and it is the base for the later CI job.
- 2026-12-06: the runner container uses the host network. Chromium resolves `*.localhost` to its own loopback address. On a Compose network, it therefore cannot reach `pm.localhost`. A resolver rule is a second, browser-only change of name resolution.
