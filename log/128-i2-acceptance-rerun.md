# Packet 128: Increment 2 acceptance rerun on `9a86c0d`

## 2026-12-26: method

- The worktree started from `9a86c0d` (merge of PR #188). The packet changes no code or test, so each run is a run on `9a86c0d`.
- The shared `.venv` stayed unchanged. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`, or with `uv run --no-sync`. `npm ci` ran in `web/` and `e2e/` of the worktree.
- `make e2e-dev` ran first, under `flock /dev/shm/pm-e2e.lock`, and `make test` ran after it. The two did not run in parallel, so the AT-136.11 timing samples did not share the host with `make test`.
- `pytest --collect-only -q` prints only counts per file, because `pyproject.toml` already sets `-q`. `-o addopts=""` gives the node IDs.
- A script rewrote the 9 rows of section 9 and stopped when a row or its old state did not match. A second script checked each citation of the run record against the inventories and counted the states.

## 2026-12-26: state choices

- AT-136.2, AT-136.3, AT-136.20 and AT-136.24: Pass. Packet 105 removed the four `test.fails` marks, and `git log 84f814e..9a86c0d` shows no later change of `PendingFeedback.test.tsx` or `BoardPending.test.tsx`.
- AT-136.11: Gap with "Partial:". UX-01 says that the target "applies on the supported browsers and devices in 04-non-functional-and-operations". 04, section 6.2, names Edge, Chrome, Firefox, Safari, Firefox ESR and mobile Safari and Chrome. `feedback-timing.spec.ts` runs in Chromium at 1280 and 375 CSS pixels. The run rules say that a test that proves less gives a Gap. DEC-50.7 did not select option C, a partial test as evidence. Packet 105 left this reading to the rerun. Only David can decide that question. So the record gives Gap and an item with options.
- AT-18.4: Pass. DEC-54.2 states that the refusal meets the case, and the test passes. The row keeps "(updated)", because its evidence differs from the catalogue.
- AT-137.12: Deferred. DEC-54.1 has the four DEC-37.2 fields in "Deferrals (DEC-54)".
- AT-31.7 and AT-136.9: Manual pending. No screen reader session ran after 2026-12-18. DEC-50.8 says that the automated checks do not replace it.

## 2026-12-26: AT-130

- DEC-50.18 names run `2570a4ac191e` on `c9395f6`. Packet 098 argued that `66f6ed9` has the same paint path.
- That argument does not hold for `9a86c0d`. `git log c9395f6..9a86c0d` lists 11 packets that change `useBoard.ts`, `Board.tsx`, `BoardCard.tsx`, `BoardColumn.tsx`, `useLiveBoard.ts` or `api/src/pm/live/`.
- The packet does not change the AT-130 states, because DEC-50.18 names the run. It records the fact and an item for David. A new `make measure-at130` needs a quiet host, and other jobs ran on the host on 2026-12-26.

## 2026-12-26: manual sessions script

- Each control that M4 names exists in `web/src/` on `9a86c0d`: "Move to" buttons, "Down", "Edit", "Cancel", the Title field, "Changed by <name>." and "T-<n> moved down.". So no step changes.
- The script named only `https://pm.localhost:8443`. David runs the sessions on the demo, so the packet adds the demo set-up, as the Increment 3 script does.
- M4 starts from the state that M3 leaves. The packet adds the start state, so David can run M4 alone.
- The note under the M5 held requests table still says that no board test shows a pending indicator. M5 is not part of the screen reader rerun, so the packet leaves it and lists it as a follow-up.
