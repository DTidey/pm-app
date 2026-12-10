# Test Plan: flaky-app-project-create

Path: `docs/test-plans/042-flaky-app-project-create.md`

Spec: `docs/specs/042-flaky-app-project-create.md`

## What changed
- `web/src/App.test.tsx`: the create test and the move test after navigation wait on real conditions.
- Round 2: the other late-answer tests of `App.test.tsx` wait for the App to handle the late answer. The table below lists each test.
- `web/src/testSupport.ts`: the helpers `settle()` and `watchBody()` of packet 040.
- No app, API or e2e file changes.

## How the stress runs work
- A shell loop runs `npx vitest run src/App.test.tsx` and keeps the log of each failed run.
- Four loops run at the same time. The parallel runs load the CPU of the 4-core machine.

## Reproduction before the fix
- On `4841254`: 170 runs of the file, 4 loops at the same time (50, 40, 40 and 40 runs). 1 run failed.
- The failure was in the create test, at `App.test.tsx:206`. The row link "Website relaunch" did not exist. The DOM showed "Loading." in place of the list.
- No run failed at the list read count. The fixed test also removes that order assumption.

## Acceptance criteria and tests
| AC | Tests |
|---|---|
| AC1 | "a project create that answers after navigation changes nothing on the newer list" |
| AC2 | The create test and "a move that answers after navigation changes nothing and reads no board" |
| AC3 | Mutation 1 and mutation 2 below |
| AC4 | 240 runs of the file under load and 5 runs of the full web suite. The PR draft records the counts |
| AC5 | `git diff --stat main` and `make lint`, `make test`, `make security`, `make precommit` |
| AC6 | The round 2 tests below that change |
| AC7 | Mutation 3 below |
| AC8 | "a screen 401 that answers before /me purges the history state and the storage", with mutation 4 below |

## Round 2: each held answer in `App.test.tsx`
The search covered each `resolve(`, `reject(` and `releaseKeys(` call of a held answer. Each row names the test and the answer.

"Body and settle" means `watchBody()`, a wait for the body read, then `settle()`. "Settle" means `settle()` alone, because the App reads no body.

| Test | Held answer | Check after it | Change |
|---|---|---|---|
| a project create that answers after navigation changes nothing on the newer list | create 201 | form, notice, list reads | Round 1: body and settle |
| a move that answers after navigation changes nothing and reads no board | move 200 | notice, alert, board reads | Round 1: body and settle |
| a focus /me that answers after a screen 401 does not undo the sign-out | `/me` 200 | sign-in link, no user, board reads | Body and settle |
| the initial /me that answers after a screen 401 does not undo the sign-out | `/me` 200 | sign-in link, board reads | Body and settle |
| a focus /me that answers after sign-out does not show the user again | `/me` 200 | no user | Body and settle |
| an older /me OK after a newer /me 401 keeps the user signed out | `/me` 200 | sign-in link, no user | Body and settle |
| a focus check that returns another user drops every draft and all data of the old user | board 200 of user A | no data of A | Body and settle |
| a create queued behind a Refresh sends the token rotated meanwhile | board 200 | waits for "Task T-3 created." | None. A positive wait follows |
| a restored page hides all content until /me answers, then shows the new user | `/me` 200 | waits for "Bea Byte" | None. A positive wait follows |
| a 401 while the account switch clears the browser state stops the switch | create 401 | no sign-in link, no user B | Settle |
| the same test | `caches.keys()` | waits for the sign-in link | None. A positive wait follows |
| the three "a resumed tab" tests (`resumeWith()`) | `/me` 200 or 401 | each test waits for a positive result first | None |
| a focus that follows a hidden period also hides the content until /me answers | `/me` 200 | waits for the content | None. A positive wait follows |
| a plain focus with no hidden period hides nothing while /me runs | `/me` 200 | content and draft stay | Body and settle |
| a 401 during a resume wins over the later /me answer of that resume | `/me` 200 | sign-in link, no data, no user | Body and settle |
| a failed resume check keeps the content hidden until a later check confirms the user | `/me` network error, not held | content stays hidden | Settle, in place of an empty `act()` |
| an older /me answer of A after a resume keeps the content hidden. The new answer B wins | older `/me` 200 | content hidden, "Loading." | Body and settle. The newer answer has a positive wait |
| an older /me answer after a resume, then the new answer A, gives the draft back | older `/me` 200 | content hidden | Body and settle. The newer answer has a positive wait |
| an older /me answer of A after a restore does not show A. The new answer B wins | older `/me` 200 | no data, no user, "Loading." | Body and settle. The newer answer has a positive wait |
| an older /me that fails after a boundary changes nothing | older `/me` network error | no sign-in link, "Loading." | Settle. The newer answer has a positive wait |
| a resume during a pending switch stops it. The new answer decides the user | `caches.keys()` | no user B | Settle. The `/me` answer has a positive wait |
| an older /me answer of B after a resume starts no switch | older `/me` 200 | no user B, storage kept | Body and settle. The newer answer has a positive wait |
| a 401 of a move by user A after the switch to user B keeps B signed in | move 401 | user B and board of B stay | Settle |
| a failed sign-out of user A after the switch to user B shows no error to B | sign-out 500 | no alert, user B stays | Settle |
| a 401 of user B after the switch from user A ends the session of B | board 401 | waits for the sign-in link | None. A positive wait follows |
| a page restored from the back-forward cache hides the content before the first paint | `/me` 200 | waits for the content | None. A positive wait follows |
| a resumed tab hides the content in the visibilitychange task, before the first paint | `/me` 200 | waits for the content | None. A positive wait follows |
| a screen 401 that answers before /me purges the history state and the storage | `/me` 401 | sign-in link, history state | Settle |
| a screen 401 shows the sign-in link only after the Cache Storage purge ends | Cache Storage delete | waits for the sign-in link | None. A positive wait follows |

