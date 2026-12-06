# Browser smoke test with Playwright

**Spec file:** `docs/specs/015-e2e-smoke.md`  
**Spec slug:** e2e-smoke  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-06

## Problem statement
- Problem: three browser checks are manual now:
  - the clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6.1, steps 5-9
  - the README "Demo walk-through" of the DEC-36 slice
  - the N-017 check: after sign-out, the browser Back button shows no signed-in content and no user data (DEC-29.5, AC-29 C part).
- David (product owner) decided on 2026-12-06 to add a Playwright browser smoke test. A later docs packet records this decision as DEC-38: Playwright as a test tool under DEC-11.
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
- The runner image `e2e/Dockerfile`. It holds Playwright, the full Chromium with its system libraries, `certutil` and a TCP pass-through (`e2e/forward.mjs`).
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
- Chromium resolves `pm.localhost` and every other `*.localhost` name to the loopback address by itself. The host resolver is not used. The runner container therefore forwards its own loopback port to the proxy (`e2e/forward.mjs`).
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
1. Make sure that these tools are on the host: `docker`, `docker compose` and `openssl`.
2. Make the run name `pm-app-e2e-<12 hex digits>`. The Compose project, the image tag `e2e-<12 hex digits>` and the temporary folder use it. The run script refuses a project name that does not start with `pm-app-e2e-`.
3. Choose a free loopback port. The run script refuses `8443`. `PM_E2E_HTTPS_PORT` can set the port.
4. Make a temporary folder (mode 700) with:
   - a throwaway CA, a certificate for `pm.localhost` and a certificate for the database host `db`. The run script deletes the CA key after it signs the two certificates
   - an env file (mode 600) with random passwords for the database roles.
5. Build the runner image `pm-app-e2e-playwright:e2e-<id>` from `e2e/Dockerfile`. The image runs `npm ci` and `playwright install --with-deps --no-shell chromium`, so it holds the full Chromium, not the headless shell. The browser is in the Docker build cache, outside the repository.
6. Run every `docker compose` command with `-p <project>`, `-f deploy/compose/compose.yaml -f e2e/compose.e2e.yaml` and the temporary env file. The child process gets only `PATH`, `HOME` and the Docker connection variables, so no `PM_*` value of the shell changes the model.
7. Build the `dev` images with the unique tag `e2e-<id>`.
8. Start the database `db`: PostgreSQL 17, the pinned test image of `api/tests/conftest.py`, TLS with the throwaway certificate, data on `tmpfs`. The Compose network gets a random `/24` prefix. The run script tries another prefix when the prefix overlaps another network.
9. Create the runtime login role through `psql` on standard input.
10. Run `migrate` and `dev-seed` as in the README, with `sslmode=verify-full` and `PM_DATABASE_CA_FILE`.
11. Start the `dev` profile and wait until the proxy answers `/dex/.well-known/openid-configuration`, `/auth/signed-out` and `/` over TLS with the throwaway CA.
12. Run the runner image on the network of the run's Compose project, with the host user, a tmpfs `HOME` and the throwaway CA (read-only). `PM_E2E_BASE_URL` is `https://pm.localhost:<port>`. Its entry point `e2e/run-tests.sh` does these steps:
    - It makes the NSS database.
    - It starts `e2e/forward.mjs`. That script forwards `127.0.0.1:<port>` in the container to `proxy-dev:<port>`. It passes bytes only, so TLS stays between Chromium and Nginx.
    - It runs `playwright test`.
13. Always, also after a failure or an interrupt, the cleanup does these steps. Each step is independent: a failed step is recorded, and the next step still runs. SIGINT and SIGTERM wait until the cleanup ends.
    - On a failure, it writes the Compose logs to `e2e/test-results/<run id>/stack.log`.
    - It removes the runner container.
    - It runs `docker compose down --volumes --remove-orphans`.
    - It removes the labelled containers, networks and volumes, and the image tags of the run.
    - In its own `finally`, it removes the temporary folder with the passwords and the CA files.
    - It makes sure that no container, network or volume with the project label remains, no image with the run tag and no temporary folder. An object that it cannot list counts as remaining.
    - A remaining object, a failed step or a waiting signal fails the run. The output lists each one.
