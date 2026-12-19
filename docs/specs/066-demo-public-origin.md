# Demo public origin

**Spec file:** `docs/specs/066-demo-public-origin.md`  
**Spec slug:** demo-public-origin  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-19

## Problem statement
- David wants to publish the demo of the development stack through a Cloudflare Tunnel that David runs, behind Cloudflare Access.
- Today the development stack serves one origin only, `https://pm.localhost:<port>`. The Dex issuer, the callback, the browser origin check and the proxy all use that name.
- A browser on the internet cannot reach `pm.localhost`. So the published demo needs one other HTTPS origin, for example `https://demo.example.org`.
- Goal: the development stack serves one configured public origin as an alternative to `https://pm.localhost:<port>`. Without the setting, everything works as before. Production and test rules do not change.
- David chose this packet on 2026-12-19. The decision is DEC-51 (refer to "Decision DEC-51").
- Round 2 (Codex review of `e7ee3f1`):
  - Point 1: with `PM_DEV_HTTPS_PORT=443` and the public origin, the proxy got two `listen 443` lines and did not start.
  - Point 2: the runbook started the LAN-bound proxy before the firewall rule. A ufw rule also does not block a Docker port.
  - Point 3: Make expanded a command-line `PM_DEV_PUBLIC_HOST` as Make text before the check of `make dev-certs`.
  - Point 4: the test plan did not map AT-40.
- Round 3 (Codex review of `358c8da`):
  - Point 1: the proxy sent `Host: pm.localhost` to Vite for every request, also without the public origin. Vite then let every unknown host name in.
  - Point 2: the `DOCKER-USER` example matched every destination with port 8443 on one interface, and it did not stay after a reboot. The proxy restarts after a reboot.
  - Point 3: the PR draft checked `make test`, but only a separate web run passed.
  - Point 4: a parse error of `urlsplit()` can repeat the authority of the value, with pasted credentials.
  - Point 5: the runbook did not show the tunnel on the stack host with `127.0.0.1`.

## Decision DEC-51
David Tidey decided this on 2026-12-19. The approver is David Tidey. This packet records it in `docs/requirements/07-decision-register.md`, section 5.29. DEC-50 is reserved for packet 061.

- In development mode only, the operator can set one extra public origin, `PM_DEV_PUBLIC_ORIGIN`, for example `https://demo.example.org`.
- The value has no path and no query. It uses `https` and the default port only.
- When it is set, the browser origin, the Dex issuer (`<origin>/dex`) and the callback (`<origin>/auth/callback`) all use it.
- When it is not set, everything works as now on `https://pm.localhost:<port>`.
- Production and test refuse `PM_DEV_PUBLIC_ORIGIN` at start-up. Production still refuses every development issuer.
- The published demo runs only behind an access gate that the operator runs, for example Cloudflare Access.
- The synthetic Dex users and their passwords are public in this repository. So the access gate is the real protection.
- No real host name, IP address or Cloudflare detail of David goes into the repository. Documents and tests use `example.org` names.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| LOCAL-01 | C / P | ARCHITECTURE.md, section 12.8 | Adds the optional public origin of DEC-51. The issuer stays one exact issuer at a time. The production start-up checks stay. Revised note in the document |
| LOCAL-02 | C / P | ARCHITECTURE.md, section 12.8 | Not changed. The clean-checkout start without the new variables works as before |
| ID-01 | C | ARCHITECTURE.md, section 4 | Not changed. The same Authlib flow, token validation and profile mapping run with the public issuer |
| CSP-01 | C | ARCHITECTURE.md, section 9.4 | Not changed. The development proxy keeps its headers. The production CSP does not change |
| AC-01 | C | 03-access-control.md | Not changed. A user who signs in without `dev-seed` is a Portfolio viewer |
| DEC-51 | C | 07-decision-register.md | New. This packet records it and builds it |

