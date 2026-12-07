# Packet 014, review round 3: no vacuous race result

Packet: `docs/specs/014-check-before-send-spike.md`

## Why reject counts instead of clamping them

- Round 2 clamped `SPIKE_V11_REVOKES` to the number of connections. With 30 or more revocations, every user lost its grant. No control user was left, so the delivery controls disappeared.
- With 0 revocations, the drop controls disappeared, and the four violation counts stayed zero.
- A clamp hides a configuration that cannot test the claim. `RaceConfig` now stops the case with a `ValueError` instead. It needs at least 1 repetition, 1 frame and 1 revocation, and at most connections - 1 revocations.
- The paced run of case f revokes at most 5 users, and always keeps 1 control user.

## Why the evaluator also checks

- The configuration check covers the inputs. The evaluator checks the outcome of each repetition. A run can still lose its controls, for example when every check is denied.
- The evaluator adds a coverage failure for no frame, no revocation and no control user. `race_verdict()` gives Partial when no repetition was evaluated, so an empty loop is never a Pass.
- The regressions use synthetic outcomes, so they need no Docker. A mixed synthetic run gives Pass, as the positive control of the fakes.

## Why these bounds

- The access change stand-in had no connect or statement bound. A stalled database stopped the race loop with no result.
- The measured lock wait of an access change reached 19.4 seconds in round 2 and 25.8 seconds in round 3. The 60-second statement bound leaves more than 2x margin.
- One default repetition took about 21 seconds. The 300-second repetition bound covers the producer, the revocations and the drain together.
- A timeout or a failed access change is recorded in `RaceStats.aborted`, and the repetition is not evaluated. `race_verdict()` gives Fail.

## Mutation results

- M8 (no repetition bound): the regression still failed, but only after 69 seconds. The 60-second access change bound stopped the repetition first. That is also a Fail, with another reason.
- M9 (no statement bound): the first version of the regression hung. An outer `timeout` stopped it after 150 seconds. The regression now has its own 5-second bound, so it fails in 14 seconds.
- After the hung run, the testcontainers reaper (Ryuk) removed the PostgreSQL container within about 30 seconds.

## Round 3 measurements

- Only `make spike-0008-v11` ran again, at commit `97fe069`. The full `make spike-0008` result for the packet 010 points comes from round 2 (commit `b241a7c`).
- Case f gave higher check times than in round 2, for example p50 9.04 ms against 7.47 ms for 1 connection. Other jobs ran on the host.

# Packet 014, review round 4: full violation evidence and no leaked tasks

## Why every violation goes to the JSON

- AC5 asks for the counts and every violation. Round 3 kept 5 examples from 2 of the 4 criteria.
- `v11.json` now holds the four lists in full. Each entry gives the criterion, the repetition, the full user, project and event IDs, and the compared times.
- The file grows with the violations. Case e wrote 1,598 entries in round 4, and the file is 1.3 MB.
- Other truncations found and removed: the coverage failures (10), the user IDs (8 characters) and the aborted error text (200 characters).
- Kept: the frame reason keeps the first line of the error, up to 120 characters. AC4 and AC12 need only the error class, which is in it.
- Kept: timings as percentiles. AC7 asks only for p50 and p95, and case g lists every closure time.

## Why the race tasks stop on every exit path

- `asyncio.gather()` does not cancel the other awaitables when one raises. After a failed revocation, the producer kept running into the cleanup.
- The producer and the revoker are now named tasks. A `finally` block cancels them and waits at most 5 seconds. A task that does not stop raises an error, so a leak is never silent.
- The same bounded stop now applies to these tasks:
  - the writers and the LISTEN task of the hub
  - the observed-revision poller
  - the revocation tasks of case b and the batch case.
- The regression uses a scripted random source. The revocation then fails at once, while the producer still has most of its frames to send.

# Packet 014, review round 5: no lost violation evidence

## Why the paced run writes the full summary

- Round 4 wrote only one aggregate count for the paced run of case f. A late frame there had no entry in `v11.json`.
- The paced result now uses `stats.summary()`, as case d does. The aggregate is `violations_total`, so nobody can mistake it for a list.
- Checked result sites built from `RaceStats`: case d, case d2, case e and the paced run of case f. All four now carry the full lists.
- Cases a, b, c, g and h, the batch case and the adversarial cases use no `RaceStats`. They assert each frame directly and record its outcome.

## Why an aborted repetition is still evaluated

- Round 4 returned before `evaluate()` on a timeout or a failed access change. A leak before the failure was lost.
- After the bounded task cleanup, the writers get at most 5 seconds to decide the queued frames. Then the repetition is evaluated against the revocations that committed.
- The coverage checks do not apply to an aborted repetition. `partial_repetitions_evaluated` counts it, and `undecided_frames_at_abort` counts the frames still queued.
- The verdict stays Fail, the original error stays in `aborted`, and the loop still stops after the aborted repetition.
- Other early exits: cases d, d2 and e and the paced run now record their results in a `finally` block. An unexpected error goes to `aborted` and is raised again.

# Packet 014, review round 6: every exit path, a final snapshot

## Exit paths of the race loop

Each path evaluates on a final snapshot and records the result:

- Success: the drain completes, then the full evaluation runs with the coverage checks.
- Timeout and database error: the error goes to `aborted`. The bounded drain runs, the writers stop, then the partial evaluation runs.
- Any other exception and cancellation: the same steps as an abort. Then the error is raised again. `record_unexpected()` records it once, so `run_checked_race()` and case e do not record it twice.
- A task that does not stop in time: it is recorded as an unexpected error, and the partial evaluation still runs.
- Cases d, d2 and e and the paced run write their results in a `finally` block, also when the error is raised again.

## Why the writers stop before the aborted snapshot

- After the drain bound, a writer can still run. It can hand over a queued frame after the snapshot, and that frame never reaches `v11.json`.
- The writers now stop within the bound before the evaluation. A frame cancelled in flight is never handed over and counts in `undecided_frames_at_abort`.
- The loop stops after an aborted repetition, so no later repetition needs these writers.

## The outbox grant

- The test role gets `SELECT` on the spike `outbox` table. Only the packet 010 hub gap read uses it, in case g.
- The writer and the entitlement never read the outbox. We chose the smaller change: the spec, the results record and the README now state the grant.

# Changelog 2026-12-06: packet 013, the demo slice web screens

Packet: `docs/specs/013-demo-web.md`

## Why no new library

- David asked for a working flow and no new dependencies. Two screens need only `pushState`, `popstate` and `fetch`.
- TanStack Router and TanStack Query are P in ARCHITECTURE.md 3.3. They come with the board filters and the live refetch of Increment 2. A demo packet does not fix their shape early.
- Tailwind CSS v4 is C (DEC-15). The demo uses one plain stylesheet of about 150 lines. The Tailwind packet replaces it. The spec lists the change under "Follow-ups".

## Why every write reloads

- KX-08 (C): on failure, restore the server state and announce the reason. Without optimistic local state, there is nothing to restore. The screen always shows the last server answer.
- After a move, the Move to buttons stay disabled until the reload is done. Otherwise a fast second click sends the old revision and gets a needless 409.
- `useApiData()` numbers each request. An answer that arrives after a newer request started is dropped. A slow focus refresh therefore never replaces the reload after a move.

## Review round 1

- A pending move kept the `reload` of its own render. "Show older Done" during the move changed the loader, but the move then reloaded the recent scope. The newer request won, so the screen showed the recent scope while the state said "all". `reload()` now reads the loader from a ref and stays the same function.
- `reload()` returned early when a newer request replaced its own. A focus refresh during the reload after a move therefore enabled the buttons before the newest answer arrived. `reload()` now waits for the newest request.
- The board region now has its heading while it loads. Refresh clears an old move message.
- Two review suggestions stay as they are. After `invalid_reference`, one remaining team is preselected, as KX-06 says. The storage checks pass because the screens never write storage.

## Codex review, round 2

- Cancel stayed enabled while a create was pending. Submit A, Cancel, reopen and type B. The late answer of A then closed the new form and lost B. The new form also had a fresh pending guard, so a second create was possible. Cancel is now disabled while a create is pending. This is the simplest fix that closes both paths.
- The same check over every control that can unmount a form or a screen found two more cases:
  - The task form rendered only while the board answer was `ok`. A failed focus refresh unmounted it during a pending create. It now stays mounted.
  - A late move or create after navigation called `reload()` of the unmounted screen. The answer was dropped, but the request still went out. `reload()` now does nothing after unmount.
- Show older Done, Show recent Done and Refresh during a pending move were already safe after round 1. Their tests stay.
- KX-05 asks for the exact UTC cutoff. The minute form showed an earlier boundary than the server filter. The cutoff now keeps the seconds and the fraction as text. `Date` keeps milliseconds only, so it converts only the whole seconds of an offset.
- Four commit subjects had the packet number in the scope or the subject. They were reworded with `git filter-branch --msg-filter`. Every tree stayed the same.

## Codex review, round 3

- A move awaited its own reload. When that reload stalled and a focus refresh answered, the move buttons stayed disabled. Every caller of `reload()` now joins one waiting list. The newest answer releases the whole list, also when it fails. A superseded answer is still dropped.
- A `/me` read that was pending when a screen got 401 answered later and signed the user in again. Each read now gets a number. An answer applies only when it is newer than the last applied answer. A 401 or a sign-out marks every earlier read as stale.
- The number rule also covers two related orders. A `/me` answer after a successful sign-out stays ignored. An older OK `/me` answer after a newer 401 answer stays ignored.
- `+25:00` matched the cutoff pattern, but the converted date was invalid. `toISOString()` then threw during render. The note now shows the server value unchanged.
- The stub threw on an unknown request, but `requestJson()` catches a rejected `fetch`. The stub now records each unknown request, and a shared `afterEach` checks the list. No existing test sent an unknown request. A throwaway probe test proved that the check fails.
- The generalising check looked for other calls that can throw on a server value:
  - `fieldErrors()` read `item.loc.length`. A 422 item without `loc` threw in the submit handler and left the form pending.
  - `encodeURIComponent()` throws a URIError for an unpaired surrogate. A task ID with one left the move buttons disabled.
  - Both now end as a normal failure that the screen shows.

## Rounds 4 and 5: account switch and resume

- DEC-29.5 and AC-29: an account switch clears all data before the new user renders. A restored or resumed tab shows no content of another user.
- A `/me` check that returns another user, or no user, hides the screen and clears storage, caches and history state. The screen tree has the user ID as its key.
- Round 5: a 401 during the clearing overtook the switch. `appliedRead` did not detect it, because the sign-out set it to the pending read ID. A session generation counter now detects every change.
- Round 5: the remounted screen of a background switch loaded with the marker. The read that set the session now passes its interaction to the next mount through a context. An effect resets it to "user" after each commit.
- Round 5: a tab that returns from hidden now hides its content with the `hidden` attribute until `/me` answers. The tree stays mounted, so the same user keeps the draft. A failed resume check keeps the content hidden until a later check confirms the user.
- Round 6: a `/me` read sent before a resume or a restore arrived first and showed the old user again. Both events now mark every earlier read as applied and raise the generation counter.

