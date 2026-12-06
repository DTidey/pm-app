# Test Plan: e2e-smoke

Path: `docs/test-plans/015-e2e-smoke.md`

Spec: `docs/specs/015-e2e-smoke.md`

## What changed
- `PM_DEV_HTTPS_PORT` (default `8443`): the port of the local origin in the `dev` profile. Compose, the Dex configuration, the development proxy template and the `proxy-dev` image use it.
- `dev-seed` accepts the Dex issuer `https://pm.localhost:<port>/dex` of any valid port.
- `e2e/`: the Playwright package (`@playwright/test` 1.65.2), the three test files, the runner image, the run script and the Compose override file.
- `make e2e-dev` and `make e2e-clean`.
- README "Browser smoke test", the make targets and the variable table.

## How the tests run
- `make test` runs the pytest files below. They need no browser. The Compose tests need the Docker CLI. The Dex and proxy image tests need the Docker daemon. They follow the packet 003 Docker rule: skip without Docker on a laptop, fail without Docker in CI.
- `api/tests/test_operator.py` runs `dev-seed` in-process against PostgreSQL 17 in testcontainers.
- `make e2e-dev` runs the Playwright tests in a real Chromium. It is not part of `make test` or CI. The PR draft records its runs.
- A negative control checks that the Playwright tests are not vacuous. Two deliberate faults in the tests made them fail. Refer to "Negative control".

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `tests/test_compose_config.py`: `test_published_ports`, `test_api_dev_identity` (default values), `test_dev_https_port_custom`, `test_dev_https_port_only_in_dev`, `test_adversarial_dev_https_port_not_a_port` |
| AC2 | `tests/test_dex_config.py`: `test_config_issuer_and_client`, `test_config_port_template`, `test_adversarial_second_template_action_detected`, `test_discovery_issuer`, `test_discovery_issuer_custom_port`. `tests/test_nginx_config.py`: `test_dev_routes`, `test_dev_template_has_one_variable`, `test_adversarial_dev_template_variable_detected`. `tests/test_dockerfile.py::test_proxy_dev_template`. `tests/test_proxy_image.py`: `test_dev_config_passes_nginx_t`, `test_dev_proxy_listens_on_custom_port` |
| AC3 | `api/tests/test_operator.py`: `test_is_dex_issuer`, `test_dev_seed_custom_port_issuer`, `test_dev_seed_refused` (14 cases), `test_dev_seed_roles`, `test_dev_seed_fixture` |
| AC4 | `tests/test_e2e_runner.py`: `test_project_name`, `test_refuses_main_project`, `test_image_tag`, `test_port_choice`, `test_adversarial_port_refused`, `test_child_environment`, `test_env_file`, `test_never_reads_developer_files`, `test_compose_command`, `test_runner_command`, `test_e2e_compose_model`, `test_e2e_database_service` |
| AC5 | `tests/test_e2e_runner.py`: `test_cleanup_runs_after_failure` (failed step, timeout, interrupt), `test_leftover_check`, `test_clean_selects_only_e2e_projects`. The `make e2e-dev` runs: after a pass and after a failure, no container, network, volume or image tag remains |
| AC6 | `tests/test_e2e_runner.py`: `test_no_certificate_bypass`, `test_adversarial_certificate_bypass_detected`, `test_runner_command`. The `make e2e-dev` runs: the browser reaches the stack only through the throwaway CA |
| AC7 | `e2e/tests/sign-in.spec.ts`: one test for each of `admin`, `owner`, `contributor` and `viewer`. `tests/test_e2e_runner.py`: `test_playwright_projects`, `test_tests_use_roles_and_no_sleep` |
| AC8 | `e2e/tests/walk-through.spec.ts`: the `contributor` test and the `viewer` test |
| AC9 | `e2e/tests/back-after-sign-out.spec.ts` |
| AC10 | `tests/test_e2e_runner.py::test_e2e_not_in_make_test_or_ci` |
| AC11 | `tests/test_e2e_runner.py`: `test_report_and_failure_files`, `test_failure_paths_are_ignored`. The negative control: the failure files were in `e2e/test-results/` |
| AC12 | `tests/test_workflow_docs.py::test_readme_browser_smoke_test` |
| AC13 | Review of the documents. `.github/scripts/validate_pr.py` on the PR draft |
| AC14 | `tests/test_e2e_runner.py::test_playwright_pinned_exactly` |

## Acceptance tests of 06
- The smoke test gives browser evidence for these items. It does not close an acceptance test of `docs/requirements/06-delivery-and-acceptance.md` alone.
  - AT-40 (P, part): a newcomer runs the browser smoke test from the README.
  - GATE-I2.P item 3 (part): section 6.1, steps 5-9 of the gate record, automated.
  - AT-108 (C / P, part): Back after sign-out shows no data. Two tabs, Forward, a restored tab and an account switch are not in this packet.
  - The demo slice of 06 section 2.4 (DEC-36), without the live part.

## Adversarial cases
Beyond the spec edge cases:
1. Every name that could be the developer's Compose project is refused: `pm-app`, `pm-app-e2e-`, `pm-app-dev`, upper-case IDs (`test_refuses_main_project`).
2. A shell with `PM_DATABASE_URL`, `PM_DEV_HTTPS_PORT=8443`, `PM_IMAGE_TAG=local` and `COMPOSE_PROJECT_NAME=pm-app` gives none of them to Compose (`test_child_environment`).
3. `PM_E2E_HTTPS_PORT` with 8443, a used port, a port below 1024, a port above 65535, a leading zero or shell text is refused (`test_adversarial_port_refused`).
4. `make e2e-clean` ignores `pm-app`, other projects, `pm-app:local` and an `e2e-` tag on another repository (`test_clean_selects_only_e2e_projects`).
5. A Playwright configuration with `ignoreHTTPSErrors`, `--ignore-certificate-errors` or `NODE_TLS_REJECT_UNAUTHORIZED` is detected (`test_adversarial_certificate_bypass_detected`).
6. `PM_DEV_HTTPS_PORT` with `8443; include /etc/passwd`, `8443 ssl`, `84 43`, `8443/udp` or `abc` stops Compose (`test_adversarial_dev_https_port_not_a_port`).
7. A second variable in the Nginx template or a second gomplate action in the Dex configuration is detected (`test_adversarial_dev_template_variable_detected`, `test_adversarial_second_template_action_detected`).
8. `dev-seed` refuses 12 near misses of the Dex issuer form: another host, `http`, another path, a trailing slash, a query, user information, no port, port 0, port 65536, a leading zero, an upper-case host and a sub-domain (`test_dev_seed_refused`).

## Negative control
- Two temporary faults in the Playwright tests, then one `make e2e-dev` run:
  - the expected lists without Website relaunch
  - the Back recorder armed before sign-out.
- Result: the four sign-in tests failed on the project list ("+1" item). The Back test failed with 108 page texts that held session data. The walk-through did not run, because it depends on the sign-in test.
- The run printed the failure folder. It held a trace, a screenshot and `error-context.md` for each failed test, and `stack.log`. `stack.log` held no database URL and no password.
- The cleanup left nothing. The faults were then removed.

## Not covered
- Firefox and WebKit.
- Two tabs, Forward, a restored tab and an account switch (AT-108).
- The `prod` profile and Okta.
- The CI job. The spec lists it under "Follow-ups".
