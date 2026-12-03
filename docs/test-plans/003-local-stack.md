# Test Plan: local-stack

Path: `docs/test-plans/003-local-stack.md`

## What changed
- A multi-stage `Dockerfile` with the targets `app` (default), `proxy`, `proxy-dev` and `web-dev`, and an allowlist `.dockerignore`.
- The entry point `deploy/app/entrypoint.sh` with the commands `api`, `api-dev` and `migrate`.
- `deploy/compose/compose.yaml` with the profiles `prod`, `dev` and `migrate`.
- Nginx configuration for production and development in `deploy/nginx/`. Dex configuration in `deploy/dex/`.
- `make dev-certs`, `.gitignore`, Dependabot `docker` and `docker-compose`, the Dependabot allowlist, and the image build in CI.
- `engines.node` is `^22.18.0`.
- TypeScript is pinned to 6.0.3. ESLint uses the `typescript-eslint` parser. Dependabot ignores TypeScript major updates.
- `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md` and the log.

## Acceptance tests (06)
- AT-40 (P), in part. `tests/test_workflow_docs.py::test_readme_local_stack` checks that the README tells a newcomer how to start, migrate and stop the local stack. The manual start of the `dev` stack in the PR draft shows that the commands work.
- The LOCAL-02 sign-in as each synthetic role needs the identity packet. `tests/test_dex_config.py::test_user_signs_in` shows that each Dex user can sign in with the README password.
- No other acceptance test in 06 applies.

## Acceptance criteria coverage
- AC1:
  - `tests/test_container_image.py`: `test_image_user_is_not_root`, `test_image_contents` (no `.env`, tests, `web/`, `deploy/`, `node_modules`, uv, compilers or npm, and root owns the code).
  - `tests/test_dockerfile.py`: `test_stage_order`, `test_final_stage`, `test_uv_sync_locked_no_dev`, `test_no_add_or_secret_args`, `test_dockerignore_is_allowlist`.
- AC2:
  - `tests/test_entrypoint.py`: `test_api_command`, `test_api_dev_command`, `test_migrate_command`, `test_refused` (13 cases), `test_script_header`.
  - `tests/test_container_image.py`: `test_entrypoint_in_image_refuses`, `test_migrate_fails_without_database`.
- AC3: `tests/test_container_image.py`: `test_api_health_without_database`, `test_image_healthcheck_reports_healthy`.
- AC4: `tests/test_compose_config.py::test_services_per_profile`.
- AC5: `tests/test_compose_config.py`: `test_no_database_anywhere`, `test_dex_only_in_dev` (each profile).
- AC6: `tests/test_compose_config.py::test_images_pinned`. `tests/test_dockerfile.py`: `test_external_images_pinned`, `test_versions_agree_with_pins`.
- AC7: `tests/test_compose_config.py`: `test_api_environment`, `test_forwarded_ips_match_proxy`, `test_compose_file_has_no_default_url`.
- AC8: `tests/test_compose_config.py`: `test_restart_and_user`, `test_missing_url_fails` (6 cases), `test_adversarial_empty_url_fails`.
- AC9:
  - `tests/test_nginx_config.py`: `test_csp_matches_architecture`, `test_other_security_headers`, `test_every_prod_location_has_headers`, `test_prod_routes_and_cache`, `test_access_log_has_no_query_string`, `test_proxy_snippet`.
  - `tests/test_proxy_image.py`: `test_prod_config_passes_nginx_t`, `test_spa_index`, `test_hashed_asset_immutable`, `test_api_routes_reach_api`, `test_access_log_without_query`.
- AC10:
  - `tests/test_nginx_config.py::test_dev_routes`. `tests/test_proxy_image.py::test_dev_config_passes_nginx_t`.
  - `tests/test_compose_config.py`: `test_published_ports`, `test_dev_issuer_host_and_dex_config`.
  - `tests/test_repo_config.py::test_makefile_targets`. `tests/test_web_config.py`: `test_gitignore_entries`, `test_no_key_or_certificate_tracked`.
