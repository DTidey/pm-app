# App test hardening

**Spec file:** `docs/specs/057-app-test-hardening.md`  
**Spec slug:** app-test-hardening  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-16

## Problem statement
- Codex flagged three older tests in `web/src/App.test.tsx` in packet 042, round 3 (`3ba0021`). Packet 042 deferred them to a follow-up. David chose this packet on 2026-12-16.
- The tests pass on `main` `8c734e0`. They do not prove what their names claim:
  - "a 401 of the old session while the account switch clears the browser state changes nothing". All purges waited on one shared `caches.keys()` promise. So the test cannot tell one purge from two.
  - "a 401 during a resume wins over the later /me answer of that resume". The test does not count the board reads. A stale `/me` answer that mounts the board again is not detected.
  - "a resume during a pending switch stops it. The new answer decides the user". The newer `/me` answers before the switch purge ends. So the test never checks a purge that ends while the newer `/me` is still pending.
- Goal: each test proves its claim. The application code does not change.
- Expected outcome: a defect in the guarded rule makes the test fail. The section "Mutation evidence" lists one such defect for each test.
- Round 2 (Codex review of `516dfde`): three steps of the changed tests did not prove that they reached the App:
  - Test 1 answered the 401 with `answerWithoutBody()`. `failureOf()` in `web/src/api.ts` reads the body of every 401, and one macrotask can end before that read.
  - Test 1 clicked Create before the project read enabled it. Then no POST goes out, and the test passes without a 401.
  - The setup of test 3 created the held Cache Storage promise before the App called `caches.keys()`. A switch that never starts its purge then passes both tests.
- Round 3 (Codex review of `1ca9be1`):
  - Both pending-switch tests answered the held resume `/me` inside `act()`. The App reads the body of a 200 `/me` answer, so AC7 needs `answerJson()`.
  - After the stopped purge ended, the old-order test checked only the user names. An extra `/me` that returned A again was not detected.

## Cause
### Test 1: the shared Cache Storage step
- Before packet 051, a screen 401 during an account switch started a second purge. Codex asked for separate promises for the account-switch purge and the screen-401 purge.
- Packet 051 (DEC-48) changed the rule. A 401 of the old session A now changes nothing, because the tab holds no current session during the switch. The test name and comment record this.
- So the correct check now is: the 401 starts no second purge, and the release of the account-switch purge alone shows B.
- With the shared promise, a 401 that wrongly starts a purge and a `/me` read is not detected. The second purge ends with the first. The `/me` read of a `session_changed` recovery returns B, so B still shows.

### Test 2: no board read count
- The test checks the sign-in link and that no data of A shows. A stale `/me` answer that applies mounts the board again. The board read then gets the next 401 and the sign-in link comes back. The old checks can then pass.

### Test 3: only one order
- The resume sets a boundary that stops the pending switch (the generation check after `clearBrowserState()`).
- When the newer `/me` answers first, its own apply also advances the generation. So the old order passes even without the boundary.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-29.5 | C | 07-decision-register.md | Tested, not changed: an account switch hides everything and purges the browser state before it shows the new user |
| AC-29 | C | 03-access-control.md | Tested, not changed: a resume and a stale `/me` answer bring back no data of the old user |
| DEC-48 | C | 07-decision-register.md | Tested, not changed: a 401 of an older session ends no newer session and starts no purge |
| AT-108 | C | 03-access-control.md, section 5 | Part: the account switch and session expiry cases in the web client. Mechanism evidence only |

## Scope
In scope:
- The three tests above in `web/src/App.test.tsx`.
- Test 3 splits into two tests with one shared setup function, one test for each order.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- App code: `web/src/**` other than `App.test.tsx`.
- The API, other tests, dependencies, migrations, `.github/`, `docs/requirements/`, ADRs and other specs.
- The files of packet 056 (`pm.live` and its documents).

## Assumptions
- Packet 051 made the screen-401 purge of test 1 obsolete. The hardened test checks the DEC-48 rule of `main`, not the pre-051 rule of the Codex finding.
- A stronger assertion that fails shows an application defect. This packet then records it in "Questions for David" and keeps the old test. No stronger assertion failed.

## Proposed behavior / API
### Public interface
- No change to the application.
- Test 1: the `caches.keys()` stub returns a new held promise for each call. The test keeps the resolve function of each call in `purges`.
- Test 3: the new local helper `resumeDuringPendingSwitch()` holds the shared setup.
- Round 2: `resumeDuringPendingSwitch()` uses the same counting `caches.keys()` stub as test 1. It checks one purge before the resume and 3 `/me` requests after it.

### Inputs / outputs
- Inputs: the existing fetch and Cache Storage stubs of `App.test.tsx`.
- Outputs: test results.
- Error handling: no change.

### Examples
```bash
npm --prefix web test -- src/App.test.tsx -t "a 401 of the old session|a 401 during a resume wins|a resume during a pending switch|a switch purge that ends after"
```

