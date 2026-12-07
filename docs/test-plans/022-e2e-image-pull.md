# Test Plan: e2e-image-pull

Path: `docs/test-plans/022-e2e-image-pull.md`

Spec: `docs/specs/022-e2e-image-pull.md`

## What changed
- `e2e/run_e2e.py`: the new step `pull_images`. It runs after the image build and before the database start.
  - `compose_model` reads `docker compose config --format json` of the run. No message shows the model.
  - `pulled_images` selects each service without a `build` key. It refuses a reference without a `@sha256:` digest and an image of a repository that the run builds.
  - The step runs one `docker compose ... pull --ignore-buildable --quiet <services>`, with the time limit `PULL_TIMEOUT` (900 seconds).
- README "Browser smoke test", step 2.
- No change to the cleanup, to `make e2e-clean`, to `.github/` or to a pinned version.

## How the tests run
- `make test` runs `tests/test_e2e_runner.py`. The new tests call the functions of the run script with a fake `execute`. They need no Docker and no network.
- One test (`test_pulled_images_of_the_e2e_model`) runs `docker compose config` on the real Compose files. It needs the Compose CLI only, as the other model tests of the file do.
- Codex round 1: no test holds a copy of a pinned version or digest.
  - `test_pulled_images_of_the_e2e_model` reads the Dex reference from `deploy/compose/compose.yaml` with `yaml.safe_load`. The PostgreSQL reference comes from `api/tests/conftest.py`.
  - The test checks that both references have a full `@sha256:` digest.
  - The other tests use synthetic references, for example `ghcr.io/dexidp/dex:v0.0.0@sha256:` with 64 zeros.
  - A local proof changed the Dex tag and digest in `compose.yaml` to other values. The pull tests passed. The script then restored the file.
- A local `make e2e-dev` run proves the step on the developer host. The PR draft records the result.
- The proof on a new runner is a manual start of the `E2E` workflow on the branch, after the PR opens. Hermes starts it.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `tests/test_e2e_runner.py::test_pull_runs_before_the_stack` |
| AC2 | `tests/test_e2e_runner.py`: `test_pulled_images_of_the_e2e_model`, `test_pulled_images_selects_every_service_without_build` |
| AC3 | `tests/test_e2e_runner.py`: `test_pull_command`, `test_adversarial_built_repository_refused` (4 cases), `test_repository_name` |
| AC4 | `tests/test_e2e_runner.py`: `test_adversarial_reference_without_digest_refused` (9 cases), `test_pull_refuses_before_any_pull`, `test_refused_reference_stops_the_run` |
| AC5 | `tests/test_e2e_runner.py`: `test_pull_command`, `test_pull_skips_an_empty_list`, `test_adversarial_image_list_error_hides_the_model`, `test_adversarial_image_list_without_json` (7 cases), `test_failed_pull_step_stops_the_run` (4 cases) |
| AC6 | `tests/test_e2e_runner.py::test_later_steps_keep_pull_never` |
| AC7 | `tests/test_e2e_runner.py::test_pulled_images_are_not_run_tags`. The existing cleanup tests of the file pass with no change |
| AC8 | `git diff --stat main`: no change under `.github/`, in `deploy/`, in the Dockerfiles, in `pyproject.toml`, `uv.lock` or a `package.json` |
| AC9 | The local `make e2e-dev` run in the PR draft. The manual `E2E` run after the PR opens |
| AC10 | Review of the documents. `.github/scripts/validate_pr.py` on the PR draft |

## Acceptance tests of 06
- This packet changes no product behaviour. It closes no acceptance test of `docs/requirements/06-delivery-and-acceptance.md`.

## Adversarial cases
Beyond the spec edge cases:
1. A reference without a full digest is refused, and the error names the service (`test_adversarial_reference_without_digest_refused`):
   - a tag only, `latest`, no tag
   - a digest with 63 digits, with upper-case digits, or with `sha512`
   - a trailing new line after a valid digest. The check uses a full match.
   - a digest with no image name, and an empty reference.
2. A service without a `build` key and with the image of a built repository is refused, also with a valid digest. A registry image with the name `pm-app` can therefore not replace a local build (`test_adversarial_built_repository_refused`, one case for each of the four repositories).
3. A failed `config` command whose output holds a password: the error shows the exit status and the error output only. The password and the model are not in the message (`test_adversarial_image_list_error_hides_the_model`).
4. `config` output that is not a JSON model stops the step with `image list: ...`. No message shows the output (`test_adversarial_image_list_without_json`). The cases:
   - empty text, and an env line with a password
   - a list, a string and `null`
   - a model whose `services` value is a list
   - a model with a service that is not a map (Codex round 2).
5. A model with no service to pull runs no `compose pull`. A `compose pull` with no service names pulls every service, built ones included (`test_pull_skips_an_empty_list`).
6. A refused reference stops the step before the pull command runs (`test_pull_refuses_before_any_pull`).
7. Codex round 2. The real `smoke_test` runs with a fake Docker host (`test_failed_pull_step_stops_the_run`). The cases:
   - the pull exits with status 1
   - the pull raises `subprocess.TimeoutExpired`
   - `config` exits with status 1
   - `config` raises `subprocess.TimeoutExpired`.
   For each case, the test checks these results:
   - the status is 1, and no later step starts: database, runtime role, `migrate`, `dev-seed`, stack or Playwright
   - the run log shows `[e2e] error:` with the step name, and `FAILED`
   - the run log holds no password, no `Command '` text and no `--env-file` argument
   - the cleanup runs once, with `failed=True`.
8. Codex round 2. A refused reference stops the real `smoke_test` before the database start, and the cleanup runs (`test_refused_reference_stops_the_run`).
