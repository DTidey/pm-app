## Summary
- Spec: `docs/specs/083-changelog-ci-checks.md`
- Test plan: `docs/test-plans/083-changelog-ci-checks.md`
- PR draft path: `.ai/pr-description/083-changelog-ci-checks.md`
- Requirements covered: none. This is a workflow packet. It builds follow-ups 1 and 2 of spec 067.
- `validate_pr.py` refuses a PR that adds or changes a non-blank line in the `## Unreleased` section of `CHANGELOG.md`. The message names the fragment path to use. A release PR from `make changelog-release` passes with no special case.
- `validate_pr.py` refuses a new unnumbered fragment whose name does not match `pull_request.head.ref`. With no `head.ref` in the event, it prints one notice line and skips this check.
- No workflow file changes. The event file that the `CI` workflow already passes holds `head.ref`.

## Changes
- `.github/scripts/validate_pr.py`: `changelog_errors()` (rule 1), `branch_fragment_errors()` (rule 2), `head_branch()` and their helpers. `main()` adds their messages.
- `tests/test_validate_pr_changelog.py` (new): 32 test cases for the two rules.
- `docs/changelog/unreleased/README.md` and the release policy lines of `CHANGELOG.md`: the two CI rules. The edit is above `## Unreleased`, so rule 1 allows it.
- `docs/changelog/unreleased/083-changelog-ci-checks.md` and `log/083-changelog-ci-checks.md` (new).

## Tests
- [x] AC1: The spec, the test plan and the PR draft exist with the prefix 083. The spec states that the packet covers no product requirement ID and documents the security review.
- [x] AC2: `validate_pr.py` refuses a PR that adds or changes a non-blank line in a `## Unreleased` section of `CHANGELOG.md` at `head.sha`. The message lists the head line numbers and names the fragment path to use.
- [x] AC3: `validate_pr.py` passes a release PR made by `changelog_fragments.py release`, a PR that edits `CHANGELOG.md` only outside `## Unreleased`, a PR that only removes lines or adds blank lines there, and a PR that does not touch `CHANGELOG.md`.
- [x] AC4: When the event has `pull_request.head.ref`, `validate_pr.py` refuses an added unnumbered fragment whose name is not the branch name without `hermes/`, with `-` for each `/`. A matching name, a numbered fragment, the folder `README.md`, an edited fragment and a deleted fragment pass.
- [x] AC5: When `pull_request.head.ref` is missing, empty or not a string, `validate_pr.py` prints exactly one notice line, skips rule 2 and does not fail because of it.
- [x] AC6: `docs/changelog/unreleased/README.md` and the release policy lines of `CHANGELOG.md` state the two new CI rules. No workflow file changes. The `## Unreleased` content of `CHANGELOG.md` does not change.
- [x] AC7: This packet writes its entry as the fragment `docs/changelog/unreleased/083-changelog-ci-checks.md` and its reasoning in `log/083-changelog-ci-checks.md`.
- The test plan maps each test to its AC. It lists 8 adversarial cases.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: the event values go to `git` as list arguments with no shell. The branch name goes only into a file name comparison and a message. `git diff` runs with `--no-ext-diff` and `--no-textconv`.

## Items for the approver
- A changed bullet in `## Unreleased` counts as an added line, so a typo fix in the old content is refused. The old content then waits for the first release. Tell me if a typo fix must pass.
- Rule 2 checks added fragments only. An edit of the fragment of another branch passes. A rename counts as an add.
- A branch name with upper-case letters or `_` gives an expected name that `make changelog-check` refuses. Such a branch must use a numbered fragment.

## Not in this PR (Follow-ups)
- Follow-up 3 of spec 067: a release lock.
- Follow-up 4 of spec 067: the first release with `make changelog-release`.
- No workflow follow-up is necessary. Rule 2 reads `pull_request.head.ref` from the existing event file.

## Checks
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make changelog-check`
- [x] `.github/scripts/validate_pr.py` with a fake event of `base.sha` = `origin/main` and `head.sha` = `HEAD`: passes, with the notice line.
- [x] `.github/scripts/validate_pr.py` with `head.ref` = `hermes/packet-083-changelog-ci-checks` added: passes, with no notice line.
