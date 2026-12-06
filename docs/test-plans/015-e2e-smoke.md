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
- A negative control proves that the Playwright tests are not vacuous. Two deliberate faults in the tests made them fail. Refer to "Negative control".

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `tests/test_compose_config.py`: `test_published_ports`, `test_api_dev_identity` (default values), `test_dev_https_port_custom`, `test_dev_https_port_only_in_dev`, `test_dev_https_port_long_syntax`, `test_adversarial_dev_https_port_not_a_port`. `tests/test_proxy_image.py::test_adversarial_dev_proxy_refuses_bad_port`. A manual check: the resolved default `dev` model is byte-identical before and after the long syntax |
| AC2 | `tests/test_dex_config.py`: `test_config_issuer_and_client`, `test_config_port_template`, `test_adversarial_second_template_action_detected`, `test_discovery_issuer`, `test_discovery_issuer_custom_port`. `tests/test_nginx_config.py`: `test_dev_routes`, `test_dev_template_has_one_variable`, `test_adversarial_dev_template_variable_detected`. `tests/test_dockerfile.py::test_proxy_dev_template`. `tests/test_proxy_image.py`: `test_dev_config_passes_nginx_t`, `test_dev_proxy_listens_on_custom_port` |
| AC3 | `api/tests/test_operator.py`: `test_is_dex_issuer`, `test_dev_seed_custom_port_issuer`, `test_dev_seed_refused` (14 cases), `test_dev_seed_roles`, `test_dev_seed_fixture` |
| AC4 | `tests/test_e2e_runner.py`: `test_project_name`, `test_refuses_main_project`, `test_image_tag`, `test_port_choice`, `test_adversarial_port_refused`, `test_child_environment`, `test_env_file`, `test_never_reads_developer_files`, `test_compose_command`, `test_runner_command`, `test_e2e_compose_model`, `test_e2e_database_service` |
| AC5 | `tests/test_e2e_runner.py`: review round 3, with the fake Docker host behind the real `clean_all()`: `test_clean_all_continues_after_a_failed_container_listing`, `test_clean_all_continues_after_a_failed_image_listing`, `test_clean_all_removes_folders_without_docker`. Earlier rounds: `test_cleanup_runs_after_failure` (failed step, timeout, interrupt), `test_leftover_check`, `test_clean_selects_only_e2e_projects`. Review round 2, with a fake Docker host behind the real `cleanup()` and `clean_all()`: `test_cleanup_continues_after_a_failed_step` (listing error, timeout, `OSError`), `test_cleanup_continues_after_a_log_write_error`, `test_cleanup_defers_a_signal` (SIGTERM, SIGINT), `test_cleanup_reports_a_folder_that_remains`, `test_cleanup_reports_an_unchecked_kind_and_tag`, `test_clean_all_passes_on_an_empty_host`, `test_clean_all_fails_when_something_remains` (stuck tag, folder, second listing). The `make e2e-dev` runs: after a pass and after a failure, nothing of the run remains |
| AC6 | `tests/test_e2e_runner.py`: `test_no_certificate_bypass`, `test_adversarial_certificate_bypass_detected`, `test_runner_command`. The `make e2e-dev` runs: the browser reaches the stack only through the throwaway CA |
| AC7 | `e2e/tests/sign-in.spec.ts`: one test for each of `admin`, `owner`, `contributor` and `viewer`. `tests/test_e2e_runner.py`: `test_playwright_projects`, `test_tests_use_roles_and_no_sleep` |
| AC8 | `e2e/tests/walk-through.spec.ts`: the `contributor` test and the `viewer` test |
| AC9 | `e2e/tests/back-after-sign-out.spec.ts`, with the back-forward cache on. Review round 4: `e2e/tests/leak-check.spec.ts` (the negative control on static pages), `tests/test_e2e_runner.py`: `test_signed_in_texts_match_the_app`, `test_leak_check_covers_the_user_bar`, `test_adversarial_missing_user_bar_text_detected`. `tests/test_e2e_runner.py::test_back_project_allows_the_back_forward_cache`. Negative controls A and B of round 2 |
| AC10 | `tests/test_e2e_runner.py::test_e2e_not_in_make_test_or_ci` |
| AC11 | `tests/test_e2e_runner.py`: `test_report_and_failure_files`, `test_failure_paths_are_ignored`. Review round 3: `test_each_run_has_its_own_results_folder`, `test_stack_log_goes_into_the_run_folder`. The negative control: the failure files were in `e2e/test-results/` |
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
1. Every name of a possible developer project is refused: `pm-app`, `pm-app-e2e-`, `pm-app-dev`, upper-case IDs (`test_refuses_main_project`).
2. A shell with `PM_DATABASE_URL`, `PM_DEV_HTTPS_PORT=8443`, `PM_IMAGE_TAG=local` and `COMPOSE_PROJECT_NAME=pm-app` gives none of them to Compose (`test_child_environment`).
3. `PM_E2E_HTTPS_PORT` with 8443, a used port, a port below 1024, a port above 65535, a leading zero or shell text is refused (`test_adversarial_port_refused`).
4. `make e2e-clean` ignores `pm-app`, other projects, `pm-app:local` and an `e2e-` tag on another repository (`test_clean_selects_only_e2e_projects`).
5. A Playwright configuration with `ignoreHTTPSErrors`, `--ignore-certificate-errors` or `NODE_TLS_REJECT_UNAUTHORIZED` is detected (`test_adversarial_certificate_bypass_detected`).
6. `PM_DEV_HTTPS_PORT` with `8443; include /etc/passwd`, `8443 ssl`, `84 43`, `8443/udp` or `abc` stops Compose (`test_adversarial_dev_https_port_not_a_port`).
7. A second variable in the Nginx template or a second gomplate action in the Dex configuration is detected (`test_adversarial_dev_template_variable_detected`, `test_adversarial_second_template_action_detected`).
8. `dev-seed` refuses 12 near misses of the Dex issuer form (`test_dev_seed_refused`):
   - another host, `http`, another path, a trailing slash, a query, user information
   - no port, port 0, port 65536, a leading zero, an upper-case host and a sub-domain.
