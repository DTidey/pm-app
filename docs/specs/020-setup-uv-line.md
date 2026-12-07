# Accept setup-uv patch tags in the workflow tests

**Spec file:** `docs/specs/020-setup-uv-line.md`  
**Spec slug:** setup-uv-line  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-07

## Problem statement
- Problem:
  - Dependabot PR #46 updates `astral-sh/setup-uv` from `v10.4.1` to `v10.4.2` in `ci.yml` and `e2e.yml`.
  - The `test` job of that PR fails two tests only. Both tests pin the exact tag `astral-sh/setup-uv@v10.4.1`:
    - `tests/test_repo_config.py::test_ci_workflow_shape`
    - `tests/test_e2e_workflow.py::test_e2e_workflow_steps`.
  - Every later setup-uv patch or minor update fails the same way.
  - setup-uv publishes only full version tags and no `v10` major tag (`log/changelog-2026-12-02.md`). The workflows must therefore keep a full `vX.Y.Z` tag.
- David's decision 2026-12-07 (packet 020):
  1. The tests accept any full tag on the setup-uv 10 line, `astral-sh/setup-uv@v10.<minor>.<patch>`. The check is a full match of the regular expression `v10\.[0-9]+\.[0-9]+` for the tag. A major update (v11) still fails on purpose, as the other version-line guards do (DEC-11).
  2. `ci.yml` and `e2e.yml` must use the same setup-uv tag. A test checks it.
  3. The workflows stay on `v10.4.1` in this packet. No file under `.github/` changes. Dependabot PR #46 does the update after this packet merges (`@dependabot rebase`).
- Goal:
  - A setup-uv patch or minor update on the 10 line passes the tests when both workflows get the same tag.
  - A setup-uv 11 tag, a short tag, a branch, a commit SHA or another owner fails the tests.
  - Different setup-uv tags in `ci.yml` and `e2e.yml` fail the tests.
- Affected area:
  - `tests/workflow_support.py` (new), `tests/test_workflow_support.py` (new)
  - `tests/test_repo_config.py`, `tests/test_e2e_workflow.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-07.md`.
- Expected outcome:
  - Dependabot PR #46 passes the `test` job after a rebase on `main`.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: the version rule. The tests keep setup-uv on the 10 line. A move to another major line needs a spec packet |

This packet changes no product behaviour. It changes tests only.

## Scope
In scope:
- One shared check for a setup-uv `uses` value on the 10 line, in `tests/workflow_support.py`.
- The use of this check in `test_ci_workflow_shape` and `test_e2e_workflow_steps`.
- A named check that `e2e.yml` uses the actions of `ci.yml`, so a test can show that a mismatch fails.
- Adversarial tests for the line check and for the mismatch check.

Out of scope / non-goals:
- Any change under `.github/`. The workflows stay on `v10.4.1`.
- The setup-uv update itself. Dependabot PR #46 does it.
- Any other version pin.
- The requirement documents, the architecture, the ADRs, the reviews and earlier specs. Spec 016 names `v10.4.1` as history and does not change.

## Assumptions
- setup-uv keeps its tag form `vX.Y.Z` on the 10 line.
- Dependabot updates both workflows in one PR, as PR #46 does.

## Proposed behavior / API
### Public interface
- `tests/workflow_support.py`:
  - `SETUP_UV`: the placeholder for a setup-uv tag on the 10 line in a list of `uses` values. It is a Python object with the representation `<setup-uv v10 line>`, not a string. No value that `yaml.safe_load` reads from a workflow can be equal to it.
  - `is_setup_uv_line(uses: str) -> bool`: true only for a full match of `astral-sh/setup-uv@v10\.[0-9]+\.[0-9]+`.
  - `mask_setup_uv(uses: list[str]) -> list[object]`: replaces each value on the 10 line with `SETUP_UV`. Other values stay unchanged.
- The two workflow tests compare `mask_setup_uv(...)` with a list that holds `SETUP_UV`. The other values and the order of the steps stay exact. A setup-uv 11 tag is not masked, so the list comparison fails.
- `tests/test_e2e_workflow.py`:
  - `action_problems(workflow, ci) -> list[str]`: empty when the e2e workflow uses `actions/checkout` and `astral-sh/setup-uv` at the versions of `ci.yml`, `actions/upload-artifact@v7`, and no other action.
  - `test_e2e_workflow_actions_match_ci` already compares the setup-uv version of the two files. It now calls `action_problems`. No second test does the same check.

### Inputs / outputs
- Inputs: the two workflow files and synthetic `uses` values in the adversarial tests.
- Outputs: pytest results.
- Error handling: a failed check shows the list difference or the problem text.