## The interaction marker

- SES-01 item 3: only a direct user action sends `X-PM-Interaction: user`.
- User actions: opening a screen, Refresh, Show older Done, a create, a move and the team list when the Create task form opens.
- Refetches without the marker:
  - the reload after a create or a move, also after a failed move
  - the team reload after a 422
  - every focus refresh.

## Move to as buttons

- 04 section 6 (C): a "Move to" control that works by keyboard and by a simple click or tap.
- A select that sends on change fires on arrow keys in some browsers. A select with a separate Move button needs two steps. One button for each other state is one step, and each button has a clear name inside the group "Move T-n to".

## Viewer screens

- The API denies every board to a Portfolio viewer (403, AC-02). The viewer list therefore shows project names as text. A link only leads to a denial.
- A viewer who opens a board address still sends the request. The screen shows the server's 403 message. The server stays the authority.

## The team select

- The team list of an administrator holds retired teams. The API refuses a retired team as the responsible team of a new task with 422. The select leaves them out.
- KX-06: the select preselects a team only when exactly one choice exists.
- A chosen team that the reloaded list no longer holds is dropped, so the next create cannot send it.

## SPA fallback

- The production Nginx already has `try_files $uri /index.html` on `/`. The proxy image test now also requests `/projects` and `/projects/<uuid>`.
- Vite serves `index.html` for page paths because `appType` defaults to `"spa"`. The config now sets it explicitly. A test checks it, so a later change cannot remove the fallback by accident.

## Tests

- `testSupport.stubApi()` answers by "METHOD path" and fails for any other request. A test therefore sees an unexpected API call at once.
- A mutation check before the commit. Each of these changes made tests fail:
  - a move reload with the marker
  - a fixed revision in the move body
  - a `canWrite()` that always allows.

# Packet 015: browser smoke test with Playwright

Packet: `docs/specs/015-e2e-smoke.md`

## Why the issuer follows the port

- David's demo stack uses port 8443, so the smoke test needs another port.
- LOCAL-01 asks for one exact issuer that the browser and the containers both reach. A smoke test stack on another port with the issuer of port 8443 sends the browser to David's Dex.
- `PM_DEV_HTTPS_PORT` therefore changes the published port, the container port of the proxy, the Dex issuer, the redirect URI and the API settings together. The container port follows too: the containers reach `pm.localhost:<port>` through the network alias of the proxy.
- With the default, the resolved `dev` model is the same as before. `test_dev_https_port_custom` compares the two models: only the port changes.

## How the port reaches Nginx and Dex

- Nginx: the `proxy-dev` stage copies the configuration as a template. The image entry point runs `envsubst` with `NGINX_ENVSUBST_FILTER=^PM_DEV_HTTPS_PORT$`, so `$host` and the other Nginx variables stay. The production proxy uses the same mechanism since packet 003.
- Dex: the image entry point of Dex v2.46.1 already renders every `.yaml` argument of `dex serve` with gomplate (`cmd/docker-entrypoint/main.go`). `{{ getenv "PM_DEV_HTTPS_PORT" "8443" }}` therefore needs no new file. Dex itself expands no environment variable in `issuer` (`cmd/dex/config.go`).
- Compose validates the value: the same variable is in the `ports` entry, and Compose refuses a value that is not a port. Text such as `8443; include ...` never reaches Nginx.

## Why `dev-seed` compares the issuer form

- The users are keyed by the issuer and subject pair (ID-01). With another port, the Dex tokens carry another issuer, so the seed must write the same issuer.
- `is_dex_issuer()` compares the value with `dex_issuer(port)` exactly. A trailing slash, another host, a leading zero or an upper-case host is refused.
- `pm.config.DEVELOPMENT_ISSUERS` does not change. In production, the `localhost` rule already refuses every port. Changing an API start-up check was out of scope.

## Why a runner image for Playwright

- The development host is a server. Chromium needs `libatk-1.0`, `libatk-bridge-2.0`, `libatspi`, `libXdamage` and `libasound`, and they are not installed. `playwright install-deps` needs root, and this job has no root.
- The runner image installs them at build time with `playwright install --with-deps --only-shell chromium`. The base is the pinned Node image of the root `Dockerfile`.
- Benefits: the host needs no Node, no `certutil` and no browser libraries. The later CI job can use the same image.
- A browser that was downloaded to `~/.cache/ms-playwright` during the investigation was not used. It was removed again.

## Why the runner uses the host network

- Chromium resolves every `*.localhost` name to its own loopback address. It does not ask DNS. On the Compose network, `pm.localhost` therefore never reaches the proxy.
- With `--network host`, the loopback address is the host loopback, where the proxy publishes the run's port.
- The tests use only the base URL of the run. Nothing in the smoke test names port 8443.

## Why one CA and a temporary NSS database

- One throwaway CA signs the certificate of `pm.localhost` and the certificate of the database host `db`. The run script deletes the CA key after the two signatures.
- The browser trusts the CA through a new NSS database in the tmpfs `HOME` of the runner container. The host trust stores do not change, and no file turns off a certificate check.
- The certificates are made with `openssl x509 -req` and an explicit extension file. `openssl req -x509` adds the default `CA:TRUE` extension to a server certificate.

