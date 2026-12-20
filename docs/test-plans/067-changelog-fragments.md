# Test Plan: changelog-fragments

Path: `docs/test-plans/067-changelog-fragments.md`

## What changed
- `.github/scripts/changelog_fragments.py` (new): the commands `check`, `preview` and `release`.
- `Makefile`: the targets `changelog-check`, `changelog-preview` and `changelog-release`.
- `docs/changelog/unreleased/README.md` (new): the fragment format.
- `docs/changelog/unreleased/067-changelog-fragments.md` and `log/067-changelog-fragments.md` (new): the entry and the reasoning of this packet.
- `AGENTS.md`, `CLAUDE.md`, `.ai/templates/pr_draft_template.md`, `.ai/templates/pr_description_template.md`, `.github/PULL_REQUEST_TEMPLATE.md` and the release policy of `CHANGELOG.md`: the new rules.
- `tests/test_changelog_fragments.py` (new), `tests/test_repo_config.py` and `tests/test_workflow_docs.py`.

## Acceptance tests (06)
- None. This is a workflow packet. It covers no product requirement, so no `AT-nn` acceptance test of `docs/requirements/06-delivery-and-acceptance.md` applies.

## Acceptance criteria coverage
- AC1: review of the three packet files, and the run of `.github/scripts/validate_pr.py` in the PR draft.
- AC2: `tests/test_changelog_fragments.py`:
  - `test_parse_valid_fragment`
  - `test_parse_errors` (19 cases, one rule each)
  - `test_round_bullets_refused` (3 cases) and `test_round_lookalikes_allowed`
  - `test_name_accepted` (4 cases) and `test_name_refused` (10 cases)
  - `test_check_good_tree`, `test_check_bad_tree`, `test_check_numbered_fragment_needs_spec`, `test_check_refuses_other_entries`, `test_check_refuses_crlf_file`, `test_check_bad_changelog` and `test_check_needs_one_unreleased` (2 cases).
  - Round 2: `test_check_numbered_fragment_needs_reference` (3 cases), `test_check_branch_fragment_needs_no_reference`, `test_linked_folder_refused` (3 cases) and `test_linked_fragment_refused`.
  - Round 5: `test_check_reports_round_next_to_syntax_error` runs `check` on a fragment with a stray line 3 and a round bullet on line 4. Both messages have their line numbers.
  - Round 4: `test_parse_reports_every_bad_line` checks three messages for three bad lines. `test_round_bullets_refused` adds two spaces and a tab. `test_check_numbered_fragment_needs_reference` adds `067-x-v2` and `1067-x`.
  - Round 3: `test_linked_changelog_never_read` (3 commands) links `CHANGELOG.md` to a FIFO. Each command exits 1 with only the link error, within a 10-second limit, so no command opens the target.
- AC3: `test_preview_without_fragments_keeps_bullets`, `test_preview_order` and `test_preview_refuses_bad_fragment`.
  - Round 4: `test_preview_order` runs in process and lists the folder in reverse name order. Only the sort in the script gives the expected order.
  - Round 3: `test_preview_without_fragments_uses_fixed_order` has no fragment and the headings out of order. The output uses the fixed heading order and keeps the bullet text and order.