## Acceptance criteria
- AC1: Test 1 gives each `caches.keys()` call its own held promise. It checks exactly one purge before the 401, after the 401 and after B shows. It checks that the 401 starts no `/me` read. It releases only the account-switch purge, and then B shows. Round 2: the test clicks Create only after Create is enabled, and checks exactly one `POST /api/v1/tasks` before the focus. It answers the 401 with `answerJson()`, so the checks run after the App read the 401 body.
- AC2: Test 2 checks exactly 2 board reads before the stale `/me` answer and exactly 2 after it.
- AC3: Test 3 releases the account-switch purge while the newer `/me` is still pending. It then checks that no B, no A and no sign-in link show, and that "Loading." shows. Then the newer `/me` answers A, and A shows without B.
- AC4: A separate test keeps the old order of test 3: the newer `/me` answers first, then the purge ends. The two tests share one setup function. Round 2: the setup checks exactly one `caches.keys()` call before the resume and exactly 3 `GET /api/v1/me` requests after it. The tests release the purge and the `/me` answer only after these checks. Round 3: both tests answer the resume `/me` with `answerJson()`. Both tests check exactly 3 `GET /api/v1/me` requests at the end. The old-order test also checks that "A secret" still shows after the purge ends.
- AC5: For each of AC1 to AC3, one named mutation of the application code makes the new test fail, and the `main` version of the test passes with that mutation. The mutations are not committed.
- AC6: The packet changes no application code and adds no dependency. Each changed test passes 20 separate runs. The whole `App.test.tsx` file passes 20 separate runs.
- AC7: Round 2 generalising check. In the four tests of this packet, each step that answers a held request or releases a held promise is proven to reach the App:
  - An answer with a JSON body that the App reads uses `answerJson()`.
  - A held promise is released only after a call count shows that the App called it.
  - A click that must send a request is followed by a call count for that request.
  - The test plan lists each step and its proof. The PR draft lists older tests with the same gap as Follow-ups.
  - Round 3: after each release step, a request count detects an extra request.

## Mutation evidence
Each mutation is a temporary edit of the application. Hermes restored the files after each run.

| Test | Mutation | `main` test | New test |
|---|---|---|---|
| Test 1 | `api.ts` maps every 401 to `signed-out`, and `onSignedOut()` treats no current session as `session_changed` | passes | fails: 2 purges |
| Test 2 | `endSession()` does not mark the pending `/me` reads as applied | passes | fails: 3 board reads |
| Test 3 | the resume `boundary()` does not advance the generation | passes | fails: B shows. The old-order test passes |
| Tests 3 and 4 (round 2) | the switch hides A, then waits forever instead of `clearBrowserState()` | passes (`516dfde` version) | both fail: no `caches.keys()` call |

A mutation of `onSignedOut()` alone does not reach test 1. The `api.ts` check maps a 401 of a session that is not current to `failed`, so no screen calls `onSignedOut()`.

## Security considerations
- Auth/authz impact: none. The tests check the session and account-switch rules. They do not change them.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use synthetic users and tokens.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none. The tests stub `fetch` and Cache Storage.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: no meaningful security impact. The diff holds one test file and documents only.

## Edge cases
- A purge that never starts: test 1 fails at the first `purges` length check.
- A Cache Storage step called again after B shows: test 1 fails at the last `purges` length check.
- A stopped switch that shows the sign-in link when its purge ends: test 3 fails.

## Test guidance
- AC1 -> `web/src/App.test.tsx`, "a 401 of the old session while the account switch clears the browser state changes nothing"
- AC2 -> `web/src/App.test.tsx`, "a 401 during a resume wins over the later /me answer of that resume"
- AC3 -> `web/src/App.test.tsx`, "a resume during a pending switch stops it. The new answer decides the user"
- AC4 -> `web/src/App.test.tsx`, "a switch purge that ends after the newer /me answer of a resume changes nothing"
- AC5 -> the section "Mutation evidence" of this spec and the test plan
- AC6 -> `git diff --stat main`. The repeat runs in the test plan.
- AC7 -> the section "Generalising check (round 2)" of the test plan

## Decision log
- 2026-12-16: test 1 checks the DEC-48 rule of `main`. The second purge of the Codex finding no longer exists after packet 051. So separate promises now prove that only one purge runs.
- 2026-12-16: test 1 keeps the `unauthenticated` 401. The purge count detects a wrong session end for both problem types.
- 2026-12-16: test 3 keeps the old order as a separate test. The new order alone does not cover a purge that ends after the newer answer applied.
- 2026-12-16, round 2: test 1 waits for an enabled Create button in the test itself. The shared helper `openDraftOnBoard()` does not change, because other tests use it.
- 2026-12-16, round 2: a step that uses `answerJson()` counts as proven. Its wait ends only when the App reads the body, so the request went out and the App got the answer.
- 2026-12-16, round 2: a `/me` 401 keeps `answerWithoutBody()`. `fetchMe()` returns on a 401 without a body read.
- 2026-12-16, round 3: a 200 `/me` answer uses `answerJson()`. `fetchMe()` reads its body with `response.json()`, so the wait ends.
- 2026-12-16, round 3: the release checks count the `/me` requests. An extra `/me` is the request that a wrong session decision sends.
