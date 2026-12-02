# Adopt the spec-first workflow from aidev

**Spec file:** `docs/specs/001-adopt-spec-first-workflow.md`  
**Spec slug:** adopt-spec-first-workflow  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-02

## Problem statement
- pm-app holds the requirement set, the architecture and the ADRs. It has no change process for the build.
- David's aidev repository has a spec-first workflow with roles, templates, a PR validator and GitHub workflows.
- This packet copies that workflow into pm-app. It adapts the workflow to three-digit packets, uv tooling and the requirement set.
- Expected outcome: packet 002 and later packets follow one checked process. Each packet links to the requirements that it implements.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEV-01 | C / P | docs/requirements/06-delivery-and-acceptance.md | P part: human review before merge. AGENTS.md says that David merges and agents never merge. The ruleset requires one approval |
| DEV-03 | P | docs/requirements/06-delivery-and-acceptance.md | Repository guidance (AGENTS.md, CLAUDE.md). The requirement set stays the one canonical source. Python dependencies are locked in `uv.lock` |
| DEV-04 | P | docs/requirements/06-delivery-and-acceptance.md | Small reviewable packets. Tests map to acceptance criteria. The PR draft records the actual check results |
| AT-40 | P | docs/requirements/06-delivery-and-acceptance.md | Supports it in part: the repository instructions name the check commands. The local environment arrives with packet 002 and later |

## Scope
In scope:
- `AGENTS.md`, `CLAUDE.md`, `.ai/roles/`, `.ai/templates/`, `.ai/pr-description/.gitkeep`
- `docs/specs/README.md`, `docs/test-plans/README.md`
- `.github/`: the validator, the PR template, CODEOWNERS, Dependabot and five workflows
- `pyproject.toml`, `uv.lock`, `Makefile`, `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`
- tests in `tests/`
- `CHANGELOG.md`, `log/changelog-2026-12-02.md` and a section in `README.md`.

Out of scope / non-goals:
- Application code, `api/` and `web/`. Packet 002 adds them.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `docs/reviews/`, `history/` and `docs/STE-CHECKLIST.md`.
- The aidev packets, logs, aidev-only tests, `.ai/skills/`, `.ai/bootstrap/`, `.vscode/` and `.codex`.
- The `protect-main` ruleset. David sets it up after this packet merges.

## Assumptions
- The aidev root files on branch `main` are the current workflow. The bootstrap copy is out of date.
- CodeQL fails for a language with no source files. CodeQL therefore runs only `actions` until packet 002.
- `requires-python = ">=3.13"` is compatible with the Python 3.14 proposal (P) in ARCHITECTURE.md section 3.2.
- The aidev sections that the brief keeps unchanged keep their aidev wording. The STE-based rules apply to new text.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `.github/scripts/validate_pr.py`: `SPEC_LINK_PATTERN`, `NUMBERED_PACKET_PATTERN`, `DEPENDABOT_ALLOWED_ROOT_FILES` and the error messages.
  - `.github/scripts/validate_pr.py`: new `invalid_packet_paths()`, with `PACKET_DIRS` and `PACKET_DIR_EXEMPT_NAMES`.
- CLI entry points (if any):
  - `make sync`, `make lint`, `make test`, `make security`, `make precommit`
  - `python .github/scripts/validate_pr.py` (reads `GITHUB_EVENT_PATH`).

### Inputs / outputs
- Inputs: the GitHub `pull_request` event payload and the git diff between its base and head.
- Outputs: exit status 0 and "PR validation passed.", or exit status 1 and a list of errors.
- Error handling:
  - A changed file in `docs/specs/`, `docs/test-plans/` or `.ai/pr-description/` without exactly three digits fails with "must use a three-digit prefix". This also applies to docs-only PRs. `README.md` and `.gitkeep` are exempt. The validator skips only the files that git reports as deleted. Any other changed path that is not a file on disk fails, because the validator cannot check it.
  - A packet name is three ASCII digits (`0-9`), a hyphen, a slug and `.md`. The slug uses only `a-z`, `0-9` and `-`, and starts with a letter or a digit. This is the aidev rule without its case-insensitive flag.
  - The whole name must match. These names fail:
    - non-ASCII names, for example `001-café.md`, `001-caſe.md` and `٠٠١-x.md`
    - uppercase slugs, for example `001-Upper.md`
    - names with a trailing space, newline or carriage return.
  - The spec link in the PR body uses the same name rule.
  - The validator reads the changed paths as bytes from `git diff --name-only -z`. It does not quote, trim or translate the paths.
  - A PR body or PR draft that does not check every AC fails with "must check every acceptance criterion".

### Examples
```text
docs/specs/001-adopt-spec-first-workflow.md   accepted
docs/specs/01-adopt-spec-first-workflow.md    rejected (two digits)
docs/specs/0001-adopt-spec-first-workflow.md  rejected (four digits)
```