- AC4: `test_release`, `test_release_twice`, `test_release_first_version`, `test_release_refuses_version` (9 cases), `test_release_refuses_bad_input`, `test_release_refuses_empty` and `test_release_existing_version_with_suffix`. Every release test runs on a copy in `tmp_path`.
  - Round 2: `test_release_fault_on_fragment_changes_nothing` and `test_release_fault_on_write_changes_nothing` inject an `OSError` with `monkeypatch`. `CHANGELOG.md` and every fragment stay byte for byte, and no staging folder stays.
  - Round 2: `test_release_sees_versions_above_unreleased` (2 cases) and `test_release_keeps_later_sections` (4 file ends).
  - Round 2: `_run`, `_make_release` and the fault tests assert that the root is outside the repository.
  - Round 6: `test_release_rollback_steps_run_independently` (2 cases) fails the rename of `CHANGELOG.md` and the delete of the temporary file. In one case, the moves back fail too.
  - The fragments are back, or the message names the staging folder. `CHANGELOG.md` is unchanged, and the message never says "changed no file".
  - Round 6: `tests/test_packet_029_docs.py::test_changelog_entry_ends_before_released_fragment` releases a valid 25-word fragment bullet after a 029 entry. The 029 slice does not contain it.
  - Round 5: `test_release_interrupt_at_fragment_move` (2 cases) raises `KeyboardInterrupt` before or after the real move of the second fragment. Every fragment is back, and `CHANGELOG.md` is unchanged.
  - Round 5: `test_release_interrupt_after_changelog_write` raises `KeyboardInterrupt` after the real rename of `CHANGELOG.md`. The new file stays, no fragment comes back, and the message names the staging folder.
  - Round 5: `test_release_keeps_changelog_mode` (modes 0644 and 0664) checks the mode after `release`.
  - Round 4: `test_release_keeps_unicode_separator_in_bullet` (5 separators) releases a bullet with `## Unreleased` after the separator. The file keeps one `## Unreleased` line and passes the next check.
  - Round 3: `test_release_sees_spaced_version_headings` (6 cases) checks a duplicate and a lower version. The headings have a tab after the version, two spaces after `##` or a tab after `##`.
- AC5: `test_real_tree_check` and `test_real_preview_keeps_unreleased` run on the real tree and name no packet. Round 3: the preview test reads the exact `## Unreleased` heading line. The bullet lines of the preview must equal the section bullets plus the fragment bullets. `test_section_lines_skips_inline_mention` pins the heading search. Round 4: the helper uses the script line rule and `LEVEL2_HEADING`, and `test_section_lines_ends_at_tab_heading` pins it. `test_make_release_refuses_bad_values` (4 cases) and `test_make_release_on_copy` run Make with `-C` on a temporary copy of the `Makefile` and the script. `tests/test_repo_config.py::test_makefile_targets` pins the targets, the recipes and the `override export` line. `tests/test_workflow_docs.py::test_claude_md_names_every_make_target` checks that `CLAUDE.md` names them.
- AC6: `tests/test_workflow_docs.py::test_changelog_fragment_rules`, `test_adversarial_old_entry_rules_detected` (4 cases) and the unchanged `test_agents_product_section` and `test_agents_sections`.
- AC7: `test_packet_067_log` (the log file and the old daily files, which a release never touches) and `test_packet_067_fragment_on_copy` (a 067 fragment on a temporary copy). Review checks the real fragment.

## Edge cases
- From spec:
  - No fragment: `test_preview_without_fragments_keeps_bullets` and `test_preview_without_fragments_uses_fixed_order`.
  - A heading with no bullet, and a repeated heading: cases of `test_parse_errors`.
  - Two fragments with the same heading: `test_preview_order` (`Add B` and `Add Z`).
  - A numbered fragment with a typo: `test_check_numbered_fragment_needs_spec`.
  - The first release of a file: `test_release_first_version`.
  - Two releases in a row: `test_release_twice`.
- Additional adversarial cases:
  - Make text in `VERSION`: the `$(shell touch {marker})` case of `test_make_release_refuses_bad_values`. The file does not exist after the run. `CHANGELOG.md` and the fragments do not change.
  - Option-like `VERSION` values: the `--help`, `-x` and `--date` cases of `test_make_release_refuses_bad_values`.
  - A link on the fragment path or a linked fragment: `test_linked_folder_refused` and `test_linked_fragment_refused`. The files outside the checkout stay.
  - A CRLF file on disk: `test_check_refuses_crlf_file`. Text mode turns CRLF into LF, so the script reads bytes.
  - Unicode digits in a version or a name: the `１.2.3` case of `test_release_refuses_version` and the `０６７-x.md` case of `test_name_refused`.
  - A version with a trailing newline or a leading zero: cases of `test_release_refuses_version`.
  - A version lower than the newest release: the `0.0.9` case of `test_release_refuses_version`.
  - Words that only look like a round, for example "round trip" and "Around 3 seconds": `test_round_lookalikes_allowed`.
  - A `.gitkeep` or a folder in the fragment folder: `test_check_refuses_other_entries`.

