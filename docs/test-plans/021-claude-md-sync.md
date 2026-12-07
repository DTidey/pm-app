# Test Plan: claude-md-sync

Path: `docs/test-plans/021-claude-md-sync.md`

Spec: `docs/specs/021-claude-md-sync.md`

## What changed
- `CLAUDE.md`: "Commands", "What the repository holds now", "Stack", "CI enforcement" and "Tooling" describe `main` as it is now.
- `tests/test_workflow_docs.py`: new tests compare `CLAUDE.md` with its sources. One assertion of `test_claude_md_local_stack` checks the longer Dependabot list.

## How the tests run
- `make test` runs the pytest file. The tests read files in the repository and run `git ls-files`. They need no Docker and no network.
- The sources of the tests:
  - `AGENTS.md`, section "GitHub Enforcement"
  - `.github/scripts/validate_pr.py`, the set `DEPENDABOT_ALLOWED_ROOT_FILES`
  - the `name:` of every file in `.github/workflows/`
  - the top-level folders that `git ls-files` shows
  - the `.PHONY` line and the recipes of the `Makefile`
  - the `scripts` of `web/package.json`
  - the `sqlalchemy[asyncio]` pin in `pyproject.toml`.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `test_claude_md_dependabot_files_match_agents_and_validator`, `test_adversarial_dependabot_list_drift_detected` (3 cases) |
| AC2 | `test_claude_md_names_every_workflow`, `test_adversarial_missing_workflow_detected` (3 cases) |
| AC3 | `test_claude_md_names_every_top_level_folder`, `test_adversarial_missing_folder_detected` (3 cases) |
| AC4 | `test_claude_md_names_every_make_target`, `test_adversarial_make_target_prefix_detected`, `test_claude_md_commands` |
| AC5 | `test_claude_md_sqlalchemy_line_matches_pyproject`, `test_claude_md_make_comments` (12 cases) |
| AC6 | `test_claude_md`, `test_claude_md_local_stack`, `tests/test_access_log.py`, and `make test` |
| AC7 | Review of the documents. `.github/scripts/validate_pr.py` on the branch diff and the PR draft |

All tests are in `tests/test_workflow_docs.py`, except the `test_access_log.py` file of AC6.

## Acceptance tests of 06
- This packet changes no product behaviour. It closes no acceptance test of `docs/requirements/06-delivery-and-acceptance.md`.

## Adversarial cases
Beyond the spec edge cases:
1. A copy of the "CI enforcement" section with one of these changes no longer matches `AGENTS.md` (`test_adversarial_dependabot_list_drift_detected`):
   - `e2e/package.json` and `e2e/package-lock.json` in the other order
   - no `e2e/Dockerfile`
   - no `uv.lock`.
2. A copy of the section without the code format of `E2E`, `CodeQL` or `CI` misses exactly that workflow (`test_adversarial_missing_workflow_detected`). The `CI` case shows that the check does not find `CI` inside `PR Title Check` or `CodeQL`.
3. A copy of "What the repository holds now" without the `e2e/`, `spikes/` or `log/` line misses exactly that folder (`test_adversarial_missing_folder_detected`).
4. A copy of "Commands" with `make spike-0008-v11` and without `make spike-0008` misses exactly `spike-0008` (`test_adversarial_make_target_prefix_detected`). The pattern refuses a following letter, digit or hyphen.
5. `test_claude_md_make_comments` first checks that the `Makefile` recipe runs the step. A removed step in the `Makefile` then fails the test, and the comment in `CLAUDE.md` must change too.
