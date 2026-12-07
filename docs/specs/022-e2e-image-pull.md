# Pull the pinned images before the e2e stack starts

**Spec file:** `docs/specs/022-e2e-image-pull.md`  
**Spec slug:** e2e-image-pull  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-07

## Problem statement
- Problem:
  - Every run of the `E2E` workflow on `main` fails before the first browser test:
    - run 47701415222 (commit `0275e74`)
    - run 47779803459 (commit `954b9c4`)
    - run 47792185290 (commit `448dbed`).
  - The log of each run:
    ```
    [e2e] start the dev profile on https://pm.localhost:59613
    [e2e] error: stack start failed with exit status 1
     Container pm-app-e2e-...-dex-1 Error response from daemon: No such image: ghcr.io/dexidp/dex:v2.46.1@sha256:65b72ca0f4b0bf6d4ada84ec21da8851782563404ac7b8f926923d27ceced9ab
    ```
  - `e2e/run_e2e.py` builds the application images, then starts the stack with `--pull never`. `migrate` and `dev-seed` also use `--pull never`.
  - The `dex` service of `deploy/compose/compose.yaml` is not built. It uses a pinned image by tag and digest. A new hosted runner has no copy of this image, so `--pull never` fails.
  - A developer host that has the Dex image in its local cache passes. The local run therefore hides the problem.
  - The failure upload and the cleanup steps of the workflow work.
- David's decision 2026-12-07: fix the E2E workflow failure (card t_386cf828).
- Goal:
  - `make e2e-dev` works on a host with no cached images.
  - The run keeps its rules: pinned images only, no unpinned pull, and the stack start stays `--pull never`.
- Affected area:
  - `e2e/run_e2e.py`: a new pull step
  - `tests/test_e2e_runner.py`
  - `README.md`, "Browser smoke test": one step in the list
  - `CHANGELOG.md` and `log/changelog-2026-12-07.md`.
- Expected outcome:
  - A manual start of the `E2E` workflow on a new runner passes the stack start.
  - A developer host with the images in its cache passes as before.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: the version rule. The run pulls only images that are pinned by digest. No pin changes |
| DEC-38 | C | docs/requirements/07-decision-register.md | Unchanged: the local smoke test and its isolation rules. The run gets one more step |
| DEC-39 | C | docs/requirements/07-decision-register.md | Unchanged: the `E2E` workflow on push to `main` and on manual start. This packet makes the workflow pass on a new runner |

DEC-39 (section 5.18 of the decision register, decided by David Tidey on 2026-12-06) added the `E2E` workflow. This packet makes that workflow pass on a new runner. It changes no product behaviour.

## Scope
In scope:
- A new step in `e2e/run_e2e.py`, "pull the pinned images". It runs after the image build and before the database start.
- The step reads the Compose model of the run and selects every service that the run does not build.
- The step refuses an image reference without a `@sha256:` digest, and an image of a repository that the run builds.
- Unit tests for the step, its order and the `--pull never` options of the later steps.
- One line in README "Browser smoke test".

Out of scope / non-goals:
- Any change to a pinned version or digest.
- Any new dependency.
- Any change to `.github/workflows/e2e.yml`. The fix is in the run script, so the workflow needs no change.
- Any change to the cleanup and to `make e2e-clean`.
- A `--pull never` option for the database start. Refer to "Follow-ups".
- A Docker layer cache (packet 016, "Decision log").
- The requirement documents, the architecture, the ADRs and earlier specs.

## Assumptions
- Docker Compose has the option `docker compose pull --ignore-buildable`. These versions have it:
  - Compose 5.8.0 on the developer host (`docker compose pull --help`)
  - Compose 5.1.3 on the hosted runner image `ubuntu-26.04` (runner image readme, image version 20261122.9.1). `ubuntu-latest` maps to this image.
  - The release notes from v2.39.2 to v5.8.1 do not name the option, so it is older than v2.39.2.
- `docker compose config --format json` gives the full model of the run, with a `build` key for each service that the run builds.
- An image pulled by `name:tag@sha256:<digest>` satisfies a later `up --pull never` with the same reference.

## Proposed behavior / API
### The run steps
- The steps of `make e2e-dev` are, in this order:
  1. the certificates and the env file
  2. the image build (`compose build` and the runner image build)
  3. the new pull step
  4. the database start
  5. the runtime role
  6. `migrate` and `dev-seed`
  7. the stack start
  8. Playwright
  9. the cleanup.
- The stack start, `migrate` and `dev-seed` keep `--pull never`.

### The pull step
- The run log shows `[e2e] pull the pinned images that the run does not build`.
- The step runs `docker compose ... --profile dev --profile migrate --profile operator config --format json`. These are the profiles of the image build and the cleanup. The model includes the `db` service of `e2e/compose.e2e.yaml`.
- `pulled_images(model)` returns a map from the service name to its image reference, for each service without a `build` key. Today the map is:
  - `db`: `postgres:17.12@sha256:97fb...` (from `PM_E2E_POSTGRES_IMAGE`, the value of `POSTGRES_IMAGE` in `api/tests/conftest.py`)
  - `dex`: `ghcr.io/dexidp/dex:v2.46.1@sha256:65b7...`.
- A new service without a `build` key gets into the map with no code change.
- `pulled_images` raises an error that names the service when:
  - the image reference does not fully match `<name>@sha256:<64 lower-case hexadecimal digits>`
  - the repository of the image is one that the run builds: `pm-app`, `pm-app-web-dev`, `pm-app-proxy-dev` or `pm-app-e2e-playwright`.
- The run log shows each service and its reference.
- The step then runs `docker compose ... <the three profiles> pull --ignore-buildable --quiet <service> ...`, with the services of the map only.
  - `--ignore-buildable` is a second guard: Compose skips a service that it can build.
  - The pull uses the reference exactly as the Compose files write it, tag and digest.
- The pull has its own time limit, `PULL_TIMEOUT` (900 seconds). The build limit is 1800 seconds. A pull of two images takes much less time than a build.

### Errors
- A failed `config` command raises `image list failed with exit status <n>`, with the last lines of the error output. The model output is never in the message, because the model holds the database passwords of the run.
- Output that is not a JSON model raises `image list: Compose printed no JSON model`.
- A model with a `services` value that is not a map raises `image list: the Compose model has no service map`. A service that is not a map raises `image list: service '<name>' is not a map`.
- A failed pull raises `image pull failed with exit status <n>`, with the last lines of the pull output. The pull output holds image names and registry messages only.
- A stalled `config` command raises `image list timed out after 600 s`. A stalled pull raises `image pull timed out after 900 s`. The message holds no command line.
- After each error of the step, the run stops before the database start. The run log shows `[e2e] error: <message>`, and the cleanup runs.

### The cleanup
- The cleanup does not change.
- The run does not remove the images that it pulls. They are pinned third-party base images, as the base images of the build. Other runs and other projects on the host can use them.
- `make e2e-clean` still removes every container, network, volume, image tag and temporary folder that a run built or created.

### Inputs / outputs
- Inputs: the Compose files and the env file of the run.
- Outputs: the pulled images in the local image store, and the log lines of the step.

## Acceptance criteria
- AC1: `run_steps` runs the pull step after the image build and before the database start, `migrate`, `dev-seed` and the stack start.
- AC2: The pull step derives its list from `docker compose config --format json` of the run, with the profiles of the build. For the current Compose files the list is exactly `db` with the PostgreSQL 17 test image and `dex` with the pinned Dex image. A new service without a `build` key is in the list with no code change.
- AC3: The pull step never pulls a service with a `build` key. It refuses an image of a repository that the run builds. The pull command has `--ignore-buildable` and names only the selected services.
- AC4: The pull step refuses an image reference without a full `@sha256:` digest of 64 lower-case hexadecimal digits. The error names the service. The step then pulls nothing.
- AC5: The run log names the step: `[e2e] pull the pinned images that the run does not build`. The pull uses `PULL_TIMEOUT`. A failure names the step (`image list` or `image pull`). The message never holds the Compose model, a password or a token.
- AC6: The stack start, `migrate` and `dev-seed` keep `--pull never`.
- AC7: The cleanup and `make e2e-clean` do not change. They never remove a pulled image. The image tags of a run do not include a pulled image.
- AC8: No pinned version or digest changes. No dependency is added. `.github/workflows/e2e.yml` does not change.
- AC9: `make e2e-dev` passes on the developer host. The PR draft records the result. After the PR opens, a manual start of the `E2E` workflow on the branch gives the proof on a new runner.
- AC10: README "Browser smoke test", the test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md` record the packet.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk:
  - The service names and image references come from the Compose files of the repository and the env file that the run writes.
  - The run passes them to Docker as separate arguments, with no shell.
- Secrets or credential handling:
  - The Compose model holds the database passwords of the run. The step reads it from standard output and never logs it. An error message holds only the exit status and the error output of Compose.
  - The pull uses no registry credentials. Both images are public.
- Data exposure or privacy impact: none.
- File system access impact: none. The step writes no file.
- Network or external service impact:
  - The step contacts Docker Hub (`postgres`) and the GitHub container registry (`ghcr.io/dexidp/dex`).
  - Before this packet, `up db` already pulled the PostgreSQL image when it was missing. The build already pulled the base images.
- Dependency or supply-chain impact:
  - The step pulls an image only by digest. A registry cannot give another image for the same digest.
  - A reference without a digest stops the run before any pull. An unpinned image therefore never gets onto the host through this step.
  - The images that the run builds are never pulled. A registry image with the name `pm-app` cannot replace a local build.
  - No version or digest changes. Dependabot keeps its coverage of the Compose file and the Dockerfiles.
- Security notes for reviewers/testers:
  - Make sure that no message of the step prints the Compose model.
  - Make sure that the stack start, `migrate` and `dev-seed` keep `--pull never`.

## Edge cases
- The images are already in the local cache: the pull downloads no layer.
- The host has no network access to a registry: the pull step possibly fails, also with cached images. The error names the step. Before this packet, a host with cached images passed without the network. A developer host that is offline needs the network once for the build anyway.
- No service without a `build` key: the step pulls nothing and logs this. A `compose pull` with no service names pulls every service, so the step does not run it.
- A Compose model without `services`: the step pulls nothing.

## Image inventory
The images that the run uses and does not build, and how they get onto a new runner:

| Image | Source | Pinned by digest | Before this packet | After this packet |
|---|---|---|---|---|
| `ghcr.io/dexidp/dex:v2.46.1@sha256:65b7...` | `deploy/compose/compose.yaml` (`dex`) | yes | not pulled. The stack start fails | the pull step |
| `postgres:17.12@sha256:97fb...` | `api/tests/conftest.py`, through `PM_E2E_POSTGRES_IMAGE` (`db`) | yes | `up db` pulls it when it is missing (the default policy) | the pull step. `up db` then finds it |
| `node:22.23.5-trixie-slim@sha256:f096...` | `Dockerfile` (`web-deps`), `e2e/Dockerfile` | yes | BuildKit pulls it during the build | unchanged |
| `nginxinc/nginx-unprivileged:1.31.7-alpine@sha256:b504...` | `Dockerfile` (`proxy-base`) | yes | BuildKit pulls it during the build | unchanged |
| `python:3.14.10-slim-trixie@sha256:f57c...` | `Dockerfile` (`app-build`, `app`) | yes | BuildKit pulls it during the build | unchanged |
| `ghcr.io/astral-sh/uv:0.13.9@sha256:d3b6...` | `Dockerfile` (`COPY --from`) | yes | BuildKit pulls it during the build | unchanged |
| `docker/dockerfile:1.29.0@sha256:572c...` | the `syntax` line of `Dockerfile` and `e2e/Dockerfile` | yes | BuildKit pulls it during the build | unchanged |

Every image is pinned by digest. Only the Dex image had no path onto a new runner.

## Test guidance
- AC1 -> `tests/test_e2e_runner.py::test_pull_runs_before_the_stack`
- AC2 -> `tests/test_e2e_runner.py`: `test_pulled_images_of_the_e2e_model`, `test_pulled_images_selects_every_service_without_build`
- AC3 -> `tests/test_e2e_runner.py`: `test_pull_command`, `test_adversarial_built_repository_refused`
- AC4 -> `tests/test_e2e_runner.py`: `test_adversarial_reference_without_digest_refused`, `test_pull_refuses_before_any_pull`, `test_refused_reference_stops_the_run`
- AC5 -> `tests/test_e2e_runner.py`: `test_pull_command`, `test_adversarial_image_list_error_hides_the_model`, `test_adversarial_image_list_without_json`, `test_failed_pull_step_stops_the_run`
- AC6 -> `tests/test_e2e_runner.py::test_later_steps_keep_pull_never`
- AC7 -> `tests/test_e2e_runner.py::test_pulled_images_are_not_run_tags`, and the existing cleanup tests
- AC8 -> `git diff --stat main`
- AC9 -> the `make e2e-dev` run in the PR draft, and the manual `E2E` run after the PR opens
- AC10 -> review of the documents, and `.github/scripts/validate_pr.py` on the PR draft

Test plan: `docs/test-plans/022-e2e-image-pull.md`

## Follow-ups
- After the PR opens, Hermes starts the `E2E` workflow on the branch by manual start. The run is the proof on a new runner.
- Possibly, `--pull never` for the database start too. Then only the pull step pulls an image that the run does not build. This packet keeps the database start as it is, because it already works on a new runner.
- Possibly, the requester records David's decision 2026-12-07 in the decision register. The requester assigns the decision number.

## Decision log
- 2026-12-07: David's decision 2026-12-07: fix the E2E workflow failure (card t_386cf828).
- 2026-12-07: one Compose pull command with the service names, not `docker pull` for each image. Compose pulls the reference exactly as the Compose file writes it, and `--ignore-buildable` is a second guard against a pull of a built image.
- 2026-12-07: the list comes from `config --format json`, not `config --images`. `--images` gives no service name and no `build` key. The error for a missing digest must name the service, and the selection must use the `build` key.
- 2026-12-07: the step runs after the build. The build already needs the network for the base images, so a network failure shows up there first. The env file exists before the build, so the Compose model is complete.
- 2026-12-07: no change to the cleanup. A pulled image is a pinned third-party image. Other runs at the same time can use it, and a removal of a shared image can break them.
- 2026-12-07: no change to `e2e.yml`. The failure is in the run script, and a developer host with no cached images fails the same way.
- 2026-12-07 (Codex round 2): a stall of the pull step names the step.
  - Round 1 let `subprocess.TimeoutExpired` reach the run log. Its text shows the command line and not the step, so AC5 was not met.
  - `execute_pull_step` turns a timeout of `config` or `pull` into an `E2EError` that names the step. The other steps do not change.
  - Tests run the real `smoke_test` with a fake Docker host for a failed and a stalled pull and `config`.
- 2026-12-07 (Codex round 2): DEC-39 is in the decision register since PR #47 (merge `954b9c4`). The spec cites it as recorded. The spec proposes no number for the decision of 2026-12-07.
- 2026-12-07 (Codex round 1): the tests hold no copy of a pinned version or digest.
  - `test_pulled_images_of_the_e2e_model` reads the Dex reference from `deploy/compose/compose.yaml`. It checks that the reference has a full `@sha256:` digest.
  - The unit tests use synthetic `v0.0.0` references with a zero digest.
  - Round 1 compared the model with a copy of the Dex pin. Every Dependabot update of the Dex image then failed a required test.