## Scratch runs (not committed)
- Before the script existed, `tests/test_changelog_fragments.py` failed at collection with `FileNotFoundError`.
- Before the fragment and the log file existed, `test_real_tree_check`, `test_real_preview_keeps_unreleased` and the round 1 test `test_packet_067_files` failed.
- Round 2: the round 1 script (`dd63024`) ran against the new tests. 14 tests failed:
  - `test_check_numbered_fragment_needs_reference` (3 cases), finding 7
  - `test_linked_folder_refused` (3 cases) and `test_linked_fragment_refused`, finding 3
  - both fault tests, finding 2
  - `test_release_sees_versions_above_unreleased` (2 cases), finding 5a
  - `test_release_keeps_later_sections` with no newline, two newlines and three newlines at the end, finding 5b.
- The `\n` case of `test_release_keeps_later_sections` passed with the round 1 script, because round 1 also wrote one newline at the end.
- Round 2: the new script with the round 1 recipe (no `--`) failed the `--help`, `-x` and `--date` cases of `test_make_release_refuses_bad_values`, finding 6. The `$(shell ...)` case passed, as in round 1.
- A scratch Makefile showed the reason for the `override export` line. `make x "VERSION=$(shell touch m1)"` with `"$(VERSION)"` in the recipe created `m1`. The exported form printed the raw text and created no file.

- Round 3: the round 2 script (`dc1ed97`) ran against the new tests. 9 tests failed:
  - `test_linked_changelog_never_read` (3 cases) hit the 10-second limit, finding 1
  - `test_release_sees_spaced_version_headings` (6 cases), finding 2.
- Round 3: with `merge` keeping the file order of the headings, `test_preview_without_fragments_uses_fixed_order` failed, finding 3.
- Round 3: with `preview` printing the fragment bullets only, the new `test_real_preview_keeps_unreleased` failed. The round 2 version of the test passed, because it stopped at the inline mention in the policy, finding 4.
- Round 4: each fix was removed in turn. The new tests failed:
  - with `splitlines()` in `split_changelog`: all 5 cases of `test_release_keeps_unicode_separator_in_bullet`, finding 1
  - with `startswith("## ")` in the test helper: `test_section_lines_ends_at_tab_heading`, finding 2
  - with `round [0-9]+`: the two-space and tab cases of `test_round_bullets_refused`, finding 3
  - with a substring test: the `067-x-v2` and `1067-x` cases of `test_check_numbered_fragment_needs_reference`, finding 4
  - without the sort: `test_preview_order`, finding 6.
- Round 5: each fix was removed in turn. The new tests failed:
  - move recorded after `os.replace`: the `after` case of `test_release_interrupt_at_fragment_move`
  - no skip of a missing staged file: the `before` case, and also `test_release_fault_on_fragment_changes_nothing`
  - no check of the written state: `test_release_interrupt_after_changelog_write`
  - round check only after a clean parse: `test_check_reports_round_next_to_syntax_error`
  - no `chmod`: both cases of `test_release_keeps_changelog_mode`.
- Round 5: the first version of the interrupt-after-write test let a `KeyboardInterrupt` stop the whole pytest session. The test now catches `BaseException` and checks the type.
- Round 6: each fix was removed in turn. The new tests failed:
  - with the round 5 script: both cases of `test_release_rollback_steps_run_independently`. The message said "release failed and changed no file".
  - with the old 029 slice to the next `### ` heading: `test_changelog_entry_ends_before_released_fragment`.

## Notes
- Flaky risks: none known. The tests use `tmp_path`, subprocesses of the current Python and `make` runs on temporary copies. They use no network and no Docker.
- Determinism considerations: every release test passes `--date`. Only the default of `--date` reads the clock.