## Acceptance criteria
- AC1: `AGENTS.md` is the aidev root file with three-digit prefixes. It has the new sections "Product requirements and decisions" and "Documentation style", the adapted "GitHub Enforcement" section, and the required commands `make lint`, `make test` and `make security`.
- AC2: `CLAUDE.md` imports `@AGENTS.md`. It describes the current repository, the planned stack and packet 002, and it describes no code that does not exist.
- AC3: `.ai/roles/` has the five aidev roles and `.ai/templates/` has the eight aidev templates, all with three-digit prefixes. The spec template has a "Requirements covered" table. The test plan template has an "Acceptance tests (06)" line. `.ai/pr-description/.gitkeep`, `docs/specs/README.md` and `docs/test-plans/README.md` exist.
- AC4: `validate_pr.py` accepts only three-digit packet names and spec links. It rejects two-digit and four-digit names in all three packet folders, also in docs-only PRs. It allows Dependabot PRs that change only `pyproject.toml`, `uv.lock` or workflow YAML files. It keeps the docs-only exemption. It passes for this packet and fails when one AC is unchecked.
- AC5: The workflows `CI` (job `test`), `CodeQL` (job `analyze (actions)`), `PR Title Check` (job `Validate PR title`), `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs` exist. The CodeQL job name is `analyze (${{ matrix.language }})`. CI runs on the `pull_request` types `opened`, `edited`, `synchronize` and `reopened`. No workflow uses `pull_request_target`. The two approval workflows keep their author and branch guards and never check out PR code. Auto-approve accepts `hermes/` and `codex/` branches.
- AC6: The Dependabot workflow allowlist is exactly `pyproject.toml` and `uv.lock`, plus `.yml` and `.yaml` files under `.github/workflows/`, with an `every` predicate. Tests fail for an extra allowed path, for `every` changed to `some` and for a removed extension check.
- AC7: `pyproject.toml` and `uv.lock` define the uv tooling with no runtime dependencies. The `Makefile` has the targets `sync`, `lint`, `test`, `security` and `precommit`. `.pre-commit-config.yaml` runs the ruff hooks through `uv run`. `.github/dependabot.yml` watches `uv` and `github-actions`. `make sync`, `make lint`, `make test`, `make security` and `make precommit` pass.
- AC8: `.gitattributes` normalises text to LF and keeps the requirement documents untouched. `git add --renormalize .` changes no existing file. The packet changes no protected document.
- AC9: `CHANGELOG.md` lists the packet under `## Unreleased`. `log/changelog-2026-12-02.md` records the reasoning and the items left out. `README.md` has a "Development workflow" section.

## Security considerations
- Auth/authz impact: the auto-approve workflow approves only PRs by the repository owner from `hermes/` or `codex/` branches. The ruleset still requires the status checks. David merges.
- Input handling or injection risk: the workflows use the PR URL only as a quoted argument to `gh`. The Dependabot filter reads file names through the GitHub API. No workflow runs PR code with a write token.
- Secrets or credential handling: no secrets are added. The workflows use only `github.token`.
- Data exposure or privacy impact: none. The repository is public and holds no personal data.
- File system access impact: the validator reads the spec, test plan and PR draft paths from the repository checkout.
- Network or external service impact: CI downloads uv, Python and the locked packages. pip-audit queries the vulnerability database.
- Dependency or supply-chain impact: dev-only dependencies, locked in `uv.lock`. Dependabot watches `uv` and GitHub Actions. pip-audit runs in CI.
- Security notes for reviewers/testers: check that `pull_request_target` is absent and that the two approval workflows have no checkout step.

## Edge cases
- A packet name with two or four digits.
- A badly named test plan or PR draft next to a good packet, and in a docs-only PR.
- A badly named file in a subfolder of a packet folder.
- A non-ASCII packet name, and a packet name with a trailing space.
- A packet name with Unicode digits, a long s, an uppercase slug, a trailing newline or a carriage return.
- A changed packet path that is neither deleted nor a file on disk.
- A PR that renames a badly named old file to a good name.
- A PR body edit that unchecks an AC after CI passed.
- A spec link inside backticks.
- A Dependabot PR that changes `uv.lock` and a test file.
- A Dependabot PR that changes `requirements.txt` (no longer allowed).
- An empty Dependabot file list.
- A PR that changes only Markdown under `docs/`.

## Test guidance
- AC1 -> `tests/test_workflow_docs.py`: `test_agents_sections`, `test_agents_product_section`, `test_agents_github_enforcement`, `test_no_two_digit_packet_names`
- AC2 -> `tests/test_workflow_docs.py`: `test_claude_md`
- AC3 -> `tests/test_workflow_docs.py`: `test_roles_and_templates_present`, `test_templates_link_requirements`, `test_pr_templates_list_required_checks`
- AC4 -> `tests/test_validate_pr.py` (all, including `test_main_fails_for_bad_name_next_to_good_packet` and `test_main_fails_for_bad_name_in_docs_only_pr`, `test_main_fails_for_non_ascii_or_trailing_space_name`, `test_changed_files_returns_raw_names`, `test_main_fails_for_names_the_loose_regex_accepted`, `test_main_fails_for_carriage_return_name`, `test_changed_files_keeps_carriage_return`), `tests/test_workflow_docs.py::test_github_pr_template_testing_commands`, and the local validator runs in the PR draft
- AC5 -> `tests/test_pull_request_workflows.py`, `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_ci_pull_request_types_include_edited`, `test_codeql_job_name_is_language_only`, `test_codeql_workflow_shape`, `test_pr_title_workflow_job_name`
- AC6 -> `tests/test_dependabot_filter.py`
- AC7 -> `tests/test_repo_config.py`: `test_pyproject_tooling`, `test_makefile_targets`, `test_dependabot_config`, and the make runs in the PR draft
- AC8 -> `tests/test_repo_config.py`: `test_gitattributes_lines`, `test_requirement_documents_keep_crlf`, and the renormalize run in the PR draft
- AC9 -> `tests/test_workflow_docs.py::test_readme_development_workflow`, and review of `CHANGELOG.md` and the log

## Decision log
- 2026-12-02: three-digit packet prefixes, because pm-app can possibly pass 99 packets and old packets are never renumbered.
- 2026-12-02: uv instead of pip-tools, because ARCHITECTURE.md section 3.2 selects uv.
- 2026-12-02: CodeQL runs only `actions` until packet 002 adds Python and TypeScript source.
- 2026-12-02: after the Codex review of 64d1513, the CodeQL job name gives the check names `analyze (<language>)`. CI reruns on PR body edits. The validator checks the names in all three packet folders.