## Scope
In scope:
- This spec, the test plan and the PR draft.
- `api/src/pm/config.py`: the setting `PM_DEV_PUBLIC_ORIGIN`, its check, the development issuers and the issuer and callback rules.
- `api/src/pm/operator/dev_seed.py` and `api/src/pm/operator/__main__.py`: `dev-seed` accepts the issuer of the configured public origin.
- `deploy/dex/config.dev.yaml`: the issuer and the redirect URI come from the environment.
- `deploy/compose/compose.yaml`, `dev` profile only: the new variables, the network alias and the bind address of the published port.
- `deploy/nginx/dev.conf.template`, a new start-up check `deploy/nginx/05-pm-check-dev-public-origin.sh` and its `COPY` line in `Dockerfile`.
- `Makefile`: `make dev-certs` adds the public host name to the mkcert certificate when it is set.
- README: a section for the published demo, which is also the operator runbook for it. Updates of the variable table and of "Operator commands".
- ARCHITECTURE.md (CRLF): LOCAL-01, section 12.3 and section 12.8, with dated revised notes. The change log of section 19.
- 07-decision-register.md (CRLF): DEC-51.
- Tests, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Production identity (Okta, Entra), sessions in production and the CSP policy.
- `web/src/`, `e2e/tests/`, `docs/design/`, migrations, `.github/` and new dependencies.
- The tunnel and the access gate themselves. The operator sets them up outside this repository.
- A list of origins, a wildcard origin or two origins at the same time.
- Moving the access fixture and the demo data to the profiles of a new issuer. Refer to "Follow-ups".
- Starting or changing the running demo stack of David.

## Assumptions
- Docker Compose cannot cut the scheme from a value. Compose interpolation has no prefix removal, so `${PM_DEV_PUBLIC_ORIGIN#https://}` is an error. The network alias of the proxy therefore needs the bare host name in its own variable, `PM_DEV_PUBLIC_HOST`. The proxy start-up check refuses a host that is not the host of `PM_DEV_PUBLIC_ORIGIN`.
- The tunnel connects to `https://<LAN address of the stack host>:<port>` and does not verify the certificate. The mkcert certificate is therefore fine for the tunnel.
- The API in `api-dev` verifies the issuer certificate with the mkcert root. So the mkcert certificate must also name the public host. `make dev-certs` adds it.
- The Vite development server (8.4.2) refuses a request with an unknown `Host` header with status 403 ("Blocked request"). It allows `localhost`, `*.localhost` and IP addresses. Round 3: the development proxy sends `Host: pm.localhost` to Vite for the public host only. Every other request keeps its own `Host`, so Vite still refuses an unknown host name.
- Docker sets `net.ipv4.ip_unprivileged_port_start=0` in a container by default. Then the Nginx user 101 can listen on port 443 inside the container. The value was `0` in the pinned Nginx image on this host.
- The issuer is part of the identity of a user (ID-01). A new issuer gives the synthetic users new profiles, as a port change does. Refer to "Edge cases".

## Proposed behavior / API
### Public interface
- New operator variables of the Compose `dev` profile:

| Variable | Default | Use |
|---|---|---|
| `PM_DEV_PUBLIC_ORIGIN` | not set | The one public origin, `https://<host name>`. It replaces `https://pm.localhost:<port>` as the browser origin, the issuer base and the callback base |
| `PM_DEV_PUBLIC_HOST` | not set | The host name of `PM_DEV_PUBLIC_ORIGIN`, for example `demo.example.org`. Set both or neither |
| `PM_DEV_BIND_ADDRESS` | `127.0.0.1` | The host address of the published port of `proxy-dev`. Compose refuses a value that is not an IP address |

- `pm.config`:
  - `check_dev_public_origin(value)`: the DEC-51 form check.
  - `development_issuers(public_origin)`: the known development issuers. They are the `pm.localhost` issuer and, when set, `<public origin>/dex`.
  - `check_issuer(issuer, environment, mode, public_origin=None)`: uses `development_issuers()`.
  - `IdentitySettings.dev_public_origin` and `OperatorSettings.dev_public_origin`, from `PM_DEV_PUBLIC_ORIGIN`. An empty value means "not set".
- `pm.operator.dev_seed.is_dex_issuer(issuer, public_origin=None)`.
- `deploy/nginx/05-pm-check-dev-public-origin.sh`: the proxy start-up check. It writes `/etc/nginx/conf.d/pm-dev-public.inc`.

### The form of `PM_DEV_PUBLIC_ORIGIN`
The value is accepted only when all these rules are true:
- It passes `check_https_url()`: the scheme is `https`, it has a host, no user information, no fragment and no query.
- It is exactly `https://<host>`. So it has no path, not even `/`, and no port, not even `:443`.
- The host is a lower-case DNS name with at least two labels. Each label has 1 to 63 characters from `a-z`, `0-9` and `-`, and does not start or end with `-`.
- The last label starts with a letter. So an IPv4 address is refused. An IPv6 address and a `*` wildcard fail the character rule.
- The host is not `localhost` and does not end with `.localhost`.
- Round 5: the host has at most 253 characters, the DNS limit for the whole name.

