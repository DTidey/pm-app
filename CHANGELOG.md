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
- The application skeleton (packet `002-api-web-skeleton`):
  - `api/`: FastAPI on Python 3.14, separate runtime and migration settings, TLS to PostgreSQL by default, `/healthz` and `/readyz`, and an empty Alembic baseline
  - `web/`: Vite, React 19 and TypeScript strict, with one placeholder page
  - tests on PostgreSQL 17 in testcontainers, mypy strict, Vitest, and a check that the web bundle has no `eval`
  - CodeQL for Python and TypeScript, and Dependabot for npm in `web/`.

### Changed
- `make sync`, `make lint`, `make test` and `make security` cover `api/` and `web/`. The tooling requires Python 3.14 (packet `002-api-web-skeleton`).
- `.gitattributes` normalises text files to LF. The requirement documents, the architecture, the ADRs, the reviews, the STE checklist and `history/` stay unchanged (packet `001-adopt-spec-first-workflow`).
