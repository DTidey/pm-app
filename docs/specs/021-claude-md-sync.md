# Bring CLAUDE.md up to date with main

**Spec file:** `docs/specs/021-claude-md-sync.md`  
**Spec slug:** claude-md-sync  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-07

## Problem statement
- Problem:
  - `CLAUDE.md` describes the repository as it was after packet 003. Packets 004-016 and 020 merged later.
  - These statements are out of date on `main`:
    - The Dependabot file list in "CI enforcement" does not name `e2e/package.json`, `e2e/package-lock.json` and `e2e/Dockerfile` (packet 016).
    - The list of other workflows does not name `E2E` (packet 016, DEC-39).
    - "What the repository holds now" does not name `e2e/`, `spikes/` or `log/`. It calls `web/` one placeholder page.
    - "Commands" does not name `make e2e-dev`, `make e2e-clean`, `make spike-0008` and `make spike-0008-v11`. The comments of `make sync`, `make lint`, `make test` and `make security` name only the packet 001 steps.
    - "Stack" names SQLAlchemy 2.0. Packet 004 moved to the 2.1 line.
  - `.github/scripts/validate_pr.py` counts `CLAUDE.md` as code. A change to `CLAUDE.md` therefore needs a spec, a test plan and a PR draft.
- David's decision 2026-12-07 (option 1 of the docs-016-sync review): the `CLAUDE.md` update is a packet of its own. `validate_pr.py` does not change.
- Goal:
  - `CLAUDE.md` describes `main` as it is now. It summarises and points to the sources. It decides nothing.
  - The sources are `AGENTS.md`, `README.md`, the `Makefile`, `.github/workflows/*.yml`, `.github/dependabot.yml`, the merged specs and the repository tree.
  - Tests compare `CLAUDE.md` with these sources where that is simple. A later change to a source then fails a test until `CLAUDE.md` follows.
- Affected area:
  - `CLAUDE.md`
  - `tests/test_workflow_docs.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-07.md`.
- Expected outcome:
  - A new agent session reads correct commands, folders, workflows and version lines from `CLAUDE.md`.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-39 | C | docs/requirements/07-decision-register.md | Part: `CLAUDE.md` names the `E2E` workflow, its triggers and the Dependabot files of `e2e/`. The decision does not change |
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: `CLAUDE.md` names the SQLAlchemy 2.1 line of packet 004 and the version-line rule. The rule does not change |

This packet changes no product behaviour. It changes `CLAUDE.md` and a test file only. No acceptance test of 06 applies.

## Scope
In scope:
- The "Commands", "What the repository holds now", "Stack", "CI enforcement" and "Tooling" parts of `CLAUDE.md`.
- New tests in `tests/test_workflow_docs.py` that compare `CLAUDE.md` with its sources.
- One changed assertion in `test_claude_md_local_stack`. The Dependabot list in `CLAUDE.md` gets three more files, so the old exact string no longer occurs. The new assertion has the same meaning.

Out of scope / non-goals:
- `AGENTS.md`, `README.md`, `docs/ARCHITECTURE.md`, `docs/requirements/`, `.github/` and all code. The PR draft reports the gaps that this packet finds in `AGENTS.md` and `README.md`.
- `validate_pr.py`. It continues to count `CLAUDE.md` as code.
- The files of the open packets 017 and 018 and of the docs-016-sync branch.
- The "Numbered packet system" rule. Refer to "Follow-ups".

## Assumptions
- `main` is at commit `448dbed` or later.
- The order of the Dependabot files in `AGENTS.md` and in `test_agents_github_enforcement` is the order to use. It is also the order of `DEPENDABOT_ALLOWED_ROOT_FILES` in `validate_pr.py`.

## Proposed behavior / API
### Public interface
- `CLAUDE.md`:
  - "Commands" names every target in `.PHONY` of the `Makefile`. The comments describe what each of the four main targets runs now.
  - "Commands" also names:
    - the web scripts that a developer runs alone
    - the local stack stop command
    - the browser smoke test and the spikes
    - a pointer to the operator commands in `README.md`.
  - "What the repository holds now" has one line for each top-level folder in git. It adds `e2e/`, `spikes/adr-0008/` and `log/`.
  - "Stack" names SQLAlchemy 2.1 and where the current pins are.
  - "CI enforcement" names the e2e Dependabot files, every workflow, and the `E2E` sentence of `AGENTS.md`. It states that `CLAUDE.md` and `AGENTS.md` count as code.
  - "Tooling" names import-linter and the lock file of `e2e/`.
- `tests/test_workflow_docs.py`: the new tests in "Test guidance".