## Why the walk-through depends on the sign-in test

- The walk-through creates a project with organisation visibility. Every user then sees it, so the lists of the sign-in test change.
- Playwright project dependencies give a fixed order with one worker. The Back test creates nothing, so it has no dependency.

## Findings for the docs packet

- Section 6.2 of the gate record predates packet 012. Every user also sees Website relaunch, and `admin`, `owner` and `contributor` also see Data warehouse. The test compares the lists with section 6.2, plus these demo projects.
- No application bug was found. The four users, the walk-through and Back after sign-out passed in a real browser.

## Negative control

- Two temporary faults in the tests: the lists without Website relaunch, and the Back recorder armed before sign-out.
- Five tests failed, and the walk-through did not run. The run wrote a trace, a screenshot and `stack.log`, and the cleanup left nothing.

# Packet 015, review round 2: bfcache, port range and cleanup

Packet: `docs/specs/015-e2e-smoke.md`

## Why the Back test now runs with the back-forward cache

- Playwright 1.65.2 starts Chromium with `--disable-back-forward-cache` (`chromiumSwitches.ts`). Round 1 therefore never saw a restore from the cache.
- The round 1 history entries also came from client routing in one document. The sign-out cleared that document, so Back had no cached signed-in document to restore.
- Round 2 drops the switch for the Back project only (`ignoreDefaultArgs`, an exact match in the Playwright source). It opens the list and the board as full page loads before sign-out.
- With the switch gone, the headless shell still refused the cache. The DevTools event `Page.backForwardCacheNotUsed` gave `BackForwardCacheDisabledForDelegate`: the headless shell has no back-forward cache. `notRestoredReasons` of the web API only said `masked`.
- The full Chromium in new headless mode (`channel: "chromium"`, `install --no-shell`) restored the list and the board from the cache. The third Back step was a `pushState` entry of the restored document.
- A restored page fires no `load` event, so `page.goBack()` with the default `load` wait timed out. Back now waits for the commit, then for the signed-out page state.
- The test fails when the first Back neither comes from the cache nor names page reasons. A set-up reason also fails it.

## Why the runner left the host network

- On the host network, the full Chromium stopped a page with `ERR_NETWORK_CHANGED`. Chromium watches the network interfaces, and container starts on the host change them. The headless shell did not react to this.
- The runner now joins the network of the run's project. `e2e/forward.mjs` forwards `127.0.0.1:<port>` in the container to `proxy-dev:<port>`. It passes bytes only, so TLS and the certificate check stay between Chromium and Nginx.
- The runner can no longer reach the host loopback, so the open risk of round 1 is gone.

## Why the long port syntax and a start-up check

- Codex showed that the short syntax accepts `18443-18444`. Compose published two ports, and the issuer became `https://pm.localhost:18443-18444/dex`.
- In the long syntax, `target` must be one integer. A range, a colon, a space or `-1` stops Compose. The resolved default `dev` model is byte-identical to the model of the short syntax.
- Compose accepts 0, 65536 and `08443` in the long syntax too. `05-pm-check-dev-port.sh` refuses them at the start of `proxy-dev`, the same pattern as the production host name check.

## Why each cleanup step is independent

- In round 1, one exception in the cleanup skipped every later step, the folder with the passwords included. A second signal raised `KeyboardInterrupt` inside the cleanup.
- Each step now runs in `attempt()`, which records the failure and returns. The folder goes in its own `finally`. SIGINT and SIGTERM are recorded while the cleanup runs, and the run then fails.
- `leftovers()` also lists the folder. An object that Docker cannot list or inspect counts as remaining, because the run cannot prove that it is gone.
- `make e2e-clean` lists the host again after the removal. It exits 1 with the list when anything remains or a step failed.

## Generalising check

- `check=False` remains in three places. `database start` reads the exit status itself. `network reset` runs before a retry with another prefix, and the final cleanup removes the network. `image check` reads the exit status, and an unknown error raises, so the caller records it.
- `ignore_errors=True` no longer appears in the run script.
- `return 0` remains only in `report_clean()`, when the second listing found nothing.
- Every `execute()` of the cleanup runs inside `attempt()` or inside the guarded leftover check.

## Negative controls

- Control A put the Playwright switch back: the Back test failed with `BackForwardCacheDisabledByCommandLine`.
- Control B turned off the `pageshow` handler of the app. The test still passed, because the `visibilitychange` resume of the app also hides the content. With both turned off, the test failed: the restored page kept the signed-in content.
- No application bug was found. The app hides the content of a page from the back-forward cache until `/me` answers.

# Packet 015, review round 3: a guarded clean listing and one result folder per run

Packet: `docs/specs/015-e2e-smoke.md`

## Why each listing of `make e2e-clean` has its own guard

- In round 2, the first listing of `make e2e-clean` ran without a guard. One failed `docker ps`, network, volume or image listing stopped the command before it removed anything.
- The temporary folders with the credentials need no Docker to find. The old code still lost them when Docker failed.
- `e2e_objects()` now runs each listing in `attempt()`: the containers, the networks, the volumes, the images and the folders. A failed listing is recorded with its stage, for example "first listing of images failed".
- The second listing after the removal uses the same guards. Any failed listing makes the command exit 1, because the host is then not proven clean.

## Why each run has its own result folder

