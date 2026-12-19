# feat(dev): serve the demo on one public origin (packet 066)

## Summary
- David chose this packet on 2026-12-19. The decision is DEC-51. DEC-50 is reserved for packet 061.
- The development stack can serve one configured public HTTPS origin instead of `https://pm.localhost:<port>`. The use is a demo through a tunnel, behind an access gate that the operator runs.
- New variables of the `dev` profile:
  - `PM_DEV_PUBLIC_ORIGIN`, for example `https://demo.example.org`. The browser origin, the Dex issuer `<origin>/dex` and the callback `<origin>/auth/callback` use it.
  - `PM_DEV_PUBLIC_HOST`, the bare host name. Compose cannot cut the scheme from the origin, and the network alias needs the host. The proxy refuses a mismatch.
  - `PM_DEV_BIND_ADDRESS`, the host address of the published port. The default stays `127.0.0.1`.
- Rules of the API:
  - The origin must be exactly `https://<lower-case DNS name>`, with no path, no port and no query. IP addresses, wildcards and `localhost` names are refused.
  - With the origin, the issuer and the callback must use it. `allowed_origin`, the CSRF and Origin checks and the `__Host-` cookie follow.
  - Production and test refuse the variable at start-up. Production still refuses the `pm.localhost` issuers and development identity mode.
- `dev-seed` accepts the `pm.localhost` issuer and, when the origin is set, exactly `<origin>/dex`.
- The development proxy:
  - A start-up check writes an include file. It is empty without the variables. With them, it holds `listen 443 ssl;` and `server_name <host>;`.
  - The 443 listener is inside the container only. `api-dev` reaches the public issuer through the Compose network alias, not through the internet.
  - `location /` sends `Host: pm.localhost` to Vite. Vite 8.4.2 refuses an unknown host with `403 Blocked request`.
- `make dev-certs PM_DEV_PUBLIC_HOST=<host>` adds the host to the mkcert certificate. The API checks the issuer certificate with the mkcert root.
- Documents:
  - the README runbook "Publish the demo behind an access gate"
  - DEC-51 in the decision register
  - LOCAL-01 and sections 12.3, 12.8 and 19 of ARCHITECTURE.md. Both CRLF documents keep CRLF.

- Round 2 (Codex review of `e7ee3f1`):
  - Point 1: with `PM_DEV_HTTPS_PORT=443` and the public origin, the include file added a second `listen 443` line. Nginx refused it, and the proxy did not start. The include now holds only the `server_name` line on port 443.
  - Point 2: the runbook started the LAN-bound proxy before the firewall rule. The new order is gate, `DOCKER-USER` rule, `dev.env`, certificate, start, LAN check, `dev-seed`, tunnel route.
  - The runbook says that Docker publishes ports through its own iptables rules, so a ufw rule does not block them.
  - Point 3: Make expanded a command-line `PM_DEV_PUBLIC_HOST` as Make text before the check of `make dev-certs`. A target-specific `override export` with `$(value ...)` now passes the raw text.
  - Point 4: the test plan maps AT-40, the LOCAL-02 hand-over. `make e2e-dev` is the automated evidence, and the README walk-through is the manual evidence.
  - Not done, as decided in the brief: a production issuer allowlist and a browser test through the public host.
  - The spec has the generalising check: each value from the environment or the Make command line, its check and its collisions.
  - STE: no gendered words, shorter sentences, and one sentence for each bullet of the DEC-51 answer.