14. `make e2e-clean` lists every smoke test project, image tag and temporary folder, and removes them. Then it lists them again.
    - Each listing is independent: the container, network, volume and image listings, and the folder listing. A failed listing is recorded, and the other listings still run.
    - The folder listing needs no Docker. When Docker fails, the command still removes the temporary folders with the credentials.
    - It exits 1 with the list when anything remains, a listing failed or a removal failed.
    - It keeps the result folders in `e2e/test-results/`. They are not Docker objects and hold no secret.

### Inputs / outputs
- Inputs: none from the developer's credentials. The run script never reads `~/.config/pm-app/dev.env`, `.dev-certs/` or the mkcert root.
- Outputs:
  - the Playwright `list` report: one line for each test with its result and time
  - the result folder of the run, `e2e/test-results/<run id>/`. Git ignores `e2e/test-results/`. The run script prints the path at the start.
  - on a failure: the trace and the screenshot under `e2e/test-results/<run id>/playwright/`, and `stack.log` under `e2e/test-results/<run id>/`. The FAILED message names this folder.
  - The result folders stay after the run, for debugging. Each run writes only into its own folder, so two runs at the same time keep their own files.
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
- `back-after-sign-out.spec.ts`: as `contributor`, sign in and open a board by client routing. Then open the list and the board again as full page loads (`page.goto`). Sign out. Then select Back until the browser leaves the application. On each page:
  - no "Signed in as" and no "Sign out"
  - no project name and no card title of the session
  - empty `localStorage` and `sessionStorage`
  - `GET /api/v1/me` gives 401.
- A recorder in every document reports `pagehide` and `pageshow` with `persisted`. It also reports the page text at the first frame after `pageshow`, and after every change. No report after the first Back holds a forbidden text. The `pageshow` report itself is not a leak, because the page has not painted yet.
- The forbidden texts (`e2e/tests/leaks.ts`, review round 4) are these:
  - the project names and the task titles of the session
  - the user bar of the user under test as rendered: "Signed in as", the name, the e-mail address and the role label
  - "Sign out" and the sign-out error "Sign-out failed. Try again."
  - the screen controls "Create project", "Create task" and "All projects".
- The forbidden texts come from the constants of `e2e/tests/support.ts`, which the sign-in steps use. The match is case-exact, as the page renders the texts.
- `leak-check.spec.ts` is the negative control. Playwright serves static pages through a route, so it needs no stack and no network:
  - a page with only the user bar fails the leak check
  - a page that shows the user bar for one frame and then the signed-out shell fails it
  - a page with only the signed-out shell passes it.
- The Back test depends on `leak-check`, so it runs only when the control passes.
- The test records the restore path of each Back step:
  - `back-forward-cache`: a `pageshow` with `persisted` true
  - `new-document`: a new document from the HTTP cache or the network
  - `same-document`: a `pushState` entry of the current document.
- For each step, the test also records the navigation entry, `notRestoredReasons` and the reasons of the DevTools event `Page.backForwardCacheNotUsed`. The web API masks the internal reasons, so the DevTools event names them.
- The first Back goes to the list, a full page load. It must come from the back-forward cache, or name page reasons why not. A set-up reason, for example `BackForwardCacheDisabledByCommandLine` or `BackForwardCacheDisabledForDelegate`, fails the test.
- Only this Playwright project drops the Playwright default switch `--disable-back-forward-cache` (`ignoreDefaultArgs`). The Chromium headless shell has no back-forward cache, so all tests use the full Chromium in new headless mode (`channel: "chromium"`). Back waits for the commit only, because a restored page fires no `load` event.

Playwright runs one worker. `walk-through` depends on `sign-in`, because the new project of the walk-through changes the lists of the sign-in test.

### Examples
```bash
make e2e-dev
PM_E2E_HTTPS_PORT=18443 make e2e-dev   # a fixed port
make e2e-clean                         # after an interrupted run
```