- AC11: `tests/test_dex_config.py`: `test_config_issuer_and_client`, `test_config_synthetic_users`, `test_config_marked_development_only`, `test_readme_documents_dex`, `test_discovery_issuer`, `test_user_signs_in` (4 users).
- AC12:
  - `tests/test_dependabot_filter.py`: `test_allowlist_is_exact`, `test_filter_eligible`, `test_filter_not_eligible`, `test_filter_matches_validate_pr`, `test_adversarial_widened_filter_detected`, `test_adversarial_extra_allowed_path_breaks_exact_set`.
  - `tests/test_validate_pr.py::test_dependabot_allowed_root_files_are_exact`. `tests/test_repo_config.py::test_dependabot_config`.
- AC13: `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_ci_pull_request_types_include_edited`.
- AC14: `tests/test_web_config.py::test_web_dependencies_are_exact_and_agreed` (the manifest and the lock file).
- AC15: `tests/test_workflow_docs.py`: `test_readme_local_stack`, `test_claude_md_local_stack`, `test_agents_github_enforcement`. `tests/test_dex_config.py::test_readme_documents_dex`. Review of `CHANGELOG.md` and the log.
- AC16: `tests/test_container_support.py`: `test_skip_outside_ci`, `test_fail_in_ci`, `test_run_with_docker`, `test_adversarial_missing_docker_program`, `test_unique_names`. The run with a missing Docker socket in the PR draft.

- AC17:
  - `tests/test_web_config.py`: `test_web_dependencies_are_exact_and_agreed`, `test_typescript_pin_excludes_version_7`, `test_package_lock_matches_package_json`.
  - `tests/test_repo_config.py::test_dependabot_config` (the `typescript` major ignore rule on `/web` only).
  - The `make lint` run (`tsc --noEmit`) and the `make test` run (`vite build`).
- AC18:
  - `tests/test_web_config.py`: `test_eslint_rules_are_errors`, `test_adversarial_eslint_rule_mutation_detected`, `test_eslint_uses_typescript_eslint_parser`, `test_engines_node_agrees_with_lock`.
  - `web/scripts/eslint-config.test.mjs` (Vitest, 6 tests): the eval fixture and the four source snippets.
- AC19:
  - `tests/test_nginx_config.py::test_proxy_pass_targets_resolving_upstreams` (both configurations).
  - `tests/test_proxy_image.py`: `test_prod_config_passes_nginx_t` and `test_dev_config_passes_nginx_t`, now without `--add-host`. The backend names do not need to resolve at start-up.
  - `tests/test_proxy_image.py::test_adversarial_replaced_upstream_reached` (refer to "Additional adversarial cases").
- AC20:
  - `tests/test_nginx_config.py::test_server_scope_headers`: the production server includes the header file at server scope. The development server sets `nosniff` and `Referrer-Policy` at server scope. Every `add_header` has `always`.
  - `tests/test_proxy_image.py::test_adversarial_early_error_has_headers` (refer to "Additional adversarial cases").
- AC6, review round 3:
  - `tests/test_dockerfile.py`: `test_syntax_directive_pinned`, `test_test_images_pinned`. `test_external_images_pinned` now includes `docker/dockerfile`.
  - A version tag must name at least major.minor, so a moving tag such as `:1` or `:v2` fails. The Dockerfile, Compose and test image checks use this rule.

## Edge cases
- From spec:
  - No profile selects no service.
  - A missing or empty database URL stops Compose. The message names the variable and the env file.
  - The production proxy refuses an empty host name, upper case letters, a semicolon, a quote, a leading dot and a name without a dot.
  - The entry point refuses these cases:
    - no command, an unknown command and a command in upper case
    - extra arguments
    - a missing forwarded address list, and `*` in it
    - `api-dev` outside development.
  - `/api/v1foo` and `/authx` get the SPA, not the API.
  - A query string on `/auth/callback` does not reach the access log.
  - A wrong Dex password gives no code.
