# Changelog

This file records intentionally published project milestones.

Release policy:
- Development packet numbers like `001-adopt-spec-first-workflow` are not release numbers.
- Release versions use `MAJOR.MINOR.PATCH` formatting, for example `0.1.0`.
- A new release section is created only when a release is explicitly requested.
- Changes accumulate under `Unreleased` until a release is intentionally cut.

## Unreleased

### Added
- The spec-first workflow from aidev, with three-digit packet prefixes and links to the requirement set (packet `001-adopt-spec-first-workflow`):
  - `AGENTS.md` and `CLAUDE.md`, with new sections for product requirements, decisions and documentation style
  - the five roles and the templates in `.ai/`
  - the PR validator, the PR template and CODEOWNERS
  - the workflows `CI`, `CodeQL`, `PR Title Check`, `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs`
  - uv tooling (`pyproject.toml`, `uv.lock`, `Makefile`) and Dependabot for `uv` and GitHub Actions.

### Changed
- `.gitattributes` normalises text files to LF. The requirement documents, the architecture, the ADRs, the reviews, the STE checklist and `history/` stay unchanged (packet `001-adopt-spec-first-workflow`).
