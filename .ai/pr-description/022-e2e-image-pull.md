## Summary
- Implements David's decision 2026-12-07: fix the E2E workflow failure (card t_386cf828).
- Every `E2E` run on `main` failed at the stack start (runs 47701415222, 47779803459 and 47792185290). The Dex image is not built, and the stack start uses `--pull never`. A new runner has no copy of the image.
- `make e2e-dev` now has a step "pull the pinned images that the run does not build". It runs after the image build and before the database start.
  - It reads `docker compose config --format json` of the run and selects each service without a `build` key. Today these are `db` (PostgreSQL 17) and `dex`.
  - It refuses a reference without a full `@sha256:` digest, and an image of a repository that the run builds. The error names the service.
  - It runs one `docker compose ... pull --ignore-buildable --quiet db dex`, with a time limit of 900 seconds.
  - No message shows the Compose model, because the model holds the database passwords of the run.
- The stack start, `migrate` and `dev-seed` keep `--pull never`. The cleanup and `make e2e-clean` do not change. The run does not remove the pulled third-party images.
- No pinned version or digest changes. No dependency is added. `.github/workflows/e2e.yml` does not change.
- Codex round 1: the tests hold no copy of a pinned version or digest.
  - `test_pulled_images_of_the_e2e_model` reads the Dex reference from `deploy/compose/compose.yaml` and checks its full `@sha256:` digest. A Dependabot Dex update therefore passes the test.
  - The unit tests use synthetic `v0.0.0` references with a zero digest.
- Codex round 2: the failure paths of the pull step.
  - A stalled `config` or pull now raises `image list timed out after 600 s` or `image pull timed out after 900 s`. Before, the run log showed the raw `TimeoutExpired` text with the command line.
  - Tests run the real `smoke_test` with a fake Docker host. A failed or stalled step stops the run before the database start. The log names the step and holds no password. The cleanup runs.
  - The spec cites DEC-39 as recorded (PR #47). It proposes no number for the decision of 2026-12-07.

## Spec
- Spec: `docs/specs/022-e2e-image-pull.md`
- Test plan: `docs/test-plans/022-e2e-image-pull.md`
- PR draft path: `.ai/pr-description/022-e2e-image-pull.md`
- Requirements covered:
  - DEC-11 (C, part: the version rule. The run pulls only images pinned by digest)
  - DEC-38 (C, unchanged: the local smoke test and its isolation rules)
  - DEC-39 (C, unchanged: the `E2E` workflow. This packet makes it pass on a new runner).

## Acceptance Criteria
- [x] AC1: The pull step runs after the image build and before the database start, `migrate`, `dev-seed` and the stack start.
- [x] AC2: The list comes from `docker compose config --format json` of the run. For the current files it is exactly `db` and `dex`. A new service without `build` is in the list with no code change.
- [x] AC3: A service with a `build` key is never pulled. An image of a built repository is refused. The pull has `--ignore-buildable` and names only the selected services.
- [x] AC4: A reference without a full `@sha256:` digest is refused. The error names the service, and nothing is pulled.
- [x] AC5: The run log names the step. The pull uses `PULL_TIMEOUT`. A failure names the step (`image list` or `image pull`) and never shows the model, a password or a token.
- [x] AC6: The stack start, `migrate` and `dev-seed` keep `--pull never`.
- [x] AC7: The cleanup and `make e2e-clean` do not change and never remove a pulled image.
- [x] AC8: No pinned version or digest changes. No dependency. `.github/workflows/e2e.yml` does not change.
- [x] AC9: `make e2e-dev` passed on the developer host. Refer to "Validation". The manual `E2E` run on the branch follows after the PR opens.
- [x] AC10: README, the test plan, this PR draft, `CHANGELOG.md` and `log/changelog-2026-12-07.md`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The run now pulls two public images by digest before the stack starts. Before this packet, `up db` already pulled the PostgreSQL image when it was missing.
  - The step refuses a reference without a digest before any pull. An unpinned image never gets onto the host through this step.
  - The images that the run builds are never pulled. A registry image with a built name cannot replace a local build.
  - The Compose model holds the run's database passwords. The step never logs it. The CI log is public, so a test feeds a failed `config` with a password in its output and checks the message.
  - No registry credentials. No change to the workflow, its permissions or its triggers.

## Validation
- Local `make e2e-dev` (`PM_E2E_HTTPS_PORT=28422`): PASSED. Codex round 2 changed the run script, so the run ran again on the new code and PASSED.
  - The log shows `[e2e] pull the pinned images that the run does not build`, then `db: postgres:17.12@sha256:97fb...` and `dex: ghcr.io/dexidp/dex:v2.46.1@sha256:65b7...`.
  - Playwright: 10 passed.
  - Cleanup: no container, network, volume, image tag or folder of the run remains.
  - This host has both images in its cache, so the run proves the step and the order, not a cold pull. The cached images stayed on the host.
- Cold runner proof: after the PR opens, Hermes starts the `E2E` workflow on the branch by manual start.
- Compose versions: 5.8.0 on this host, and 5.1.3 on the runner image `ubuntu-26.04` (runner image readme). Both have `pull --ignore-buildable`.
- Codex round 1 proof: a changed `compose.yaml` with another Dex tag and digest. The pull tests of `tests/test_e2e_runner.py` passed (8 tests). The script then restored the file.
- Codex round 2 proof: with the round 1 run script, the two timeout cases of `test_failed_pull_step_stops_the_run` failed. With the new script, all cases pass.
- `make lint` passed (Ruff, mypy, import-linter, `tsc`, ESLint).
- `make test` passed after Codex round 2: pytest 1837 passed and 0 skipped, so every Docker test ran. The packet adds 35 cases, 6 more than round 1. Vitest 12 files and 186 tests passed. The web build passed `check:no-eval`. No test container or `pm-app-e2e-*` container remained.
- `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `448dbed` as the base.
- The tests ran in a private virtual environment and a worktree `node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- The `E2E` workflow is not a required check. Start it by hand on this branch.

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The local run had warm caches. Only the manual `E2E` run proves the pull on a new runner.
- A host with no registry access possibly fails at the pull step, also with cached images. Before this packet, such a host passed with cached images. The build needs the network anyway on a host without a build cache.
- The database start still uses the default pull policy. The image is already present after the pull step, so it does not pull. A follow-up can add `--pull never` there too.
