## Summary
- Packet 054 takes the two open Dependabot image updates together with the version pins that Dependabot cannot change. Each Dependabot PR alone fails CI.
- Dependabot PR #94: the `app-build` and `app` stages of the `Dockerfile` move to `python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e`. `.python-version` moves to 3.14.11.
- Dependabot PR #95: the `web-deps` stage moves to `node:22.24.0-trixie-slim@sha256:8aab0e10f343ab58893adc2250a47ec2bd1d3bf0d255e2d971a3045abbaea4e1`, the image of `e2e/Dockerfile`. `web/.nvmrc` moves to 22.24.0.
- `README.md` and `CLAUDE.md` name Python 3.14.11. `requires-python` and every `engines.node` range do not change.
- `tests/test_dockerfile.py`: the drift check compares every Python stage with `.python-version`. New adversarial cases cover the states of PRs #94 and #95, an older or newer patch release and a change of one stage only. The drift tags derive from the pin files.
- No test ties the `e2e/Dockerfile` Node tag to `web/.nvmrc`. Packet 016 AC8 lets Dependabot update the two Dockerfiles in separate PRs.
- No application code, lock file, migration or workflow changes.
- After the merge, Dependabot PRs #94 and #95 close themselves, because `main` has their changes.
- After the merge, Hermes installs Python 3.14.11 in the shared development environment, outside the repository. This needs uv 0.13.15 or later.

## Spec
- Spec: `docs/specs/054-runtime-pins.md`
- Test plan: `docs/test-plans/054-runtime-pins.md`
- PR draft path: `.ai/pr-description/054-runtime-pins.md`
- Requirements covered:
  - DEC-11 (C, version pins): a Python patch update within the 3.14 line and a Node minor update within the 22 line
  - Python 3.14 and the versions of the other components (P, "Maintainer and stack" row). The markers do not change.

## Acceptance Criteria
- [x] AC1: The `app-build` and `app` stages use `python:3.14.11-slim-trixie` with the digest of PR #94. The `web-deps` stage uses `node:22.24.0-trixie-slim` with the digest of PR #95, the image of `e2e/Dockerfile`.
- [x] AC2: `.python-version` is `3.14.11`. `web/.nvmrc` is `22.24.0`. `README.md` and `CLAUDE.md` name Python 3.14.11. `requires-python` and every `engines.node` range do not change.
- [x] AC3: `test_versions_agree_with_pins` passes. The drift check fails for the states of PRs #94 and #95.
  - It also fails for a change of only the `app-build` stage or only the `app` stage, and for an older patch release.
- [x] AC4: `docker build .` succeeds. This is the step of the `test` job in CI that failed for PR #94.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Compare the tags and digests with Dependabot PRs #94 and #95.
  - Every image stays pinned by version tag and digest (DEC-11).
  - Python 3.14.11 is a patch release on the pinned 3.14 line.
  - Node 22.24.0 is a minor release on the pinned 22 line. Packet 006 permits Node 22 minor updates.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 UV_PYTHON=3.14.10 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3750 passed, 0 skipped. Vitest 953 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding. The local uv cannot find Python 3.14.11 for `uv export`, so this run set `UV_PYTHON=3.14.10`. CI gets the latest uv and Python 3.14.11.
  - `make precommit`: ruff and ruff-format pass.
  - `docker build --tag pm-app:p054-check .` succeeds. The image runs Python 3.14.11 and imports `pm`. We then removed the tag.
  - `UV_NO_SYNC=1 UV_PYTHON=3.14.10 make e2e-dev`: 46 passed. The e2e stack builds its images from the root `Dockerfile`, so this run covers the new images. The harness removed every container, network, volume and image tag of the run.
  - With `web/.nvmrc` set back to 22.23.5, `test_versions_agree_with_pins` fails.
  - Review round 2 mutation check: we changed `version_problems()` to skip the `app` stage. Only `python-app-only` failed. We then restored the file.
  - `.github/scripts/validate_pr.py` passes on this draft.
- The shared `.venv` runs Python 3.14.10. uv prints "Using incompatible environment" for every command. This warning is expected.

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
- A contributor with a uv before 0.13.15 cannot install Python 3.14.11. `uv sync` then fails with "No interpreter found". The fix is a uv upgrade.
- The local checks ran on Python 3.14.10. CI runs them on Python 3.14.11.
- Packet 053 runs beside this packet. The packet that merges second merges `main` and keeps both changelog and log entries, with `main` first.

## Follow-ups
- After the merge, check that Dependabot closed PRs #94 and #95. If one stays open, Hermes closes it.
- After the merge, Hermes installs Python 3.14.11 in the shared development environment.
