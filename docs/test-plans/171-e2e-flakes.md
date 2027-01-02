# Test Plan: e2e-flakes

Path: `docs/test-plans/171-e2e-flakes.md`

## What changed
- File `e2e/compose.e2e.yaml`: the service `proxy-dev` of the e2e stack gets the Compose config `e2e-keepalive`. It holds `keepalive_requests 1000000;` at `/etc/nginx/conf.d/zz-e2e-keepalive.conf`.
- File `tests/test_e2e_runner.py`: the new test `test_e2e_proxy_keeps_connections_past_default_request_limit`.
- No test check, expect timeout, test limit, `retries` setting or product file changes.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-108 | Browser state after sign-out and account switch | Playwright | the 15 tests of the `at108` project, `e2e/tests/at108-*.spec.ts` |
| AT-101 | Task that leaves a team board | Playwright | `at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it" |
| AT-61, AT-97, AT-99 | Custom field filters and sorts on both boards | Playwright | `field-filter-sort.spec.ts` "AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board" |

The packet changes no test of these cases. It removes a failure of the test stack under them.

## Acceptance criteria coverage
- AC1: `tests/test_e2e_runner.py::test_e2e_proxy_keeps_connections_past_default_request_limit` reads the Compose model of the e2e stack. It checks the target and the text of the config. It also checks that `deploy/nginx/nginx.conf` sets no `keepalive_requests`. In a live run, `nginx -T` in the proxy container shows the directive.
- AC2: review of the diff. Only `e2e/compose.e2e.yaml`, `tests/test_e2e_runner.py` and the packet documents change.
- AC3: the repeat runs below.
- AC4: `flock /dev/shm/pm-e2e.lock make e2e-dev`.
- AC5: review of the diff, and the 20 repeats of `at108-account-switch.spec.ts` below.

## Adversarial cases
- The Compose model of the e2e stack without the config: the new test fails at the unpacking of `configs`.
- A config text other than the fixed directive, for example a second directive: the new test fails on the text.
- The same value in `deploy/nginx/nginx.conf`, so that the dev stack and the production proxy change too: the new test fails.
- The config on another service than `proxy-dev`, for example `api-dev`: the new test fails.

## Runs before the change
- `--project=at108 --repeat-each=3 --trace on`: 81 passed, 1 failed (`at108-restored-tab.spec.ts:36`).
- Full suite: 160 passed, 3 failed (`at108-account-switch-gap.spec.ts:165`, `at108-first-frame.spec.ts:210`, `at108-session-expiry.spec.ts:57`).
- `--project=at108 --repeat-each=3` with a Chromium network log: 80 passed, 2 failed (`at108-first-frame.spec.ts:210`, `at108-two-tabs.spec.ts:46`).
- Each failure: module requests with `net::ERR_FAILED` after an HTTP/2 GOAWAY of nginx at stream 1000. Refer to `log/171-e2e-flakes.md`.

## Runs after the change
- Repeat run of 20: `flock /dev/shm/pm-e2e.lock uv run --no-sync python e2e/run_e2e.py -- --project=at108 --repeat-each=20 --grep-invert=expir`.
- Group run of 2: `flock /dev/shm/pm-e2e.lock uv run --no-sync python e2e/run_e2e.py -- --project=at108 --repeat-each=2`.
- Full suite: `flock /dev/shm/pm-e2e.lock make e2e-dev`.
- Results:
  - Repeat run of 20: 297 of 297 passed. Each of the 13 cases passed 20 of 20.
  - Group run of 2: 67 of 67 passed. Both session expiry cases passed 2 of 2.
  - Full suite: 163 of 163 passed.
  - `nginx -T` in the proxy of a run shows the directive from `zz-e2e-keepalive.conf`.