### Inputs / outputs
- Inputs: `CLAUDE.md`, `AGENTS.md`, the `Makefile`, `pyproject.toml`, `.github/workflows/*.yml`, `.github/scripts/validate_pr.py` and `git ls-files`.
- Outputs: pytest results.
- Error handling: a failed test names the missing or extra item.

## Acceptance criteria
- AC1: The Dependabot sentence of "CI enforcement" in `CLAUDE.md` lists the same files as the Dependabot bullet of `AGENTS.md`, in the same order. The set of these files equals `DEPENDABOT_ALLOWED_ROOT_FILES` in `validate_pr.py`. The list includes `e2e/package.json`, `e2e/package-lock.json` and `e2e/Dockerfile`, after `deploy/compose/compose.yaml`.
- AC2: "CI enforcement" in `CLAUDE.md` names the `name:` of every workflow in `.github/workflows/`, `E2E` included. It holds the `E2E` sentence of the "GitHub Enforcement" section of `AGENTS.md` word for word.
- AC3: "What the repository holds now" names every top-level folder that `git ls-files` shows, with one line for each folder or folder group. It names `e2e/` (packets 015 and 016), `spikes/adr-0008/` (packets 010 and 014) and `log/`. It no longer calls `web/` one placeholder page.
- AC4: "Commands" in `CLAUDE.md` names `make <target>` for every target in `.PHONY` of the `Makefile`. It names `make e2e-dev` and `make e2e-clean`, the web test, type check, lint and build scripts, the local stack stop command, and "Operator commands" of `README.md`.
- AC5: "Stack" names the SQLAlchemy line that `pyproject.toml` pins (2.1), and not 2.0. The comments of `make sync`, `make lint`, `make test` and `make security` match the `Makefile`. "Tooling" names import-linter. The PR draft reports each changed statement and each statement that this packet reports only.
- AC6: Every string that a test checks in `CLAUDE.md` stays, except one. The Dependabot assertion of `test_claude_md_local_stack` now checks the longer list with the same meaning. `make test` passes.
- AC7: The test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md` record the packet. `validate_pr.py` passes on the branch diff and the PR draft.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. The tests read files in the repository and run `git ls-files`.
- Secrets or credential handling: none. `CLAUDE.md` names no credential. It points to `README.md` for the variables.
- Data exposure or privacy impact: none.
- File system access impact: the tests read files in the repository only.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact. The packet changes a guidance document and its tests.

## Edge cases
- A new workflow or a new `.PHONY` target on `main` fails a test until `CLAUDE.md` names it.
- A new top-level folder in git fails a test until `CLAUDE.md` names it. An untracked folder, for example `.venv/` or `.dev-certs/`, does not count.
- A Dependabot file that `AGENTS.md` and `CLAUDE.md` list in different orders fails a test.

## Test guidance
- AC1 -> `test_claude_md_dependabot_files_match_agents_and_validator`, `test_adversarial_dependabot_list_drift_detected`
- AC2 -> `test_claude_md_names_every_workflow`, `test_adversarial_missing_workflow_detected`
- AC3 -> `test_claude_md_names_every_top_level_folder`, `test_adversarial_missing_folder_detected`
- AC4 -> `test_claude_md_names_every_make_target`, `test_adversarial_make_target_prefix_detected`, `test_claude_md_commands`
- AC5 -> `test_claude_md_sqlalchemy_line_matches_pyproject`, `test_claude_md_make_comments`
- AC6 -> `test_claude_md`, `test_claude_md_local_stack`, and `make test`
- AC7 -> review of the documents, and `validate_pr.py` on the PR draft

Test plan: `docs/test-plans/021-claude-md-sync.md`

## Follow-ups
- "Numbered packet system" tells agents to find the highest prefix in `docs/specs/`. Open branches can hold prefixes that `main` does not show yet, for example 017-019. A later packet can add a rule. This packet reports it only.
- `README.md` does not list `make spike-0008-v11` in its target table. A later docs packet can add it.

## Decision log
- 2026-12-07: David's decision 2026-12-07 (option 1 of the docs-016-sync review) makes the `CLAUDE.md` update its own packet. `validate_pr.py` does not change.
- 2026-12-07: the Dependabot order follows `AGENTS.md` and `test_agents_github_enforcement`. It is also the source order of `DEPENDABOT_ALLOWED_ROOT_FILES`.
- 2026-12-07: the new tests compare `CLAUDE.md` with the sources, not with fixed strings, where that is simple. A drift then fails without a test change.
- 2026-12-07: "Commands" points to `README.md` for the operator commands. It does not copy the long commands, because they can drift.