- Round 3 (Codex review of `358c8da`):
  - Point 1: round 2 sent `Host: pm.localhost` to Vite for every request, so Vite let every unknown host name in. A `map` now rewrites the configured public host only.
  - Without the variables, `location /` includes the proxy snippet as before packet 066. A test runs the real Vite server behind the real proxy: an unknown host still gets 403.
  - Point 2: the `DOCKER-USER` rule matches the bind address and the port with `--ctorigdst` and `--ctorigdstport`, on every interface. A systemd unit loads it before `docker.service`, because the proxy restarts after a reboot.
  - The bind address is IPv4. Docker 29.10 on this host published an IPv4 host address with no IPv6 listener.
  - Point 3: the validation section records the split results of `make test` as they are. The box is checked only for a passing full run.
  - Point 4: `check_dev_public_origin()` replaces a parse error of `urlsplit()` with its own message, so a pasted password does not reach the operator output.
  - Point 5: the runbook shows the tunnel on the stack host: `127.0.0.1`, no firewall step, and `https://127.0.0.1:8443` for the check and the route.
  - The spec has the round 3 unset-case check: each change for the case without the variables, with the test that pins the old behaviour.
- Round 4 (Codex review of `be813e0`, David PM-172 A). The runbook and its tests change, and no code changes:
  - Point 1: the tunnel on the stack host needs Docker Engine 28.0.0 or later. An older engine lets the same network segment reach a loopback port, so the operator then uses the firewall procedure.
  - Point 2: step 2 checks the firewall backend first. The `DOCKER-USER` steps apply to `iptables` only. For `nftables`, the operator adds an equivalent rule and checks from another LAN host after step 6.
  - The runbook says once that the firewall steps are best effort and that Cloudflare Access is the real control.
- Round 5 (Codex review of `ad14f6b`, Hermes PM-176 A):
  - Point 1: the proxy check writes the public host as an anchored regex with escaped dots in `server_name` and in the Vite map. A 253-character host no longer stops `nginx -t`.
  - Point 2: the API check, the proxy check and `make dev-certs` refuse a host over 253 characters. The messages do not repeat the value.
  - Point 3: the AC5 test guidance names `test_sign_in_through_public_dex`. Every other test name in the spec and the test plan exists.
  - Point 4: this draft no longer copies the procedure. It points to the README runbook.

## Spec
- Spec: `docs/specs/066-demo-public-origin.md`
- Test plan: `docs/test-plans/066-demo-public-origin.md`
- PR draft path: `.ai/pr-description/066-demo-public-origin.md`
- Requirements covered:
  - LOCAL-01 (C / P): the optional public origin of DEC-51. One exact issuer at a time. The production start-up checks stay
  - LOCAL-02, ID-01, CSP-01 and AC-01 (C): not changed
  - DEC-51 (C): new. This packet records it and builds it.