- In round 2, every run mounted `e2e/test-results`. Playwright empties its output folder at the start, and `stack.log` had a fixed name.
- Two runs at the same time therefore deleted the traces of the other run and overwrote its `stack.log`. The spec says that such runs share nothing.
- Each run now writes into `e2e/test-results/<run id>/`. The runner mounts only that folder, and the FAILED message names it.
- The folders stay after the run, for debugging. `make e2e-clean` keeps them: they are not Docker objects, and they hold synthetic data only.

## Generalising checks

- Calls in the cleanup paths: every `execute()` and every listing runs in `attempt()` or in the guarded leftover listing. Two calls ran outside a guard: the direct `remove_project()` call in `clean_all()` and `tempfile.gettempdir()` in `e2e_objects()`. Both now run in a guard.
- Shared fixed paths: the only shared host path is the parent `e2e/test-results/`. A run only creates it. Every other path of a run is unique to the run:
  - the temporary folder from `mkdtemp`, with the env file and the certificates
  - the result folder `e2e/test-results/<run id>/`
  - the Compose project, its network, the image tags and the runner container name
  - `/tmp`, `/home/e2e` and `/run/pm-e2e` inside the containers of the run.

# Packet 015, review round 4: the user bar in the N-017 leak check, and a port change

Packet: `docs/specs/015-e2e-smoke.md`

David chose option 1 of the review on 2026-12-06: fix both findings in this packet.

## Why the leak check forbids the user bar

- In round 3, the leak check of the recorded frames matched only project names and task titles. The end-state assertions wait until "Sign in" shows.
- A cached page can therefore show the user bar for a moment, then clear it, and still pass. N-017 forbids any signed-in content after Back.
- `e2e/tests/leaks.ts` now builds the forbidden texts from the constants of `support.ts`, which the sign-in steps use. The match is case-exact, because the page renders the texts exactly.
- The list holds the user bar (prefix, name, e-mail address, role label), "Sign out", the sign-out error and three screen controls, next to the session data.
- The Back test still passed with the wider list. The app clears the user bar before the first frame after a restore. No application bug was found.

## Why the negative control runs on static pages

- The control must not need David's stack. Playwright serves three static pages through a route, so no network, no stack and no certificate take part.
- The pages use the real recorder in a real document, so the control proves the same code path as the Back test.
- The user-bar-only page fails, the page that clears the user bar after one frame fails, and the signed-out shell passes.
- The Back test depends on the `leak-check` project, so a broken leak check stops it.

## Why some signed-in texts stay out of the list

- Every signed-in screen renders the user bar, so "Signed in as" and "Sign out" catch any signed-in screen.
- Common words such as "Name", "Status" or "Done" can appear on the Dex pages after Back, so they give false failures.
- The test plan lists each text of `web/src` that the leak check covers or leaves out, with the reason.

## Why a port change needs a fresh database

- The port is part of the Dex issuer, and the service finds users by the issuer and subject pair.
- On a database with the sample data, a new port gives the synthetic users new profiles. `dev-seed` does not write the access fixture again, so the new `owner` and `viewer` have no grants.
- The README now says that a port change of the `dev` profile needs a fresh database. `make e2e-dev` always uses a fresh throwaway database.

# Packet 016: browser smoke test in CI and Dependabot for e2e/

Packet: `docs/specs/016-e2e-ci.md`

## Why a new workflow and not a job in ci.yml

- `ci.yml` runs on pull requests, and its job `test` is a required check. David's decision keeps the smoke test off pull requests.
- A separate workflow keeps the trigger, the permissions and the time limit of the smoke test in one small file.

## Why no Docker layer cache

- The run script builds the images with `docker compose build` and `docker build`. `docker/build-push-action` cannot take over these builds without a change to the run script.
- The `gha` cache backend needs the containerd image store or another build driver. Outside `docker/build-push-action`, it reads a runtime token from the environment.
- The run script passes only an allowlist of variables to Docker (packet 015). A cache needs a new path for that token, and Compose files with `cache_from` and `cache_to`.
- The job runs on `main` only, so a slower run blocks no PR. The spec lists the cache as a follow-up.

## Why UV_NO_PROJECT and no setup-node

- `e2e/run_e2e.py` uses the standard library only. With `UV_NO_PROJECT=1`, `uv run` uses Python 3.14.10 from `.python-version` and creates no project environment. A local probe in an empty folder with `.python-version` confirmed this with uv 0.13.9.
- `make sync` installs the full project environment and runs `npm ci` in `web/`. The job uses neither.
- The runner image holds Node, Playwright and Chromium. The host needs Docker, Compose v2 and `openssl`, which `ubuntu-latest` has.

## Why the run log goes through tee

- The artifact must hold the run log. The job log of a public repository is public too, so the run log has the same content.
- `shell: bash` gives `bash -eo pipefail`. Without it, the default shell has no pipefail, and the `tee` hides a failed run.

## Why the runtime role step changed

- The artifact and the job log are public. A local run kept these files on the developer's host only.
- PostgreSQL logs the statement of an error at the default `log_min_error_statement = error`. For `CREATE ROLE ... PASSWORD`, that is the password in `stack.log`. The step now sets `log_min_error_statement = panic` for its session first.
- `psql` can echo the statement in a syntax error. The run script puts the last 40 lines of the output into its error message. The message now replaces the password with `<password>`.

## Why the pin tests accept a patch update

