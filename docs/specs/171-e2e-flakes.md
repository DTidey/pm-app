# Unstable E2E specs on main

**Spec file:** `docs/specs/171-e2e-flakes.md`  
**Spec slug:** e2e-flakes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2027-01-02

## Problem statement
- The `E2E` workflow failed on the last 10 runs on `main`. Each run had 1 or 2 failed tests and 150 to 162 passed tests. The failed test changed from run to run.
- The failed tests:
  - `at108-account-switch.spec.ts:54`, `at108-account-switch-gap.spec.ts:165`, `at108-back-forward.spec.ts:44`, `at108-restored-tab.spec.ts:36`, `at108-session-expiry.spec.ts:57` and `at108-two-tabs.spec.ts:46`
  - `at101-left-board.spec.ts:119` and `field-filter-sort.spec.ts:79`.
- Most failures are a wait of 20 s for "Signed in as" after a Dex sign-in. Two failures are a click on the "Sign in" link that waits until the test limit of 240 s.
- Goal: find the cause of each failure and remove it in the E2E code. Keep every check of each test.

## Cause
- The e2e stack runs the Vite dev server behind the dev proxy (nginx, `http2 on`). Vite serves each source module as its own request, so one page load sends about 200 requests.
- nginx closes an HTTP/2 connection after 1000 requests. This is the default value of `keepalive_requests`. At that point nginx sends a GOAWAY frame.
- Chromium can start a request on that connection in the same few milliseconds as the GOAWAY. Chromium then ends that request with `net::ERR_FAILED` and does not retry it.
- When the failed request is a module of the app, the app never starts. The page stays blank. The next wait for "Signed in as" or for the "Sign in" link then fails.
- A test with two or three tabs sends more than 1000 requests in one browser context. Each AT-108 case does. So the AT-108 cases failed most often.
- Evidence:
  - The trace of every reproduced failure shows module requests with `net::ERR_FAILED` on the first page load after the sign-in.
  - nginx logged none of these failed requests.
  - Each of these failures came after about 1070 to 1100 requests of the browser context.
  - A Chromium network log of two failures links each failed request to an HTTP/2 session that got a GOAWAY 1 to 11 ms before. The GOAWAY named stream 1999 as the last stream, that is stream 1000 of the connection.
- This cause is in the test stack, not in the app. No trace shows data of user A in a view of user B. Refer to the log file for the runs.
- Scope: the fix removes the blank page after a sign-in that this packet reproduced. It does not explain every failure of the list.
- The failure "a read of the old page of A from before the purge" (`at108-account-switch.spec.ts:54`) is still unexplained.
  - It did not occur in any run of this packet: 7 runs of the case before the fix and 23 after it.
  - It is a content check, so a blank page does not obviously cause it. The proxy fix possibly does not remove it.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-108 | C | docs/requirements/06-delivery-and-acceptance.md | The browser cases of AT-108 run with no failed module load. Every check stays. |
| AT-101 | C | docs/requirements/06-delivery-and-acceptance.md | The AT-101 browser case runs on the same fixed stack. Every check stays. |
| AT-61, AT-97, AT-99 | C | docs/requirements/06-delivery-and-acceptance.md | The custom field filter and sort case runs on the same fixed stack. Every check stays. |

This packet changes no requirement, no catalogue case, no review record and no decision.

## Scope
In scope:
- File `e2e/compose.e2e.yaml`: a Compose config that sets `keepalive_requests 1000000;` for the e2e proxy only.
- File `tests/test_e2e_runner.py`: one test of the Compose model of the e2e stack.
- The packet documents.

Out of scope / non-goals:
- Product code in `api/src/` and `web/src/`.
- The nginx files in `deploy/nginx/` and the Compose file `deploy/compose/compose.yaml`. The dev stack and the production proxy keep the nginx default. Refer to "Decision log".
- The `retries` and `workers` settings of `e2e/playwright.config.ts`.
- Requirements, ADRs, decisions, the acceptance catalogue and `docs/ARCHITECTURE.md`.