9. Review round 2: `PM_DEV_HTTPS_PORT` with a range `18443-18444`, `18443:18443`, `127.0.0.1:18443` or `-1` stops Compose. `0`, `65536`, `08443`, an empty value or `8443 1` stops the `proxy-dev` start-up check.
10. Review round 2: a cleanup step fails with a second signal, a listing error, a timeout or a log write error. Every later step still runs, and the folder goes.
11. Review round 2: `make e2e-clean` never touches the containers and networks of the project `pm-app` or the `local` image tags in the fake host.

## Negative control
- Two temporary faults in the Playwright tests, then one `make e2e-dev` run:
  - the expected lists without Website relaunch
  - the Back recorder armed before sign-out.
- Result: the four sign-in tests failed on the project list ("+1" item). The Back test failed with 108 page texts that held session data. The walk-through did not run, because it depends on the sign-in test.
- The run printed the failure folder. It held a trace, a screenshot and `error-context.md` for each failed test, and `stack.log`. `stack.log` held no database URL and no password.
- The cleanup left nothing. The faults were then removed.

12. Review round 3: every Docker listing of `make e2e-clean` fails, before and after the removal. The command still removes the temporary folders and names all eight failed listings (`test_clean_all_removes_folders_without_docker`).
13. Review round 3: another run left a `stack.log` in its own result folder. A new `stack.log` goes into the folder of the current run, and the other file stays unchanged (`test_stack_log_goes_into_the_run_folder`).
14. Review round 4: a page shows the user bar for one frame, then the signed-out shell. Its end state passes the end-state assertions, but the leak check fails (`leak-check.spec.ts`).
15. Review round 4: a leak check without "Signed in as", the username, the role label or "Sign out" is detected (`test_adversarial_missing_user_bar_text_detected`).

## Signed-in texts of the app (review round 4)
The review asked for every text that the app renders only for a signed-in user. `test_signed_in_texts_match_the_app` makes sure that each covered constant is in `web/src`.

The leak check covers these texts:
- the user bar of `App.tsx`: "Signed in as", the name, the e-mail address (the fallback when the name is empty) and the role label of the user under test
- "Sign out" and "Sign-out failed. Try again." (`App.tsx`)
- "Create project" (`ProjectList.tsx`), "Create task" and "All projects" (`Board.tsx`)
- the project names and the task titles of the session.

The leak check leaves out these texts, for the reasons that follow:
- "unnamed user": the fallback when a profile has no name and no e-mail address. The synthetic users have both, so the page never renders it in this test.
- The other role labels, "Portfolio viewer" and "Service administrator": they are not the role of the user under test.
- Screen texts without user data: "Projects", "Board", "Refresh", "Work you can access", "Page not found.", "Move to:", "No projects.", "No tasks." and the error messages of the screens.
- Labels that are common words:
  - the table headers "ID", "Name" and "Status"
  - the column labels "To Do", "In Progress", "Blocked" and "Done"
  - the status, priority and visibility labels, and the form labels.
- Team names on the cards: every role sees them, and the task title on the same card is a forbidden text.
- Every signed-in screen renders the user bar, so "Signed in as" and "Sign out" already catch any signed-in screen. Common words can also appear on the Dex pages after Back, so they give false failures.

## Negative controls of review round 4
- `leak-check.spec.ts` runs in every `make e2e-dev`, before the Back test. Playwright serves the pages through a route, so the control needs no stack, no network and no certificate.
- A page with only the user bar fails the leak check. The check finds "Signed in as", the username, the role label and "Sign out".
- A page that clears the user bar after one frame fails the leak check. Its end state shows "Sign in" and no "Signed in as".
- A page with only the signed-out shell passes the leak check.

## Negative controls of review round 2
- Control A: the Back project with the Playwright switch `--disable-back-forward-cache` again. The Back test failed: the first Back gave the set-up reasons `BackForwardCacheDisabled` and `BackForwardCacheDisabledByCommandLine`.
- Control B, step 1: the `pageshow` handler of `web/src/App.tsx` turned off. The Back test passed, because the `visibilitychange` resume of the app also hides the content until `/me` answers.
- Control B, step 2: the `pageshow` handler and the resume turned off together. The Back test failed: the page from the back-forward cache kept the signed-in content.
- The faults were local edits, removed with the editor. `web/src` has no change.
- Earlier finding of the same work: with the headless shell, the reason was `BackForwardCacheDisabledForDelegate` even without the switch. The headless shell has no back-forward cache.

## Not covered
- Firefox and WebKit.
- Two tabs, Forward and an account switch (AT-108). Back with a restore from the back-forward cache is covered.
- A frame that the browser keeps from before the cache. The page cannot see it, so the test reads the first frame after `pageshow`.
- The `prod` profile and Okta.
- The CI job. The spec lists it under "Follow-ups".
