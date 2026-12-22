# Changelog CI checks

**Spec file:** `docs/specs/083-changelog-ci-checks.md`  
**Spec slug:** changelog-ci-checks  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-22

## Problem statement
- Packet 067 moved new changelog entries into fragments in `docs/changelog/unreleased/`.
- Two rules of packet 067 have no CI check yet. Spec 067, section "Follow-ups", lists them:
  - Follow-up 1: nothing refuses a PR that adds lines to the `## Unreleased` section of `CHANGELOG.md`.
  - Follow-up 2: the check tests only the syntax of an unnumbered fragment name, not the PR head branch.
- Goal: `.github/scripts/validate_pr.py` refuses both mistakes on every PR. A release PR from `make changelog-release` still passes.

## Requirements covered
This is a workflow packet. It implements no product requirement ID of `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. It changes no product behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| None | Not applicable | Not applicable | Workflow packet: the PR validator checks the changelog rules of packet 067 |

## Scope
In scope:
- This spec, the test plan and the PR draft.
- `.github/scripts/validate_pr.py`: the two new rules.
- `tests/test_validate_pr_changelog.py`: the tests of the two rules.
- `docs/changelog/unreleased/README.md` and the release policy lines at the top of `CHANGELOG.md`: only the text that says what CI checks.
- The fragment `docs/changelog/unreleased/083-changelog-ci-checks.md` and the log file `log/083-changelog-ci-checks.md`.

Out of scope / non-goals:
- A workflow file. The rules use the event data that `validate_pr.py` already reads.
- Follow-up 3 of spec 067, a release lock.
- Follow-up 4 of spec 067, the first release. This packet does not run `make changelog-release` and does not move any `## Unreleased` content.
- A change to `.github/scripts/changelog_fragments.py`.
- Application code, migrations, dependencies, the requirement documents and the decision register.

## Assumptions
- The `CI` workflow runs `validate_pr.py` on the `pull_request` event only. The event file holds `pull_request.base.sha`, `pull_request.head.sha` and `pull_request.head.ref`.
- `pull_request.head.ref` is the head branch name without `refs/heads/`, for example `hermes/packet-083-changelog-ci-checks`.
- The checkout of the `CI` workflow is the merge commit, not `head.sha`. So the rules read `CHANGELOG.md` from the `head.sha` commit with `git show`, not from the working tree.
- The checkout has the full history (`fetch-depth: 0`), so `git diff base...head` works.
- Hermes and local runs use a fake event. It can hold only `base.sha` and `head.sha`.

## Proposed behavior / API
### Rule 1: no added line in `## Unreleased`
- The rule runs when the PR changes `CHANGELOG.md` and does not delete it.
- Diff: `git diff --no-color --no-ext-diff --no-textconv -U0 <base.sha>...<head.sha> -- CHANGELOG.md`.
- Added lines:
  - An added line is a line that starts with `+` after the first hunk header.
  - A changed line is a removed line and an added line, so it counts as added.
  - The line number of an added line is its number in the `head.sha` version of `CHANGELOG.md`. The hunk header `+c` gives the first number.
- The `## Unreleased` section:
  - The script reads `CHANGELOG.md` at `head.sha` and splits it on LF only, as `changelog_fragments.py` does.
  - A section starts at every line that is exactly `## Unreleased`. The heading line is part of the section.
  - A section ends before the next line that matches `##`, one or more spaces or tabs, then text. This is the `LEVEL2_HEADING` rule of `changelog_fragments.py`.
  - The rule reads every `## Unreleased` section, also a second one.
- The rule refuses the PR when an added line is in a section and has text other than spaces or tabs. Added blank lines and removed lines are allowed.
- Lines above the first `## Unreleased` line are outside the section. So a PR can edit the release policy lines.
- Lines in a released version section are outside the section.
- Release PR:
  - The rule needs no special case for a release PR.
  - After `make changelog-release`, the `## Unreleased` heading is followed by a blank line and the new `## <version> - <date>` heading.
  - The moved content is below the version heading, so it is outside the section. The removed lines are allowed.
  - A release PR therefore adds no non-blank line to the section, and it passes.
- Refusal message: `CHANGELOG.md adds lines to `## Unreleased` (head lines <n>, <n>). Only `make changelog-release` changes that section. Write the entry in <fragment path> instead.`
- The fragment path in the message:
  - When the PR body links a spec: `docs/changelog/unreleased/<spec file name>`.
  - Else, when the event has `head.ref`: the unnumbered fragment name of the branch. Refer to rule 2.
  - Else: `docs/changelog/unreleased/<packet file stem>.md`.

### Rule 2: an unnumbered fragment name matches the head branch
- Branch value: `pull_request.head.ref` of the event. It must be a non-empty string.
- Expected name: the branch without a leading `hermes/`, with `-` for each `/`, then `.md`. This is the name rule of spec 067.
- The rule checks every file that the PR adds directly in `docs/changelog/unreleased/`:
  - Added files: `git diff --name-only --no-renames --diff-filter=A <base.sha>...<head.sha>`. With `--no-renames`, a renamed fragment counts as added.
  - It skips the folder `README.md`.
  - It skips a numbered fragment, that is a name that starts with three digits and a hyphen. `make changelog-check` already checks it against `docs/specs/`.
  - It skips a file in a subfolder. `make changelog-check` refuses it.
- The rule refuses an added unnumbered fragment with a name that is not the expected name.
- The rule does not check an edited or a deleted fragment. Reason: a PR can correct the fragment of an older branch, and a release PR deletes fragments.
- Refusal message: `Unnumbered changelog fragment <path> does not match the PR head branch '<branch>'. Use docs/changelog/unreleased/<expected name>, or the packet file stem.`
- Missing branch:
  - When `head.ref` is missing, empty or not a string, the script prints one line: `Notice: the event has no pull_request.head.ref. Skipping the fragment branch check.`
  - Then rule 2 does not run. A missing `head.ref` never makes the PR fail.

