# Packet 083: changelog CI checks

## 2026-12-22: rule definitions

- Rule 1 reads the diff with `-U0` and maps each added line to its line number in `CHANGELOG.md` at `head.sha`.
  - The CI checkout is the merge commit, not `head.sha`. The working tree line numbers can differ, so the rule reads the file with `git show <head.sha>:CHANGELOG.md`.
  - `test_rule_reads_head_commit_not_working_tree` pins this. The working tree holds the clean file, and the head commit holds the added line.
- A changed line in `## Unreleased` counts as added. The diff shows an edit as a removed and an added line. Spec 067 says that nobody adds to the old content, and an edit is a kind of addition. The approver can relax this rule later.
- A release PR needs no special case. After `release`, the section holds only a blank line, then the version heading ends it. `test_release_pr_passes` runs the real `changelog_fragments.py release` on a temporary repository, then runs the validator on that commit.
- The section rule uses the same line split (LF only) and the same `LEVEL2_HEADING` pattern as `changelog_fragments.py`. The validator copies the two short rules and does not import the other script. Reason: `validate_pr.py` stays one standalone file, as the `CI` workflow runs it.
- Every `## Unreleased` line starts a section. A PR that adds a second section at the end is refused, and `make changelog-check` refuses the second heading too.
- Rule 2 checks added fragments only, with `--no-renames`. A rename of another fragment to a wrong name counts as added. An edited or a deleted fragment does not count. A release deletes fragments, and a PR can correct a typo in the fragment of another branch.
- Rule 2 needs no workflow change. The `CI` workflow already passes the `pull_request` event file, and that file holds `pull_request.head.ref`.
- A missing, empty or non-string `head.ref` prints one notice line and skips rule 2. Hermes runs the validator with a fake event that holds only the two SHAs.
- The notice line has no semicolon, because the spec quotes it and the STE rules apply to the spec.
- The refusal message names the fragment path. It uses the linked spec first, then the branch, then a placeholder.
