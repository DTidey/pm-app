# Test Plan: changelog-ci-checks

Path: `docs/test-plans/083-changelog-ci-checks.md`

## What changed
- `.github/scripts/validate_pr.py`: rule 1 (no added line in `## Unreleased`) and rule 2 (an unnumbered fragment name matches the head branch).
- `tests/test_validate_pr_changelog.py` (new): the tests of the two rules.
- `docs/changelog/unreleased/README.md` and the release policy lines of `CHANGELOG.md`: the text that says what CI checks.
- `docs/changelog/unreleased/083-changelog-ci-checks.md` and `log/083-changelog-ci-checks.md` (new).

## Acceptance tests (06)
- None. This is a workflow packet. It covers no product requirement, so no `AT-nn` acceptance test of `docs/requirements/06-delivery-and-acceptance.md` applies.

## Acceptance criteria coverage
Every test in `tests/test_validate_pr_changelog.py` builds a temporary git repository with a base and a head commit. Then it runs `validate_pr.main()` with an event file.
- AC1: review of the three packet files, and the two runs of `.github/scripts/validate_pr.py` in the PR draft.
- AC2:
  - `test_added_unreleased_line_refused` (2 cases): an added bullet is refused. The message lists head line 11 and names the fragment of the branch or of the linked spec.
  - `test_missing_ref_and_spec_names_the_stem_placeholder`: with no spec link and no branch, the message names `<packet file stem>.md`.
  - `test_changed_unreleased_line_refused`: an edited bullet is refused.
  - `test_added_lines_numbers` and `test_unreleased_line_numbers`: the diff parser and the section rule.
- AC3:
  - `test_release_pr_passes`: runs `changelog_fragments.py release 0.2.0` on the temporary repository. The release commit passes.
  - `test_changes_outside_unreleased_pass` (4 cases): a new release policy line, an edit in a released section, a deleted line and an added blank line.
  - `test_pr_without_changelog_passes`: a PR that adds only a fragment.
- AC4:
  - `test_unnumbered_fragment_name_checked` (5 cases): two matching names, with and without `hermes/`, and three names that do not match.
  - `test_branch_rule_ignores_other_changes` (5 cases): a numbered fragment, the folder `README.md`, an edited and a deleted fragment of another branch, and a file in a subfolder.
- AC5: `test_missing_head_ref_skips_branch_rule` (3 cases: no `ref`, an empty `ref`, a number). The output has exactly one notice line, and the run passes with a wrong fragment name.
- AC6: `tests/test_changelog_fragments.py::test_real_tree_check` passes on the edited tree. Review of the diff shows no workflow file and no change below `## Unreleased`.
- AC7: `make changelog-check` and review.

## Edge cases
- From spec:
  - A release PR: `test_release_pr_passes`.
  - An edited bullet: `test_changed_unreleased_line_refused`.
  - A second `## Unreleased` heading: the `second-unreleased` case of `test_adversarial_additions_refused`.
  - A bullet just before the first version heading: the `before-next-heading` case.
  - A fake event with only the two SHAs: `test_missing_head_ref_skips_branch_rule` and `test_missing_ref_and_spec_names_the_stem_placeholder`.
- Additional adversarial cases:
  - An added line with the text `+++ b/CHANGELOG.md`: the `plus-line` case. The parser does not read it as a file header.
  - An added line that looks like a hunk header: the `hunk-like-line` case. The parser does not restart its line count.
  - A new `### Security` heading directly below `## Unreleased`: the `heading` case.
  - A working tree that differs from `head.sha`: `test_rule_reads_head_commit_not_working_tree`.
  - A rename of another fragment to a wrong name: `test_renamed_fragment_checked`.

## Validation commands
- `make lint`
- `make test`
- `make security`
- `make changelog-check`
- `.github/scripts/validate_pr.py` with a fake event, once without and once with `head.ref`.
