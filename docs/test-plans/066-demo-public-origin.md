# Test Plan: demo-public-origin

Path: `docs/test-plans/066-demo-public-origin.md`

## What changed
- `api/src/pm/config.py`: the setting `PM_DEV_PUBLIC_ORIGIN` in `IdentitySettings` and `OperatorSettings`, `check_dev_public_origin()`, `development_issuers()` and the public origin in `check_issuer()`.
- `api/src/pm/operator/dev_seed.py` and `__main__.py`: `dev-seed` also accepts `<origin>/dex` when the public origin is set.
- `deploy/dex/config.dev.yaml`: the issuer and the redirect URI read `PM_DEV_PUBLIC_ORIGIN` first.
- `deploy/compose/compose.yaml`, `dev` profile: the new variables, the issuer and callback of `api-dev`, the network alias and the bind address.
- `deploy/nginx/05-pm-check-dev-public-origin.sh` (new), `deploy/nginx/dev.conf.template` and `Dockerfile`: the proxy start-up check, its include file and `Host: pm.localhost` for Vite.
- `Makefile`: `make dev-certs` adds `PM_DEV_PUBLIC_HOST` to the certificate.
- `README.md`, `.env.example`, `docs/ARCHITECTURE.md` and `docs/requirements/07-decision-register.md`: the runbook, DEC-51 and the LOCAL-01 revision.

## Acceptance tests (06)
- Acceptance tests: AT-40 (C / P), the LOCAL-02 development hand-over. LOCAL-01 and LOCAL-02 themselves have no `AT-nn` ID.
- AT-40, automated evidence: `make e2e-dev` without the new variables. The default stack starts on `https://pm.localhost:<port>`, and each synthetic user signs in as before.
- AT-40, manual evidence: the newcomer walk-through of the README, "Local stack". A developer starts the stack from a clean checkout without the new variables. Packet 066 changes no step of it.
- The clean-checkout sign-in of LOCAL-02 (06, the evidence before Increment 2) runs unchanged in `make e2e-dev`.

| Rule or check | Part | Level | Test |
|---|---|---|---|
| LOCAL-01 (DEC-51) | One exact issuer at a time, also with the public origin | API settings | `test_public_origin_needs_its_issuer_and_callback` |
| LOCAL-01 | Production refuses development values and the variable | API settings | `test_public_origin_refused_outside_development`, `test_production_still_refuses_local_issuers` |
| LOCAL-01, ID-01 | The same Authlib flow and real Dex tokens with the public issuer | API with real Dex | `test_sign_in_through_public_dex` |
| LOCAL-02 | The clean-checkout sign-in without the variables | Browser | `make e2e-dev` |
| AT-40 | The default stack still starts and signs in without the new variables | Browser, automated | `make e2e-dev` |
| AT-40 | A newcomer starts the local stack from the README | Manual | README "Local stack" walk-through |