### The rules of the API (`IdentitySettings`)
- Not set: no change.
- Set: the API refuses to start unless all these rules are true:
  - `PM_ENVIRONMENT=development` and `PM_IDENTITY_MODE=development`. Production and test refuse the variable.
  - The value has the form above.
  - `PM_OIDC_ISSUER` is exactly `<origin>/dex`.
  - `PM_OIDC_REDIRECT_URI` is exactly `<origin>/auth/callback`.
- The browser origin (`allowed_origin`) is the origin of the callback URL, as before. So the CSRF and Origin checks, the WebSocket Origin check and the `__Host-` cookie follow the public origin. The cookie has no `Domain` attribute, so it belongs to the public host only.
- With the setting, `https://pm.localhost:<port>` is not a working sign-in origin. One issuer and one callback apply at a time.

### The rules of `dev-seed` (`OperatorSettings`)
- `OperatorSettings` refuses `PM_DEV_PUBLIC_ORIGIN` unless `PM_ENVIRONMENT=development`, and checks its form.
- `dev-seed` accepts the issuer `https://pm.localhost:<port>/dex`, as before.
- When `PM_DEV_PUBLIC_ORIGIN` is set, `dev-seed` also accepts exactly `<origin>/dex`. It refuses every other issuer.
- The `operator` service does not forward `PM_DEV_PUBLIC_ORIGIN` from the env file. The operator passes it with `-e` to `dev-seed` only. So the other operator commands, which default to production, do not stop.

### Dex
- The issuer is `{{ getenv "PM_DEV_PUBLIC_ORIGIN" (print "https://pm.localhost:" (getenv "PM_DEV_HTTPS_PORT" "8443")) }}/dex`.
- The redirect URI uses the same base with `/auth/callback`.
- gomplate `getenv` returns the default for an unset or an empty variable. A run of the pinned Dex image showed this.

### Compose, `dev` profile
- `dex` gets `PM_DEV_PUBLIC_ORIGIN`, default empty.
- `api-dev` gets `PM_DEV_PUBLIC_ORIGIN`, default empty. Its issuer is `${PM_DEV_PUBLIC_ORIGIN:-https://pm.localhost:${PM_DEV_HTTPS_PORT:-8443}}/dex`. Its callback uses the same base.
- `proxy-dev` gets `PM_DEV_PUBLIC_ORIGIN` and `PM_DEV_PUBLIC_HOST`, default empty.
- `proxy-dev` has the network alias `${PM_DEV_PUBLIC_HOST:-pm.localhost}` in addition to `pm.localhost`. Compose removes the duplicate when the variable is not set. So `api-dev` reaches the public issuer through the proxy on the Compose network, not through the internet.
- The published port of `proxy-dev` uses `host_ip: ${PM_DEV_BIND_ADDRESS:-127.0.0.1}`.
- No other profile gets the new variables.

### Development proxy
- The template gets one new line in the server block: `include /etc/nginx/conf.d/pm-dev-public.inc;`.
- The start-up check `05-pm-check-dev-public-origin.sh` runs before the template step:
  - Both variables empty: it writes an empty `pm-dev-public.inc`.
  - The check stops the proxy with a message in these cases:
    - Only one of the two variables is set.
    - The host is not a valid public host name.
    - The origin is not `https://<host>`.
  - Both valid: it writes `listen 443 ssl;` and `server_name <host>;` into `pm-dev-public.inc`.
  - Round 2: with `PM_DEV_HTTPS_PORT=443`, the template already listens on 443. The file then holds only the `server_name` line.
- The `listen 443` is in the container only. Compose does not publish it. `api-dev` uses it to reach `https://<host>/dex`.
- Round 3: `location /` includes `pm-dev-vite.inc`, which the start-up check writes. Without the variables, the file holds `include /etc/nginx/snippets/proxy.conf;`, as before packet 066. With them, a `map` in `pm-dev-public-map.conf` gives `pm.localhost` for the public host and `$host` for every other host.
- The other locations keep `Host $host`, `X-Forwarded-Proto https` and `X-Forwarded-For $remote_addr` from `snippets/proxy.conf`.
- The headers `X-Content-Type-Options` and `Referrer-Policy` stay at server scope. The development proxy has no HSTS and no CSP header now, and this packet adds none.

### `make dev-certs`
- `make dev-certs PM_DEV_PUBLIC_HOST=demo.example.org` adds the host name to the mkcert certificate.
- Without the variable, the command is the same as before.
- A value with a character outside `a-z`, `0-9`, `.` and `-` stops the target before mkcert runs.
- Round 2: a target-specific `override export` passes the raw command-line text to the recipe. Make does not expand `$(...)` in the value first.

