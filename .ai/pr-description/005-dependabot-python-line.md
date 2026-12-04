## Summary
- Stops Dependabot offering Python 3.15 and later base images (David's decision: Python stays on 3.14).
- The `docker` ecosystem in `.github/dependabot.yml` ignores `version-update:semver-major` and `version-update:semver-minor` updates of the `python` image.
- Python 3.14.x patch updates and digest updates of the same tag still arrive.
- `test_dependabot_config` checks the exact rule. A new adversarial test shows that a removed, narrowed or widened rule fails. An ignore rule on another ecosystem or image also fails.
- No version changes. The `Dockerfile` keeps `python:3.14.10-slim-trixie` and its digest.
- After the merge, Hermes closes Dependabot PR #10 (`python:3.15.2-slim-trixie`).

## Spec
- Spec: `docs/specs/005-dependabot-python-line.md`
- Test plan: `docs/test-plans/005-dependabot-python-line.md`
- PR draft path: `.ai/pr-description/005-dependabot-python-line.md`
- Requirements covered:
  - DEC-11 (C, version pins)
  - Python 3.14 (P, "Maintainer and stack" row). The marker does not change.

## Acceptance Criteria
- [x] AC1: The `docker` ecosystem ignores exactly the minor and major updates of the `python` image. The rule ignores no patch updates and has no version range.
- [x] AC2: The test fails if the rule is removed, narrowed, widened to patch updates, moved to another image, or given a version range. It also fails if another ecosystem or image gets an ignore rule.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The rule has no `semver-patch` entry and no `versions` key. CPython security fixes in 3.14.x patch releases still arrive.
  - Digest updates still arrive. They carry the Debian security fixes in the base image.
  - The rule names only the `python` image. The `node` and `nginxinc/nginx-unprivileged` images keep all updates.
  - A move to 3.15 needs a new decision and a packet that removes or changes this rule.

## Validation
- [x] `make lint`: ruff check and ruff format pass. mypy, `tsc --noEmit` and ESLint pass.
- [x] `make test`: pytest and Vitest pass. The new adversarial test has 10 cases.
- [x] `make security`: Bandit, pip-audit and `npm audit` report no issues.
- [x] With the rule deleted from `.github/dependabot.yml`, `test_dependabot_config` fails.
- [x] `validate_pr.py` with this draft as the PR body: "PR validation passed.", exit status 0.
- Not checked: the Dependabot run on GitHub. The tests cannot show how Dependabot reads the image tag.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.

## Open Risks
- Dependabot PR #10 stays open until Hermes closes it after the merge.
- If Dependabot reads the tag suffix in an unexpected way, a 3.15 PR can possibly still arrive. Then we recommend a `versions` rule as a second option.