## Acceptance criteria coverage
- AC1: `api/tests/test_dev_public_origin.py::test_public_origin_accepted` (3 values) and `test_public_origin_refused` (23 values, one rule each). Round 3: `test_public_origin_error_hides_the_value` (4 values with a password marker). It checks the `ValueError`, the `ValidationError` text and the printed error of the operator command. Round 5: `test_public_origin_total_length` accepts 253 characters and three labels of 63, and refuses 254 characters without the value in the message.
- AC2: `test_unset_or_empty_keeps_local_origin` (unset and empty, through the environment) and `test_public_origin_sets_issuer_callback_and_origin`.
- AC3: `test_public_origin_refused_outside_development` (production, test, production with the public values, development with Okta mode) and `test_public_origin_needs_its_issuer_and_callback` (7 cases).
- AC4: `test_development_issuers`, `test_public_issuer_needs_development_mode` and `test_production_still_refuses_local_issuers` (5 cases). The unchanged `api/tests/test_identity_settings.py` passes.
- AC5: `test_csrf_follows_public_origin` (6 origins). `api/tests/test_dex_sign_in.py::test_sign_in_through_public_dex` checks the `__Host-session` cookie (`Secure`, `Path=/`, no `Domain`), a `403` sign-out from `https://pm.localhost:8443` and a `204` sign-out from the public origin.
- AC6: `test_operator_settings_public_origin` (6 cases) and `test_is_dex_issuer_public_origin`. `api/tests/test_operator.py::test_dev_seed_accepts_public_issuer` and `test_dev_seed_refuses_other_public_issuer` (6 cases). `test_sign_in_through_public_dex` signs in all four users after `dev-seed` with the public issuer. The roles match the seed.
- AC7: `tests/test_dex_config.py::test_config_origin_template`, `test_config_port_template`, `test_config_issuer_and_client` and `test_discovery_issuer_public_origin` (real Dex image: public, public with a custom port, empty value).
- AC8: `tests/test_compose_config.py::test_dev_public_origin_unset`, `test_dev_public_origin_set`, `test_dev_public_variables_only_in_dev` (5 profiles), `test_adversarial_dev_bind_address_not_an_ip` (5 values) and `test_service_environment_matches_settings`. The unchanged packet 015 tests pass, for example `test_dev_https_port_custom` and `test_published_ports`.
- AC9: `tests/test_nginx_config.py::test_dev_public_include_and_vite_host` and `test_dev_routes`. `tests/test_proxy_image.py::test_dev_proxy_public_origin` (`nginx -t` and `nginx -T` for unset, empty, public, public with a custom port and, round 2, public with port 443) and `test_adversarial_dev_proxy_public_origin_refused` (16 cases). Round 2: `test_dev_proxy_public_origin_starts` runs the proxy with the public origin on port 443 and on port 8443. It checks the listening sockets: one on 443, or one on 443 and one on 8443. Round 3: `test_dev_public_include_and_vite_host` checks that the unset `location /` equals the location before packet 066. `test_dev_proxy_public_origin` checks the written `pm-dev-vite.inc` and map file. `test_dev_proxy_vite_host_guard` runs the real Vite server of the `web-dev` image behind the real proxy, on a test network. Vite answers 403 "Blocked request" for `evil.example.net` in both cases, and for the public host without the variables. Round 5: `test_dev_proxy_long_public_host` runs the start-up check and `nginx -t` in the pinned image with a 253-character host and with three labels of 63. The `total-254` case of `test_adversarial_dev_proxy_public_origin_refused` stops the proxy. `test_dev_proxy_vite_host_guard` adds `demo.examplexorg`, which differs from the public host at the dot. Vite refuses it with 403.
- AC10: `tests/test_repo_config.py::test_dev_certs_public_host` (7 cases, with a fake `mkcert`) and `test_makefile_targets`. Round 2: `test_dev_certs_public_host_command_line` (7 cases) runs the documented form `make dev-certs PM_DEV_PUBLIC_HOST=<value>`. `test_makefile_targets` pins the target-specific `override export` line. Round 5: both `make dev-certs` tests accept 253 characters and refuse 254.
- AC11: `tests/test_workflow_docs.py::test_readme_publish_demo`, `tests/test_demo_public_origin_docs.py::test_readme_firewall_before_lan_start` (round 2: gate, `DOCKER-USER` rule, LAN bind address, start, LAN check, tunnel route), `tests/test_demo_public_origin_docs.py::test_register_records_dec51` and `test_architecture_local01_revised`. `tests/test_repo_config.py::test_requirement_documents_keep_crlf`. Round 3: `test_readme_firewall_before_lan_start` also pins `--ctorigdst`, the IPv4 rule, the systemd unit before `docker.service` and the check after each reboot. `test_readme_same_host_tunnel` pins the variant on `127.0.0.1`. Round 4: `test_readme_same_host_tunnel` pins Docker Engine 28.0.0, the version command and the fallback to step 2. `test_readme_firewall_before_lan_start` pins the backend check before the unit, the nftables path and the best-effort sentence.
- AC12: `tests/test_demo_public_origin_docs.py::test_packet_files_use_example_names` and the validation runs in the PR draft.

