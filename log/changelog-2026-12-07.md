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
