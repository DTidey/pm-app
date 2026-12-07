## Summary
- Implements David's decision 2026-12-07 (option 1 of the docs-016-sync review). The `CLAUDE.md` update is its own packet, because `validate_pr.py` counts `CLAUDE.md` as code.
- `CLAUDE.md` now describes `main` as it is. It summarises and points to `AGENTS.md`, `README.md`, the `Makefile`, the workflows and the merged specs. It decides nothing.
- New tests compare `CLAUDE.md` with its sources. A new workflow, make target, top-level folder or Dependabot file on `main` then fails a test until `CLAUDE.md` names it.
- Changed statements in `CLAUDE.md` (old -> new):
  - CI enforcement, Dependabot files: `..., Dockerfile, deploy/compose/compose.yaml or workflow YAML files` -> `..., Dockerfile, deploy/compose/compose.yaml, e2e/package.json, e2e/package-lock.json, e2e/Dockerfile or workflow YAML files`. The order is the order of `AGENTS.md`, of `test_agents_github_enforcement` and of `DEPENDABOT_ALLOWED_ROOT_FILES`.
  - CI enforcement, other workflows: four names -> five names with `E2E`, and the `E2E` sentence of `AGENTS.md` word for word. `validate_pr.py` now names its workflow, `CI`. A new sentence states that `CLAUDE.md` and `AGENTS.md` count as code.
  - What the repository holds now: new lines for `e2e/`, `spikes/adr-0008/` and `log/`. `api/` names packets 007, 008, 009 and 012. `web/` "One placeholder page" -> the demo slice screens of packet 013. `deploy/` adds the `operator` profile (packet 007). `docs/reviews/` adds spike results and gate evidence.
  - Commands: the comments of `make sync`, `make lint`, `make test` and `make security` -> the steps that the `Makefile` runs now. New: the four web scripts, the stack stop command, a pointer to the operator commands, `make e2e-dev`, `make e2e-clean`, `make spike-0008` and `make spike-0008-v11`.
  - Stack: `SQLAlchemy 2.0 async` -> `SQLAlchemy 2.1 async` (packet 004). Authlib joins the backend list (packet 007). "Spec 002 lists the pinned versions" -> spec 002 lists the first pins. The manifests hold the current pins. A new version line needs a spec packet (DEC-11).
  - Tooling: import-linter (packet 008). The `e2e/` lock file and the exact Playwright pin (DEC-38).
- Statements checked and already correct:
  - the Five-role workflow and the packet table
  - the CHANGELOG and log rules and the pre-commit hooks
  - Python 3.14.10, Node 22, PostgreSQL 17 and the `PM_` settings.
- Reported only, not changed:
  - "Numbered packet system": the highest prefix in `docs/specs/` on `main` is 020. The open branches hold 017 and 018. The rule "look in `docs/specs/`" does not show them. The source does not set a rule, so this packet does not add one.
  - "CI enforcement" says "Markdown" for the docs-only rule. `validate_pr.py` also accepts `.rst` and `.txt` files under `docs/`, `.ai/` and `.github/`. The difference is old and small.
- Gaps found in other files (not fixed, out of scope):
  - `README.md`: the make target table does not list `make spike-0008-v11`.
  - `README.md`: the introduction names packets 002, 003, 007, 008 and 009 only.
  - `AGENTS.md`: no gap found.

## Spec
- Spec: `docs/specs/021-claude-md-sync.md`
- Test plan: `docs/test-plans/021-claude-md-sync.md`
- PR draft path: `.ai/pr-description/021-claude-md-sync.md`
- Requirements covered:
  - DEC-39 (C, part: `CLAUDE.md` names the `E2E` workflow and the e2e Dependabot files)
  - DEC-11 (C, part: `CLAUDE.md` names the SQLAlchemy 2.1 line and the version-line rule).

## Acceptance Criteria
- [x] AC1: The Dependabot files in `CLAUDE.md` equal the list of `AGENTS.md` in the same order, and the set of `validate_pr.py`. The three e2e files follow `deploy/compose/compose.yaml`.
- [x] AC2: "CI enforcement" names every workflow `name:`, `E2E` included, and holds the `E2E` sentence of `AGENTS.md`.
- [x] AC3: "What the repository holds now" names every top-level folder in git, with `e2e/`, `spikes/adr-0008/` and `log/`. `web/` is no longer one placeholder page.
- [x] AC4: "Commands" names every `.PHONY` target, the web scripts, the stop command and the README pointers.
- [x] AC5: "Stack" names SQLAlchemy 2.1. The make comments match the `Makefile`. "Tooling" names import-linter. This draft reports each changed and each report-only statement.
- [x] AC6: Every checked string stays, except the Dependabot assertion of `test_claude_md_local_stack`. It checks the longer list with the same meaning. `make test` passes.
- [x] AC7: The test plan, this PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md`. `validate_pr.py` passes.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The packet changes a guidance document and its tests. No code, workflow, permission or dependency changes.
  - `CLAUDE.md` names no credential. It points to `README.md` for the variables and the operator commands.
  - The new tests read files in the repository and run `git ls-files`. They need no network.

## Validation
- `make lint` passed (Ruff, mypy, import-linter with 4 contracts kept, `tsc`, ESLint).
- `make test` passed: pytest 1830 passed and 0 skipped, so every Docker test ran. Vitest 12 files and 186 tests passed. The web build passed `check:no-eval`. No test container remained.
- `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- The new tests failed before the `CLAUDE.md` change (commit order: tests, then `CLAUDE.md`), and pass after it.
- `.github/scripts/validate_pr.py` passed ("PR validation passed."). The run used a `GITHUB_EVENT_PATH` file with this draft as the body, base `448dbed` and head `HEAD`, as the `CI` workflow does.
- The tests ran in a private virtual environment and a worktree `node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The new tests fail when a later packet adds a workflow, a make target or a top-level folder without a `CLAUDE.md` line. This is the purpose. The packet that adds the item must also change `CLAUDE.md`, so it needs a spec.
- The docs-016-sync branch changes only `docs/ARCHITECTURE.md`. This packet does not touch it, so the two branches do not conflict.
