# Test Plan: identity-sessions

Path: `docs/test-plans/007-identity-sessions.md`

## What changed
- Alembic revision `0002` with the tables `user`, `session`, `login_request` and `admin_audit`, and optional runtime grants.
- The OIDC client (Authlib, httpx2, joserfc) and the routes `GET /auth/login`, `GET /auth/callback`, `POST /auth/logout` and `GET /auth/signed-out`.
- The profile lookup by (issuer, subject), sessions with the two SES-01 clocks, activity classes, CSRF and the `Origin` check.
- `GET /api/v1/me`, `Cache-Control: no-store`, and the suspension function.
- The operator commands `admin-bootstrap`, `sessions-purge` and `dev-seed`, the entry point and the Compose `operator` profile.
- The LOCAL-01 production start-up checks in `IdentitySettings`.
- `api-dev` gets the Dex values and the mkcert root certificate. `make dev-certs` copies the root certificate.
- The front end: sign-in link, signed-in user, sign-out and the interaction marker.

## Acceptance tests (06)
- 03-access-control, section 5.1:
  - AT-20 (C): `api/tests/test_identity.py::test_first_sign_in_creates_viewer`, `api/tests/test_sign_in.py::test_callback_creates_session_and_cookie`.
  - AT-21 (P): `api/tests/test_identity.py` (`test_changed_email_keeps_one_profile`, `test_concurrent_first_sign_ins_make_one_profile`, `test_concurrent_callbacks_make_one_profile`).
  - AT-22 (C / P): `api/tests/test_identity.py::test_first_sign_in_creates_viewer`. Teams and grants come with packet 008, so their part is not tested here.
  - AT-23 (C / P), part: the `test_callback_refuses_*` tests in `api/tests/test_sign_in.py`. The Okta assignment part is an Okta setting. `test_callback_refuses_provider_failures[provider-error]` covers the `access_denied` answer.
  - AT-24 (P), part: `api/tests/test_sign_in.py::test_suspended_user_refused_without_session`, `api/tests/test_sessions.py::test_suspended_user_refused_on_open_session`. Role and grant changes come with packet 008.
- 03-access-control, section 5.5:
  - AT-110 (C / P): `api/tests/test_operator.py` (`test_first_sign_in_without_admin_is_viewer`, `test_bootstrap_creates_administrator`, `test_bootstrap_rerun_changes_nothing`, `test_bootstrap_refuses_other_issuer`).
  - AT-111 (C / P), part: `api/tests/test_operator.py::test_bootstrap_recovers_after_last_admin_suspended`, `test_bootstrap_refuses_suspended_profile`. The suspension uses `suspend_user()`, because there is no administration screen yet.
- 06-delivery-and-acceptance:
  - AT-35 (C / P), Increment 1 part: `api/tests/test_sessions.py` (idle, absolute, suspension) and `api/tests/test_session_activity.py::test_adversarial_background_traffic_does_not_extend`. The final run is in Increment 7.
  - AT-134 (C), Increment 1 part: `api/tests/test_session_activity.py` (`test_action_just_before_deadline_extends`, `test_concurrent_requests_do_not_revive_expired_session`, `test_background_route_with_marker_does_not_refresh`, `test_two_tabs_share_the_clocks`), `api/tests/test_sessions.py` (`test_idle_deadline_with_tolerance`, `test_idle_session_valid_just_before_full_period`).
  - AT-30 (C / P / O), sign-out part (P): `api/tests/test_sign_out.py`.
  - AT-108 (C / P), part: `web/src/api.test.ts` and `web/src/App.test.tsx` (sign-out clears the browser state before the signed-out page), `api/tests/test_me.py::test_no_store_on_api_and_auth`. Two tabs, Back and Forward and an account switch need Playwright (a later packet).

## Acceptance criteria coverage
- AC1: `api/tests/test_identity_migration.py` (`test_runtime_role_privileges`, `test_session_columns`, `test_unique_issuer_subject`, `test_profile_constraints`, `test_adversarial_runtime_role_limits`, `test_upgrade_without_role_and_downgrade`). `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`. `api/tests/test_identity_settings.py` (`test_runtime_role_name_accepted`, `test_adversarial_runtime_role_name_refused`).
- AC2: `api/tests/test_identity_settings.py` (`test_reads_environment_with_dec09_defaults`, `test_session_limits_configurable`, `test_development_values_accepted_in_development_mode`, `test_production_refuses` with 21 cases, `test_development_values_need_development_mode`, `test_create_app_refuses_development_mode_in_production`, `test_create_app_refuses_missing_identity`, `test_known_development_values_match_dex_config`, `test_operator_settings_refuse_dev_issuer_in_production`).
- AC3: `api/tests/test_sign_in.py` (`test_login_redirects_with_pkce_state_and_nonce`, `test_login_values_are_random`, `test_adversarial_login_table_holds_no_handle`).
- AC4: `api/tests/test_sign_in.py`:
  - `test_callback_refuses_invalid_id_token` with 16 cases. Each case also checks the logged reason code. The cases are:
    - the issuer, also with a trailing slash
    - the audience, and an audience list without `azp`
    - a wrong and a missing nonce
    - an old and a missing expiry, and `iat` in the future
    - a missing, empty and long subject
    - a bad signature, HS256 with the client secret, `alg: none` and an unknown key ID.
  - `test_callback_accepts_audience_list_with_azp`, `test_callback_refuses_state_mismatch`, `test_callback_refuses_missing_state`, `test_callback_refuses_without_login_cookie`, `test_callback_refuses_replayed_login_request`, `test_callback_refuses_old_login_request`, `test_callback_refuses_provider_failures` (3 cases), `test_provider_unavailable`, `test_discovery_issuer_mismatch`, `test_key_rotation_reloads_keys`, `test_adversarial_explicit_checks_without_library_check` (4 cases).
