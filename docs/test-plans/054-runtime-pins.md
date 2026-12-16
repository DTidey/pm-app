# Test Plan: runtime-pins

Path: `docs/test-plans/054-runtime-pins.md`

## What changed
- `Dockerfile`: the `app-build` and `app` stages use `python:3.14.11-slim-trixie`. The `web-deps` stage uses `node:22.24.0-trixie-slim`. Both have the digests of Dependabot PRs #94 and #95.
- `.python-version` is `3.14.11`. `web/.nvmrc` is `22.24.0`.
- `README.md` and `CLAUDE.md` name Python 3.14.11.
- `tests/test_dockerfile.py`:
  - `version_problems()` checks every `python` and `node` tag, so a drift in one stage is a problem.
  - It takes the pins as optional arguments, so a test can give the old pin values.
  - The adversarial drift test derives every drift tag from the pin files, not from a literal tag. It changes the `FROM` line of one named stage, or of every stage.
  - Every adversarial case checks that its change differs from the original input, so a no-op change cannot pass.
  - The new test `test_adversarial_pin_file_drift_detected` checks the states of PRs #94 and #95.
- `CHANGELOG.md` and `log/changelog-2026-12-16.md`.

## Acceptance tests (06)
- No acceptance test in 06 applies. This packet changes version pins only. The application behaviour does not change.

## Acceptance criteria coverage
- AC1:
  - `tests/test_dockerfile.py::test_external_images_pinned`: every image has a version tag and a digest.
  - `tests/test_dockerfile.py::test_versions_agree_with_pins`: the tags name 3.14.11 and 22.24.0.
  - `tests/test_e2e_runner.py::test_runner_base_image`: `e2e/Dockerfile` keeps a pinned Node 22 base image.
  - Review: the tags and digests in the diff equal Dependabot PRs #94 and #95. The `node` line equals the line in `e2e/Dockerfile`.
- AC2:
  - `tests/test_dockerfile.py::test_versions_agree_with_pins`: `.python-version` and `web/.nvmrc` agree with the `Dockerfile`.
  - `tests/test_repo_config.py::test_pyproject_tooling`: `requires-python` is still `>=3.14,<3.15`. `.python-version` is an exact 3.14 release.
  - `tests/test_web_config.py`: `engines.node` is still `^22.22.2`. `web/.nvmrc` is a Node 22 release. The CI Node satisfies every locked package.
  - Review: `README.md` and `CLAUDE.md` name 3.14.11.
- AC3:
  - `tests/test_dockerfile.py::test_adversarial_version_drift_detected`, 7 cases. Each changes a copy of the `Dockerfile` text. The drift tag derives from the pin. Each case checks that the text changed:
    - `python-two-patches-older`: both Python stages name the pin minus two patches, now 3.14.9.
    - `python-older-patch`: both Python stages name the pin minus one patch, now 3.14.10.
    - `python-newer-patch`: both Python stages name the pin plus one patch, now 3.14.12.
    - `python-app-build-only`: only the `app-build` stage names the pin plus one patch. The case checks that exactly this `FROM` line changed.
    - `python-app-only`: only the `app` stage names the pin minus one patch. The case checks that exactly this `FROM` line changed.
    - `node-older`: the `web-deps` stage names an older Node release, now 22.23.0. At patch 0, the helper takes the previous minor release.
    - `node-next-major`: the `web-deps` stage names the next even Node major, now 24.0.0.
  - `tests/test_dockerfile.py::test_adversarial_pin_file_drift_detected`, 3 cases. Each gives a pin value to `version_problems()` and expects exactly one problem:
    - `pr-94`: the pin is Python 3.14.10.
    - `pr-95`: the pin is Node 22.23.5.
    - `python-minor-only`: the pin is `3.14` without a patch number.
    - Each case checks that its pin value differs from the current pin file.
  - Manual check: with `web/.nvmrc` set back to 22.23.5, `test_versions_agree_with_pins` fails. We then restored the file.
  - Mutation check: we changed `version_problems()` to skip the `app` stage. Only `python-app-only` failed. We then restored the file, and `git diff` showed no leftover.
- AC4:
  - Manual check: `docker build --tag pm-app:p054-check .` succeeds. We then removed the tag with `docker image rm pm-app:p054-check`.
  - CI: the `test` job runs `docker build --tag pm-app:ci .`.

## Edge cases
- From spec:
  - The state of PR #94: `pr-94` and `python-older-patch`.
  - The state of PR #95: `pr-95` and `node-older`.
  - One Python stage changes: `python-app-build-only` and `python-app-only`.
- Additional adversarial cases:
  - `python-app-build-only`: before this packet the helper stopped with an assertion error for two Python tags. Now it reports a problem.
  - `python-newer-patch`: a tag newer than the pin is detected, not only an older tag.
  - `python-minor-only`: a pin file without a patch number does not match a full tag.
  - `python-two-patches-older`: a tag two patch releases older is detected, not only the previous release.

## Notes
- Flaky risks: none. The tests read the repository files only.
- Determinism considerations: the tests change an in-memory copy of the text. They do not write files.
- The shared `.venv` runs Python 3.14.10. We ran every uv command with `UV_NO_SYNC=1`. uv then prints the warning "Using incompatible environment" and uses 3.14.10. This warning is expected. The checks do not depend on the Python patch version.
- The local uv is 0.13.9. It cannot download Python 3.14.11. uv 0.13.15 is the first release that can. CI gets the latest uv through `astral-sh/setup-uv`.
- `make security` runs `uv export`, which needs a Python 3.14.11 interpreter. The local uv cannot download one. We therefore set `UV_PYTHON=3.14.10` for two targets. We ran these exact commands:
  - `UV_NO_SYNC=1 UV_PYTHON=3.14.10 make security`
  - `UV_NO_SYNC=1 UV_PYTHON=3.14.10 make e2e-dev`
- The other targets ran with `UV_NO_SYNC=1` only.
- The e2e runner image does not change. The e2e stack builds its images from the root `Dockerfile`, so it changes. We ran `make e2e-dev` once, with the command above: 46 passed. The harness removed everything of the run.