## Acceptance Criteria
- [x] AC1: `check_dev_public_origin()` accepts `https://demo.example.org`. It refuses `http`, a path, `/`, a query, a fragment and a port, also `:443`. It also refuses user information, an upper-case host, a wildcard, an IP address, a single-label host and a `localhost` host. Round 3: the error message never repeats the value. Round 5: a host of 253 characters passes, and a host of 254 characters is refused.
- [x] AC2: `IdentitySettings` without `PM_DEV_PUBLIC_ORIGIN` behaves as before. An empty value means "not set". With a valid value in development mode, it needs the issuer `<origin>/dex` and the callback `<origin>/auth/callback`, and `allowed_origin` is the public origin.
- [x] AC3: `IdentitySettings` refuses `PM_DEV_PUBLIC_ORIGIN` in production and in test, and in development with Okta identity mode. It refuses a public origin with another issuer or another callback, also the `pm.localhost` ones.
- [x] AC4: `development_issuers()` holds the `pm.localhost` issuer, and also `<origin>/dex` when the origin is set. `check_issuer()` refuses the public development issuer outside development mode. Production still refuses every `pm.localhost` issuer and `PM_DEV_PUBLIC_ORIGIN`.
- [x] AC5: The CSRF and Origin checks of the API accept the public origin and refuse `https://pm.localhost:8443` when the public origin is set. The sign-in callback sets the `__Host-` cookie without a `Domain` attribute.
- [x] AC6: `OperatorSettings` refuses `PM_DEV_PUBLIC_ORIGIN` outside development and checks its form. `dev-seed` accepts `https://pm.localhost:<port>/dex` and, when set, `<origin>/dex`. It refuses every other issuer, also the public issuer without the setting and the issuer of another public origin.
- [x] AC7: The Dex configuration renders the `pm.localhost` issuer and redirect URI without the variable or with an empty value. It renders `https://demo.example.org/dex` and `https://demo.example.org/auth/callback` with it. The real Dex image shows the public issuer in its discovery document.
- [x] AC8: The Compose `dev` model without the new variables equals the model of `main`, apart from the new empty variables. With them, `api-dev` gets the public issuer and callback, `proxy-dev` gets the alias and the bind address, and no other profile names the variables. Compose refuses a bind address that is not an IP address.
- [x] AC9: The development proxy without the variables passes `nginx -t` and has an empty include file. With valid values, it passes `nginx -t`, listens on 443 and on `PM_DEV_HTTPS_PORT`, and has the public `server_name`. It stops for a mismatch, for one variable alone and for a bad host. The server-scope headers stay. Round 3: `location /` sends `Host: pm.localhost` to Vite for the public host only. Without the variables, `location /` equals the location before packet 066. Vite refuses an unknown host name in both cases. Round 2: with `PM_DEV_HTTPS_PORT=443` and the public origin, the proxy starts and has one listening socket on 443. Round 5: the public host is an anchored regex with escaped dots in `server_name` and in the map. A 253-character host passes `nginx -t`, and a 254-character host stops the proxy.
- [x] AC10: `make dev-certs` adds `PM_DEV_PUBLIC_HOST` to the mkcert command when it is set, and refuses a value with other characters. Round 2: this also applies to the command-line form, for a value with `$(`. Round 5: it refuses a value over 253 characters.
- [x] AC11: README has the published-demo runbook with `example.org` names. It names the access gate as the real protection, lists the variables and the steps in order, and explains the way back to `pm.localhost`. Round 2: the gate and a `DOCKER-USER` firewall rule come before the start with a LAN bind address. A LAN check follows the start. Round 3: the rule matches the bind address and the port, and loads before Docker at boot. The runbook shows the tunnel on the stack host. DEC-51 is in the decision register. LOCAL-01 and section 12.8 of ARCHITECTURE.md have dated revised notes. Both documents keep CRLF. Round 4: the loopback variant needs Docker Engine 28.0.0 or later. The `DOCKER-USER` steps apply to the iptables backend only, and the runbook calls the firewall steps best effort.
- [x] AC12: `make lint`, `make test`, `make security`, `make precommit` and `make e2e-dev` pass. The e2e stack runs without the new variables. No real host name or address of David is in the repository.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The published demo exposes public synthetic credentials, including the service administrator. DEC-51 makes the operator-run access gate the protection. The runbook sets up the gate before the tunnel route. The repository cannot enforce the gate.
  - `PM_DEV_BIND_ADDRESS` other than `127.0.0.1` opens the stack to that network without the gate. The runbook asks for a host firewall rule for the tunnel host.
  - The API rules do not get weaker: one issuer, one callback and one browser origin at a time. No wildcard and no list.
  - The host reaches the Nginx configuration only after the label check of the start-up script. Compose refuses a bind address that is not an IP address. `make dev-certs` reads the host from the environment and refuses other characters.
  - No real host name, IP address or tunnel detail is in the diff. `test_packet_files_use_example_names` and `test_readme_publish_demo` check the packet files and the runbook.

