# Test Plan: adopt-spec-first-workflow

Path: `docs/test-plans/001-adopt-spec-first-workflow.md`

## What changed
- The spec-first workflow from aidev: agent rules, roles, templates, the PR validator and five GitHub workflows.
- Three-digit packet prefixes everywhere.
- uv tooling, Dependabot for `uv` and GitHub Actions, and LF normalisation outside the requirement documents.

## Acceptance tests (06)
- Acceptance tests: AT-40 (in part). The tests check that the repository instructions name the check commands (`test_agents_sections`, `test_readme_development_workflow`). The local environment of AT-40 arrives with packet 002 and later. No application acceptance test applies.

## Acceptance criteria coverage
- AC1: `tests/test_workflow_docs.py`: `test_agents_sections`, `test_agents_product_section`, `test_agents_github_enforcement`, `test_no_two_digit_packet_names`.
- AC2: `tests/test_workflow_docs.py::test_claude_md`.
- AC3: `tests/test_workflow_docs.py`: `test_roles_and_templates_present`, `test_templates_link_requirements`, `test_pr_templates_list_required_checks`, `test_no_two_digit_packet_names`.
- AC4: `tests/test_validate_pr.py`:
  - `test_has_numbered_packet_name_requires_three_digit_prefix`
  - `test_has_numbered_packet_name_rejects_two_and_four_digit_prefixes`
  - `test_spec_link_rejects_two_and_four_digit_prefixes`, `test_spec_link_accepts_three_digit_prefix`
  - `test_dependabot_allowed_root_files_are_uv_files_only`
  - `test_is_docs_only_*` for the docs-only exemption
  - `test_main_passes_for_complete_three_digit_packet`, `test_main_fails_when_one_ac_is_unchecked`, `test_main_fails_for_two_and_four_digit_packets`
  - `test_main_fails_for_bad_name_next_to_good_packet`: names `01-x.md`, `0001-x.md` and `x.md` in each of the three packet folders
  - `test_main_fails_for_bad_name_in_docs_only_pr`: the same nine cases in a docs-only PR
  - `test_main_fails_for_non_ascii_or_trailing_space_name`: names `01-café.md`, `001-café.md`, `001-x.md ` and `01-x.md ` in each of the three packet folders
  - `test_main_fails_for_names_the_loose_regex_accepted`: names `001-caſe.md`, `٠٠١-x.md`, `001-Upper.md` and `001-x.md` plus a newline in each of the three packet folders
  - `test_main_passes_for_valid_extra_name`: `002-valid-name-2.md` in each of the three packet folders passes
  - `test_has_numbered_packet_name_rejects_loose_names`, `test_spec_link_rejects_loose_forms`: the same name rule for file names and spec links
  - `test_main_fails_for_carriage_return_name`, `test_changed_files_keeps_carriage_return`: a name that ends with a carriage return
  - `test_invalid_packet_paths_flags_missing_files_that_are_not_deleted`: a changed path that cannot be checked fails
  - `test_changed_files_returns_raw_names`: `changed_files()` returns a non-ASCII name and a name with a trailing space without change
  - `test_main_allows_readme_in_packet_folders`, `test_invalid_packet_paths_exempts_readme_and_gitkeep`
  - `tests/test_workflow_docs.py::test_github_pr_template_testing_commands`
  - the local validator runs against this packet (recorded in the PR draft).
- AC5: `tests/test_pull_request_workflows.py` (triggers, permissions, guards, no checkout, no `pull_request_target`). `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_ci_pull_request_types_include_edited`, `test_codeql_job_name_is_language_only`, `test_codeql_workflow_shape`, `test_pr_title_workflow_job_name`.
- AC6: `tests/test_dependabot_filter.py`: `test_allowlist_is_exact`, `test_filter_eligible`, `test_filter_not_eligible`, `test_filter_matches_validate_pr`, `test_adversarial_widened_filter_detected`, `test_adversarial_extra_allowed_path_breaks_exact_set`.
- AC7: `tests/test_repo_config.py`: `test_pyproject_tooling`, `test_makefile_targets`, `test_dependabot_config`, `test_precommit_hooks_use_uv`. The runs of `make sync`, `make lint`, `make test`, `make security` and `make precommit` (recorded in the PR draft).
- AC8: `tests/test_repo_config.py`: `test_gitattributes_lines`, `test_requirement_documents_keep_crlf`. The `git add --renormalize .` run (recorded in the PR draft).
- AC9: `tests/test_workflow_docs.py::test_readme_development_workflow`. Review of `CHANGELOG.md` and `log/changelog-2026-12-02.md`.

## Edge cases
- From spec:
  - Two-digit and four-digit packet names fail, in file names and in spec links.
  - A spec link inside backticks passes.
  - `uv.lock` together with a test file is not a Dependabot-only change.
  - `requirements.txt` is not an allowed Dependabot file.
  - An empty Dependabot file list is not eligible.
  - Markdown-only changes under `docs/` need no spec.
- Additional adversarial cases:
  - The Dependabot filter mutations: an extra allowed path, `every` changed to `some`, a removed extension check, a removed empty-list check and a wider workflow directory. Each mutation makes a file-list case fail.
  - JavaScript outside the known token map in the Dependabot filter fails to translate. It does not pass silently.
  - A checkout step or a `git fetch` of PR code added to an approval workflow is detected.
  - A lost or weaker `if:` guard on an approval workflow is detected, including a guard without the branch prefixes.
  - `pull_request_target` in any of the `on:` forms is detected.
  - The two-digit text forms (`<nn>`, "two-digit", `03-my-change.md`) are detected in the workflow documents.
  - The requirement documents keep CRLF in the working tree.
  - A badly named file in a subfolder of a packet folder fails (`test_main_fails_for_nested_bad_name`).
  - A non-ASCII name and a name with a trailing space fail. Git quotes non-ASCII paths in line output, and trimming removes trailing spaces (`test_main_fails_for_non_ascii_or_trailing_space_name`).
  - A PR that renames a badly named old file to a good name passes (`test_main_allows_renaming_a_bad_name_away`).
  - A bare `pull_request:` trigger with the default types does not rerun on a PR body edit (`test_adversarial_ci_default_pull_request_types_miss_edited`).

## Notes
- Flaky risks: the `main()` tests create temporary git repositories. They need `git` on the path. CI has it.
- Determinism considerations: the tests use no network and no clock. pip-audit in `make security` uses the network and a changing vulnerability database.
