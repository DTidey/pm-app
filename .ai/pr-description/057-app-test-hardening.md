## Summary
- Packet 057 hardens three older account switch tests in `web/src/App.test.tsx`. Codex flagged them in packet 042, round 3 (`3ba0021`). They passed on `main` but did not prove their claims.
- Test 1, "a 401 of the old session while the account switch clears the browser state changes nothing": each `caches.keys()` call now gets its own held promise. The test proves that the 401 starts no second purge and no `/me` read. The release of the account-switch purge alone shows B.
- Test 2, "a 401 during a resume wins over the later /me answer of that resume": the test now checks exactly 2 board reads before and after the stale `/me` answer.
- Test 3, "a resume during a pending switch stops it. The new answer decides the user": the account-switch purge now ends while the newer `/me` is still pending. A new test keeps the old order, with one shared setup function.
- Test 1 follows DEC-48 (packet 051). After packet 051, a 401 of the old session starts no purge. So the separate promises now prove one purge, not the order of two purges.
- No stronger assertion failed, so no application defect was found. No application code, dependency, migration or workflow changes.

## Spec
- Spec: `docs/specs/057-app-test-hardening.md`
- Test plan: `docs/test-plans/057-app-test-hardening.md`
- PR draft path: `.ai/pr-description/057-app-test-hardening.md`
- Requirements covered:
  - DEC-29.5, AC-29 and DEC-48 (C): tested, not changed
  - AT-108 (C): part, mechanism evidence.

## Acceptance Criteria
- [x] AC1: Test 1 gives each `caches.keys()` call its own held promise. It checks exactly one purge before the 401, after the 401 and after B shows. It checks that the 401 starts no `/me` read. It releases only the account-switch purge, and then B shows.
- [x] AC2: Test 2 checks exactly 2 board reads before the stale `/me` answer and exactly 2 after it.
- [x] AC3: Test 3 releases the account-switch purge while the newer `/me` is still pending. It then checks that no B, no A and no sign-in link show, and that "Loading." shows. Then the newer `/me` answers A, and A shows without B.
- [x] AC4: A separate test keeps the old order of test 3: the newer `/me` answers first, then the purge ends. The two tests share one setup function.
- [x] AC5: For each of AC1 to AC3, one named mutation of the application code makes the new test fail, and the `main` version of the test passes with that mutation. The mutations are not committed.
- [x] AC6: The packet changes no application code and adds no dependency. Each changed test passes 20 separate runs. The whole `App.test.tsx` file passes 20 separate runs.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The diff holds one test file and documents only.
  - Test 1 checks the DEC-48 rule of `main`, not the pre-051 rule of the Codex finding.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format (643 files), mypy (356 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3801 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - The first `make test` run reached its 10-minute background limit at 49 percent. It had one pytest failure, and the kill removed its name. The full rerun had no failure. This packet changes no Python file.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding. The first run stopped on a network reset during pip-audit. The rerun passed.
  - `make precommit`: ruff and ruff-format pass.
  - Repeat: 20 of 20 separate runs of the 4 changed tests passed. 20 of 20 separate runs of the whole `App.test.tsx` (82 tests) passed.
  - Mutations: each of the 3 mutations in the spec fails the new test and passes the `main` test.
  - `.github/scripts/validate_pr.py` passes on this draft.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Packet 056 runs beside this packet. Both add a `CHANGELOG.md` entry and a log entry. The packet that merges second merges `main` and keeps both entries, with `main` first.

## Questions for David
- None.