- Additional adversarial cases:
  - `tests/test_compose_config.py::test_adversarial_changed_model_detected` changes the parsed Compose model in 11 ways. Each change fails a check:
    - Dex in `prod`, the Dex config in the `prod` proxy, and the migration URL in `api`
    - a Dex image without a digest, a built image with `latest`, and a database service
    - a published database port, a root user, no restart policy, `*` as the forwarded address list, and two `api` replicas.
  - `tests/test_dockerfile.py`: an image without a digest, with `latest`, without a tag, or with a short digest is detected. A Python or Node tag that drifts from `.python-version` or `web/.nvmrc` is detected.
  - `tests/test_nginx_config.py`: a location without the security headers, each query-string variable in the log format, and a weaker CSP are detected.
  - `tests/test_entrypoint.py`: the API refuses an empty migration URL as well as a set one. The variable must not exist in its environment.
  - `tests/test_container_image.py::test_migrate_fails_without_database`: the failed migration shows no password.
  - `tests/test_dex_config.py::test_adversarial_bad_password_refused`: another user's password and an unknown user give no code.
  - `tests/test_dependabot_filter.py`: an extra `deploy/` file in the allowlist and a `deploy/` prefix rule each fail a file-list case. `deploy/compose/compose.override.yaml`, `web/Dockerfile`, `Dockerfile.dev` and `.dockerignore` are not eligible.
  - `tests/test_container_support.py`: a missing `docker` program counts as "not available", also in CI.
  - `tests/test_web_config.py::test_adversarial_typescript_pin_allowing_7_detected`: `7.0.2`, `^6.0.3`, `>=6.0.3`, `6.x`, `*`, `latest`, `6.1.0` and `~6.0.3` each fail the pin check.
  - `tests/test_nginx_config.py::test_adversarial_static_upstream_detected`: each of these changes fails the check:
    - a `server` line without `resolve`, in the production or the development configuration
    - a `proxy_pass` straight to `http://api:8000` or `http://web-dev:5173`
    - an upstream group without its `zone`
    - a missing `resolver`.
  - `tests/test_proxy_image.py::test_adversarial_replaced_upstream_reached` (AC19):
    - The production proxy runs with a stub backend `api` at address `.10`.
    - The test removes the stub and starts a new stub `api` at address `.20`. The proxy keeps running.
    - The next requests through the proxy reach the new stub within 60 seconds. The proxy did not restart.
    - Against the proxy image of commit 8879996 (no `resolve`), the test failed: "timed out after 60 s waiting for the new stub".
  - `tests/test_compose_config.py`:
    - `test_compose_environment_is_clean`: the `docker compose` child gets `PATH`, `HOME`, `CI` and the Docker connection settings only.
    - `test_adversarial_shell_variables_ignored`: exported `PM_DATABASE_URL`, `PM_MIGRATION_DATABASE_URL`, `PM_COMPOSE_NETWORK_PREFIX`, `COMPOSE_PROFILES`, `COMPOSE_FILE` and `COMPOSE_PROJECT_NAME` do not change the result of any profile.
    - `test_adversarial_shell_url_does_not_fill_missing`: an exported `PM_DATABASE_URL` does not hide a URL that is missing from the env file.
    - With the old helper, which passed the shell to Compose, these tests failed.
  - Review round 3:
    - `tests/test_dockerfile.py::test_adversarial_unpinned_syntax_detected`: a `# syntax=` directive without a digest, with `:1`, with `:1` and a digest, with a digest and no tag, and with `latest` each fail.
    - `tests/test_dockerfile.py::test_adversarial_unpinned_test_image_detected`: `postgres:17`, `postgres:17.12`, `testcontainers/ryuk:0.8.1` and a digest without a tag each fail.
    - `tests/test_compose_config.py`: the new mutation `dex_major_tag` (`:v2@sha256:...`) fails the Compose image check.
    - `tests/test_nginx_config.py::test_adversarial_server_scope_headers_removed`: four mutations fail the check. They remove the production server include, a development server header, or an `always`.
    - `tests/test_proxy_image.py::test_adversarial_early_error_has_headers` sends four early-error requests: an invalid Host header, a malformed request line, two Host headers and an oversized URI (414).
    - Each response gets the CSP-01 header and the other three headers. Against the proxy image of commit dd2e332, the 400 responses had no CSP header.

## Notes
- Flaky risks:
  - The container tests build four images. The first run pulls the base images and takes a few minutes. Later runs use the BuildKit cache.
  - The tests wait at most 60 seconds for a container. A slow machine can reach this limit on the first run.
  - The tests need `openssl` for the throwaway certificates.
- Determinism considerations:
  - The `docker compose` child processes get a clean environment. Exported `PM_*` and `COMPOSE_*` variables of the developer have no effect.
  - The replacement test creates its network with a random free /24, so that it can set the two stub addresses.
  - Every container, network and image tag has a unique name. The fixtures remove them, also after a failure.
  - The Compose tests use an env file with placeholder URLs. They never connect to a database.
  - The API containers use the host `db.invalid`, which never resolves.