## Validation
- [x] `make lint`
- [x] `make test`: checked for the full runs of rounds 3, 4 and 5. In rounds 1 and 2, no full run passed. Refer to the split results below.
- [x] `make security`
- Round 5 runs, on the round 5 commits:
  - `make lint`: passed.
  - Full `UV_NO_SYNC=1 make test`: passed. pytest 4022 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
  - `make security`: passed. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make e2e-dev` without the new variables: run `ef26e771a715` passed, 46 passed in 3.4 minutes. The runner removed every container, network, volume and image tag of the run.
  - Scratch runs, not committed: before the fix, the 253-character host failed `nginx -t` and the 254-character host passed the proxy check. With unescaped dots, the public guard case failed on `demo.examplexorg`. Without the total check, the API accepted 254 characters.
- Round 4 runs, on the round 4 commits:
  - `make lint`: passed.
  - Full `UV_NO_SYNC=1 make test`: passed. pytest 4014 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed.
  - `make security`: passed. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make e2e-dev` without the new variables: run `966461b7baae` passed, 46 passed in 3.9 minutes. The runner removed every container, network, volume and image tag of the run.
- Round 3 runs, on the round 3 commits:
  - `make lint`: passed.
  - First full `make test`: pytest failed 1 test and passed 4013. `test_packet_files_use_example_names` refused `evil.example.net`, a reserved example name in the new test plan text. Vitest did not run, because pytest failed first.
  - The test now allows the reserved example domains of RFC 2606. The fix is in its own commit.
  - Second full `UV_NO_SYNC=1 make test`: passed. pytest 4014 passed. Vitest 956 passed in 41 files. The build and the no-eval check passed. The load average was from 4 to 6.
  - `make security`: passed. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make e2e-dev` without the new variables: run `2b5055fdcb73` passed, 46 passed in 4.0 minutes. The runner removed every container, network, volume and image tag of the run.
  - The Vite guard test made its own network and two containers. The test removed them, and none remains.
  - Scratch runs, not committed: with the round 2 Vite behaviour, both cases of `test_dev_proxy_vite_host_guard` failed. Without the round 3 origin check, 2 of 4 cases of `test_public_origin_error_hides_the_value` failed.
- Round 2 runs, on the round 2 commits. No full `make test` passed in this round:
  - `make lint`: passed.
  - `make test`: pytest 4007 passed. In the same run, Vitest failed 1 of 956 tests again. `scripts/eslint-config.test.mjs` timed out after 5 seconds, with a load average of about 10 from other jobs.
  - The test file alone passed 3 of 3 runs. The web steps of `make test` then passed: Vitest 956 passed in 41 files, the build and the no-eval check. This packet changes no file in `web/`.
  - `make security`: passed. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make e2e-dev` without the new variables: run `9de3ed5ad89e` passed, 46 passed in 3.5 minutes. The runner removed every container, network, volume and image tag of the run.
  - Scratch runs, not committed: without the change of `05-pm-check-dev-public-origin.sh`, both port-443 tests failed ("a duplicate listen 0.0.0.0:443"). Without the `override export` line, 3 of 7 command-line `make dev-certs` cases failed.
  - Rendered check: `docker compose --profile dev config` ran with the public origin on port 8443 and on port 443. Both give the public issuer and callback, the alias and the bind address `192.0.2.10`.
- Round 1 runs. No full `make test` passed in this round:
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree. `npm ci` filled `web/node_modules` and `e2e/node_modules` from the lock files. No dependency changed.
- `make lint`: passed. Ruff found no issue. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
- `make test`: pytest 3996 passed. In the same run, Vitest failed 1 of 956 tests: `scripts/eslint-config.test.mjs` hit its 5-second timeout under a machine load of 11. This packet changes no file in `web/`.
- The web steps of `make test` ran again: Vitest 956 passed in 41 files. The build and the no-eval check passed.
- The first `make test` run found one inventory gap: `ENV_NAMES` in `tests/test_web_config.py` needed `PM_DEV_PUBLIC_ORIGIN`. The fix is in its own commit.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev` without the new variables: run `63d7ba5128e8` passed, 46 passed in 3.4 minutes. The runner removed every container, network, volume and image tag of the run.
- An earlier `make e2e-dev` run, `7c40ad963a40`, stopped after 44 passed tests. Docker sent SIGKILL to all six containers of the run in the same second, from outside the runner. Another job on the host possibly ran `make e2e-clean`. The runner then removed what was left of its run.
- `.github/scripts/validate_pr.py` passed on this PR draft as the PR body.

## Rendered check with `PM_DEV_PUBLIC_ORIGIN=https://demo.example.org`
The real development stack was not started.
- `docker compose --profile dev config`, with `PM_DEV_PUBLIC_HOST=demo.example.org` and `PM_DEV_BIND_ADDRESS=192.0.2.10`:
  - `dex`: `PM_DEV_PUBLIC_ORIGIN: https://demo.example.org`.
  - `api-dev`: `PM_OIDC_ISSUER: https://demo.example.org/dex`, `PM_OIDC_REDIRECT_URI: https://demo.example.org/auth/callback`.
  - `proxy-dev`: aliases `pm.localhost` and `demo.example.org`. Port `192.0.2.10:8443` to `8443`.
  - The profiles `prod`, `operator` and `migrate` name no new variable.