## Round 3: checks that cannot fail
Codex review of `ef5d2ec`: a "changes nothing" check is useless when the wrong behaviour gives the same end value.
- Changed: "a screen 401 that answers before /me purges the history state and the storage".
  - The first purge empties the storage and the history state. A second purge by the late `/me` 401 gave the same values, so the test passed.
  - The test now sets a new local storage entry, a new session storage entry and a new history state after the first purge. It checks that all three survive the late answer.
- No change for the other "changes nothing" tests. In each of them, a wrong late answer changes a checked value:
  - The create and move tests: a notice, an alert or one more list or board read.
  - The late `/me` 200 tests: the user name, the hidden content or the sign-in link.
  - The stale board answer of user A: the text "A secret".
  - "an older /me answer of B after a resume starts no switch": it already sets the `probe` entry and checks that it survives.
  - The 401, 500, network error and `caches.keys()` tests: the sign-in link, an alert, "Loading." or the name of user B.

## Adversarial cases
- Mutation 1: remove the unmount check at the start of `reload()` in `web/src/useApiData.ts`. The late create answer then sends a list read. The create test fails with 3 list reads where it expects 2.
- Mutation 2: remove both closed-board checks of `request` in `web/src/useBoard.ts`. The late move answer then reads the board. The move test fails with 2 board reads where it expects 1.
- Mutation 3 (round 2): remove the check of `App.tsx` that drops an older `/me` answer (`id <= appliedRead.current`). 9 tests fail:
  - the four `/me` tests from "a focus /me that answers after a screen 401 does not undo the sign-out"
  - the four "an older /me answer" tests after a resume or a restore
  - "an older /me that fails after a boundary changes nothing".
- The round 1 form of the tests fails the same 9 tests with mutation 3 on a fast machine. The new waits keep this proof on a slow run.
- Mutation 4 (round 3): remove `id <= appliedRead.current` in `App.tsx` again. The late `/me` 401 then applies and purges a second time. The PR draft records the result.
- Load: 4 parallel runs of the file. Before the fix, this load gave the failure.
- The fixed count of 2 list reads also fails when the newer list sends an extra read on mount.
- Hermes restored each mutation after the run. `git diff -- 'web/src/*.ts' 'web/src/*.tsx'` then showed only `App.test.tsx`.

## Mapping to the acceptance tests in 06
- No acceptance test in 06 checks a late answer after navigation. These tests are mechanism evidence for the packet 013 rule.
- AT-01 (C) and AT-06 (C), screen parts, do not change. Packet 013 maps them.
- AT-108 (C), the account switch and session expiry cases, part. These tests check that a late answer from before a switch or a session expiry brings back no user and no data of user A:
  - "a focus check that returns another user drops every draft and all data of the old user"
  - "a 401 while the account switch clears the browser state stops the switch"
  - "an older /me answer of A after a resume keeps the content hidden. The new answer B wins"
  - "an older /me answer of A after a restore does not show A. The new answer B wins"
  - "a resume during a pending switch stops it. The new answer decides the user"
  - "an older /me answer of B after a resume starts no switch"
  - "a 401 of a move by user A after the switch to user B keeps B signed in"
  - "a failed sign-out of user A after the switch to user B shows no error to B"
  - "a screen 401 that answers before /me purges the history state and the storage".
- Round 2 makes each check run after the late answer. Round 3 makes the storage and history check of the last test able to fail. Packets 034 and 040 record the mapping and its gaps.