- AC5: `api/tests/test_identity.py` (all tests).
- AC6: `api/tests/test_sign_in.py::test_suspended_user_refused_without_session`.
- AC7: `api/tests/test_sign_in.py` (`test_callback_creates_session_and_cookie`, `test_callback_replaces_previous_session`), `api/tests/test_sessions.py::test_adversarial_token_is_not_stored`.
- AC8: `api/tests/test_sessions.py` (`test_no_cookie_gives_401`, `test_unknown_cookie_gives_401_and_clears_cookie`, `test_idle_deadline_with_tolerance`, `test_idle_session_valid_just_before_full_period`, `test_absolute_deadline`, `test_revoked_session_gives_401`, `test_suspended_user_refused_on_open_session`, `test_adversarial_api_clock_is_not_used`).
- AC9: `api/tests/test_session_activity.py` (all tests).
- AC10: `api/tests/test_me.py` (all tests).
- AC11: `api/tests/test_csrf.py` (all tests).
- AC12: `api/tests/test_sign_out.py` (all tests).
- AC13: `api/tests/test_sessions.py` (`test_suspension_revokes_all_sessions`, `test_suspension_is_atomic`, `test_check_session_without_http`).
- AC14: `api/tests/test_operator.py` (the `test_bootstrap_*` tests, `test_first_sign_in_without_admin_is_viewer`, `test_operator_refuses_missing_settings`).
- AC15: `api/tests/test_operator.py::test_sessions_purge`.
- AC16: `api/tests/test_operator.py` (`test_dev_seed_roles`, `test_dev_seed_rerun`, `test_dev_seed_refused`, `test_dex_subject_encoding`).
- AC17:
  - `tests/test_entrypoint.py` (`test_operator_commands` with 4 cases, `test_refused`).
  - `tests/test_compose_config.py` (`test_services_per_profile`, `test_api_environment`, `test_api_dev_identity`, `test_prod_api_identity_from_environment`, `test_operator_service`, `test_missing_url_fails`, `test_restart_and_user`).
  - `tests/test_repo_config.py::test_makefile_targets`. `tests/test_container_image.py` and `tests/test_proxy_image.py` start the API image with the production identity values.
- AC18: `api/tests/test_token_logging.py::test_no_secret_in_logs`.
- AC19: `web/src/api.test.ts` (5 tests), `web/src/App.test.tsx` (5 tests).
- AC20: `api/tests/test_route_protection.py` (all tests).
- AC21: `api/tests/test_dex_sign_in.py` (`test_sign_in_through_dex_as_each_role`, `test_wrong_password_gives_no_session`).
- AC22: `tests/test_workflow_docs.py::test_readme_sign_in_and_operator_commands`, `tests/test_web_config.py::test_env_example_has_placeholders_only`.
- AC23 (review round 2, findings 1 and 2): `api/tests/test_provider_document.py`:
  - `test_invalid_endpoint_refused` with 8 cases. Three cases use `http` for the token endpoint, the JWK set URL and the authorization endpoint.
  - The other cases are no host, user information, a fragment, a value that is not text and a missing endpoint.
  - `test_valid_endpoints_accepted`: an endpoint with a port and a query still works.
  - `test_no_common_algorithm_refused`: only `HS256`, only `none`, both, and a value that is not a list.
  - `test_empty_algorithm_list_means_rs256`: an empty and a missing list give `RS256`.
  - `test_empty_algorithms_guard_at_call_site`: joserfc never runs with an empty list.
- AC24 (finding 3 and the general check): `api/tests/test_secret_exposure.py`:
  - `test_database_error_hides_parameters`: a unique violation on a login request insert shows no state, nonce or verifier in the traceback or the log.
  - `test_every_engine_hides_parameters` and `test_adversarial_engine_without_hidden_parameters_detected`: an AST scan of every engine call.
  - `test_repr_hides_secrets`, `test_exchange_error_has_no_chain`, `test_token_error_response_has_no_chain`, `test_refused_callback_logs_no_query`.