### Order and exit code
- The two rules run on every PR event, also on a docs-only PR. They do not run on a Dependabot dependency-only PR, because that path returns first.
- Their messages join the other messages of `validate_pr.py`. Any message makes the script exit 1.

### Examples
```text
PR validation failed:
- CHANGELOG.md adds lines to `## Unreleased` (head lines 11). Only `make changelog-release` changes that section. Write the entry in docs/changelog/unreleased/083-changelog-ci-checks.md instead.
- Unnumbered changelog fragment docs/changelog/unreleased/fix-typos.md does not match the PR head branch 'hermes/fix/typo'. Use docs/changelog/unreleased/fix-typo.md, or the packet file stem.
```

## Acceptance criteria
- AC1: The spec, the test plan and the PR draft exist with the prefix 083. The spec states that the packet covers no product requirement ID and documents the security review.
- AC2: `validate_pr.py` refuses a PR that adds or changes a non-blank line in a `## Unreleased` section of `CHANGELOG.md` at `head.sha`. The message lists the head line numbers and names the fragment path to use.
- AC3: `validate_pr.py` passes a release PR made by `changelog_fragments.py release`, a PR that edits `CHANGELOG.md` only outside `## Unreleased`, a PR that only removes lines or adds blank lines there, and a PR that does not touch `CHANGELOG.md`.
- AC4: When the event has `pull_request.head.ref`, `validate_pr.py` refuses an added unnumbered fragment whose name is not the branch name without `hermes/`, with `-` for each `/`. A matching name, a numbered fragment, the folder `README.md`, an edited fragment and a deleted fragment pass.
- AC5: When `pull_request.head.ref` is missing, empty or not a string, `validate_pr.py` prints exactly one notice line, skips rule 2 and does not fail because of it.
- AC6: `docs/changelog/unreleased/README.md` and the release policy lines of `CHANGELOG.md` state the two new CI rules. No workflow file changes. The `## Unreleased` content of `CHANGELOG.md` does not change.
- AC7: This packet writes its entry as the fragment `docs/changelog/unreleased/083-changelog-ci-checks.md` and its reasoning in `log/083-changelog-ci-checks.md`.

## Security considerations
- Auth/authz impact: none. The rules only read the repository and the event file.
- Input handling or injection risk:
  - The base and head SHAs and the branch name come from the event. The script passes them to `git` as list arguments, with no shell.
  - The branch name goes only into the expected file name and the message. The script never uses it as a path or as a `git` argument.
  - The `git diff` call uses `--no-ext-diff` and `--no-textconv`, so no diff helper of the local configuration runs.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The messages print repository paths, line numbers and the public branch name.
- File system access impact: read only. The rules read `CHANGELOG.md` from the head commit with `git show`.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. The script uses the Python standard library only.
- Security notes for reviewers/testers: no meaningful security impact. The packet changes a CI check script, its tests and documentation only.

## Edge cases
- A release PR: passes. Refer to "Rule 1".
- A PR that edits a bullet of `## Unreleased`: refused, because a changed line is an added line.
- A PR that adds a second `## Unreleased` heading with a bullet: refused.
- A PR that inserts a bullet just before the first version heading: refused, because that line is in the section.
- A PR that deletes `CHANGELOG.md`: rule 1 does not run. `make changelog-check` refuses the missing file.
- A `CHANGELOG.md` with CRLF line ends: no line is exactly `## Unreleased`, so rule 1 finds no section. `make changelog-check` refuses that file.
- A branch name with characters outside the fragment name rule: the expected name fails `make changelog-check`. The PR then uses a numbered fragment.
- A fake event with only `base.sha` and `head.sha`: rule 1 runs, and rule 2 prints the notice.

## Test guidance
- AC1 -> the validation run of `validate_pr.py` in the PR draft, and review
- AC2 -> `test_added_unreleased_line_refused`, `test_missing_ref_and_spec_names_the_stem_placeholder`, `test_changed_unreleased_line_refused`, `test_adversarial_additions_refused`, `test_rule_reads_head_commit_not_working_tree`, `test_added_lines_numbers`, `test_unreleased_line_numbers`
- AC3 -> `test_release_pr_passes`, `test_changes_outside_unreleased_pass`, `test_pr_without_changelog_passes`
- AC4 -> `test_unnumbered_fragment_name_checked`, `test_branch_rule_ignores_other_changes`, `test_renamed_fragment_checked`
- AC5 -> `test_missing_head_ref_skips_branch_rule`
- AC6 -> `tests/test_changelog_fragments.py::test_real_tree_check`, `git diff --stat` and review
- AC7 -> `make changelog-check` and review

## Follow-ups
- Follow-up 3 of spec 067, a release lock, stays open.
- Follow-up 4 of spec 067, the first release with `make changelog-release`, stays open.
- No workflow follow-up. Rule 2 reads `pull_request.head.ref` from the event file that the `CI` workflow already passes.

## Decision log
- 2026-12-22: A changed line in `## Unreleased` counts as an added line. Reason: nobody adds to the old content, and an edit is a remove and an add in the diff.
- 2026-12-22: A release PR needs no special case. Reason: after a release, the section holds blank lines only.
- 2026-12-22: Rule 2 checks added fragments only. Reason: a release deletes fragments, and a PR can correct the fragment of another branch.
- 2026-12-22: Rule 1 reads `CHANGELOG.md` from `head.sha`. Reason: the CI checkout is the merge commit, and the diff line numbers belong to `head.sha`.