## Acceptance criteria
- AC1: `PM_DEV_HTTPS_PORT` unset gives the same `dev` model as before: the published port `127.0.0.1:8443:8443`, the issuer `https://pm.localhost:8443/dex` and the redirect URI `https://pm.localhost:8443/auth/callback`. A custom port changes the published port, the container port, the issuer and the redirect URI, and nothing else. A value that is not one port stops `docker compose config`, for example a range, a colon or a space. The `proxy-dev` start-up check refuses 0, 65536 and a leading zero. No other profile gets the variable.
- AC2: The Dex configuration gives the issuer and the redirect URI of `PM_DEV_HTTPS_PORT`, with the default `8443`. A Dex container with a custom port shows that issuer in its discovery document. The `proxy-dev` image passes `nginx -t`, and listens on the default and on a custom port. The template has no other variable.
- AC3: `dev-seed` maps the synthetic users under the Dex issuer of any valid port. It refuses an issuer with another host, scheme, path, a trailing slash, a query, user information, no port or port 0, as before.
- AC4: The run script uses these values:
  - a project name that starts with `pm-app-e2e-`
  - a unique image tag that is not `local`
  - a port that is not `8443`
  - a child environment without `PM_*` values of the shell.

  It never reads the developer's env file, `.dev-certs/` or the mkcert root. The database is a PostgreSQL 17 test container with TLS. The URLs use `sslmode=verify-full`.
- AC5: After a pass, a failure or an interrupt, the run removes its temporary folder. A failed cleanup step, a second signal or a Docker error does not stop the later steps. It also removes every container, network, volume and image tag of the run. Then it lists what remains, the folder included. It fails when something remains or when Docker cannot list it. `make e2e-clean` removes the leftovers of earlier runs and lists them again. It fails when something remains or a listing failed. It touches no other Compose project. A failed Docker listing does not stop the removal of the temporary folders.
- AC6: The browser trusts the throwaway CA through a temporary NSS database in the runner container. No file of the smoke test turns off a certificate check: no `ignoreHTTPSErrors`, no `--ignore-certificate-errors` and no `NODE_TLS_REJECT_UNAUTHORIZED`.
- AC7: The sign-in test passes for the four synthetic users. It tests the Dex login form and the name and role on the page. It compares the project and team lists with section 6.2, plus the demo projects. It ends with sign-out to `/auth/signed-out`.
- AC8: The walk-through test passes. As `contributor`: create project, open board, create task with a team, move it, reload, same state. As `viewer`: no Create project, no board link, no Move to, and the access message on a board address.
- AC9: The Back test passes with the back-forward cache on. After sign-out, Back shows no signed-in content and no user data. No page text after the first Back holds a project name, a card title or a signed-in text of the user bar. A static negative control proves that a frame with only the user bar fails. The test records the restore path of each Back step. It fails when the first Back neither comes from the back-forward cache nor names a page reason.
- AC10: `make test` and CI do not run the Playwright tests. pytest does not collect `e2e/`, and the CI workflow does not name `e2e`. A test in `make test` proves this.
- AC11: `make e2e-dev` writes one result line for each test with its time. On a failure, it prints the result folder of the run, `e2e/test-results/<run id>/`, with the trace, the screenshot and `stack.log`. Two runs at the same time never write into the same folder. `e2e/test-results/` and `e2e/playwright-report/` are git-ignored.
- AC14: Playwright is pinned exactly (`@playwright/test` 1.65.2, with `playwright` and `playwright-core` 1.65.2 in the lock file). The runner image installs Chromium only, and uses only base images that the root `Dockerfile` pins.
- AC12: README "Browser smoke test" gives the prerequisites, the command, what it tests and where the failure files are. It says that the run never touches the development database or a running development stack. README "Profiles and optional variables" names `PM_DEV_HTTPS_PORT`.
- AC13: The test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet. "Follow-ups" gives the DEC-38 wording, the ARCHITECTURE.md lines, the gate record notes and the CI job.

## Security considerations
- Auth/authz impact:
  - `dev-seed` accepts the Dex issuer of any port on `pm.localhost`. It still runs only with `PM_ENVIRONMENT=development`. It still maps users by the issuer and subject pair, never by email.
  - The production start-up checks do not change. They refuse every `localhost` issuer and redirect URI in production.
  - The API, the session rules and the access model do not change.
- Input handling or injection risk:
  - `PM_DEV_HTTPS_PORT` goes into the Nginx `listen` line and into the Dex configuration. The same value is the `target` of the long Compose port syntax, which must be one integer. Compose therefore refuses a range, a colon, a space or a `;`. The `proxy-dev` start-up check `05-pm-check-dev-port.sh` refuses 0, 65536 and a leading zero.
  - The Nginx template replaces only `PM_DEV_HTTPS_PORT` (`NGINX_ENVSUBST_FILTER`). The Nginx variables, for example `$host`, stay.
  - The run script passes every command as an argument list, with no shell. The runtime role password goes to `psql` on standard input, not on the command line.