## Edge cases
- From spec:
  - Empty `PM_DEV_PUBLIC_ORIGIN`: `test_unset_or_empty_keeps_local_origin`, the `empty` case of `test_discovery_issuer_public_origin` and of `test_dev_proxy_public_origin`.
  - One of the two proxy variables alone: the `origin-only` and `host-only` cases of `test_adversarial_dev_proxy_public_origin_refused`.
  - `https://demo.example.org/` and `https://demo.example.org:443`: the `slash` and `default-port` cases of `test_public_origin_refused`, and the `path` and `port` proxy cases.
  - Upper case: the `upper-case` cases in the settings, the proxy and `make dev-certs` tests.
  - A new issuer gives new profiles: `test_dev_seed_accepts_public_issuer` checks that all profiles carry the public issuer.
- Additional adversarial cases:
  - Nginx injection through the host: the `semicolon` and `space` proxy cases. No value reaches the configuration (`listen 443` is absent from the output).
  - Shell injection through `make dev-certs`: the `quote` and `command` cases. The test checks that no `pwned` file exists.
  - Two origins in one value: the `two-origins` case of `test_public_origin_refused`.
  - The public issuer without the setting, or the issuer of another public origin: the `unset` and `other-origin` cases of `test_dev_seed_refuses_other_public_issuer`.
  - A look-alike Origin header (`https://demo.example.org.evil.example`): `test_csrf_follows_public_origin`.
  - A 64-character label: the `long-label` proxy case.

## Round 5 scratch runs (not committed)
- Before the round 5 change, the 253-character host failed `nginx -t` with a `map_hash` error (the bucket size is too small). The 254-character host passed the check.
- With unescaped dots in the regex, the public case of `test_dev_proxy_vite_host_guard` failed. `demo.examplexorg` reached Vite as `pm.localhost`.
- Without the total check, `check_dev_public_origin()` accepted the 254-character host.
- Every test name in the spec and in this plan now has a definition in `tests/` or `api/tests/`.

## Round 4 checks
- Round 4 changes the README runbook and its tests only. The unset case does not change.
- On this host, `docker version --format '{{.Server.Version}}'` printed `29.10.0`. `docker info --format '{{.FirewallBackend.Driver}}'` printed `iptables`.

## Round 3 scratch runs (not committed)
- With the round 2 behaviour (`Host: pm.localhost` for every request), both cases of `test_dev_proxy_vite_host_guard` failed. An unknown host got 200 instead of 403.
- Without the round 3 change of `check_dev_public_origin()`, 2 of 4 cases of `test_public_origin_error_hides_the_value` failed. The NFKC case printed the password, and the IPv6 case did not name the variable.
- Docker 29.10 on this host: a port with the host address `127.0.0.1` or `0.0.0.0` had an IPv4 listener only. A port with no host address also had an IPv6 listener.

## Round 2 scratch runs (not committed)
- Without the round 2 change of `05-pm-check-dev-public-origin.sh`, both port-443 cases failed. Nginx reported "a duplicate listen 0.0.0.0:443".
- Without the `override export` line of the Makefile, 3 of the 7 command-line cases failed: `$(id)`, `demo$(shell echo x).example.org` and `$(shell touch pwned)`.

## Runtime and rendered checks
These checks ran by hand on 2026-12-19. They are not in `make test`.
- The pinned Dex image with a nested gomplate `getenv` gave these issuers:
  - `https://pm.localhost:8443/dex` for unset and empty
  - `https://demo.example.org/dex` with the value
  - `https://pm.localhost:18443/dex` with only the port.
- The `proxy-dev` image, run as UID 101: without the variables it listened on 8443 only. With them it listened on 443 and 8443, and the include file held `listen 443 ssl;` and `server_name demo.example.org;`.
- Vite 8.4.2: `Host: demo.example.org` gave `403 Blocked request`. `pm.localhost`, `pm.localhost:8443` and `127.0.0.1` gave `200`.
- `docker compose --profile dev config` with and without the variables. The PR draft has the rendered values.

## Notes
- Flaky risks: the Docker tests start Dex and Nginx containers. They use the existing helpers of packets 003, 007 and 015, with their timeouts.
- Determinism considerations: no clock, no random value and no network outside Docker. The fake `mkcert` writes its arguments to a file in `tmp_path`.