- `test_playwright_pinned_exactly` required 1.65.2, and the runner image check required the exact image of the root `Dockerfile`. A Dependabot PR for `/e2e` changes one folder only, so both tests failed every update.
- The tests now accept any exact version on the 1.65 line and any pinned Node 22 `trixie-slim` image. Packet 004 uses the same rule for the Python libraries.
- The runner image and the root `Dockerfile` can differ for a short time, until both Dependabot PRs merge. One grouped PR needs a change to the root `docker` entry, so the spec lists it as a follow-up.

## Open order of the decision record

- The DEC-38 note in 06 says that Playwright runs local smoke tests only "for now". David decided the CI job on 2026-12-06, before the decision register records it as DEC-39.
- We recommend that the DEC-39 docs packet merges before or together with this packet.

# Packet 016, review round 2: no traces in the artifact, and the PR draft in the diff

## Why an allowlist for the artifact

- Round 1 uploaded all of `e2e/test-results/`. A Playwright trace holds the request headers with the session cookies, the Dex login form post and DOM snapshots.
- The stack is gone before the upload. That does not make the trace safe, because a cleanup can fail.
- The upload `path` now names three patterns: `run.log`, `stack.log` and the PNG screenshots. A file type that a later Playwright version adds stays out.
- Rejected: an exclude pattern for `trace.zip`. The READMEs of `upload-artifact` and `@actions/glob` do not state how include and exclude patterns interact. An exclude list also lets unknown files through.
- Rejected: traces off in CI only. The run script passes no `CI` variable to the runner container. A local run keeps the trace for the developer.

## The file names

- The names come from the source of Playwright 1.65.2 (`lib/index.js`): `trace.zip`, `test-failed-<n>.png`, `error-context.md`, `video.webm`, `attachments/` and `.last-run.json`.
- The Dex v2.46.1 template `password.html` renders the password input with `type="password"`. A screenshot therefore shows the password masked.

## Why the PR draft is now committed

- `validate_pr.py` requires the PR draft in the diff of the PR, as for packets 011-015. The round 1 brief said not to commit it. That was wrong.

# Packet 017: manual card order, board Sort by and Load more

Packet: `docs/specs/017-board-order.md`

## Why the cursor holds no sort key

- ARCHITECTURE.md 5.3 keys the page on `(sort key, id)` and asks for an encrypted cursor. The cursor here holds only the ID of the last loaded card, the number of loaded cards and a fingerprint.
- The server reads the sort key of that card in the same snapshot as the page. A cursor with the old key misses a card in one case:
  - the last loaded card gets a new key in the same place
  - another card enters between the old and the new key
  - a card after the range leaves, so the total stays the same.
- The fingerprint is SHA-256 over the column total and the loaded IDs. The same fingerprint means that the loaded range and the total did not change. Then the page after the current key of the last card is exact.
- A change after the loaded range that keeps the total gives no `409`. The next page then shows the new order there, which is still each card once.

## Why the cursor uses the standard library

- `cryptography` is in `uv.lock` only as a dependency of Authlib and `joserfc`. A direct import needs a direct dependency, and DEC-11 asks to avoid new dependencies.
- The construction is encrypt-then-MAC from HMAC-SHA256. A pseudorandom key stream in counter mode runs over a random 16-byte nonce. A tag then covers the version, the nonce and the cipher text. The tag is checked with `hmac.compare_digest()` before any decryption.
- The key is random for each process. DEC-28.6 (C) runs one API process. A key setting needs changes to the Compose and e2e files, which this packet must not touch. A restart gives `400` on old cursors, and the client reloads the column.

## Why the repair runs inline

- Only a reorder makes keys longer. Create and move put a key after the last key, which stays short.
- The reorder already holds the column lock, so it can rewrite the column in the same transaction. No job, scheduler or worker is needed (ADR-0008 is still Proposed).
- The repair uses `generate_n_keys_between(None, None, n)`, so the new keys have 2 or 3 characters for normal column sizes.

## Why a reorder does not change updated_at

- KX-10 keeps reorders out of task activity, and CON-01 keeps every revision. A reorder is a position change, not a task edit.
- With a changed `updated_at`, a "Last updated" sort moves the card after a reorder. That is a surprising result of a manual order change.

## Why neighbours out of order still succeed

- KX-10 and AT-96 ask that two concurrent reorders in the same column both succeed. After the first one, the second request can name neighbours in the wrong order.
- The server then places the card directly after `before_id`. A `409` breaks the "both succeed" rule.

## Why the client reloads the column after a reorder

- Packet 013 moves nothing on screen before the server answers. The reorder follows that rule.
- A reorder in the loaded range changes the fingerprint, so the old Load more cursor gives `409`. The reload gets a fresh cursor. It asks for every loaded card, from 50 to 200.

## Keyboard test in jsdom

- jsdom does not turn Enter or Space on a button into a click, and `@testing-library/user-event` is not installed (DEC-11: no new dependency).
- The tests therefore check that each action is a real `button` with a name and that it takes focus. Then they fire the click on the focused button. Browsers fire that click for Enter and Space.

# Packet 018: administration screens

Packet: `docs/specs/018-admin-screens.md`

## Why an access change takes the revision row FOR UPDATE first

