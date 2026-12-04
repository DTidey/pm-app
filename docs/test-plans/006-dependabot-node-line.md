# Test Plan: dependabot-node-line

Path: `docs/test-plans/006-dependabot-node-line.md`

## What changed
- The `docker` ecosystem in `.github/dependabot.yml` ignores major updates of the `node` image. Minor, patch and digest updates still arrive.
- `tests/test_repo_config.py`: `_assert_dependabot_ignores` checks the `node` rule after the `python` rule. A new adversarial test runs the helper on changed copies of the configuration.
- `CHANGELOG.md` and `log/changelog-2026-12-04.md`.

## Acceptance tests (06)
- No acceptance test in 06 applies. This packet changes the Dependabot configuration only. The application behaviour does not change.

## Acceptance criteria coverage
- AC1:
  - `tests/test_repo_config.py::test_dependabot_config`: the `docker` ignore list is exactly two rules. The first is the packet 005 `python` rule. The second names the `node` image and the update type `version-update:semver-major` only. It has no `versions` key.
  - The same test: only `npm` and `docker` have ignore rules. The TypeScript rule does not change.
  - The packet 005 test `test_adversarial_dependabot_python_rule_drift_detected` still passes with its 10 cases.
- AC2:
  - `tests/test_repo_config.py::test_adversarial_dependabot_node_rule_drift_detected`: each case changes a copy of the configuration and expects the ignore assertions to fail. The cases are:
    - `rule-removed`: the `docker` ecosystem has the `python` rule only.
    - `minor-added`: the update types also include `version-update:semver-minor`.
    - `patch-added`: the update types also include `version-update:semver-patch`.
    - `all-update-types`: the rule has no `update-types` key, so it ignores every update.
    - `version-range`: the rule gets a `versions` key.
    - `other-dependency`: the rule names `nginxinc/nginx-unprivileged` instead of `node`.
    - `moved-to-npm`: the rule moves from the `docker` ecosystem to the `npm` ecosystem.
    - `moved-to-docker-compose`: the rule moves to the `docker-compose` ecosystem.
    - `extra-dependency`: the `docker` ecosystem also ignores major updates of `nginxinc/nginx-unprivileged`.
  - Manual check: with the `node` rule deleted from `.github/dependabot.yml`, `test_dependabot_config` fails. We then restored the file.

## Edge cases
- From spec:
  - A 22.x minor or patch update still arrives: `minor-added`, `patch-added` and `version-range` fail.
  - A Node 23 or later update does not arrive: `rule-removed` fails.
  - The `nginxinc/nginx-unprivileged` image keeps all updates: `other-dependency` and `extra-dependency` fail.
  - The other ecosystems have no Node rule: `moved-to-npm` and `moved-to-docker-compose` fail.
- Additional adversarial cases:
  - `all-update-types`: a rule without `update-types` ignores every update, also security releases.
  - `version-range`: a range such as `>=23` names a version number. The test keeps the update-type form.
  - `moved-to-npm`: the `npm` registry has a package called `node`. A rule there looks correct but does not stop the image updates.

## Notes
- Flaky risks: none. The tests read the repository files only.
- Determinism considerations: the tests change an in-memory copy of the configuration. They do not write files.
- The tests cannot show how Dependabot reads the image tag. The spec records this as an assumption.
