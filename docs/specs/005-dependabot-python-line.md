# Dependabot: keep the Python base image on 3.14

**Spec file:** `docs/specs/005-dependabot-python-line.md`  
**Spec slug:** dependabot-python-line  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-04

## Problem statement
- Problem: Dependabot PR #10 proposes the base image `python:3.15.2-slim-trixie` for the `Dockerfile`.
- The project stays on Python 3.14 (David's decision). `.python-version` and the `Dockerfile` pin 3.14.10. `requires-python` is `>=3.14,<3.15`.
- A `@dependabot ignore this minor version` comment on PR #10 did not close it. The comment also leaves no record in the repository.
- Goal: Dependabot stops offering Python 3.15 and later base images. Python 3.14 patch updates still arrive.
- Affected area:
  - `.github/dependabot.yml` (the `docker` ecosystem)
  - `tests/test_repo_config.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-04.md`.
- Expected outcome:
  - The `docker` ecosystem ignores minor and major updates of the `python` image.
  - Dependabot still offers 3.14.x patch updates and digest updates of the same tag.
  - A test fails if the rule changes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: keeps the pinned Python version line. Dependabot offers only updates within the selected line |
| Python 3.14 ("Maintainer and stack" row, DEC-11) | P | docs/requirements/07-decision-register.md | Keeps the base image on Python 3.14. The marker stays P. This packet does not change it |

No acceptance test in 06 applies. This packet changes no confirmed (C) requirement.

## Scope
In scope:
- The ignore rule for the `python` image in the `docker` ecosystem of `.github/dependabot.yml`.
- The test of the rule in `tests/test_repo_config.py`, with adversarial cases.
- `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Any Python, Node or image version change. The `Dockerfile` keeps `python:3.14.10-slim-trixie` and its digest.
- The `uv` ecosystem. `requires-python` already refuses Python 3.15.
- Closing PR #10. Hermes closes it after the merge.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`.

## Assumptions
- Dependabot reads the `python` image tag `3.14.10-slim-trixie` as version 3.14.10 with the suffix `-slim-trixie`. A move to 3.15 is then a semver minor update, and a move to 3.14.11 is a semver patch update.
- The `dependency-name` value `python` matches only the `python` image. The `node` and `nginxinc/nginx-unprivileged` images are other dependencies.

## Proposed behavior / API
### Public interface
- The application does not change.
- The `docker` ecosystem in `.github/dependabot.yml` has one ignore rule:
  - `dependency-name: "python"`
  - `update-types: ["version-update:semver-major", "version-update:semver-minor"]`.
- The rule has no `versions` key. Every 3.14.x patch update therefore still arrives.
- The `npm` ignore rule for TypeScript major updates (packet 003) does not change.
- No other ecosystem has an ignore rule.

### Inputs / outputs
- Inputs: none new.
- Outputs: Dependabot opens no PR for a Python 3.15 or 4.x base image.
- Error handling: none. A change to the rule fails `test_dependabot_config`.

## Acceptance criteria
- AC1: The `docker` ecosystem in `.github/dependabot.yml` ignores exactly the `version-update:semver-major` and `version-update:semver-minor` updates of the `python` image. The rule ignores no patch updates and has no version range.
- AC2: The test fails if the rule is removed, narrowed, widened to patch updates, moved to another image, or given a version range. The test also fails if another ecosystem, or another image in the `docker` ecosystem, gets an ignore rule.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. The packet adds no code path.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact:
  - Python 3.14 patch updates still arrive. These carry the CPython security fixes.
  - Digest updates of the same tag still arrive. These carry the Debian security fixes in the base image.
  - The rule blocks 3.15 and later only. A move to 3.15 needs a new decision and a packet that changes `.python-version`, `requires-python`, the `Dockerfile` and this rule.
- Security notes for reviewers/testers:
  - Check that the rule has no `semver-patch` entry and no `versions` key.
  - Check that the rule names only the `python` image.

## Edge cases
- A Python 3.14.x patch tag, for example `3.14.11-slim-trixie`, still arrives as a Dependabot PR.
- A new digest for `3.14.10-slim-trixie` still arrives.
- A Python 3.15.x or 4.x tag does not arrive.
- The `node` and `nginxinc/nginx-unprivileged` images keep all updates.
- The `docker-compose` ecosystem has no ignore rule. The compose file names no `python` image.

## Test guidance
- AC1 -> `tests/test_repo_config.py::test_dependabot_config`
- AC2 -> `tests/test_repo_config.py::test_adversarial_dependabot_python_rule_drift_detected`

## Follow-ups
- After the merge, Hermes closes Dependabot PR #10.
- A later move to Python 3.15 needs a new decision. That packet removes or changes this rule.

## Decision log
- 2026-12-04 (David's decision): Python stays on 3.14. Dependabot must not offer 3.15 or later base images.
- 2026-12-04: the rule lives in `.github/dependabot.yml`, not in a `@dependabot ignore` comment. The comment did not close PR #10, and it leaves no record in the repository.
- 2026-12-04: the rule ignores minor and major updates, not a version range such as `>=3.15`. The update types name no version number, so the rule does not depend on the current pin. The TypeScript rule of packet 003 uses the same form.
- 2026-12-04: the ignore assertions moved into a helper, `_assert_dependabot_ignores`. The adversarial test runs the same assertions on changed copies of the configuration.