### Inputs / outputs
- Inputs: the three new variables.
- Outputs: the rendered Dex configuration, the rendered Compose model, the Nginx configuration and the API settings.
- Error handling:
  - The API and the operator commands raise a settings `ValueError`. The message names `PM_DEV_PUBLIC_ORIGIN`. Pydantic hides the input value (`hide_input_in_errors`).
  - The proxy start-up check writes the variable names to standard error and exits with status 1.
  - `make dev-certs` writes a message and stops with status 1.

### Examples
```text
# dev.env, published demo
PM_DEV_PUBLIC_ORIGIN=https://demo.example.org
PM_DEV_PUBLIC_HOST=demo.example.org
PM_DEV_BIND_ADDRESS=192.0.2.10
```

```bash
make dev-certs PM_DEV_PUBLIC_HOST=demo.example.org
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm \
  -e PM_ENVIRONMENT=development -e PM_DEV_PUBLIC_ORIGIN=https://demo.example.org \
  -e PM_OIDC_ISSUER=https://demo.example.org/dex operator dev-seed
```

## Acceptance criteria
- AC1: `check_dev_public_origin()` accepts `https://demo.example.org`. It refuses `http`, a path, `/`, a query, a fragment and a port, also `:443`. It also refuses user information, an upper-case host, a wildcard, an IP address, a single-label host and a `localhost` host. Round 3: the error message never repeats the value. Round 5: a host of 253 characters passes, and a host of 254 characters is refused.
- AC2: `IdentitySettings` without `PM_DEV_PUBLIC_ORIGIN` behaves as before. An empty value means "not set". With a valid value in development mode, it needs the issuer `<origin>/dex` and the callback `<origin>/auth/callback`, and `allowed_origin` is the public origin.
- AC3: `IdentitySettings` refuses `PM_DEV_PUBLIC_ORIGIN` in production and in test, and in development with Okta identity mode. It refuses a public origin with another issuer or another callback, also the `pm.localhost` ones.
- AC4: `development_issuers()` holds the `pm.localhost` issuer, and also `<origin>/dex` when the origin is set. `check_issuer()` refuses the public development issuer outside development mode. Production still refuses every `pm.localhost` issuer and `PM_DEV_PUBLIC_ORIGIN`.
- AC5: The CSRF and Origin checks of the API accept the public origin and refuse `https://pm.localhost:8443` when the public origin is set. The sign-in callback sets the `__Host-` cookie without a `Domain` attribute.
- AC6: `OperatorSettings` refuses `PM_DEV_PUBLIC_ORIGIN` outside development and checks its form. `dev-seed` accepts `https://pm.localhost:<port>/dex` and, when set, `<origin>/dex`. It refuses every other issuer, also the public issuer without the setting and the issuer of another public origin.
- AC7: The Dex configuration renders the `pm.localhost` issuer and redirect URI without the variable or with an empty value. It renders `https://demo.example.org/dex` and `https://demo.example.org/auth/callback` with it. The real Dex image shows the public issuer in its discovery document.
- AC8: The Compose `dev` model without the new variables equals the model of `main`, apart from the new empty variables. With them, `api-dev` gets the public issuer and callback, `proxy-dev` gets the alias and the bind address, and no other profile names the variables. Compose refuses a bind address that is not an IP address.
- AC9: The development proxy without the variables passes `nginx -t` and has an empty include file. With valid values, it passes `nginx -t`, listens on 443 and on `PM_DEV_HTTPS_PORT`, and has the public `server_name`. It stops for a mismatch, for one variable alone and for a bad host. The server-scope headers stay. Round 3: `location /` sends `Host: pm.localhost` to Vite for the public host only. Without the variables, `location /` equals the location before packet 066. Vite refuses an unknown host name in both cases. Round 2: with `PM_DEV_HTTPS_PORT=443` and the public origin, the proxy starts and has one listening socket on 443. Round 5: the public host is an anchored regex with escaped dots in `server_name` and in the map. A 253-character host passes `nginx -t`, and a 254-character host stops the proxy.
- AC10: `make dev-certs` adds `PM_DEV_PUBLIC_HOST` to the mkcert command when it is set, and refuses a value with other characters. Round 2: this also applies to the command-line form, for a value with `$(`. Round 5: it refuses a value over 253 characters.
- AC11: README has the published-demo runbook with `example.org` names. It names the access gate as the real protection, lists the variables and the steps in order, and explains the way back to `pm.localhost`. Round 2: the gate and a `DOCKER-USER` firewall rule come before the start with a LAN bind address. A LAN check follows the start. Round 3: the rule matches the bind address and the port, and loads before Docker at boot. The runbook shows the tunnel on the stack host. DEC-51 is in the decision register. LOCAL-01 and section 12.8 of ARCHITECTURE.md have dated revised notes. Both documents keep CRLF. Round 4: the loopback variant needs Docker Engine 28.0.0 or later. The `DOCKER-USER` steps apply to the iptables backend only, and the runbook calls the firewall steps best effort.
- AC12: `make lint`, `make test`, `make security`, `make precommit` and `make e2e-dev` pass. The e2e stack runs without the new variables. No real host name or address of David is in the repository.

