# Packet 171: unstable E2E specs on main

## 2027-01-02: reproduction

- The brief lists 13 failures of the `E2E` workflow in 10 runs. Most are a wait of 20 s for "Signed in as" after a Dex sign-in. Two are a click on "Sign in" that waits until the test limit of 240 s.
- The logs of packets 162, 164, 168, 169 and 170 already name the same Dex sign-in failure in full runs. Each of those tests passed alone.
- Runs before the change, all on throwaway stacks of `e2e/run_e2e.py` under `flock /dev/shm/pm-e2e.lock`:

| Run | Tests | Passed | Failed | Failed tests |
|---|---|---|---|---|
| `--project=at108 --repeat-each=3 --trace on` | 82 | 81 | 1 | `at108-restored-tab.spec.ts:36` (repeat 2) |
| full suite, no arguments | 163 | 160 | 3 | `at108-account-switch-gap.spec.ts:165`, `at108-first-frame.spec.ts:210`, `at108-session-expiry.spec.ts:57` |
| `--project=at108 --repeat-each=3`, Chromium network log | 82 | 80 | 2 | `at108-first-frame.spec.ts:210`, `at108-two-tabs.spec.ts:46` (240 s limit at the "Sign in" click) |

- The two at108 runs include the 37 `leak-check` tests as a dependency. The at108 project has 15 tests, so each repeat run ran 45 at108 tests.

## 2027-01-02: cause

- Every one of the 6 failures has the same trace: the first page load of `/` after a step fails. A group of module requests of the Vite dev server (for example `/src/route.ts`, `/src/PersonPicker.tsx`) ends with `net::ERR_FAILED`. The app never mounts, and the screenshot is a white page.
- nginx logged none of the failed requests. So Chromium ended them before they reached the proxy.
- Each failure came after 1069 to 1097 requests of the browser context in the trace. The test, the step and the tab differed.
- The Chromium network log (`--log-net-log`, a temporary local change of `e2e/playwright.config.ts`, not committed) of 2 failures:
  - Session 43551: 1004 streams. `HTTP2_SESSION_RECV_GOAWAY` with `last_accepted_stream_id` 1999 at 836267841. The failed request was bound to that session 4 ms later and ended with `ERR_FAILED` before it sent its headers. 13 requests failed in the same way within 12 ms.
  - Session 73048: 1002 streams, the same GOAWAY. The failed request ended 1 ms after it.
  - Other sessions got the same GOAWAY with no failed request: 10 and 5 GOAWAYs in the two logs. So the race is short, as the failure rate shows.
- Stream 1999 is stream 1000 of the connection. The proxy has no `keepalive_requests`, so nginx uses its default of 1000. Since nginx 1.19.7 this also limits HTTP/2 connections.
- Probes that did not reproduce the race (temporary spec `zz-probe-h2.spec.ts`, not committed):
  - 2500 `fetch()` calls in batches of 50 in one page: 0 failures. Chromium retried the fetches across each GOAWAY.
  - 30 full loads of `/` in one page, 5970 requests: no blank page.
  - 20 Dex sign-in and sign-out cycles in one page with the back-forward cache on, 8313 requests: no blank page.
  - So the race needs a page load whose module requests start in the same milliseconds as the GOAWAY. The real tests with several tabs meet it about once in 40 tests.
- Rejected causes:
  - the session limits of the API: there is no cap
  - Dex: the log shows "login successful", and the callback answers 303 to `/`
  - the recorder init script: it uses no network
  - the Vite dependency optimizer: `stack.log` has no reload message.

## 2027-01-02: fix

- `e2e/compose.e2e.yaml` gives the e2e proxy a Compose config with `keepalive_requests 1000000;` in `/etc/nginx/conf.d/zz-e2e-keepalive.conf`. The file `nginx.conf` includes that folder in its `http` block.
- Inline Compose `configs` keep the fix in the override file. The runner needs no new path variable, and the pinned proxy volume list of `test_e2e_compose_model` does not change.
- Not chosen:
  - A reload of a blank page in `signIn()` or `loginOnDex()`. That is a retry, and it hides the cause.
  - A change of `deploy/nginx/`. The brief limits the packet to `e2e/`. The dev stack and the production proxy keep the default. The PR draft lists the question for the approver.
- The old-read check of `at108-account-switch.spec.ts` ("a read of the old page of A from before the purge") does not change.

## 2027-01-02: runs after the fix

| Run | Tests | Passed | Failed |
|---|---|---|---|
| `--project=at108 --repeat-each=20 --grep-invert=expir` | 297 | 297 | 0 |
| `--project=at108 --repeat-each=2`, the whole AT-108 group twice | 67 | 67 | 0 |
| full suite, `make e2e-dev` | 163 | 163 | 0 |

- The repeat run ran each of the 13 at108 cases without the session expiry wait 20 times (260 tests), and the 37 `leak-check` tests.
- Before the fix, the two at108 project runs failed 3 of 90 at108 tests. At that rate, 260 tests with no failure has a chance well below 1 in 1000.
- The failure "a read of the old page of A from before the purge" of `at108-account-switch.spec.ts:54` is still unexplained.
  - It did not occur in any run of this packet. The case ran 7 times before the fix and 23 times after it.
  - It is a content check, so a blank page does not obviously cause it. The proxy fix possibly does not remove it.
  - I have no trace of it. The check is unchanged.

## 2027-01-02: review of the documents

- The reviewer approved the fix at 72db7e7e with no blocker. This round changes only documents.
- Three sentences longer than 25 words are now two sentences each.
- The PR draft, the spec and this log now state that the old-read failure of `at108-account-switch.spec.ts:54` is still unexplained.
- The changelog fragment and the summaries name only the blank page after a sign-in. They no longer claim that the smoke test never fails.
- The PR draft asks for a repeat run of the session expiry case after the merge. It ran only 3 times after the fix.
- The guard test is in `tests/` and checks the Compose model only. I checked `nginx -T` by hand.
- The inline Compose `configs` with `content:` needs Docker Compose 2.23.1 or later. This host has v5.8.0.
