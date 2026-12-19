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
  - Finding 1: with `PM_DEV_HTTPS_PORT=443` and the public origin, the include file added a second `listen 443` line. Nginx refused it, and the proxy did not start. The include now holds only the `server_name` line on port 443.
  - Finding 2: the runbook started the LAN-bound proxy before the firewall rule. The new order is gate, `DOCKER-USER` rule, `dev.env`, certificate, start, LAN check, `dev-seed`, tunnel route.
  - The runbook says that Docker publishes ports through its own iptables rules, so a ufw rule does not block them.
  - Finding 3: Make expanded a command-line `PM_DEV_PUBLIC_HOST` as Make text before the check of `make dev-certs`. A target-specific `override export` with `$(value ...)` now passes the raw text.
  - Finding 4: the test plan maps AT-40, the LOCAL-02 hand-over. `make e2e-dev` is the automated evidence, and the README walk-through is the manual evidence.
  - Not done, as decided in the brief: a production issuer allowlist and a browser test through the public host.
  - The spec has the generalising check: each value from the environment or the Make command line, its check and its collisions.
  - STE: no gendered words, shorter sentences, and one sentence for each bullet of the DEC-51 answer.

## Spec
- Spec: `docs/specs/066-demo-public-origin.md`
- Test plan: `docs/test-plans/066-demo-public-origin.md`
- PR draft path: `.ai/pr-description/066-demo-public-origin.md`
- Requirements covered:
  - LOCAL-01 (C / P): the optional public origin of DEC-51. One exact issuer at a time. The production start-up checks stay
  - LOCAL-02, ID-01, CSP-01 and AC-01 (C): not changed
  - DEC-51 (C): new. This packet records it and builds it.

