# Python 3.14.11 and Node 22.24.0 runtime pins

**Spec file:** `docs/specs/054-runtime-pins.md`  
**Spec slug:** runtime-pins  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-16

## Problem statement
- Problem: two Dependabot image updates fail CI, because each changes the `Dockerfile` only. The version pin files keep the old values.
  - Dependabot PR #94 moves the `python` image of the `app-build` and `app` stages from `3.14.10-slim-trixie` to `3.14.11-slim-trixie`. `.python-version` still names 3.14.10. The image has no Python 3.14.10, and the build sets `UV_PYTHON_DOWNLOADS=0`. The Docker build therefore stops with "No interpreter found for Python 3.14.10".
  - Dependabot PR #95 moves the `node` image of the `web-deps` stage from `22.23.5-trixie-slim` to `22.24.0-trixie-slim`. `web/.nvmrc` still names 22.23.5. `tests/test_dockerfile.py::test_versions_agree_with_pins` fails.
- Dependabot does not update `.python-version` or `.nvmrc` files.
- `e2e/Dockerfile` already uses `node:22.24.0-trixie-slim` with the same digest as PR #95 (Dependabot PR #96, merged). Packet 016 AC8 permits this difference for a time.
- Goal: take both image updates together with the pin files, so that the pins agree again and CI passes.
- Affected area:
  - `Dockerfile`, `.python-version` and `web/.nvmrc`
  - `README.md` and `CLAUDE.md`, which name the Python patch version
  - `tests/test_dockerfile.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-16.md`.
- Expected outcome:
  - The `Dockerfile`, `.python-version` and `web/.nvmrc` name Python 3.14.11 and Node 22.24.0.
  - `docker build .` succeeds.
  - Dependabot PRs #94 and #95 close themselves after the merge, because `main` then has their changes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: a Python 3.14 patch update and a Node 22 minor update. Every image stays pinned by version tag and digest |
| Python 3.14 ("Maintainer and stack" row, DEC-11) | P | docs/requirements/07-decision-register.md | Moves to the patch release 3.14.11 on the same line. The marker stays P. This packet does not change it |
| Versions of the other components ("Maintainer and stack" row, DEC-11) | P | docs/requirements/07-decision-register.md | Moves the frontend image to Node 22.24.0, a minor update. The marker stays P. This packet does not change it |

No acceptance test in 06 applies. This packet changes no confirmed (C) requirement. A patch or minor update within a line is not a new version line, so DEC-11 needs no new decision. Packet 006 permits Node 22 minor updates.

## Where the Python and Node patch versions occur
- Python 3.14.10 before this packet:
  - `Dockerfile`, stages `app-build` and `app`. Changes.
  - `.python-version`. The CI and E2E workflows install Python from it through uv. Changes.
  - `README.md` ("It installs Python 3.14.10") and `CLAUDE.md` ("`.python-version` pins 3.14.10"). Change, so that they stay correct.
  - `tests/test_dockerfile.py::test_adversarial_version_drift_detected` names the tag as a literal. Changes to read `.python-version`.
  - `docs/reviews/adr-0008-spike.md`, `docs/reviews/check-before-send-spike.md` and a comment in `api/tests/test_live_protocol.py`. These record the Python of a past run. They do not change.
- Node 22.23.5 before this packet:
  - `Dockerfile`, stage `web-deps`. Changes.
  - `web/.nvmrc`. The CI workflow reads it through `actions/setup-node`. Changes.
- Ranges that do not change:
  - `requires-python = ">=3.14,<3.15"` in `pyproject.toml`.
  - `engines.node` `^22.22.2` in `web/package.json` and its lock file. `^22.22.0` in `e2e/package.json`.
- `e2e/Dockerfile` already names Node 22.24.0. It does not change.
- `deploy/compose/compose.yaml` names no Python or Node image.

