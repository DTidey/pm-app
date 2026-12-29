# Test Plan: release-auto-approve

Path: `docs/test-plans/145-release-auto-approve.md`

## What changed
- File `.github/workflows/auto-approve-own-prs.yml`: the job condition also accepts head branches that start with `release/`. The comment at the top names the three prefixes.
- File `tests/test_pull_request_workflows.py`: the pinned condition `OWN_PRS_IF` holds the `release/` term.
- File `tests/test_workflow_docs.py`: the GitHub section of AGENTS.md must name `hermes/`, `codex/` and `release/`.
- New file `tests/test_auto_approve_release.py`:
  - The helper `approved_prefixes()` reads the condition. It accepts only the shape `<owner check> && (<prefix term> || ...)`.
  - The helper `approves()` decides for one author and one head branch, as the `if:` does.

## Acceptance tests (06)
This is a workflow packet. The document 06 names no acceptance test for the CI workflows. This packet maps no AT.

## Acceptance criteria coverage
- AC1: the test `test_auto_approve_release.py::test_owner_branches_approved` (3 cases: `release/0.3.0`, a `hermes/` branch and a `codex/` branch).
- AC2:
  - the test `test_auto_approve_release.py::test_condition_has_owner_check_and_three_prefixes`
  - the test `test_pull_request_workflows.py::test_own_prs_workflow_permissions_condition_and_steps`
  - the adversarial tests below.
- AC3: the tests of `test_pull_request_workflows.py`. The trigger, permission, step, no-checkout and no-`pull_request_target` tests pass without change.
- AC4: the test `test_workflow_docs.py::test_agents_github_enforcement` checks the three prefixes. The review of the diff checks the "Release Notes" bullet.
- AC5: the diff changes only the files in "What changed", AGENTS.md and the packet documents.

## Adversarial cases
- A `release/` PR by another user and by `dependabot[bot]`: not approved.
- The branches `release-0.3.0`, `releases/0.3.0`, `feature/release/0.3.0` and `main` of the owner: not approved.
- A condition with `'release'` (no slash), an empty prefix or an extra `feature/` prefix: the prefix list differs.
- A condition with `||` in place of `&&` before the prefix group, with no owner check, or with `github.actor` in place of `github.repository_owner`: the shape check fails.

## Failing test first
- The new tests ran against the workflow of `main` (`bc42152`). Five tests failed:
  - the test `test_condition_has_owner_check_and_three_prefixes`
  - the test `test_owner_branches_approved[release/0.3.0]`
  - the tests `test_adversarial_widened_prefixes_detected[release-no-slash]` and `[empty-prefix]`, because the mutation found no `release/` term
  - the test `test_own_prs_workflow_permissions_condition_and_steps`.
- With the new workflow, all tests of the three files pass.