- Secrets or credential handling:
  - The run script makes new random database passwords for each run. They are only in the env file (mode 600) of the temporary folder, and the cleanup deletes it.
  - The run script never reads `~/.config/pm-app/dev.env`, so it cannot connect to `pm_app_dev`.
  - The Dex passwords and the client secret are the public development values of the README.
  - The throwaway CA key stays in the temporary folder. The browser trusts the CA only in the temporary NSS database. The run does not change any trust store of the host.
- Data exposure or privacy impact: none. The test data is synthetic. Traces and screenshots hold synthetic data only, in a git-ignored folder.
- File system access impact: the run writes a temporary folder under the system temporary directory and its result folder `e2e/test-results/<run id>/`. The runner container writes only that result folder, as the host user, and its tmpfs `HOME`.
- Network or external service impact:
  - The stack publishes one port on `127.0.0.1` only.
  - The first image build downloads Debian packages, the npm packages and the full Chromium from the Playwright download server.
  - The runner container joins only the network of the run's Compose project. It cannot reach the host loopback or port 8443. The pass-through `e2e/forward.mjs` forwards bytes only, so the browser keeps the full certificate check.
  - The run does not stop, restart or reuse David's containers, network or volumes. It does not use port 8443.
- Dependency or supply-chain impact:
  - One new npm package, `@playwright/test` 1.65.2, with its exact lock file. It pulls `playwright` and `playwright-core` at the same version. It is not in the application images (`.dockerignore` is an allowlist). It is not a dependency of `web/`.
  - `make security` runs `npm audit` on `e2e/package-lock.json`. It reads the lock file only and installs nothing.
  - The runner image uses the pinned Node image and the pinned BuildKit frontend of the root `Dockerfile`. The Debian packages of `certutil` and of the Chromium libraries are not pinned. They come from the Debian release of the pinned base image.
- Certificate checks: the browser keeps the full certificate check. The test never sets `ignoreHTTPSErrors` and never adds `--ignore-certificate-errors`.
- Security notes for reviewers/testers:
  - Make sure that no command of the run script names the project `pm-app` without the `-e2e-` part.
  - Make sure that the cleanup removes only labelled objects of `pm-app-e2e-*` projects and image tags `e2e-*`.

## Edge cases
- The run is interrupted with Ctrl-C or `SIGTERM`: the cleanup runs. A `kill -9` leaves objects. `make e2e-clean` removes them.
- Two runs at the same time: each has its own project, tag, port, network, temporary folder and result folder. `make e2e-clean` also removes a running run. The README says so.
- The random network prefix overlaps a network: the run tries another prefix, at most 20 times.
- The free port is taken between the choice and the start: Compose fails, the cleanup runs, and a second run picks another port.
- The developer's shell sets `PM_DEV_HTTPS_PORT=8443` or `PM_DATABASE_URL`: the child environment of Compose does not hold them.
- The runner image is not in the build cache: the first run builds it. Without network access, the build fails and the cleanup runs.
- A value `PM_DEV_HTTPS_PORT=18443-18444` or `18443:18443`: Compose stops. A value `0`, `65536` or `08443`: the `proxy-dev` start-up check stops the proxy.
- A second Ctrl-C or `SIGTERM` during the cleanup: the cleanup records it and goes on. The run then fails.
- A Docker error during the cleanup: the cleanup records it and goes on. The temporary folder still goes.
- A restored page from the back-forward cache fires no `load` event. Back therefore waits for the commit, then for the signed-out page state.
- Playwright empties its output folder at the start. The output folder is `e2e/test-results/<run id>/playwright`, not the mount point itself. It never empties the folder of another run.
- Docker answers no listing during `make e2e-clean`: the command still removes the temporary folders and exits 1 with each failed listing.
- A Dex login form without a `label` element for the email field: the test finds the field by its accessible name.
- A developer changes `PM_DEV_HTTPS_PORT` on a database that already holds the sample data. The Dex issuer changes, so the synthetic users get new identities. `dev-seed` does not move the fixture grants to them. A port change of the `dev` profile therefore needs a fresh database. The README says so. `make e2e-dev` always uses a fresh throwaway database.

