## Summary
- Implements David's decision 2026-12-07 (packet 020).
- The workflow tests accept any full setup-uv tag on the 10 line, `astral-sh/setup-uv@v10.<minor>.<patch>`. A v11 tag still fails on purpose (DEC-11).
- `ci.yml` and `e2e.yml` must use the same setup-uv tag. `test_e2e_workflow_actions_match_ci` already checked this. It now calls `action_problems`, so an adversarial test can feed it a changed copy.
- The shared check is in `tests/workflow_support.py`. `test_ci_workflow_shape` and `test_e2e_workflow_steps` use it. The other actions, the step names and the step order stay exact.
- Review round 2:
  - The placeholder `SETUP_UV` is an object, not the string `astral-sh/setup-uv@<v10 line>`. With the string, a workflow with this literal in both files passed every test. No value that `yaml.safe_load` reads can be equal to the object.
  - `test_e2e_workflow_steps` also checks the `uses` values alone. A step with the setup-uv text as its name and no `uses` key now fails it.
  - The mismatch test derives its new tag from the loaded tag (the next patch), not a fixed `v10.99.0`.
- No file under `.github/` changes. Both workflows stay on `v10.4.1`. After the merge, `@dependabot rebase` on PR #46 does the update to `v10.4.2`.

## Spec
- Spec: `docs/specs/020-setup-uv-line.md`
- Test plan: `docs/test-plans/020-setup-uv-line.md`
- PR draft path: `.ai/pr-description/020-setup-uv-line.md`
- Requirements covered:
  - DEC-11 (C, part: the version rule. setup-uv stays on the 10 line).

## Acceptance Criteria
- [x] AC1: One shared check in `tests/workflow_support.py` accepts a `uses` value only for a full match of `astral-sh/setup-uv@v10\.[0-9]+\.[0-9]+`.
- [x] AC2: `test_ci_workflow_shape` and `test_e2e_workflow_steps` use the shared check. The other actions, the step names and the step order stay exact.
- [x] AC3: A test fails when `ci.yml` and `e2e.yml` use different setup-uv tags. `test_e2e_workflow_actions_match_ci` holds this check.
- [x] AC4: Parametrised adversarial tests for the accepted and rejected tags, and for a mismatch in either workflow.
- [x] AC5: No file under `.github/` changes. Both workflows stay on `v10.4.1`. No other test names the exact setup-uv tag.
- [x] AC6: The throwaway run on changed workflow copies. Refer to "Validation".
- [x] AC7: The test plan, this PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The packet changes tests only. The workflows, their permissions and their triggers do not change.
  - Dependabot PRs for setup-uv on the 10 line can now pass CI and get the same auto-management as the other dependency PRs. A v11 tag still fails and needs a spec packet.
  - The tag stays a mutable full version tag, as in packet 001. This packet adds no commit SHA pin.

## Validation
- Throwaway run (AC6): the script `/dev/shm/p020/proof.py` copied `tests/`, `api/tests/`, `.github/workflows/` and `pyproject.toml` to `/dev/shm/p020/proof/<scenario>`. It changed the tags in the copies. It ran these three tests in each copy:
  - `tests/test_repo_config.py::test_ci_workflow_shape`
  - `tests/test_e2e_workflow.py::test_e2e_workflow_steps`
  - `tests/test_e2e_workflow.py::test_e2e_workflow_actions_match_ci`.

| Scenario | `ci.yml` | `e2e.yml` | Result |
|---|---|---|---|
| baseline | `v10.4.1` | `v10.4.1` | 3 passed |
| both updated | `v10.4.2` | `v10.4.2` | 3 passed |
| `e2e.yml` only | `v10.4.1` | `v10.4.2` | 1 failed (`test_e2e_workflow_actions_match_ci`), 2 passed |
| `ci.yml` only | `v10.4.2` | `v10.4.1` | 1 failed (`test_e2e_workflow_actions_match_ci`), 2 passed |
| major update | `v11.0.0` | `v11.0.0` | 2 failed (`test_ci_workflow_shape`, `test_e2e_workflow_steps`), 1 passed |
| literal placeholder (round 2) | `<v10 line>` | `<v10 line>` | 2 failed (`test_ci_workflow_shape`, `test_e2e_workflow_steps`), 1 passed |
| literal placeholder, helper of round 1 | `<v10 line>` | `<v10 line>` | 3 passed. This row shows the defect that round 2 fixes |

- In the table, `<v10 line>` stands for the tag text of `astral-sh/setup-uv@<v10 line>`. The last row uses `tests/workflow_support.py` of commit `9f56fa8`.
- The script deleted `/dev/shm/p020/proof`. Both workflows on the branch keep `astral-sh/setup-uv@v10.4.1`.
- `grep -rn "setup-uv" tests/ web/ api/ e2e/` (without `node_modules`) found the exact tag only in the two tests of the problem statement. `test_e2e_workflow_actions_match_ci` compares the two files and names no tag.
- `make lint` passed (Ruff, mypy, import-linter, `tsc`, ESLint).
- `make test` passed: pytest 1802 passed and 0 skipped (review round 2, was 1792), so every Docker test ran. Vitest 12 files and 186 tests passed. The web build passed `check:no-eval`. No test container, network or image tag remained.
- `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `.github/scripts/validate_pr.py` passed on this draft.
- The tests ran in a private virtual environment and a worktree `node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- A Dependabot PR that updates only one of the two workflows fails the match test. Dependabot updates both files in one PR today, as PR #46 does.
- A setup-uv minor update on the 10 line now passes without a spec packet. The other actions use a major tag, so they accept minor updates in the same way.