## Acceptance criteria
- AC1: One shared check in `tests/workflow_support.py` accepts a `uses` value only when it fully matches `astral-sh/setup-uv@v10\.[0-9]+\.[0-9]+`.
- AC2: `test_ci_workflow_shape` and `test_e2e_workflow_steps` use the shared check for setup-uv. `actions/checkout@v7`, `actions/setup-node@v7`, `actions/upload-artifact@v7`, the step names and the order of the steps stay exact.
- AC3: A test fails when `ci.yml` and `e2e.yml` use different setup-uv tags. `test_e2e_workflow_actions_match_ci` holds this check.
- AC4: Parametrised adversarial tests show the rule:
  - the check accepts `v10.4.1`, `v10.4.2`, `v10.5.0` and `v10.10.12`
  - the check rejects `v11.0.0`, `v9.9.9`, `v10`, `v10.4`, `v10.4.2-rc1`, `v10.4.2.1`, a commit SHA, `main` and another owner, for example `astral-sh-fork/setup-uv@v10.4.2`
  - a changed copy with a different setup-uv tag in one of the two workflows is a mismatch.
- AC5: No file under `.github/` changes. Both workflows stay on `astral-sh/setup-uv@v10.4.1`. No other test in `tests/`, `web/`, `api/` or `e2e/` names the exact setup-uv tag.
- AC6: A run on throwaway copies of the workflows shows:
  - `v10.4.2` in both files passes
  - `v10.4.2` in one file fails the match test
  - `v11.0.0` in both files fails the line check.
  The PR draft records the commands and the results.
- AC7: The test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md` record the packet.

## Security considerations
- Auth/authz impact: none. The workflows do not change.
- Input handling or injection risk: none. The tests read two files in the repository.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: the tests read `.github/workflows/ci.yml` and `.github/workflows/e2e.yml` only.
- Network or external service impact: none.
- Dependency or supply-chain impact:
  - Dependabot PRs for setup-uv on the 10 line pass CI and get auto-management, as other dependency PRs do.
  - A tag is mutable. This packet keeps the tag form of packet 001 and does not add a commit SHA pin. The `actions` CodeQL analysis does not change.
  - A setup-uv 11 tag still fails. A major update needs a spec packet.
- Security notes for reviewers/testers: no meaningful security impact. The packet changes tests only.

## Edge cases
- A tag with a leading zero, for example `v10.04.1`, matches the regular expression. setup-uv does not publish such tags.
- A trailing space or a new line after the tag does not match, because the check uses a full match.
- Two setup-uv steps in one job: the step list check expects exactly one.

## Test guidance
- AC1 -> `tests/test_workflow_support.py`: `test_setup_uv_line_accepts`, `test_adversarial_setup_uv_line_rejects`
- AC2 -> `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_adversarial_ci_setup_uv_literal_detected`. `tests/test_e2e_workflow.py`: `test_e2e_workflow_steps`, `test_adversarial_e2e_setup_uv_literal_detected`, `test_adversarial_e2e_setup_uv_as_step_name_detected`. `tests/test_workflow_support.py`: `test_mask_setup_uv`, `test_adversarial_placeholder_text_is_not_the_placeholder`
- AC3 -> `tests/test_e2e_workflow.py`: `test_e2e_workflow_actions_match_ci`, `test_adversarial_e2e_setup_uv_mismatch_detected`
- AC4 -> `tests/test_workflow_support.py`: `test_setup_uv_line_accepts`, `test_adversarial_setup_uv_line_rejects`, `test_adversarial_mask_keeps_other_lines`, `test_adversarial_placeholder_text_is_not_the_placeholder`. `tests/test_e2e_workflow.py::test_adversarial_e2e_setup_uv_mismatch_detected`
- AC5 -> `git diff --stat main` and `grep -rn "setup-uv" tests/ web/ api/ e2e/`
- AC6 -> the throwaway run in the PR draft
- AC7 -> review of the documents, and `.github/scripts/validate_pr.py` on the PR draft

Test plan: `docs/test-plans/020-setup-uv-line.md`

## Follow-ups
- After this packet merges, comment `@dependabot rebase` on PR #46.
- Possibly, a docs packet records David's decision 2026-12-07 in the decision register.

## Decision log
- 2026-12-07: David's decision 2026-12-07 (packet 020) selects the setup-uv 10 line rule, one tag for both workflows, and no workflow change in this packet.
- 2026-12-07: a small helper module `tests/workflow_support.py`, not a copy in each test file. Both test files use one rule, so the rule cannot drift. `tests/container_support.py` uses the same pattern.
- 2026-12-07: the tests mask the setup-uv value and compare the whole list. A separate check for each list item loses the order check.
- 2026-12-07 (review round 2): `SETUP_UV` is an object, not the string `astral-sh/setup-uv@<v10 line>`. With the string, a workflow that held this literal in both files passed every shape and match test. `test_e2e_workflow_steps` also checks the `uses` values alone. Its label list cannot tell a step name from a `uses` value.
- 2026-12-07: no new test for the tag match. `test_e2e_workflow_actions_match_ci` already compares the setup-uv version of `e2e.yml` with `ci.yml`. The packet moves the comparison into `action_problems`, so an adversarial test can feed it a changed copy.