## Test guidance
- AC1 -> `tests/test_compose_config.py`: `test_published_ports`, `test_api_dev_identity`, `test_dev_https_port_custom`, `test_dev_https_port_only_in_dev`, `test_dev_https_port_long_syntax`, `test_adversarial_dev_https_port_not_a_port`. `tests/test_proxy_image.py::test_adversarial_dev_proxy_refuses_bad_port`
- AC2 -> `tests/test_dex_config.py`: `test_config_issuer_and_client`, `test_config_port_template`, `test_discovery_issuer_custom_port`. `tests/test_nginx_config.py::test_dev_routes`, `test_dev_template_has_one_variable`. `tests/test_proxy_image.py`: `test_dev_config_passes_nginx_t`, `test_dev_proxy_listens_on_custom_port`. `tests/test_dockerfile.py::test_proxy_dev_template`
- AC3 -> `api/tests/test_operator.py`: `test_dev_seed_custom_port_issuer`, `test_dev_seed_refused`, `test_is_dex_issuer`
- AC4 -> `tests/test_e2e_runner.py`: `test_project_name`, `test_refuses_main_project`, `test_image_tag`, `test_port_choice`, `test_adversarial_port_refused`, `test_child_environment`, `test_env_file`, `test_never_reads_developer_files`, `test_compose_command`, `test_runner_command`, `test_e2e_compose_model`, `test_e2e_database_service`
- AC5 -> `tests/test_e2e_runner.py`: `test_clean_all_continues_after_a_failed_container_listing`, `test_clean_all_continues_after_a_failed_image_listing`, `test_clean_all_removes_folders_without_docker`, `test_cleanup_runs_after_failure`, `test_leftover_check`, `test_clean_selects_only_e2e_projects`, `test_cleanup_continues_after_a_failed_step`, `test_cleanup_continues_after_a_log_write_error`, `test_cleanup_defers_a_signal`, `test_cleanup_reports_a_folder_that_remains`, `test_cleanup_reports_an_unchecked_kind_and_tag`, `test_clean_all_passes_on_an_empty_host`, `test_clean_all_fails_when_something_remains`. The runs of `make e2e-dev` in the PR draft
- AC6 -> `tests/test_e2e_runner.py`: `test_no_certificate_bypass`, `test_adversarial_certificate_bypass_detected`. The runs of `make e2e-dev`
- AC7 -> `e2e/tests/sign-in.spec.ts`. `tests/test_e2e_runner.py`: `test_playwright_projects`, `test_tests_use_roles_and_no_sleep`
- AC8 -> `e2e/tests/walk-through.spec.ts`
- AC9 -> `e2e/tests/back-after-sign-out.spec.ts`, `e2e/tests/leak-check.spec.ts`. `tests/test_e2e_runner.py`: `test_back_project_allows_the_back_forward_cache`, `test_signed_in_texts_match_the_app`, `test_leak_check_covers_the_user_bar`, `test_adversarial_missing_user_bar_text_detected`. The negative controls of round 2 in the test plan
- AC10 -> `tests/test_e2e_runner.py::test_e2e_not_in_make_test_or_ci`
- AC11 -> `tests/test_e2e_runner.py`: `test_report_and_failure_files`, `test_failure_paths_are_ignored`, `test_each_run_has_its_own_results_folder`, `test_stack_log_goes_into_the_run_folder`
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
  - the N-017 row can cite the result of `back-after-sign-out.spec.ts` as browser evidence for Back after sign-out. It covers restores from the back-forward cache and a `pushState` entry. Two tabs, Forward and an account switch stay without browser evidence.
  - the test reads the page text at the first frame after `pageshow`. A frame that the browser keeps from before the cache is not visible to the page, so the test cannot see it.
- A CI job for `make e2e-dev`. It needs Docker for the PostgreSQL 17 test container and the runner image. The runner image with the full Chromium is about 1.5 GB. A run takes several minutes without a cache. A Docker layer cache keyed on `e2e/package-lock.json` is recommended.
- Dependabot for `npm` in `/e2e`, and the matching file list in the Dependabot exception of `.github/scripts/validate_pr.py` and `AGENTS.md`.
- Possibly, Playwright tests for two tabs, Forward and an account switch (AT-108).

## Decision log
- 2026-12-06: David's decision of 2026-12-06 selects Playwright. A later docs packet records this decision as DEC-38: Playwright as a test tool under DEC-11.
- 2026-12-06: `e2e/` is a separate npm package, not a part of `web/`. Reasons:
  - `web/package.json` holds the agreed library list of DEC-11, and `tests/test_web_config.py` tests it. A browser tool is not a part of the web bundle.
  - The web image build runs `npm ci` on `web/package-lock.json`. A Playwright entry there grows the image build.
  - `make sync` and CI install `web/` only. They need no Playwright.