- Without the variables, the `dev` model differs from `main` only by three empty variables.
- Dex (`gomplate` in the pinned Dex image): `issuer: https://demo.example.org/dex` and the redirect URI `https://demo.example.org/auth/callback`.
- Round 2: with `PM_DEV_HTTPS_PORT=443`, `test_dev_proxy_public_origin_starts` ran the proxy as UID 101 with one listening socket on 443.
- Nginx (`proxy-dev` image run as UID 101): the include file held `listen 443 ssl;` and `server_name demo.example.org;`. The proxy listened on 443 and 8443. Without the variables, the file was empty and the proxy listened on 8443 only.
- API settings from the rendered `api-dev` environment: issuer, callback and allowed origin are the public values. With `PM_ENVIRONMENT=test`, the settings refuse `PM_DEV_PUBLIC_ORIGIN`. With `production`, they refuse development identity mode first.

## What David needs to publish the demo
- Cloudflare Access in front of the tunnel is required. It is the real control, because the synthetic users and their passwords are public.
- Follow the README section "Publish the demo behind an access gate", in its order. It is the one copy of the procedure, with the Docker version and firewall backend checks.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The access gate is outside the repository. A tunnel route without the gate publishes public administrator credentials.
- A bind address other than `127.0.0.1` without the `DOCKER-USER` rule opens the stack to the LAN without the gate. The runbook loads the rule from a systemd unit before Docker. An unusual Docker setup without `DOCKER-USER` (the nftables firewall backend) needs an equivalent rule.
- In production, an issuer `https://<any host>/dex` without `PM_DEV_PUBLIC_ORIGIN` looks like a real issuer. Production refuses only the known development values, as before.
- The public issuer gives the synthetic users new profiles. On the current development database, the new `owner` and `viewer` do not get the fixture grants.
- The 443 listener inside the container relies on the Docker default `net.ipv4.ip_unprivileged_port_start=0`. A daemon with another default stops the proxy with a clear bind error, only when the public origin is set.
- The development proxy has no HSTS and no CSP header, as before. The tunnel edge can add HSTS.

## Follow-ups
- Hardening option: let `cloudflared` check the origin certificate with `caPool` (the mkcert root) and `originServerName`, instead of `noTLSVerify`.
- A test that reads the Dex discovery document through the real proxy at the public host.
- Move the access fixture and the demo data to the profiles of the current issuer, or document a fresh database for each issuer change.

## Questions for David
- The public issuer gives the synthetic users new identities (ID-01). The demo database already holds the `pm.localhost` fixture. Which option do you prefer for the published demo?
  - A: a fresh development database for the published demo (we recommend this, no code change).
  - B: a follow-up packet that makes `dev-seed` attach the fixture to the profiles of the current issuer.
  - C: accept that the new `owner` and `viewer` have no fixture grants.
- DEC-51 names one variable. Compose needs the bare host too, so this packet adds `PM_DEV_PUBLIC_HOST`, checked against the origin. Is the second variable acceptable, or do you prefer one host variable with a derived origin?
