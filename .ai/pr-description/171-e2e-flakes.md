## Summary

- Spec: `docs/specs/171-e2e-flakes.md`
- Test plan: `docs/test-plans/171-e2e-flakes.md`
- PR draft: `.ai/pr-description/171-e2e-flakes.md`
- The `E2E` workflow failed on the last 10 runs on `main`, with 1 or 2 failed tests each. The failed test changed from run to run. Most are AT-108 cases that wait for "Signed in as" after a Dex sign-in.
- Cause, the same for every failure that I reproduced:
  - The e2e stack serves the app through the Vite dev server, about 200 module requests for each page load.
  - nginx ends an HTTP/2 connection after 1000 requests, its default `keepalive_requests`, with a GOAWAY frame.
  - Chromium can start a request on that connection in the same milliseconds. It then ends the request with `net::ERR_FAILED` and does not retry it.
  - A failed module request stops the app from mounting. The page stays blank, and the next wait for "Signed in as" or the "Sign in" link fails.
  - A test with several tabs passes 1000 requests in one browser context, so the AT-108 cases met it most often.
- Fix: the e2e proxy keeps one HTTP/2 connection for 1000000 requests. This is a Compose config in `e2e/compose.e2e.yaml` only.
- Scope of the fix: it removes the blank page after a sign-in that this packet reproduced. It does not explain every failure of the list. Refer to "Items for the approver".
- No trace shows data of user A in a view of user B. No failure traced to application code.

## Changes

- File `e2e/compose.e2e.yaml`: the config `e2e-keepalive` (`keepalive_requests 1000000;`) at `/etc/nginx/conf.d/zz-e2e-keepalive.conf` of the service `proxy-dev`.
- File `tests/test_e2e_runner.py`: `test_e2e_proxy_keeps_connections_past_default_request_limit` checks the Compose model of the e2e stack.
  - This guard test is in `tests/`, outside `e2e/`. It checks only the Compose model, not the running proxy.
  - I checked the running proxy by hand with `nginx -T`. No automated test does that.
- Packet documents: spec, test plan, this draft, `log/171-e2e-flakes.md` and the changelog fragment.

## Tests

- Before the change, on throwaway stacks:
  - at108 project, 3 repeats with traces: 81 passed, 1 failed (`at108-restored-tab.spec.ts:36`).
  - Full suite: 160 passed, 3 failed (`at108-account-switch-gap.spec.ts:165`, `at108-first-frame.spec.ts:210`, `at108-session-expiry.spec.ts:57`).
  - at108 project, 3 repeats with a Chromium network log: 80 passed, 2 failed (`at108-first-frame.spec.ts:210`, `at108-two-tabs.spec.ts:46`).
  - Each of the 6 traces shows module requests with `net::ERR_FAILED` on the first page load after a step. They came after 1069 to 1097 requests of the context.
  - nginx logged none of these failed requests.
  - The network log links each failed request to an HTTP/2 session with a GOAWAY at stream 1000, 1 to 11 ms before.
- After the change, on throwaway stacks:
  - at108 project without the two session expiry cases, 20 repeats: 297 passed, 0 failed. This is each of the 13 cases 20 times, 260 at108 tests, and the 37 `leak-check` tests.
  - The whole at108 project, 2 repeats: 67 passed, 0 failed. This is 30 at108 tests, with both session expiry cases twice, and the 37 `leak-check` tests.
  - Full suite, `make e2e-dev`: 163 passed, 0 failed.
  - In the proxy of a run, `nginx -T` shows `keepalive_requests 1000000;` from `/etc/nginx/conf.d/zz-e2e-keepalive.conf`.
- The new runner test fails when the config value is 1000.

## Acceptance criteria

- [x] AC1: The proxy of the e2e stack keeps one HTTP/2 connection for 1000000 requests. The nginx files in `deploy/nginx/` and the Compose file of the dev stack do not change.
- [x] AC2: No check of any test changes. No expect timeout or test limit gets longer. The `retries` setting stays 0. No test gets `skip`, `fixme` or `slow`. No file under `web/src/` or `api/src/` changes.
- [x] AC3: After the change, every AT-108 case except the two session expiry cases passes in a repeat run of 20 on one throwaway stack. The whole AT-108 group, with the session expiry cases, passes in a repeat run of 2.
- [x] AC4: The full `make e2e-dev` suite passes after the change.
- [x] AC5: The check "a read of the old page of A from before the purge" in `at108-account-switch.spec.ts` does not change. A failure of it with a cause in the app is reported to the approver, not fixed in the test.

## Security review

- No meaningful security impact. Only the throwaway e2e stack, one test and documents change.
- No product code, route, setting, migration, image or dependency changes.

## Items for the approver

- The failure "a read of the old page of A from before the purge" is still unexplained. It failed in `at108-account-switch.spec.ts:54`, in the CI runs of 0f1142a7 and 1a806300.
  - It did not occur in any run of this packet. The case ran 7 times before the fix and 23 times after it, with 0 failures.
  - It is a content check, so a blank page does not obviously cause it. The proxy fix possibly does not remove it.
  - I have no trace of it. The check is unchanged.
- No failure traced to application code. No trace shows data of A to B.
- `at101-left-board.spec.ts:119` and `field-filter-sort.spec.ts:79` did not fail in any run of this packet. Both load many pages in one browser context, and both failed at a wait for a visible element, as a blank page does. No trace proves their cause.
- The dev stack and the production proxy keep the nginx default of 1000 requests for each connection. A production page sends far fewer requests, so a browser meets the GOAWAY much more rarely. But the same Chromium race can then fail one request of a real user. Refer to "Not in this PR".

## Not in this PR (Follow-ups)

- Decide whether the production proxy (`deploy/nginx/templates/pm.conf.template`) and the dev proxy need a higher `keepalive_requests`. That is a change of `deploy/`, with its own packet and possibly an ADR note.
- The session expiry case `at108-session-expiry.spec.ts` ran only 3 times after the fix. Run it in a repeat run of 10 or 20 after the merge, or watch the next `E2E` runs on `main`.
- The `E2E` workflow results on `main` after the merge are the final proof. The brief of a later packet can read them.

## Checks

- The three e2e runs below ran on commit 72db7e7e. The later commit changes only documents, so the code under test is the same.
- Full suite, `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 163 of 163 in 15.3 minutes. The cleanup left no container, network, volume, image tag or folder
- Repeat run, `e2e/run_e2e.py -- --project=at108 --repeat-each=20 --grep-invert=expir`: passed, 297 of 297 in 23.7 minutes. The cleanup left nothing
- Group run, `e2e/run_e2e.py -- --project=at108 --repeat-each=2`: passed, 67 of 67 in 8.5 minutes. The cleanup left nothing
- Lint, `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- Tests, `make test`: passed. pytest 6544 tests in 1924 seconds, Vitest 2217 tests in 97 files, the build and the no-eval check
- Security, `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- Changelog, `make changelog-check`: passed
- PR validator, `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed
