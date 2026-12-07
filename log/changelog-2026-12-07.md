# Packet 020: accept setup-uv patch tags in the workflow tests

## Why a line check and not a major tag
- setup-uv publishes only full version tags. It has no `v10` major tag (`log/changelog-2026-12-02.md`). The workflows must therefore pin `vX.Y.Z`.
- Before this packet, two tests pinned `v10.4.1`. Dependabot PR #46 (`v10.4.2`) failed them. Every later setup-uv update fails the same way.
- David's decision 2026-12-07 (packet 020): the tests accept any full tag on the 10 line. A v11 tag still fails, as the other version-line guards do (DEC-11).

## Why one helper module
- `tests/workflow_support.py` holds the rule once. `test_repo_config.py` and `test_e2e_workflow.py` import it. Two copies of a regular expression can drift.
- `tests/container_support.py` already uses this pattern. The default pytest import mode `prepend` puts `tests/` on `sys.path`, because `tests/conftest.py` is there. A plain import therefore works.

## Why mask, not split the list
- `mask_setup_uv` replaces the setup-uv value with a placeholder. The test then compares the whole list.
- This keeps the order check and the exact values of the other actions and steps in one assertion.
- A v11 tag is not masked. The assertion diff then shows the real tag.

## Why the placeholder is an object (review round 2)
- Round 1 used the string `astral-sh/setup-uv@<v10 line>`. `mask_setup_uv` left this string unchanged, so a workflow with this literal in both files passed every test.
- `SETUP_UV` is now an object with identity equality. `yaml.safe_load` returns only plain values, so no workflow value can be equal to it.
- A related gap: `test_e2e_workflow_steps` builds one list from `uses` values and step names. A step with the name `astral-sh/setup-uv@v10.4.1` and no `uses` key passed it. `test_e2e_workflow_actions_match_ci` caught that case, but the step test now also checks the `uses` values alone.
- The mismatch test derives its new tag from the loaded tag. A fixed tag such as `v10.99.0` changes nothing when the workflows already use it.

## Why `[0-9]` and `fullmatch`
- `\d` matches every Unicode digit, for example the Arabic-Indic zero. `[0-9]` matches ASCII digits only.
- `fullmatch` rejects a trailing new line. `re.match` with `$` accepts one.

## Why no second match test
- `test_e2e_workflow_actions_match_ci` already compares the setup-uv version of `e2e.yml` with `ci.yml`.
- The packet moves this comparison into `action_problems`. An adversarial test feeds it a changed copy of each file. No test reads a changed file from disk.

## Proof on throwaway copies
- The script copied `tests/`, `api/tests/`, `.github/workflows/` and `pyproject.toml` to `/dev/shm/p020/proof/<scenario>` and changed the tags there.
- `api/tests/` is needed because `tests/conftest.py` loads `api/tests/docker_gate.py`.
- The script deleted the copies. The branch keeps `v10.4.1` in both workflows.

# Packet 022: pull the pinned images before the e2e stack starts

## The failure
- Every `E2E` run on `main` failed at the stack start: runs 47701415222, 47779803459 and 47792185290.
- `run_e2e.py` starts the stack with `--pull never`. The `dex` service is not built, and a new runner has no copy of its image. The developer host had the image in its cache, so the local run passed.
- David's decision 2026-12-07: fix the E2E workflow failure (card t_386cf828).

## Why a pull step and not a different pull policy
- `--pull missing` on the stack start also fixes the failure. But then the stack start can pull any image, and the run has no place to refuse a reference without a digest.
- A separate step checks every reference first and then pulls. The stack start, `migrate` and `dev-seed` keep `--pull never`, as packet 015 set them.

## Why the list comes from the Compose model
- `config --format json` gives the service name and the `build` key. `config --images` gives only the references. The error for a missing digest names the service, and the selection uses the `build` key.
- A new service without a `build` key gets into the list with no code change.
- The model holds the database passwords of the run. `compose_model` never puts the model into a message. A failed `config` shows the error output only.

## Why one `compose pull` with `--ignore-buildable`
- Compose pulls the reference exactly as the Compose file writes it, tag and digest.
- `--ignore-buildable` is a second guard. Compose skips a service that it can build, also when a later change passes one by mistake.
- The command names the selected services. Without names, `compose pull` pulls every service of the profiles.
- Compose 5.8.0 on this host and Compose 5.1.3 on the runner image `ubuntu-26.04` have the option. The release notes from v2.39.2 to v5.8.1 do not name it, so it is older.

## Why after the build
- The build already needs the network for the base images. A network problem shows up there first.
- The env file exists before the build, so the Compose model is complete.

## Why the cleanup does not change
- A pulled image is a pinned third-party image, as the base images of the build. Another run at the same time can use it. A removal of a shared image can break that run.
- The image tags of a run are `pm-app*:e2e-<id>` only. A test shows that no pulled reference is one of them, and that `make e2e-clean` selects none.

## Images that the run does not build
- Dex: no path onto a new runner before this packet. Now the pull step.
- PostgreSQL 17 (`PM_E2E_POSTGRES_IMAGE`): `up db` pulled it with the default policy. Now the pull step pulls it first.
- The base images of both Dockerfiles, the uv image and the Dockerfile frontend: BuildKit pulls them during the build. All are pinned by digest. No change.

## Codex round 1: no copy of a pin in the tests
- Round 1 of `test_pulled_images_of_the_e2e_model` compared the model with a literal copy of the Dex version and digest. Dependabot updates `deploy/compose/compose.yaml`, so each Dex update failed the required `test` job.
- The test now reads the Dex reference from `compose.yaml` and checks its digest. The unit tests use synthetic `v0.0.0` references.
- A search of the new test code found no other copy of a pin. The PostgreSQL reference already came from `api/tests/conftest.py`.
- Pins on `main` that stay on purpose: `api/tests/conftest.py` (the one source of the PostgreSQL test image), and three adversarial cases in `tests/test_dockerfile.py`.
- Proof: with another Dex tag and digest in a changed `compose.yaml`, the pull tests passed. The file was then restored.

## Codex round 2: the failure paths of the pull step
- Round 1 tested the pull command with a fake that always succeeded. No test reached a failed or a stalled pull.
- A stalled command raised `subprocess.TimeoutExpired` up to the run log. Its text shows the command line, not the step. AC5 requires the step name.
- Fix: `execute_pull_step` wraps `execute` for `config` and `pull`. A timeout becomes `<step> timed out after <n> s`. The other steps keep their behaviour.
- Tests run the real `smoke_test` and `run_steps` with a fake Docker host. A failed or stalled step stops the run before the database start, and the cleanup runs.
- A walk through the failure modes of the spec found one more gap: a service that is not a map. A new case covers it.
- DEC-39 is in the decision register since PR #47 (merge `954b9c4`). The spec now cites it as recorded. The follow-up for the decision of 2026-12-07 names no number. The requester assigns it.
