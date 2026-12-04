# Test Plan: dependabot-python-line

Path: `docs/test-plans/005-dependabot-python-line.md`

## What changed
- The `docker` ecosystem in `.github/dependabot.yml` ignores minor and major updates of the `python` image. Patch updates and digest updates still arrive.
- `tests/test_repo_config.py`: the ignore assertions are in the helper `_assert_dependabot_ignores`. A new adversarial test runs them on changed copies of the configuration.
- `CHANGELOG.md` and `log/changelog-2026-12-04.md`.

## Acceptance tests (06)
- No acceptance test in 06 applies. This packet changes the Dependabot configuration only. The application behaviour does not change.

## Acceptance criteria coverage
- AC1:
  - `tests/test_repo_config.py::test_dependabot_config`: the `docker` ignore list is exactly one rule. The rule names the `python` image and the update types `version-update:semver-major` and `version-update:semver-minor`. It has no `semver-patch` entry and no `versions` key.
  - The same test: only `npm` and `docker` have ignore rules. The TypeScript rule does not change.
- AC2:
  - `tests/test_repo_config.py::test_adversarial_dependabot_python_rule_drift_detected`: each case changes a copy of the configuration and expects the ignore assertions to fail. The cases are:
    - `rule-removed`: the `docker` ecosystem has no ignore rule.
    - `patch-added`: the update types also include `version-update:semver-patch`.
    - `major-only`: the rule ignores major updates only, so 3.15 arrives.
    - `all-update-types`: the rule has no `update-types` key, so it ignores every update.
    - `version-range`: the rule gets a `versions` key.
    - `other-image`: the rule names `node` instead of `python`.
    - `extra-docker-rule`: the `docker` ecosystem also ignores the `nginxinc/nginx-unprivileged` image.
    - `ignore-on-uv`, `ignore-on-github-actions` and `ignore-on-docker-compose`: another ecosystem gets an ignore rule.
  - Manual check: with the rule deleted from `.github/dependabot.yml`, `test_dependabot_config` fails. We then restored the file.

## Edge cases
- From spec:
  - A 3.14.x patch update still arrives: `patch-added` and `version-range` fail, so the rule ignores no patch update.
  - A 3.15 or 4.x update does not arrive: `rule-removed` and `major-only` fail.
  - The `node` and `nginxinc/nginx-unprivileged` images keep all updates: `other-image` and `extra-docker-rule` fail.
  - The `docker-compose` ecosystem has no ignore rule: `ignore-on-docker-compose` fails.
- Additional adversarial cases:
  - `all-update-types`: a rule without `update-types` ignores every update, also security patches.
  - `version-range`: a range such as `>=3.14.11` ignores patch updates although the update types are correct.
  - `ignore-on-uv` and `ignore-on-github-actions`: the test detects an ignore rule on an ecosystem that has none.
  - `rule-removed` first failed with `KeyError`, not with a failed assertion. The helper now reads the key with `get`, so every case fails with an assertion.

## Notes
- Flaky risks: none. The tests read the repository files only.
- Determinism considerations: the tests change an in-memory copy of the configuration. They do not write files.
- The tests cannot show how Dependabot reads the image tag. The spec records this as an assumption.