- 2026-12-06: the issuer follows the port. The browser and the containers must use one exact issuer (LOCAL-01). A different host port with the issuer of port 8443 sends the browser to David's Dex.
- 2026-12-06: `dev-seed` accepts the Dex issuer of any port, by its exact form. Rejected: a new operator setting for the port. The form check is simpler, and the issuer is already a setting.
- 2026-12-06: `pm.config.DEVELOPMENT_ISSUERS` does not change. In production, the `localhost` rule already refuses every port. A change there changes an API start-up check, which is out of scope.
- 2026-12-06: the throwaway database is a service of the e2e Compose project in `e2e/compose.e2e.yaml`, not a testcontainers container. One `docker compose down --volumes` then removes it with the stack. It is a test container, as in the packet 011 Docker test, so DEC-31.5 holds for the `dev` profile.
- 2026-12-06: a throwaway CA for each run, not the mkcert root. The run then needs no `make dev-certs`, does not read `.dev-certs/` and does not change a trust store of the host.
- 2026-12-06: the run script is Python with the standard library only, run through `uv run`. A `finally` block cleans up after every exit, and pytest can test its functions without Docker.
- 2026-12-06: Playwright runs in a runner image, not on the host. The development host is a server without the GTK and audio libraries of Chromium (`libatk-1.0`, `libatk-bridge-2.0`, `libatspi`, `libXdamage`, `libasound`). `playwright install-deps` needs root. The runner image installs them at build time, so every Docker host can run the smoke test. It also removes Node and `certutil` from the host prerequisites, and it is the base for the later CI job.
- 2026-12-06: the runner container used the host network in round 1. Chromium resolves `*.localhost` to its own loopback address, so on a Compose network it cannot reach `pm.localhost` directly. Round 2 replaces the host network. Refer to the next entries.
- 2026-12-06 (review round 2): the full Chromium replaces the headless shell. Playwright 1.65.2 adds `--disable-back-forward-cache` to Chromium (`chromiumSwitches.ts`). Without that switch, the headless shell still gave the reason `BackForwardCacheDisabledForDelegate`: it has no back-forward cache. The full Chromium restored the list and the board from the cache.
- 2026-12-06 (review round 2): the runner joins the network of the run's project, with the TCP pass-through `e2e/forward.mjs`. On the host network, the full Chromium stopped a page with `ERR_NETWORK_CHANGED` when a container started on the host. The pass-through also keeps the runner away from the host loopback.
- 2026-12-06 (review round 2): the long Compose port syntax replaces the short one. The short syntax accepted `18443-18444` and published two ports. Compose accepts 0, 65536 and a leading zero in the long syntax too, so a start-up check in `proxy-dev` refuses them. The resolved default `dev` model is byte-identical to the model before the change.
- 2026-12-06 (review round 3): each listing of `make e2e-clean` runs in its own guard, before and after the removal. In round 2, the first listing was unguarded, so a Docker error stopped the command before it removed the folders with the credentials.
- 2026-12-06 (review round 4): the leak check forbids the signed-in texts of the user bar, not only the session data. A cached page can show the user bar for a moment and then clear it. The end-state assertions wait for "Sign in", so they cannot catch that.
- 2026-12-06 (review round 4): the negative control is a Playwright project on static pages, not a unit test outside the browser. It then proves the real recorder in a real document.
- 2026-12-06 (review round 4): the leak check leaves out texts that also appear without a session, or that are common words. Examples are "pm-app", "Loading.", "Sign in", "Board", "Done" and the column labels. The test plan lists each text.
- 2026-12-06 (review round 3): each run writes into its own result folder, `e2e/test-results/<run id>/`. In round 2, all runs shared one folder, and Playwright empties its output folder at the start. Two runs at the same time therefore deleted the traces of the other run. The folders stay after the run for debugging. `make e2e-clean` keeps them, because they hold synthetic data only and are not Docker objects.
- 2026-12-06 (review round 2): every cleanup step runs in its own guard and records its failure. Rejected: one `try` around the whole cleanup, because one failure then skips the removal of the folder with the passwords.