- AC25 (finding 6): `api/tests/test_origin.py` (`test_canonical_origin` with 9 cases, `test_non_origins_refused` with 9 cases, `test_allowed_origin_is_canonical`, `test_origin_check_uses_canonical_forms` with 7 cases), and `api/tests/test_csrf.py`.
- AC26 (finding 7): `api/tests/test_identity_settings.py` (`test_empty_optional_values_mean_not_set`, `test_empty_optional_values_from_environment`), `tests/test_compose_config.py::test_runtime_role_forwarded_to_migrate`.
- AC27 (finding 8 and the general check): `tests/test_compose_config.py` (`test_session_limits_forwarded`, `test_service_environment_matches_settings` for 4 services, `test_documents_name_every_setting`).
- AC28 (finding 4): `tests/test_access_log.py` (6 files and the entry point, `test_main_module_turns_access_log_off`, `test_adversarial_missing_flag_detected`), `api/tests/test_app.py::test_main_module_runs_uvicorn_factory`.
- AC29 (finding 5):
  - `web/src/api.test.ts`: status 200, 204, 401, 403 and 500, and a rejected fetch.
  - `web/src/App.test.tsx`: 403, 500 and a network error keep the user on screen with an error.

## Edge cases
- From spec:
  - A callback without the login cookie, a replayed login request and an old login request: `test_callback_refuses_without_login_cookie`, `test_callback_refuses_replayed_login_request`, `test_callback_refuses_old_login_request`.
  - `error=access_denied`: `test_callback_refuses_provider_failures[provider-error]`.
  - An audience list without `azp`, HS256 with the client secret, `alg: none`, an unknown key ID: `test_callback_refuses_invalid_id_token`.
  - A key rotation: `test_key_rotation_reloads_keys`.
  - Requests at the idle and absolute deadlines, and concurrent requests at the idle deadline: `test_idle_deadline_with_tolerance`, `test_absolute_deadline`, `test_concurrent_requests_do_not_revive_expired_session`.
  - A failed interactive request with the marker: `test_failed_request_does_not_refresh`.
  - Other marker values: `test_no_refresh_without_marker` (4 cases).
  - Two tabs on one session: `test_two_tabs_share_the_clocks`.
  - A missing, `null` or other-port `Origin`: `test_origin_check` (6 cases).
  - An issuer with a trailing slash for `admin-bootstrap`: `test_bootstrap_refuses_other_issuer`.
- Additional adversarial cases:
  - Review round 2: an engine without `hide_parameters=True`, and a Uvicorn start without `--no-access-log`. The scans find both.
  - Review round 2: an `Origin` that adds the service host as a prefix of another host, for example `https://pm.example.org.evil.example`, fails.
  - An email-only lookup added to the code: `api/tests/test_identity.py::test_adversarial_email_lookup_detected` proves that the source scan finds it. `test_no_email_lookup_in_source` runs the scan on `api/src/pm`.
  - An API route without the session dependency, or with two activity classes: `api/tests/test_route_protection.py` (`test_adversarial_unprotected_route_detected`, `test_adversarial_two_activity_classes_detected`).
  - Background traffic with the marker keeps an idle session alive: `test_adversarial_background_traffic_does_not_extend` proves that it does not.
  - Authlib's claim check switched off: `test_adversarial_explicit_checks_without_library_check` proves that the explicit ID-01 checks still refuse the token.
  - The API clock moved 10 days ahead: `test_adversarial_api_clock_is_not_used` proves that the check uses database time.
  - A forged cookie that holds the stored hash: `test_adversarial_token_is_not_stored`.
  - The runtime role tries to delete a profile or read the audit: `test_adversarial_runtime_role_limits`.
  - A role name that tries SQL injection in the GRANT: `test_adversarial_runtime_role_name_refused`.
  - An unsafe method on a path that does not exist yet: `test_every_unsafe_method_checked`.
  - Repeated `Origin` or token headers: `test_repeated_headers_refused`.
  - An operator argument with spaces and a semicolon: `tests/test_entrypoint.py::test_operator_commands[argument-with-spaces]`.

## Notes
- Flaky risks:
  - The concurrency tests use `asyncio.gather` and a short sleep inside the transaction. The unique constraint decides the result, not the timing.
  - The Dex test starts a container and waits up to 60 seconds for the discovery document.
- Determinism considerations:
  - The session tests move the stored times relative to `now()` of the database. They do not wait for real time to pass.
  - The fake issuer signs real RS256 tokens with a key that each test creates. The API reaches it through an httpx2 `MockTransport`, so the tests need no network.
  - The Docker tests follow the packet 002 rule: skip without Docker, fail in CI without Docker. Every container has a unique name, and the test removes it.