## Security considerations
- Auth/authz impact:
  - The development stack can now be reachable from the internet. The synthetic Dex users and their passwords are public in this repository. Without an access gate, anyone can sign in as the service administrator of the demo.
  - DEC-51 makes the access gate a rule. The README runbook sets up the gate first, before the tunnel route. The repository cannot enforce the gate.
  - The API rules do not get weaker. One exact issuer, one exact callback and one browser origin apply at a time. There is no wildcard and no list.
  - Production and test refuse the variable at start-up. Production still refuses the `pm.localhost` issuers, `localhost` hosts and development identity mode.
- Input handling or injection risk:
  - The host goes into the Nginx configuration through a shell `printf`. The start-up check accepts only `a-z`, `0-9`, `.` and `-`, with the label rules. So no Nginx syntax can reach the file.
  - The origin goes into the Dex configuration through gomplate. The API refuses to start with a value that has another form, so the stack does not work with a bad value.
  - Compose refuses a bind address that is not an IP address.
- Secrets or credential handling: no new secret. The client secret and the passwords stay development-only values. Round 3: the error of a malformed `PM_DEV_PUBLIC_ORIGIN` never repeats the value, so pasted credentials do not reach the operator output.
- Data exposure or privacy impact:
  - The demo holds synthetic data only. The development database of David also holds the data that earlier demos created.
  - `PM_DEV_BIND_ADDRESS=0.0.0.0` or a LAN address opens the stack to the local network without the access gate. When the tunnel runs on the stack host, the operator keeps `127.0.0.1`.
  - Round 2: Docker publishes a port through its own iptables rules, before the rules of ufw. The runbook therefore puts a rule in the `DOCKER-USER` chain before the stack starts on a LAN address. A check from another LAN computer follows the start.
  - Round 3: the rule matches the bind address and the port on every interface, and a systemd unit loads it before `docker.service`. The bind address is IPv4, so Docker opens no IPv6 listener. A tunnel on the stack host keeps `127.0.0.1` and opens no LAN listener.
  - Round 3: Vite keeps its guard against DNS rebinding. Only the configured public host reaches Vite as `pm.localhost`.
- File system access impact: the proxy writes one file in `/etc/nginx/conf.d`, where the template step already writes.
- Network or external service impact: `api-dev` reaches the public issuer through the Compose network alias, not through the internet. The tunnel is outside this repository.
- Dependency or supply-chain impact: none. No new dependency and no new image.
- Security notes for reviewers/testers:
  - Check that no real host name, IP address or Cloudflare detail is in the diff.
  - Open risk: in production, an issuer `https://<any host>/dex` without `PM_DEV_PUBLIC_ORIGIN` looks like a real issuer. Production refuses only the known development values. This is the same as before for any other host name.

## Edge cases
- Empty `PM_DEV_PUBLIC_ORIGIN`: "not set". Compose forwards an unset variable as an empty value.
- `PM_DEV_PUBLIC_HOST` set and `PM_DEV_PUBLIC_ORIGIN` not set, or the reverse: the proxy stops.
- `https://demo.example.org/`: refused (path `/`).
- `https://demo.example.org:443`: refused (explicit port).
- `https://Demo.example.org`: refused (upper case).
- A new issuer gives the synthetic users new profiles. On a database that already holds the `pm.localhost` fixture, `dev-seed` makes new profiles. The access fixture and the demo data keep the old profiles. So the new `owner` and `viewer` lose their grants. The same applies to a port change today.
- Back to `pm.localhost`: the old profiles still exist, so the old fixture works again.

