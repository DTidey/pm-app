# Packet 020: accept setup-uv patch tags in the workflow tests

## Why a line check and not a major tag
- setup-uv publishes only full version tags. It has no `v10` major tag (`log/changelog-2026-12-02.md`). The workflows must therefore pin `vX.Y.Z`.
- Before this packet, two tests pinned `v10.4.1`. Dependabot PR #46 (`v10.4.2`) failed them. Every later setup-uv update fails the same way.
- David's decision 2026-12-07 (packet 020): the tests accept any full tag on the 10 line. A v11 tag still fails, as the other version-line guards do (DEC-11).

## Why one helper module
- `tests/workflow_support.py` holds the rule once. `test_repo_config.py` and `test_e2e_workflow.py` import it. Two copies of a regular expression can drift.
- `tests/container_support.py` already uses this pattern. The default pytest import mode `prepend` puts `tests/` on `sys.path`, because `tests/conftest.py` is there. A plain import therefore works.

## Why mask, not split the list
- `mask_setup_uv` replaces the setup-uv value with a placeholder. The test then compares the whole list.
- This keeps the order check and the exact values of the other actions and steps in one assertion.
- A v11 tag is not masked. The assertion diff then shows the real tag.

## Why the placeholder is an object (review round 2)
- Round 1 used the string `astral-sh/setup-uv@<v10 line>`. `mask_setup_uv` left this string unchanged, so a workflow with this literal in both files passed every test.
- `SETUP_UV` is now an object with identity equality. `yaml.safe_load` returns only plain values, so no workflow value can be equal to it.
- A related gap: `test_e2e_workflow_steps` builds one list from `uses` values and step names. A step with the name `astral-sh/setup-uv@v10.4.1` and no `uses` key passed it. `test_e2e_workflow_actions_match_ci` caught that case, but the step test now also checks the `uses` values alone.
- The mismatch test derives its new tag from the loaded tag. A fixed tag such as `v10.99.0` changes nothing when the workflows already use it.

## Why `[0-9]` and `fullmatch`
- `\d` matches every Unicode digit, for example the Arabic-Indic zero. `[0-9]` matches ASCII digits only.
- `fullmatch` rejects a trailing new line. `re.match` with `$` accepts one.

## Why no second match test
- `test_e2e_workflow_actions_match_ci` already compares the setup-uv version of `e2e.yml` with `ci.yml`.
- The packet moves this comparison into `action_problems`. An adversarial test feeds it a changed copy of each file. No test reads a changed file from disk.

## Proof on throwaway copies
- The script copied `tests/`, `api/tests/`, `.github/workflows/` and `pyproject.toml` to `/dev/shm/p020/proof/<scenario>` and changed the tags there.
- `api/tests/` is needed because `tests/conftest.py` loads `api/tests/docker_gate.py`.
- The script deleted the copies. The branch keeps `v10.4.1` in both workflows.

# Packet 021: bring CLAUDE.md up to date with main

## Why a packet for one guidance file
- `validate_pr.py` counts only `README.md`, `CHANGELOG.md` and text files under `docs/`, `.ai/` and `.github/` as docs. `CLAUDE.md` is code for the validator.
- David's decision 2026-12-07 (option 1 of the docs-016-sync review): the `CLAUDE.md` update is its own packet. The validator does not change.

## Why the Dependabot order of AGENTS.md
- `test_agents_github_enforcement` checks `` `e2e/package.json`, `e2e/package-lock.json`, `e2e/Dockerfile` `` after `deploy/compose/compose.yaml` in `AGENTS.md`.
- `DEPENDABOT_ALLOWED_ROOT_FILES` in `validate_pr.py` uses the same source order. `CLAUDE.md` now uses it too, and a test compares the lists.
- The old exact string in `test_claude_md_local_stack` ended with `compose.yaml` or workflow YAML files. It cannot stay with three more files in the list, so the assertion checks the longer list. The meaning is the same.

## Why tests against the sources
- A fixed string in a test only proves what the writer typed. It does not find the next drift.
- The new tests read these sources:
  - the workflow names and the `.PHONY` targets
  - the `git ls-files` top-level folders and the `sqlalchemy[asyncio]` pin
  - the Dependabot list of `AGENTS.md` and `validate_pr.py`. A new workflow, target or folder on `main` then fails until `CLAUDE.md` names it.
- The folder test uses `git ls-files`, not the file system. Untracked folders such as `.venv/`, `.dev-certs/` or `node_modules/` then do not count.
- The make comment test first checks the `Makefile` recipe. A removed step then fails the test, so the comment cannot keep naming it.

## Why pointers for the operator commands
- The `dev-seed` and `admin-bootstrap` commands are long and carry issuer values. `README.md` owns them and its tests check them. `CLAUDE.md` names the commands and points to the README sections.

## Gaps reported, not fixed
- `README.md` does not list `make spike-0008-v11` in its target table.
- "Numbered packet system" tells agents to look in `docs/specs/` for the highest prefix. Open branches (017, 018) are not in `docs/specs/` on `main`.