## Scope
In scope:
- The three image lines in the `Dockerfile`, copied exactly from Dependabot PRs #94 and #95.
- `.python-version`, `web/.nvmrc`, `README.md` and `CLAUDE.md`.
- `tests/test_dockerfile.py`: the drift check and its adversarial cases.
- `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Any other dependency, lock file or application code change.
- The version ranges `requires-python` and `engines.node`.
- A test that the `e2e/Dockerfile` Node tag equals `web/.nvmrc`. Refer to the decision log.
- Docs history in other specs and in `docs/reviews/`.
- The shared development environment. Hermes installs Python 3.14.11 there after the merge.

## Assumptions
- The new digests are the digests of PRs #94 and #95. The `node` digest equals the digest in `e2e/Dockerfile`.
- The CI and E2E workflows use `astral-sh/setup-uv` without a uv version, so they get the latest uv.
- uv 0.13.15 is the first release that can download Python 3.14.11. The latest release is 0.13.16.
- The `app-build` stage uses uv 0.13.9 with `UV_PYTHON_DOWNLOADS=0`. It uses the Python of the base image, so its uv version needs no download list.

## Proposed behavior / API
### Public interface
- The application does not change. The application image runs Python 3.14.11. The web build runs Node 22.24.0.
- `version_problems()` in `tests/test_dockerfile.py` takes the Python and Node pins as optional arguments. By default it reads `.python-version` and `web/.nvmrc`.
- `version_problems()` reports a problem when the Python stages name different tags. Before, the helper stopped with an assertion error.

### Inputs / outputs
- Inputs: none new.
- Outputs: none new.
- Error handling: a drift between an image tag and its pin file fails `test_versions_agree_with_pins`.

## Acceptance criteria
- AC1: The `app-build` and `app` stages of the `Dockerfile` use `python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e`. The `web-deps` stage uses `node:22.24.0-trixie-slim@sha256:8aab0e10f343ab58893adc2250a47ec2bd1d3bf0d255e2d971a3045abbaea4e1`, the image of `e2e/Dockerfile`.
- AC2: `.python-version` is `3.14.11`. `web/.nvmrc` is `22.24.0`. `README.md` and `CLAUDE.md` name Python 3.14.11. `requires-python` and every `engines.node` range do not change.
- AC3: `test_versions_agree_with_pins` passes. The drift check fails for the state of PR #94 and for the state of PR #95. It also fails when only the `app-build` stage or only the `app` stage changes, and when a tag moves to an older patch release.
- AC4: `docker build .` succeeds. This is the step of the `test` job in CI that failed for PR #94.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. The packet adds no code path.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact:
  - The images stay pinned by version tag and digest (DEC-11). `test_external_images_pinned` checks it.
  - Python 3.14.11 is a patch release on the pinned 3.14 line.
  - Node 22.24.0 is a minor release on the pinned 22 line. Packet 006 permits Node 22 minor updates.
  - These releases carry the security fixes of their line.
  - The `node` digest equals the digest that `e2e/Dockerfile` already uses.
- Security notes for reviewers/testers:
  - Compare the tags and digests with Dependabot PRs #94 and #95.

## Edge cases
- The state of PR #94: the `Dockerfile` names 3.14.11, and `.python-version` names 3.14.10.
- The state of PR #95: the `Dockerfile` names 22.24.0, and `web/.nvmrc` names 22.23.5.
- Only the `app` stage moves to a new Python, and `app-build` keeps the old one.
- Only the `app-build` stage moves to a new Python, and `app` keeps the old one.
- A local uv before 0.13.15 cannot install Python 3.14.11. Contributors upgrade uv. The shared development environment stays on 3.14.10 until Hermes updates it.

## Test guidance
- AC1 -> `tests/test_dockerfile.py::test_external_images_pinned`, `test_versions_agree_with_pins`, and the review of the diff against PRs #94 and #95
- AC2 -> `tests/test_dockerfile.py::test_versions_agree_with_pins`, `tests/test_repo_config.py::test_pyproject_tooling`, `tests/test_web_config.py`
- AC3 -> `tests/test_dockerfile.py::test_adversarial_version_drift_detected`, `test_adversarial_pin_file_drift_detected`
- AC4 -> `docker build --tag pm-app:p054-check .` (manual), and the `test` job in CI

## Follow-ups
- After the merge, Dependabot PRs #94 and #95 close themselves. If one stays open, Hermes closes it.
- After the merge, Hermes installs Python 3.14.11 in the shared development environment. This needs uv 0.13.15 or later. The local uv is 0.13.9.

## Decision log
- 2026-12-16: one packet takes both image updates. Each Dependabot PR alone fails CI, and Dependabot cannot change the pin files.
- 2026-12-16: no test requires the `e2e/Dockerfile` Node tag to equal `web/.nvmrc`. Packet 016 AC8 lets Dependabot update the two Dockerfiles in separate PRs. Such a test fails every future Dependabot PR for `e2e/Dockerfile`.
- 2026-12-16: `README.md` and `CLAUDE.md` change, because they state the pinned Python patch version. The spike records in `docs/reviews/` keep 3.14.10, because they record a past run.