## Test guidance
- AC1 -> `api/tests/test_dev_public_origin.py`: `test_public_origin_accepted`, `test_public_origin_refused`, `test_public_origin_error_hides_the_value`, `test_public_origin_total_length`
- AC2 -> `api/tests/test_dev_public_origin.py`: `test_unset_or_empty_keeps_local_origin`, `test_public_origin_sets_issuer_callback_and_origin`
- AC3 -> `api/tests/test_dev_public_origin.py`: `test_public_origin_refused_outside_development`, `test_public_origin_needs_its_issuer_and_callback`
- AC4 -> `api/tests/test_dev_public_origin.py`: `test_development_issuers`, `test_public_issuer_needs_development_mode`, `test_production_still_refuses_local_issuers`
- AC5 -> `api/tests/test_dev_public_origin.py`: `test_csrf_follows_public_origin`. `api/tests/test_dex_sign_in.py`: `test_sign_in_through_public_dex` (the callback cookie without `Domain` and the Origin check)
- AC6 -> `api/tests/test_dev_public_origin.py`: `test_operator_settings_public_origin`, `test_is_dex_issuer_public_origin`. `api/tests/test_operator.py`: `test_dev_seed_accepts_public_issuer`, `test_dev_seed_refuses_other_public_issuer`
- AC7 -> `tests/test_dex_config.py`: `test_config_origin_template`, `test_discovery_issuer_public_origin`
- AC8 -> `tests/test_compose_config.py`: `test_dev_public_origin_unset`, `test_dev_public_origin_set`, `test_dev_public_variables_only_in_dev`, `test_adversarial_dev_bind_address_not_an_ip`
- AC9 -> `tests/test_nginx_config.py`: `test_dev_public_include_and_vite_host`. `tests/test_proxy_image.py`: `test_dev_proxy_public_origin`, `test_dev_proxy_public_origin_starts`, `test_dev_proxy_vite_host_guard`, `test_dev_proxy_long_public_host`, `test_adversarial_dev_proxy_public_origin_refused`
- AC10 -> `tests/test_repo_config.py`: `test_dev_certs_public_host`, `test_dev_certs_public_host_command_line`, `test_makefile_targets`
- AC11 -> `tests/test_workflow_docs.py`: `test_readme_publish_demo`. `tests/test_demo_public_origin_docs.py`: `test_readme_firewall_before_lan_start`, `test_readme_same_host_tunnel`. `tests/test_dex_config.py`: `test_readme_documents_dex`
- AC12 -> the validation runs in the PR draft

## Round 2 generalising check
Each place where a value from the environment or the Make command line reaches Nginx, Dex, Compose or a shell command:

| Value | Where it goes | Check | Collision with another setting |
|---|---|---|---|
| `PM_DEV_HTTPS_PORT` | Nginx `listen` (envsubst), Compose `target` and `published`, the Dex issuer and redirect URI (gomplate), the `api-dev` issuer and callback | Compose long port syntax refuses a value that is not one integer. `05-pm-check-dev-port.sh` refuses empty, 0, more than 65535 and a leading zero. The API checks the port of the issuer URL | Port 443 with the public origin gave two `listen 443` lines. Round 2 fixes it. A port that another host service uses stops Docker at start, with a bind error |
| `PM_DEV_PUBLIC_ORIGIN` | Dex issuer and redirect URI (gomplate), `api-dev` issuer and callback (Compose interpolation), the proxy check, `dev-seed` with `-e` | The API refuses a value outside `https://<host>` and an issuer or callback on another base. `OperatorSettings` does the same for `dev-seed`. The proxy needs exactly `https://$host`. Dex has no own check, so a bad value stops the API and the stack does not work | With the origin set, the issuer ignores `PM_DEV_HTTPS_PORT`. This is the DEC-51 rule. An origin that does not match `PM_DEV_PUBLIC_HOST` stops the proxy |
| `PM_DEV_PUBLIC_HOST` | Compose network alias, Nginx `server_name` through `printf` in `05-pm-check-dev-public-origin.sh`, the `mkcert` argument of `make dev-certs` | The proxy check: lower-case DNS labels, at least one dot, no IP address, no `localhost`, and equal to the host of the origin. `make dev-certs`: only `a-z`, `0-9`, `.` and `-`, read as raw text (round 2) | The dot rule keeps the alias apart from the Compose service names (`dex`, `api-dev`, `web-dev`, `proxy-dev`). A host equal to `pm.localhost` is refused. Compose drops an alias that repeats `pm.localhost` |
| `PM_DEV_BIND_ADDRESS` | Compose `host_ip` of the published port | Compose refuses a value that is not an IP address | Any address other than `127.0.0.1` opens the port to that network. Docker rules come before ufw rules, so the runbook puts the `DOCKER-USER` rule first (round 2) |

Each operator procedure of this packet in README.md, in order:

