## Summary
- Stops Dependabot offering new Node major versions (David's decision: Node stays on 22).
- The `docker` ecosystem in `.github/dependabot.yml` ignores `version-update:semver-major` updates of the `node` image.
- Node 22.x minor, patch and digest updates still arrive.
- Only the `docker` ecosystem watches a Node version. The `npm`, `docker-compose`, `github-actions` and `uv` ecosystems get no rule. The spec lists what we checked.
- `test_dependabot_config` checks the exact rule. A new adversarial test shows that a removed, widened, renamed or moved rule fails. An ignore rule on another dependency also fails.
- No version changes. The `Dockerfile` keeps `node:22.23.5-trixie-slim` and its digest.
- After the merge, Hermes closes Dependabot PR #20 (`node` 22.23.5 to 25.9.0).

## Spec
- Spec: `docs/specs/006-dependabot-node-line.md`
- Test plan: `docs/test-plans/006-dependabot-node-line.md`
- PR draft path: `.ai/pr-description/006-dependabot-node-line.md`
- Requirements covered:
  - DEC-11 (C, version pins)
  - Versions of the other components (P, "Maintainer and stack" row). The marker does not change.

## Acceptance Criteria
- [x] AC1: The `docker` ecosystem ignores exactly the major updates of the `node` image. The rule ignores no minor or patch updates and has no version range. The `python` rule does not change.
- [x] AC2: The test fails if the `node` rule is removed or widened to minor, patch or all updates. It also fails if the rule gets a version range, is renamed, or moves to another ecosystem. The test also fails if another dependency gets an ignore rule.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The rule has no `semver-minor` or `semver-patch` entry and no `versions` key. Node 22 security releases still arrive.
  - Digest updates still arrive. They carry the Debian security fixes in the base image.
  - The rule names only the `node` image. The `nginxinc/nginx-unprivileged` image keeps all updates.
  - A move to a newer Node line needs a new decision and an LTS check.

## Validation
- [x] `make lint`: ruff check and ruff format pass. mypy, `tsc --noEmit` and ESLint pass.
- [x] `make test`: pytest and Vitest pass. The new adversarial test has 9 cases.
- [x] `make security`: Bandit, pip-audit and `npm audit` report no issues.
- [x] With the `node` rule deleted from `.github/dependabot.yml`, `test_dependabot_config` fails.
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
- Dependabot PR #20 stays open until Hermes closes it after the merge.
- If Dependabot reads the tag suffix in an unexpected way, a Node major PR can possibly still arrive. Then we recommend a `versions` rule as a second option.
- Node 22 support ends in April 2027. A new decision on the next LTS line is necessary before then.
