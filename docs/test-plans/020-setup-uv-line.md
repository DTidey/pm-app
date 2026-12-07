# Test Plan: setup-uv-line

Path: `docs/test-plans/020-setup-uv-line.md`

Spec: `docs/specs/020-setup-uv-line.md`

## What changed
- `tests/workflow_support.py` (new): the shared check `is_setup_uv_line`, the helper `mask_setup_uv` and the placeholder `SETUP_UV`. The placeholder is an object, not a string (review round 2).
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
| AC2 | `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_adversarial_ci_setup_uv_literal_detected` (3 cases). `tests/test_e2e_workflow.py`: `test_e2e_workflow_steps`, `test_adversarial_e2e_setup_uv_literal_detected` (3 cases), `test_adversarial_e2e_setup_uv_as_step_name_detected`. `tests/test_workflow_support.py`: `test_mask_setup_uv`, `test_adversarial_placeholder_text_is_not_the_placeholder` (3 cases) |
| AC3 | `tests/test_e2e_workflow.py`: `test_e2e_workflow_actions_match_ci`, `test_adversarial_e2e_setup_uv_mismatch_detected` (2 cases) |
| AC4 | `tests/test_workflow_support.py`: `test_setup_uv_line_accepts`, `test_adversarial_setup_uv_line_rejects`, `test_adversarial_mask_keeps_other_lines` (3 cases), `test_adversarial_placeholder_text_is_not_the_placeholder` (3 cases). `tests/test_e2e_workflow.py::test_adversarial_e2e_setup_uv_mismatch_detected` |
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
3. A changed copy with the next patch tag in `e2e.yml` only, or in `ci.yml` only, is a mismatch. The test derives the tag from the loaded tag, for example `v10.4.2` from `v10.4.1`. It first asserts that the new tag differs from both loaded tags. Both tags are on the 10 line, so only the match check finds it. The same tag in both copies is no mismatch (`test_adversarial_e2e_setup_uv_mismatch_detected`).
4. Review round 2. The text of the placeholder is not the placeholder (`test_adversarial_placeholder_text_is_not_the_placeholder`). The line check rejects these values, and the masked list differs from the expected list:
   - `astral-sh/setup-uv@<v10 line>`, the string placeholder of round 1
   - `<setup-uv v10 line>`, the representation of the new placeholder
   - `astral-sh/setup-uv@<setup-uv v10 line>`.
5. Review round 2. A copy of `ci.yml` or of both workflows with `<v10 line>`, `<setup-uv v10 line>` or `v11.0.0` as the setup-uv tag fails the shape check. The match check alone passes these copies, because both files hold the same value (`test_adversarial_ci_setup_uv_literal_detected`, `test_adversarial_e2e_setup_uv_literal_detected`).
6. Review round 2. A step that has the name `astral-sh/setup-uv@v10.4.1` and no `uses` key passes the label list. The check of the `uses` values alone fails it (`test_adversarial_e2e_setup_uv_as_step_name_detected`).