- "Publish the demo behind an access gate". The gate (step 1) and the `DOCKER-USER` rule (step 2) come first. The LAN bind address (step 3) and the start (step 5) follow. A check from the LAN (step 6) comes before the tunnel route (step 8).
- With `PM_DEV_BIND_ADDRESS=127.0.0.1`, no LAN computer reaches the port, and step 2 does not apply.
- The way back: the tunnel route goes first. The `DOCKER-USER` rule goes only after the proxy listens on `127.0.0.1` again.
- "Sign in as each synthetic role" and "Operator commands": `dev-seed` with `-e PM_DEV_PUBLIC_ORIGIN` exposes nothing. It writes to the database only.

## Round 3 unset-case check
This table lists each change of packet 066 for the case without the new variables. It names the test that pins the old behaviour:

| Area | Change for the unset case | Test that pins the old behaviour |
|---|---|---|
| Nginx, `location /` | The location includes `pm-dev-vite.inc`. The start-up check writes `include /etc/nginx/snippets/proxy.conf;` into it, and no map file | `test_nginx_config.py::test_dev_public_include_and_vite_host` (equal to the location before packet 066). `test_proxy_image.py::test_dev_proxy_public_origin[unset]` and `[empty]` (file content, no map). `test_dev_proxy_vite_host_guard[unset]` (real Vite: 403 for an unknown host) |
| Nginx, server block | The server block includes `pm-dev-public.inc`, which is empty | `test_dev_proxy_public_origin[unset]` and `[empty]` (listen and `server_name`). `test_dev_proxy_listens_on_custom_port` (packet 015) |
| Nginx image | The new start-up check runs at every start | `test_dev_config_passes_nginx_t`. The unset cases of `test_dev_proxy_public_origin` |
| Compose, `dev` profile | Three new empty variables. The issuer and the callback use a nested default. A second alias that Compose drops. `host_ip` with the default `127.0.0.1` | `test_compose_config.py::test_dev_public_origin_unset`, `test_api_dev_identity`, `test_published_ports`, `test_dev_issuer_host_and_dex_config`, `test_dev_https_port_custom` and `test_dev_public_variables_only_in_dev` |
| Dex | The issuer and the redirect URI use the nested `getenv` expression | `test_dex_config.py::test_config_issuer_and_client`, `test_config_origin_template` (empty equals unset), `test_discovery_issuer` (real Dex), `test_discovery_issuer_public_origin[empty]`. `test_identity_settings.py::test_known_development_values_match_dex_config` |
| API settings | The new field `dev_public_origin` is `None`. `check_issuer()` uses `development_issuers(None)`, which is `DEVELOPMENT_ISSUERS` | `test_dev_public_origin.py::test_unset_or_empty_keeps_local_origin`. The unchanged `test_identity_settings.py` and `test_origin.py`. `test_dex_sign_in.py::test_sign_in_through_dex_as_each_role` |
| Operator | `OperatorSettings.dev_public_origin` is `None`. `is_dex_issuer(issuer, None)` accepts the `pm.localhost` form only. Compose does not forward the variable | `test_operator.py::test_is_dex_issuer`, `test_dev_seed_refused`, `test_dev_seed_custom_port_issuer`, `test_dev_seed_refuses_other_public_issuer[unset]`. `test_compose_config.py::test_operator_service`, `test_service_environment_matches_settings` |
| Makefile | `dev-certs` exports an empty `PM_DEV_PUBLIC_HOST`, and the check accepts it | `test_repo_config.py::test_dev_certs_public_host[unset]` and `[empty]`, `test_dev_certs_public_host_command_line[empty]` (the old `mkcert` arguments). `test_makefile_targets` |
| `.env.example` | One new empty line | `test_web_config.py::test_env_example_has_placeholders_only` |
| The whole stack | All of the above | `make e2e-dev` without the new variables |

Not pinned by a test: the start-up check removes a map file of an earlier start of the same container. Compose makes a new container when a variable changes, so this case needs a manual restart with other values.

## Round 4
David chose this round on 2026-12-19 (PM-172 A). Codex reviewed `be813e0`. Round 4 changes the runbook and its tests only.

- Point 1: the tunnel on the stack host uses a port on `127.0.0.1` and skips the firewall step.
  - Before Docker Engine 28.0.0, other hosts on the same network segment can reach a port that Docker publishes on loopback.
  - The variant now needs Docker Engine 28.0.0 or later. The runbook gives `docker version --format '{{.Server.Version}}'`.
  - On an older engine, the operator uses the procedure for a tunnel on another computer, with the firewall step.
- Point 2: Docker's nftables firewall backend does not use the `DOCKER-USER` chain. The rule and its check can then both succeed while the LAN still reaches the demo.
  - Step 2 first checks the backend with `docker info --format '{{.FirewallBackend.Driver}}'`.
  - The `DOCKER-USER` steps apply only to `iptables`. For `nftables`, the operator adds an equivalent rule and goes on after step 6 only when another LAN host cannot reach the port.
