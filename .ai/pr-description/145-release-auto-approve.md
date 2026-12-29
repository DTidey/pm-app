## Summary

- Spec: `docs/specs/145-release-auto-approve.md`
- Test plan: `docs/test-plans/145-release-auto-approve.md`
- PR draft: `.ai/pr-description/145-release-auto-approve.md`
- The ruleset `protect-main` requires one approval. The owner cannot approve their own PR, so the workflow `Auto-approve maintenance PRs` gives it.
- The workflow approved only `hermes/` and `codex/` branches. The release PR #210 (head `release/0.3.0`) has green checks but no approval.
- Now the workflow also approves same-repo PRs by the owner from `release/` branches. Nothing else changes.

## Changes

- File `.github/workflows/auto-approve-own-prs.yml`: one more term `startsWith(github.event.pull_request.head.ref, 'release/')` in the prefix group of the job condition. The top comment names the three prefixes.
- File `AGENTS.md`:
  - "GitHub Enforcement": the auto-approve bullet names `hermes/`, `codex/` or `release/`.
  - "Release Notes": new bullet. A release PR uses the head branch `release/X.Y.Z`.
- Tests:
  - New file `tests/test_auto_approve_release.py`. It reads the prefix group of the condition and decides for one author and one branch.
  - File `tests/test_pull_request_workflows.py`: the pinned condition holds the `release/` term.
  - File `tests/test_workflow_docs.py`: the AGENTS.md GitHub section must name the three prefixes.
- Packet documents: spec, test plan, this draft, `log/145-release-auto-approve.md` and the changelog fragment.

## Tests

- The new tests ran against the workflow of `main` first. Five tests failed, among them the `release/0.3.0` case and the pinned condition.
- With the new workflow, all tests of the three changed test files pass.
- Adversarial cases:
  - a `release/` PR by another user or a bot
  - the branches `release-0.3.0`, `releases/0.3.0` and `feature/release/0.3.0`
  - a prefix without the slash, an empty prefix or an extra prefix
  - `||` in place of `&&` before the prefix group, a lost owner check, or `github.actor` in place of the owner.

## Acceptance criteria

- [x] AC1: The workflow `Auto-approve maintenance PRs` approves a PR by the repository owner from a head branch that starts with `release/`.
- [x] AC2: The job condition keeps the owner check, joined with `&&`. It allows exactly the prefixes `hermes/`, `codex/` and `release/`, and no other prefix.
- [x] AC3: The workflow keeps the `pull_request` trigger on `main`, the permission `pull-requests: write` and its single approval step. No workflow uses `pull_request_target`. The workflow does not check out PR code.
- [x] AC4: In AGENTS.md, "GitHub Enforcement" lists `hermes/`, `codex/` and `release/` for auto-approve. "Release Notes" states that a release PR uses the head branch `release/X.Y.Z`.
- [x] AC5: No other workflow, no ruleset, no release script, no `CHANGELOG.md` and no application code changes.

## Security review

- Auth/authz behavior changes: one more branch prefix of the owner gets the automatic approval.
- Only a PR by the repository owner gets the approval. The owner check stays, so a collaborator with write access cannot open a `release/` PR and get the approval.
- A fork PR runs under `pull_request` with a read-only token. Its approval step cannot approve, whatever the branch name.
- The branch name goes only into `startsWith()` in the `if:` expression, not into a `run:` script.
- The required status checks still apply. David merges.

## Items for the approver

- Release PRs now get the same automatic approval as `hermes/` PRs. The one-review rule then rests on the required checks and on David's merge, as for `hermes/` PRs.
- After merge, PR #210 needs a new `pull_request` event to start the workflow, for example a close and reopen. The run uses the merge ref of `main` and #210, so it includes the new condition.
- The old spec 001 names only `hermes/` and `codex/`. It records the state of packet 001 and stays unchanged.

## Not in this PR (Follow-ups)

- No change to the ruleset `protect-main`, to other workflows or to the release script `.github/scripts/changelog_fragments.py`.

## Checks

- Lint, `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- Tests, `make test`: passed. pytest 5493 tests in 1,481 seconds, Vitest 1584 tests in 81 files, the build and the no-eval check
- Security, `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- Changelog, `make changelog-check`: passed (81 fragments)
- PR validator, `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