## Assumptions
- nginx applies `keepalive_requests` to HTTP/2 connections. nginx 1.19.7 replaced `http2_max_requests` with it. The proxy image uses nginx 1.31.
- `deploy/nginx/nginx.conf` includes `/etc/nginx/conf.d/*.conf` in its `http` block, so a file in that folder sets the value for every server of the proxy.
- No browser context of the smoke test sends 1000000 requests.
- The inline Compose `configs` with `content:` needs Docker Compose 2.23.1 or later. This host has Docker Compose v5.8.0.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - Service `proxy-dev` of the e2e Compose project gets the config `e2e-keepalive` at `/etc/nginx/conf.d/zz-e2e-keepalive.conf`.
- CLI entry points (if any): none. `make e2e-dev` and `e2e/run_e2e.py` do not change.

### Inputs / outputs
- Inputs: none.
- Outputs: the e2e proxy keeps one HTTP/2 connection open for the whole test. It still closes an idle connection after 65 s (`keepalive_timeout`).
- Error handling: nginx refuses to start with a wrong directive. The runner then stops at its ready check.

### Examples
```yaml
configs:
  e2e-keepalive:
    content: |
      keepalive_requests 1000000;
```

## Acceptance criteria
- AC1: The proxy of the e2e stack keeps one HTTP/2 connection for 1000000 requests. The nginx files in `deploy/nginx/` and the Compose file of the dev stack do not change.
- AC2: No check of any test changes. No expect timeout or test limit gets longer. The `retries` setting stays 0. No test gets `skip`, `fixme` or `slow`. No file under `web/src/` or `api/src/` changes.
- AC3: After the change, every AT-108 case except the two session expiry cases passes in a repeat run of 20 on one throwaway stack. The whole AT-108 group, with the session expiry cases, passes in a repeat run of 2.
- AC4: The full `make e2e-dev` suite passes after the change.
- AC5: The check "a read of the old page of A from before the purge" in `at108-account-switch.spec.ts` does not change. A failure of it with a cause in the app is reported to the approver, not fixed in the test.

## Security considerations
- Auth/authz impact: none. Only the throwaway e2e stack and test code change.
- Input handling or injection risk: none. The config text is fixed.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none. Compose writes one read-only file into the proxy container of the run.
- Network or external service impact: the e2e proxy keeps a connection for more requests. It listens on the loopback address of the run only.
- Dependency or supply-chain impact: none. No package or image changes.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- A test that sends more than 1000000 requests in one context: not possible in a test of 240 s or less.
- A connection that is idle for 65 s: nginx closes it with a GOAWAY as before. The idle close does not race a request, because no request is in flight.
- A developer runs the dev stack (`--profile dev`) without `compose.e2e.yaml`: it keeps the nginx default. Refer to "Not in this PR" of the PR draft.

## Test guidance
- AC1 -> `tests/test_e2e_runner.py::test_e2e_proxy_keeps_connections_past_default_request_limit`, and `nginx -T` in the proxy of a run.
- AC2 -> review of the diff.
- AC3 -> the repeat runs in the test plan.
- AC4 -> `make e2e-dev`.
- AC5 -> review of the diff, and the repeat run of `at108-account-switch.spec.ts`.

## Decision log
- 2027-01-02: the fix goes in the e2e Compose override. The brief limits this packet to `e2e/`, and the dev proxy serves developers with the same Vite server. A change of the product proxy needs its own packet, so the PR draft lists it as a follow-up.
- 2027-01-02: the test helpers do not reload a blank page. A reload after a failed load is a retry that hides the cause.
- 2027-01-02: the two session expiry cases wait 1.6 minutes each for the idle limit. They run in the AT-108 group run and in the full suite, not 20 times. The job has a limit of 3 hours.