- Scope rule (PM-172 A): the firewall steps are best effort. Cloudflare Access in front of the tunnel is the real control. The runbook says this once, where the firewall steps start. Round 4 adds no other network hardening.
- A check that the port is closed before the stack starts proves nothing, because nothing listens yet. So the runbook places the LAN check after the start in step 5 and before the next steps.
- Not changed: the production issuer check without `PM_DEV_PUBLIC_ORIGIN`, and `noTLSVerify` of the tunnel. The PR draft lists `caPool` with `originServerName` and a discovery test through the real proxy as Follow-ups.
- Unset case: round 4 changes no code and no configuration. The table of the round 3 unset-case check still applies unchanged.

## Round 5
Hermes chose this round on 2026-12-19 (PM-176 A). Codex reviewed `ad14f6b`. The scope rules of PM-172 A still apply.

- Point 1: the proxy check wrote the public host as a plain name in `server_name` and in the Vite `map`. Nginx puts plain names in hash tables with a default bucket of 64 bytes. A valid 253-character host then stopped `nginx -t` with a `map_hash` error (the bucket size is too small).
  - The check now writes an anchored regex with escaped dots, for example `~^demo\.example\.org$`, in both places. Regex names use no hash table.
  - The labels hold only `a-z`, `0-9` and `-`, so the dot is the only character that needs an escape. A host that differs at the dot does not match.
  - The configuration without the variables does not change. The start-up check writes the same files as in round 4 for that case.
- Point 2: the checks tested 63 characters for each label, but not the DNS limit of 253 characters for the whole name. `check_dev_public_origin()`, the proxy check and `make dev-certs` now refuse a longer host. The error messages do not repeat the value.
- Point 3: the AC5 line of the test guidance named a test that does not exist. It now names `test_sign_in_through_public_dex`. A scan found no other wrong test name in this spec or in the test plan.
- Point 4: the PR draft held an old copy of the procedure. It now points to the README runbook, the one copy, and keeps the sentence that Cloudflare Access is required.
- Unset case: the proxy check writes the same files as before for the unset case. `check_dev_public_origin()` and the new length checks run only with a value. `make dev-certs` without a value passes the new length check, because the length is 0. The table of the round 3 unset-case check still applies.

## Follow-ups
- Move the access fixture and the demo data to the profiles of the current issuer, or document a fresh database for each issuer change. Refer to "Questions for David" in the PR draft.

## Decision log
- 2026-12-19: one variable for the origin and one for the bare host. Compose interpolation has no prefix removal, and the network alias needs the host. The proxy refuses a host that does not match the origin.
- 2026-12-19: the proxy listens on 443 inside the container only when the public origin is set. A start-up check writes the include file, so the default configuration does not change.
- 2026-12-19: `location /` sends `Host: pm.localhost` to Vite, not `server.allowedHosts` in `web/vite.config.ts`. This keeps `web/` unchanged. Round 3 limits the rewrite to the public host.
- 2026-12-19, round 3: a `map` on `$host` with the default `$host`. A plain `if` on `$host` cannot set a proxy header, and a second server block repeats every location.
- 2026-12-19, round 3: the firewall rule loads from a systemd unit before `docker.service`. Stopping the stack before each reboot does not cover a crash or a power loss.
- 2026-12-19, round 3: an IPv4 `host_ip` gives no IPv6 listener. Docker 29.10 on this host published `127.0.0.1` and `0.0.0.0` on IPv4 only, and an empty host address on both.
- 2026-12-19: the `operator` service does not forward `PM_DEV_PUBLIC_ORIGIN`. A forwarded value stops every operator command that runs with the default `PM_ENVIRONMENT=production`.
- 2026-12-19: the public host must be a DNS name, not an IP address. A tunnel and an access gate need a host name, and the mkcert certificate names the host.
- 2026-12-19, round 2: with `PM_DEV_HTTPS_PORT=443`, the include file holds only the `server_name` line. The template line already listens on 443.
- 2026-12-19, round 2: `make dev-certs` uses `override export` with `$(value ...)`. Without `override`, a command-line value wins over the target-specific line.
- 2026-12-19, round 2: the runbook names `DOCKER-USER`, not ufw. Docker inserts its own rules, and a ufw rule does not stop a published port.
- 2026-12-19, round 2: Codex also asked for a production issuer allowlist and a browser test through the public host. Both are out of scope: production identity and `e2e/tests/` stay unchanged.
