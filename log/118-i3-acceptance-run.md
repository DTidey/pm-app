# Packet 118: Increment 3 acceptance run

## 2026-12-25: method

- The worktree started from `c702e18`. The packet changes no code or test, so each run is a run on `c702e18`.
- The shared `.venv` stayed unchanged. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. `npm ci` ran in `web/` and `e2e/` of the worktree, because they had no `node_modules`.
- The evidence run of `make test` started on the clean worktree. The packet Markdown files were written while it ran, and the final `make test` ran with them. Neither run changes code or tests. `PYTEST_ADDOPTS` added a JUnit report and a base folder in `/dev/shm/p118`. The first start had no JUnit report, so the job stopped it after a few minutes and started it again.
- `make e2e-dev` ran under `flock /dev/shm/pm-e2e.lock`, in parallel with `make test`, to fit the 3-hour cap.
- A scratch script parsed the 548 case rows of the catalogue and checked each citation against the inventories. All 447 test citations are present on `c702e18`. A second script gave each case its state from the JUnit report and the e2e log. It also wrote the count tables and the tables of section 9.
- The run environment denies `gh`. A read-only GET of the public GitHub REST API gave the state of `CI` run 51808712030 and `E2E` run 51808712067.

## 2026-12-25: file names and the catalogue header

- The packet file stem is `118-i3-acceptance-run`, after the branch name and the scope. The commit section of the brief named `118-cf10-field-change-job` for the spec, the test plan and the PR draft, and said "not for a docs-only packet" for the test plan. The scope section of the same brief asked for `docs/specs/118-i3-acceptance-run.md` and a short test plan. Packet 115 met the same mismatch and chose the branch slug. This packet does the same and writes a short test plan.
- Spec 115 says nothing that allows a later packet to edit the catalogue. Its out-of-scope list keeps the Increment 2 catalogue unchanged, and DEC-50.13 does the same for that catalogue. So the header status line stays "Every case is Not run". Item N5 of the acceptance record asks David.

## 2026-12-25: state choices

- AT-60.8 is Pass (updated). `test_job_entries_removal_to_empty` of packet 114 filters the activity rows to the actor and the time of the latest field change. It asserts the exact list of entries: one for each of the two changed tasks. That is the whole expected outcome of AT-60.8, "Each changed task gets exactly one new activity entry".
- AT-60.20 stays Gap. No new test reads the `field.converted` audit entry. `test_organisation_change_reaches_every_state` of packet 116 counts activity entries, not audit entries.
- No case is Deferred. The catalogue already removed the later-increment parts (section 10), and no DEC defers an Increment 3 case.
- AT-106.16 and AT-106.20 are Pass, because the cited tests pass. Catalogue open item 9 asks the run to confirm that `422 not_found` and `403` are both a denial. The record gives the facts and leaves the reading to David (item 9).

## 2026-12-25: the CF-10 wait

- The brief states that David accepted the CF-10 wait on large fields on 2026-12-25. No DEC records it, and the write target of 04, section 5, is C. The packet does not record a decision. Item N1 asks for a DEC. This is not a stop under the brief rules, because no packet file contradicts a C rule: the acceptance record reports a measured miss.

## 2026-12-25: the runs and the two focus tests

- Local evidence run: pytest 5,359 passed. Vitest 1,532 passed and 1 failed. Playwright 142 passed.
- The failed Vitest test is `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" (packet 029). It passed alone and with its whole file. No case cites it. `make test` stops at the first failed step, so the web build and the no-eval check ran alone after it. Both passed.
- `E2E` run 51808712067 ended with success. `CI` run 51808712030 ended with failure. The public check annotation names `CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector" (packet 105). The job log needs authentication.
- That test passed in the local `make test`. Alone it failed in 3 of 13 runs with the same assertion as CI, at a load average of about 2.5 to 3. So it is flaky without host load. No case cites it, so no case state changes. The brief says not to fix a failed test. Item N2 of the acceptance record proposes a small test fix packet.
- The second `make test`, with the packet files, gave pytest 5,359 passed and one other Vitest failure: `DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed". It passed alone and with its file. The whole Vitest suite then passed alone, and the build and the no-eval check passed. No case cites it. The second `make e2e-dev` gave 142 passed.
- `make e2e-clean` did not run. The run reported that it left nothing. `make e2e-clean` removes the runs of all packets, and other packets run on this host.

## 2026-12-25: review round 2

- The review of `8f8c574` approved the packet with four non-blocking findings. Findings 1 to 3 are fixed. Finding 4 stays: the spec states the evidence source, and no script is kept.
- Finding 1: both records list the 18 Pass cases that rest on a reading for David. The items are 9, 11, 15, 21, 24, 25 and 32. The case IDs come from the catalogue rows that each item names. No state or count changes.
- Finding 2: the labels come from `TaskDiscussion.tsx`, `CommentForm.tsx` and `DiscussionComment.tsx`. The visible texts are "Edit", "Hide" and "Unhide". The accessible names are "Edit the comment of <author>, <time>" and the same form for Hide and Unhide. The time has the form "2026-12-25 16:40 UTC" (`serverTime()`).
- Finding 3: S5 runs use "Edit during run <n>" and "Live comment <n>", so each run finds its own comment.
- Generalising check: the steps of S1 to S4 now name each comment by its text. The demo task can hold other comments, so "the new comment" was not unique. No other review record has steps.