- ARCHITECTURE.md 4.5 says that an access change takes `disclosure_revision` exclusively with `UPDATE`.
- `protected_write()` took the row `FOR SHARE`. An `UPDATE` after that is a lock upgrade, which DEC-29.4 forbids. Two access changes that both hold the shared lock and then update the row deadlock.
- The helper therefore takes the row `FOR UPDATE` at once in the new `access_change` mode. `bump_disclosure_revision()` updates the value only when the request changes access state. A request that changes nothing then does not invalidate reports (JOB-04).
- A mutation check confirmed it: with `FOR SHARE` in the access-change mode, the lock-order test and the ordering test fail. The race test of two self-downgrades still passes, because the later `UPDATE` deadlocks and the retry checks again. That is also correct behaviour, but the helper tests are the guard.

## Why retirement is refused while a team has outstanding work

- 01-work-management, section 5.1 marks "Reassign its outstanding work before final retirement" as C (BK-02, DEC-05). The brief called it P.
- A retire endpoint that ignores outstanding work contradicts a C sentence. No reassignment tool exists yet (BK-02 and task edit come later).
- The conservative reading: refuse with `team_has_outstanding_work` while a task of the team is not Done and not archived. The spec asks David whether this is the intended reading.

## Why the user list cursor holds the user ID only

- User names come from Okta and have no length limit. A cursor with the name can pass `MAX_CURSOR_LENGTH`, and then the server cannot accept its own cursor.
- The service reads the name of the cursor user in the same snapshot and continues after (name, ID). Users are never deleted, so the anchor always exists. A renamed anchor moves the start of the next page only.

## Why membership removal deletes the row

- A soft delete changes `load_actor()` and every membership condition of the selectors.
- The `admin_audit` row keeps the history. The runtime role gets `DELETE` on `team_membership` only. ARCHITECTURE.md 4.5 says that no grant includes `DELETE`, so the spec lists this as a follow-up for the document.

## Why the web form resets a refused role

- The user row is keyed by the user ID and the server role, so an accepted change remounts the row.
- A refused change (for example `last_administrator`) keeps the server role, so the key stays and the select kept the stale choice. A Vitest case found this. The row now resets its select to the server role after a refused change.

## Why the smoke test runs

- The Administration link is in the user bar, which the smoke test shares. One step in `e2e/tests/sign-in.spec.ts` checks that only `admin` sees the link and the user screen. Every other user gets "Page not found." on `/admin/users`.

# Packet 018, review round 2 (2026-12-07): own access changes and panel races

Packet: `docs/specs/018-admin-screens.md`

## Why the admin screens ask the App to read /me again

- The App holds the role from `/api/v1/me`. An administrator who made themselves a Contributor kept the Administration link, and admin addresses still sent admin requests.
- The screens now call `onSessionChanged` after an own role change or an own suspension. The App runs its existing `/me` read as background traffic. There is still one `/me` client.
- A `403` on any admin request also calls it. This covers a demotion in another tab or by another administrator, which no screen can see directly.
- An own suspension revokes the session, so `/me` answers 401 and the App shows the sign-in link.
- A membership change of the own user needs no refresh. Administrator access does not depend on teams, and the session holds no team.

## Why one team write at a time

- A save of team A, then the Edit form of team B, then A's answer closed B's form and lost its draft. Retire had the same race through `onClose()`.
- Create team, Edit and Retire are disabled while a team write is pending. `TeamForm` reports its pending state to the screen.
- Each panel also has its own number. A completion closes the panel only when the same panel is still open. With the disabled switches the second guard is not reachable from the screen, so the tests assert the disabled switches.
- The role selects of the user screen are disabled while a user write is pending, so a late refusal cannot reset a newer choice.

## Cases checked

- `AdminUsers.tsx`: own role change (fixed), own suspension (fixed), 403 on list or write (fixed), the select reset after a refusal (fixed with disabled selects).
- `AdminTeams.tsx`: `onSaved` and `RetireConfirmation.confirm` (fixed with panel numbers and disabled switches), 403 on the list (fixed).
- `TeamForm.tsx`: `setErrors` and `setPending` after the answer act on the form itself. The form cannot close while its save is pending. No change beyond the pending report.
- `AdminTeamMembers.tsx`: add and remove change no own access. The add select resets through its key after each reload. 403 on the load (fixed).
- `useAdminWrite.ts`: one write at a time, messages only at screen level, reload guarded by `useApiData`. 403 on a write now refreshes the session.

# Packet 018, review round 3 (2026-12-07): every admin 403 refreshes the session

Packet: `docs/specs/018-admin-screens.md`

## Why one shared module

- Round 1 and round 2 each found a place where a 403 did not refresh the App session. Round 3 found two more: the team form and the member screen loader.
- `web/src/adminSession.ts` now holds the rule. `reportSession()` sends a 401 to `onSignedOut` and a 403 to `onSessionChanged`. `firstFailure()` combines answers.
- Loads through `useApiData` keep their split: `useApiData` already calls `onSignedOut` on a 401, and `useRefreshOnForbidden` handles the 403.
- `adminRequests.test.tsx` lists every admin request site. A new site without a row is a review point, the same as the API route inventories.

## Why a 401 wins, then a 403

- After a demotion, the team of the member screen can answer 404, because the policy hides an invisible record. The user list answers 403 at the same time.
- The old loader returned the first failure in request order, so the 404 hid the 403 and the admin screens stayed.
- A 401 ends the session, so it wins over a 403. A 403 changes the role, so it wins over a 404 or another failure.

## Sites checked

- `useApiData` loads of the user screen, the team screen and the member screen: the 401 goes through `useApiData`, the 403 through `useRefreshOnForbidden`. No change.
- `useAdminWrite.run()`, which serves the role change, suspend, reactivate, retire, member add and member remove: now through `reportSession()`.
- `TeamForm` submit, for team create and edit: fixed.
- `RetireConfirmation`: through `useAdminWrite.run()`. No change.
- `loadTeamData()` with `Promise.all`: fixed with `firstFailure()`.
- `listAll()` in `adminApi.ts`: it reads pages one after another and returns the first failed page at once. It drops no answer. No change.

