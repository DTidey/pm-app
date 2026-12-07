# Test Plan: setup-uv-line

Path: `docs/test-plans/020-setup-uv-line.md`

Spec: `docs/specs/020-setup-uv-line.md`

## What changed
- `tests/workflow_support.py` (new): the shared check `is_setup_uv_line` and the helper `mask_setup_uv`.
- `tests/test_repo_config.py::test_ci_workflow_shape` and `tests/test_e2e_workflow.py::test_e2e_workflow_steps` use the shared check. They accept any full setup-uv tag on the 10 line.
- `tests/test_e2e_workflow.py`: the new function `action_problems` holds the comparison of `test_e2e_workflow_actions_match_ci`.
- No file under `.github/` changes.

## How the tests run
- `make test` runs the pytest files below. They parse the YAML and need no Docker and no GitHub.
- A throwaway run copies `tests/`, `api/tests/`, `.github/workflows/` and `pyproject.toml` to `/dev/shm/p020/proof/<scenario>`. It changes the setup-uv tag in the copies and runs the three workflow tests there. Then it deletes the copies. The PR draft records the results.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `tests/test_workflow_support.py`: `test_setup_uv_line_accepts` (4 cases), `test_adversarial_setup_uv_line_rejects` (16 cases) |
| AC2 | `tests/test_repo_config.py::test_ci_workflow_shape`, `tests/test_e2e_workflow.py::test_e2e_workflow_steps`, `tests/test_workflow_support.py::test_mask_setup_uv` |
| AC3 | `tests/test_e2e_workflow.py`: `test_e2e_workflow_actions_match_ci`, `test_adversarial_e2e_setup_uv_mismatch_detected` (2 cases) |
| AC4 | `tests/test_workflow_support.py`: `test_setup_uv_line_accepts`, `test_adversarial_setup_uv_line_rejects`, `test_adversarial_mask_keeps_other_lines` (3 cases). `tests/test_e2e_workflow.py::test_adversarial_e2e_setup_uv_mismatch_detected` |
| AC5 | `git diff --stat main -- .github` is empty. `grep -rn "setup-uv" tests/ web/ api/ e2e/` finds no other exact tag |
| AC6 | The throwaway run in the PR draft |
| AC7 | Review of the documents. `.github/scripts/validate_pr.py` on the PR draft |

## Acceptance tests of 06
- This packet changes no product behaviour. It closes no acceptance test of `docs/requirements/06-delivery-and-acceptance.md`.

## Adversarial cases
Beyond the spec edge cases:
1. The line check rejects these values (`test_adversarial_setup_uv_line_rejects`):
   - another major line: `v11.0.0`, `v9.9.9`
   - a short tag: `v10`, `v10.4`
   - a pre-release or a fourth part: `v10.4.2-rc1`, `v10.4.2.1`
   - a commit SHA and the branch `main`
   - another owner or path: `astral-sh-fork/setup-uv`, `fork/astral-sh/setup-uv`, `astral-sh/setup-uv-fork`
   - no `v`, or an upper-case `V`
   - a trailing new line or a leading space
   - an Arabic-Indic digit in the major version. The regular expression uses `[0-9]`, not `\d`.
2. A tag off the 10 line stays unmasked. The list comparison of a workflow test then fails (`test_adversarial_mask_keeps_other_lines`).
3. A changed copy with `v10.99.0` in `e2e.yml` only, or in `ci.yml` only, is a mismatch. Both tags are on the 10 line, so only the match check finds it. The same tag in both copies is no mismatch (`test_adversarial_e2e_setup_uv_mismatch_detected`).
