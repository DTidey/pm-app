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
- AC3: `test_preview_without_fragments_is_unchanged`, `test_preview_order` and `test_preview_refuses_bad_fragment`.
- AC4: `test_release`, `test_release_twice`, `test_release_first_version`, `test_release_refuses_version` (9 cases), `test_release_refuses_bad_input`, `test_release_refuses_empty` and `test_release_existing_version_with_suffix`. Every release test runs on a copy in `tmp_path`.
- AC5: `test_real_tree_check`, `test_real_preview_keeps_unreleased` and `test_make_release_refuses_make_text`. `tests/test_repo_config.py::test_makefile_targets` pins the targets, the recipes and the `override export` line. `tests/test_workflow_docs.py::test_claude_md_names_every_make_target` checks that `CLAUDE.md` names them.
- AC6: `tests/test_workflow_docs.py::test_changelog_fragment_rules`, `test_adversarial_old_entry_rules_detected` (4 cases) and the unchanged `test_agents_product_section` and `test_agents_sections`.
- AC7: `test_packet_067_files`.

## Edge cases
- From spec:
  - No fragment: `test_preview_without_fragments_is_unchanged`.
  - A heading with no bullet, and a repeated heading: cases of `test_parse_errors`.
  - Two fragments with the same heading: `test_preview_order` (`Add B` and `Add Z`).
  - A numbered fragment with a typo: `test_check_numbered_fragment_needs_spec`.
  - The first release of a file: `test_release_first_version`.
  - Two releases in a row: `test_release_twice`.
- Additional adversarial cases:
  - Make text in `VERSION`: `test_make_release_refuses_make_text` runs `make changelog-release VERSION=$(shell touch <file>)`. The file does not exist after the run. `CHANGELOG.md` and the fragments do not change.
  - A CRLF file on disk: `test_check_refuses_crlf_file`. Text mode turns CRLF into LF, so the script reads bytes.
  - Unicode digits in a version or a name: the `１.2.3` case of `test_release_refuses_version` and the `０６７-x.md` case of `test_name_refused`.
  - A version with a trailing newline or a leading zero: cases of `test_release_refuses_version`.
  - A version lower than the newest release: the `0.0.9` case of `test_release_refuses_version`.
  - Words that only look like a round, for example "round trip" and "Around 3 seconds": `test_round_lookalikes_allowed`.
  - A `.gitkeep` or a folder in the fragment folder: `test_check_refuses_other_entries`.

## Scratch runs (not committed)
- Before the script existed, `tests/test_changelog_fragments.py` failed at collection with `FileNotFoundError`.
- Before the fragment and the log file existed, `test_real_tree_check`, `test_real_preview_keeps_unreleased` and `test_packet_067_files` failed.
- A scratch Makefile showed the reason for the `override export` line. `make x "VERSION=$(shell touch m1)"` with `"$(VERSION)"` in the recipe created `m1`. The exported form printed the raw text and created no file.

## Notes
- Flaky risks: none known. The tests use `tmp_path`, subprocesses of the current Python and one `make` run. They use no network and no Docker.
- Determinism considerations: every release test passes `--date`. Only the default of `--date` reads the clock.