## Acceptance Criteria
- [x] AC1: `check_dev_public_origin()` accepts `https://demo.example.org`. It refuses `http`, a path, `/`, a query, a fragment and a port, also `:443`. It also refuses user information, an upper-case host, a wildcard, an IP address, a single-label host and a `localhost` host.
- [x] AC2: `IdentitySettings` without `PM_DEV_PUBLIC_ORIGIN` behaves as before. An empty value means "not set". With a valid value in development mode, it needs the issuer `<origin>/dex` and the callback `<origin>/auth/callback`, and `allowed_origin` is the public origin.
- [x] AC3: `IdentitySettings` refuses `PM_DEV_PUBLIC_ORIGIN` in production and in test, and in development with Okta identity mode. It refuses a public origin with another issuer or another callback, also the `pm.localhost` ones.
- [x] AC4: `development_issuers()` holds the `pm.localhost` issuer, and also `<origin>/dex` when the origin is set. `check_issuer()` refuses the public development issuer outside development mode. Production still refuses every `pm.localhost` issuer and `PM_DEV_PUBLIC_ORIGIN`.
- [x] AC5: The CSRF and Origin checks of the API accept the public origin and refuse `https://pm.localhost:8443` when the public origin is set. The sign-in callback sets the `__Host-` cookie without a `Domain` attribute.
- [x] AC6: `OperatorSettings` refuses `PM_DEV_PUBLIC_ORIGIN` outside development and checks its form. `dev-seed` accepts `https://pm.localhost:<port>/dex` and, when set, `<origin>/dex`. It refuses every other issuer, also the public issuer without the setting and the issuer of another public origin.
- [x] AC7: The Dex configuration renders the `pm.localhost` issuer and redirect URI without the variable or with an empty value. It renders `https://demo.example.org/dex` and `https://demo.example.org/auth/callback` with it. The real Dex image shows the public issuer in its discovery document.
- [x] AC8: The Compose `dev` model without the new variables equals the model of `main`, apart from the new empty variables. With them, `api-dev` gets the public issuer and callback, `proxy-dev` gets the alias and the bind address, and no other profile names the variables. Compose refuses a bind address that is not an IP address.
- [x] AC9: The development proxy without the variables passes `nginx -t` and has an empty include file. With valid values, it passes `nginx -t`, listens on 443 and on `PM_DEV_HTTPS_PORT`, and has the public `server_name`. It stops for a mismatch, for one variable alone and for a bad host. `location /` sends `Host: pm.localhost`. The server-scope headers stay. Round 2: with `PM_DEV_HTTPS_PORT=443` and the public origin, the proxy starts and has one listening socket on 443.
- [x] AC10: `make dev-certs` adds `PM_DEV_PUBLIC_HOST` to the mkcert command when it is set, and refuses a value with other characters. Round 2: this also applies to the command-line form, for a value with `$(`.
- [x] AC11: README has the published-demo runbook with `example.org` names. It names the access gate as the real protection, lists the variables and the steps in order, and explains the way back to `pm.localhost`. Round 2: the gate and a `DOCKER-USER` firewall rule come before the start with a LAN bind address. A LAN check follows the start. DEC-51 is in the decision register. LOCAL-01 and section 12.8 of ARCHITECTURE.md have dated revised notes. Both documents keep CRLF.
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
- [x] `make test`
- [x] `make security`
- Round 2 runs, on the round 2 commits:
  - `make lint`: passed.
  - `make test`: pytest 4007 passed. In the same run, Vitest failed 1 of 956 tests again. `scripts/eslint-config.test.mjs` timed out after 5 seconds, with a load average of about 10 from other jobs.
  - The test file alone passed 3 of 3 runs. The web steps of `make test` then passed: Vitest 956 passed in 41 files, the build and the no-eval check. This packet changes no file in `web/`.
  - `make security`: passed. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make e2e-dev` without the new variables: run `9de3ed5ad89e` passed, 46 passed in 3.5 minutes. The runner removed every container, network, volume and image tag of the run.
  - Scratch runs, not committed: without the change of `05-pm-check-dev-public-origin.sh`, both port-443 tests failed ("a duplicate listen 0.0.0.0:443"). Without the `override export` line, 3 of 7 command-line `make dev-certs` cases failed.
  - Rendered check: `docker compose --profile dev config` ran with the public origin on port 8443 and on port 443. Both give the public issuer and callback, the alias and the bind address `192.0.2.10`.
- Round 1 runs:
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
In this order, with the real host name and LAN address in place of the examples:
1. Set up Cloudflare Access for the host. Allow only named people.
2. Before the stack listens on a LAN address, add a `DOCKER-USER` rule that lets only the tunnel host reach the published port. A ufw rule does not block a Docker port. Skip this step when `cloudflared` runs on the stack host and the bind address stays `127.0.0.1`.
3. Add to `~/.config/pm-app/dev.env`: `PM_DEV_PUBLIC_ORIGIN=https://demo.example.org`, `PM_DEV_PUBLIC_HOST=demo.example.org` and `PM_DEV_BIND_ADDRESS=<LAN address of the stack host>`.
4. `make dev-certs PM_DEV_PUBLIC_HOST=demo.example.org`.
5. Restart the stack: `down`, then `up --build`.
6. Check from another LAN computer that the published port does not answer, and from the tunnel host that it answers.
7. Run `dev-seed` with `-e PM_ENVIRONMENT=development -e PM_DEV_PUBLIC_ORIGIN=https://demo.example.org -e PM_OIDC_ISSUER=https://demo.example.org/dex`.
8. Route the tunnel to `https://<bind address>:8443`, with no TLS verification and the original `Host` header.
9. Open the public origin. Cloudflare Access asks first, then Dex.
The README runbook has the commands and the way back to `pm.localhost`.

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
- A bind address other than `127.0.0.1` without the `DOCKER-USER` rule opens the stack to the LAN without the gate. The rule does not stay after a host restart unless the operator makes it permanent.
- In production, an issuer `https://<any host>/dex` without `PM_DEV_PUBLIC_ORIGIN` looks like a real issuer. Production refuses only the known development values, as before.
- The public issuer gives the synthetic users new profiles. On the current development database, the new `owner` and `viewer` do not get the fixture grants.
- The 443 listener inside the container relies on the Docker default `net.ipv4.ip_unprivileged_port_start=0`. A daemon with another default stops the proxy with a clear bind error, only when the public origin is set.
- The development proxy has no HSTS and no CSP header, as before. The tunnel edge can add HSTS.

## Follow-ups
- Move the access fixture and the demo data to the profiles of the current issuer, or document a fresh database for each issuer change.

## Questions for David
- The public issuer gives the synthetic users new identities (ID-01). The demo database already holds the `pm.localhost` fixture. Which option do you prefer for the published demo?
  - A: a fresh development database for the published demo (we recommend this, no code change).
  - B: a follow-up packet that makes `dev-seed` attach the fixture to the profiles of the current issuer.
  - C: accept that the new `owner` and `viewer` have no fixture grants.
- DEC-51 names one variable. Compose needs the bare host too, so this packet adds `PM_DEV_PUBLIC_HOST`, checked against the origin. Is the second variable acceptable, or do you prefer one host variable with a derived origin?