## Why the focus listener moved to a layout effect

- The full `make test` run failed one App test once: after "Page not found." showed, a focus event still sent `GET /api/v1/teams`. Six repeated runs failed once.
- `useApiData` added its focus listener in a passive effect. React runs a passive cleanup after the commit. In that gap the unmounted screen still listened and still counted as mounted.
- A layout effect runs its cleanup in the same commit as the unmount. After the change, 30 repeated runs passed. The App test now prints the requests it saw when it fails.
- `useApiData` also serves the packet 013 screens. Their tests pass unchanged.

# Packet 018, review round 4 (2026-12-07): the admin screens fail closed

Packet: `docs/specs/018-admin-screens.md`

## Why one rule instead of another case

- Rounds 1 to 3 fixed five places where the screen did not catch up after a loss of admin access. Round 4 found a sixth: a failed `/me` after a 403 was ignored, so the screens stayed open.
- Each fix added a trigger. None of them made the screens closed while the answer was unknown.
- David decided on 2026-12-07 to run one more round and to close the whole class.

## The rule

- The App keeps `adminCheck`: "ok", "checking" or "failed". `adminAvailable(me, adminCheck)` in `adminSession.ts` is true only for "ok" and the administrator role. The link and the admin routes use only this function.
- A 401 or 403 on any admin request, an own role change and an own suspension call the same function in the App. It sets "checking", marks every earlier `/me` read as stale and reads `/me` again.
- A `/me` answer that applies sets "ok". A failed re-check sets "failed", and the page shows "Check again". A `/me` 401 takes the normal signed-out path.
- Closed admin screens unmount. A pending write and its drafts are gone, and a late answer of that write changes nothing on screen.
- The 403 of a list load closes the screens in a layout effect, so the browser never paints the failed list.

## Notes

- In a test, a team list that answered 403 every time while `/me` said administrator made the screen reopen and close in a loop. The server cannot give that combination, because both answers come from the same role. The test now gives one 403.
- The new tests ran against `d56fa95` from a scratch copy of `web/`: 22 failed and 14 passed. The 14 are the paths that already worked (every 401).

# Packet 018, review round 5 (2026-12-07): one request gate for every admin request

Packet: `docs/specs/018-admin-screens.md`

## Why the request layer

- Round 4 made the screens fail closed, but a 401 or 403 still reached the rule late or not at all. The member screen waited for all three requests. `useApiData` dropped an outdated answer with its 403.
- A write also reloaded the list after a 403 and after an own demotion, so one more admin request went out after the loss.
- David decided on 2026-12-07 (PM-2 A) to fix both in one more round.

## The gate

- `adminRequest()` in `adminSession.ts` is the only way to send an admin request. `adminApi.ts` uses it for every route.
- The App registers the gate. `open()` reads a ref that the App closes in the same call that reports a loss. Without a registered App, the gate is closed.
- The gate reports a 401 or 403 when the answer arrives, before the caller sees it. Combining, stale-answer checks and screens use the answer only for their data.
- `useAdminWrite` decides a loss first: a 403, or an accepted answer that shows an own demotion or suspension. Then it reports the loss and sends no reload.
- The App sends one re-check at a time. A second loss report while the re-check is pending sends no second `/me`.

## Why the screen key holds an access generation

- In a test, the 403 report and an instant `/me` answer came in one React render. The screen then never unmounted and kept its pending form.
- Each loss now adds 1 to an access generation in the screen key. A loss therefore always unmounts the admin screen, whatever the timing of the re-check.

## Notes

- The per-screen 403 reporting of rounds 2 to 4 is gone. The component tests now check the reports of a test gate that `testSetup.ts` registers before each test.
- The new tests ran against `e0c511d` from a scratch copy of `web/`: 11 failed and 28 passed.

# Packet 018, review round 6 (2026-12-07): the merge with main, and only the newest /me reopens

Packet: `docs/specs/018-admin-screens.md`

## The merge

- The branch merges `origin/main` with packets 016, 017, 020 and 021 and DEC-39. The conflicts were additions in the same places, so each kept both sides.
- `problems.py`: the 409 bodies of packet 018, then those of packet 017. `main.py`: both imports, both exception handlers and both registrations.
- The viewer route inventory, `route.test.ts`, `CHANGELOG.md` and this log: both sides, main first in the logs.
- The write inventory failed on the new reorder route of packet 017, as it is meant to. Its write runs in `pm.modules.tasks.reorder`, so the spy now covers every `pm.modules` module that imports the helper. Packet 017 added no migration, so revision `0005` stays.

## Why every loss starts a fresh /me

- Round 5 sent one re-check at a time. A second loss while that `/me` was pending returned early. Then the older `/me` answered "administrator" and reopened the screens after the second loss.
- A loss also did not advance the generation. An account switch that waited on `clearBrowserState()` passed its generation check after the loss and opened the screens of the new user.
- Now each loss advances the generation, marks every pending `/me` as stale and sends a fresh `/me`. A stale answer is ignored, which cancels it for the screen.
- `apply()` is the only place that opens the admin screens. It checks the generation right before that step, on every path: page load, focus refresh, resume, back-forward restore, account switch and re-check.
