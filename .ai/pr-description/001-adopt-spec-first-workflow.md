## Summary
- Copies the spec-first workflow from the root of aidev: `AGENTS.md`, `CLAUDE.md`, the five roles, the templates, the PR validator, the PR template, CODEOWNERS and five workflows.
- Changes every packet name to a three-digit prefix (`001-my-change.md`). The validator rejects two-digit and four-digit names in all three packet folders.
- Links packets to the requirement set. New AGENTS.md sections cover product requirements, decisions and the STE-based documentation style. The spec template has a "Requirements covered" table.
- Adds uv tooling (`pyproject.toml`, `uv.lock`, `Makefile`, `.pre-commit-config.yaml`), Dependabot for `uv` and GitHub Actions, and LF normalisation outside the requirement documents.

## Spec
- Spec: `docs/specs/001-adopt-spec-first-workflow.md`
- Test plan: `docs/test-plans/001-adopt-spec-first-workflow.md`
- PR draft path: `.ai/pr-description/001-adopt-spec-first-workflow.md`
- Requirements covered: DEV-01 (C / P), DEV-03 (P), DEV-04 (P). Supports AT-40 (P) in part.

## Acceptance Criteria
- [x] AC1: `AGENTS.md` has three-digit prefixes, the two new sections, the adapted GitHub Enforcement section and the three required commands.
- [x] AC2: `CLAUDE.md` imports `@AGENTS.md` and describes only what exists, the planned stack and packet 002.
- [x] AC3: The five roles and eight templates use three-digit prefixes. The spec and test plan templates link to the requirements. The `.gitkeep` and the two folder READMEs exist.
- [x] AC4: `validate_pr.py` accepts only three-digit packets in all three packet folders, also in docs-only PRs. The whole name must match ASCII classes. Non-ASCII names, uppercase slugs and names with a trailing space, newline or carriage return fail. It uses the uv Dependabot allowlist and keeps the docs-only exemption. It passes for this packet. It fails with one AC unchecked and with a badly named test plan.
- [x] AC5: The five workflows exist. The CodeQL check is `analyze (actions)`. CI reruns when the PR body changes. No workflow uses `pull_request_target`. The approval workflows keep their guards, never check out PR code, and accept `hermes/` and `codex/` branches.
- [x] AC6: The Dependabot allowlist is exact and uses `every`. Mutation tests catch an extra path, `every` changed to `some` and a removed extension check.
- [x] AC7: The uv tooling, the Makefile targets, the pre-commit hooks and Dependabot are in place. `make sync`, `make lint`, `make test`, `make security` and `make precommit` pass.
- [x] AC8: `.gitattributes` normalises to LF outside the requirement documents. `git add --renormalize .` changes no existing file.
- [x] AC9: `CHANGELOG.md`, `log/changelog-2026-12-02.md` and the README section "Development workflow" are in place.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `auto-approve-own-prs.yml`: the owner and branch guard (`hermes/` or `codex/`) and no checkout.
  - `auto-manage-dependabot-prs.yml`: the exact allowlist and the `every` predicate.
  - The dev dependencies in `uv.lock`.

## Validation
- [x] `make lint`: ruff check "All checks passed!", ruff format "47 files already formatted".
- [x] `make test`: 215 passed.
- [x] `make precommit`: the `ruff` and `ruff-format` hooks pass.
- [x] `make security`: Bandit reports no issues. pip-audit reports "No known vulnerabilities found" for 43 locked packages.
- [x] `make sync`: passes with `uv sync --locked` on Python 3.13.18.
- [x] `validate_pr.py`:
  - This draft as the PR body: "PR validation passed.", exit status 0.
  - AC2 unchecked: exit status 1, "PR body must check every acceptance criterion from docs/specs/001-adopt-spec-first-workflow.md: AC2".
  - An added `docs/test-plans/01-bad.md`: exit status 1, "... must use a three-digit prefix like 003-my-change.md: docs/test-plans/01-bad.md".
- [x] `git add --renormalize .`: no existing file changed.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- The CodeQL job name `analyze (${{ matrix.language }})` gives these exact check names.
- Until packet 002, only `analyze (actions)` runs. Add the other two CodeQL checks to the `protect-main` ruleset when packet 002 merges.

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.

## Open Risks
- The CodeQL behaviour for a language with no source files was not confirmed from the documentation. CodeQL therefore runs only `actions` now.
- The STE check ran at error level only. Some aidev wording possibly has review-level findings.
