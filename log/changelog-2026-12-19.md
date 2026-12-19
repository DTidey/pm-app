# Packet 066 (demo public origin, DEC-51)

## Why a second variable for the host
- The Compose network alias of `proxy-dev` needs the bare host name. Compose interpolation has no prefix removal: `${PM_DEV_PUBLIC_ORIGIN#https://}` is an "invalid interpolation format" error in Compose 5.8.0.
- So the operator also sets `PM_DEV_PUBLIC_HOST`. The proxy start-up check refuses one without the other, and a host that is not the host of the origin.
- A single host variable with a derived origin was the other option. DEC-51 names `PM_DEV_PUBLIC_ORIGIN` as the setting, so the origin stays the variable that the API checks.

## Why the proxy listens on 443 inside the container
- The issuer `https://demo.example.org/dex` has the default port. The API in `api-dev` fetches the discovery document, the JWK set and the token endpoint at that URL.
- The network alias sends the host name to `proxy-dev`. Containers on one network connect directly, with no port mapping. So the proxy must listen on 443 itself.
- Docker sets `net.ipv4.ip_unprivileged_port_start=0` in containers. The pinned Nginx image showed `0`, and the image ran as UID 101 with 443 and 8443 open.
- The `listen 443 ssl;` line comes from the start-up check, in an include file. Without the public origin the file is empty, so the configuration is the same as before.
- Compose does not publish 443. The tunnel connects to the published `PM_DEV_HTTPS_PORT`.

## Why Vite gets `Host: pm.localhost`
- Vite 8.4.2 refused `Host: demo.example.org` with `403 Blocked request` (its `server.allowedHosts` check). It allowed `pm.localhost`, `pm.localhost:8443` and `127.0.0.1`.
- The proxy sends `pm.localhost` to Vite. For a `pm.localhost` request, `$host` was already `pm.localhost`, so nothing changes there.
- The other option was `server.allowedHosts` in `web/vite.config.ts`. That needs the host in the `web-dev` container and touches `web/`, where packet 064 works.
- The Vite location repeats the lines of `snippets/proxy.conf` with the other Host value. Two `proxy_set_header Host` lines on one level can both reach the upstream, so the location does not include the snippet.

## Why `make dev-certs` adds the host
- The tunnel does not check the certificate. The API does: it checks the issuer with the mkcert root (`PM_OIDC_CA_FILE`). So the certificate must name the public host.
- The recipe reads `PM_DEV_PUBLIC_HOST` from the shell environment, never as Make text in the command line. A value with other characters stops before mkcert runs. Make still expands a command-line value such as `$(id)` to an empty value before export, so no command runs.

## Why the `operator` service does not forward the variable
- The `operator` service defaults to `PM_ENVIRONMENT=production`, and production refuses `PM_DEV_PUBLIC_ORIGIN`.
- A forwarded value from `dev.env` stops `sessions-purge`, `admin-bootstrap` and the other commands. The operator passes it with `-e` to `dev-seed` only.

## Why the gomplate expression is nested
- `getenv "PM_DEV_PUBLIC_ORIGIN" (print "https://pm.localhost:" (getenv "PM_DEV_HTTPS_PORT" "8443"))` keeps the Dex file self-contained.
- A run of the pinned Dex image showed that `getenv` returns the default for an empty value. Compose forwards an unset variable as an empty value, so this matters.

## New identities
- The issuer is part of the identity key (ID-01). The public issuer gives the synthetic users new profiles, as a port change does.
- On a database with the `pm.localhost` fixture, `dev-seed` creates new profiles. The access fixture and the demo data keep the old profiles. The README says this, and the PR draft asks David how to handle it.

# Packet 066, round 2 (Codex review of e7ee3f1)

## Why the include drops `listen 443` on port 443
- With `PM_DEV_HTTPS_PORT=443`, the template line is already `listen 443 ssl;`. A second one in the same server block is an Nginx error ("a duplicate listen 0.0.0.0:443").
- The check compares the port as text. `05-pm-check-dev-port.sh` runs first and has refused every other form, so `443` is the only spelling.

## Why `override export` with `$(value ...)`
- GNU Make expands a command-line variable as Make text when it exports it. `$(id)` became empty, and `demo$(shell echo x).example.org` became `demox.example.org`, a valid name.
- `$(value PM_DEV_PUBLIC_HOST)` gives the raw text. A plain target-specific assignment does not apply, because a command-line value wins. `override` lets the line apply.
- The environment form already passed raw text. The test covers both forms.

## Why the runbook names `DOCKER-USER`
- Docker writes its own iptables rules for a published port. A packet to the port goes through the `FORWARD` chain after Docker's DNAT, so the `INPUT` rules of ufw do not see it.
- Docker keeps the `DOCKER-USER` chain for rules of the operator, and checks it first. The example matches the original port with `conntrack --ctorigdstport`, so it also works when the published port and the container port differ.
- The order now closes the port before the stack listens on a LAN address. A check from a LAN computer comes before the tunnel route.

# Packet 066, round 3 (Codex review of 358c8da)

## Why a map for the Vite host
- Round 2 sent `Host: pm.localhost` for every request. Vite then accepted every host name, so its DNS-rebinding guard (`server.allowedHosts`) no longer worked.
- Nginx cannot set a proxy header inside `if`, and a second server block repeats every location. A `map $host $pm_vite_host` with the default `$host` changes the public host only.
- The start-up check writes the map only when the public origin is set. Without it, `location /` includes `snippets/proxy.conf` through `pm-dev-vite.inc`, so the effective configuration equals the one before packet 066.
- A test runs the real Vite server of the `web-dev` image behind the real proxy on a test network. It needs no database and no dev stack.

## Why a systemd unit for the firewall rule
- The proxy has `restart: unless-stopped`. After a reboot, Docker opens the LAN listener again before any manual step. A rule that the operator adds by hand is gone then.
- "Stop the stack before a reboot" does not cover a crash or a power loss. So the runbook loads the rule from a unit with `Before=docker.service` and `RequiredBy=docker.service`.
- The rule matches `--ctorigdst` and `--ctorigdstport`, so it does not touch other forwarded traffic on port 8443. Without `-i`, it covers every interface.
- Docker 29.10 on this host published a port with the host address `127.0.0.1` or `0.0.0.0` on IPv4 only. With no host address, it also opened `[::]`. Compose always sets `host_ip`, so an IPv4 bind address needs no IPv6 rule.

## Why the origin check replaces parse errors
- `urlsplit()` checks a non-ASCII netloc after NFKC normalization and raises with the whole netloc in the message. A pasted `user:password@` then reached the operator output.
- `check_dev_public_origin()` catches the `ValueError` and raises its own message outside the `except` block, so the new error has no context with the value.

# Packet 066, round 4 (Codex review of be813e0, David PM-172 A)

## Why the runbook checks the engine version and the firewall backend
- Docker Engine before 28.0.0 lets other hosts on the same network segment reach a port that Docker publishes on `127.0.0.1`. The loopback variant therefore needs 28.0.0 or later.
- Docker's nftables firewall backend does not use the `DOCKER-USER` chain. The iptables rule then loads and lists without error, but it does not filter the port.
- David decided (PM-172 A) that the firewall steps are best effort. Cloudflare Access in front of the tunnel is the real control, so round 4 adds no other hardening.
- A check that the port is closed before the stack starts proves nothing. Nothing listens yet. The LAN check stays after the start, before the dev-seed and the tunnel route.

# Packet 066, round 5 (Codex review of ad14f6b, Hermes PM-176 A)

## Why regex names for the public host
- Nginx keeps plain names of `server_name` and of a `map` in hash tables. The default bucket is 64 bytes. A valid 253-character host stopped `nginx -t` with a `map_hash` error (the bucket size is too small).
- A larger bucket size in the generated files was the other option. An anchored regex with escaped dots needs no hash table and no new directive, and it matches the exact host only.
- The labels allow only `a-z`, `0-9` and `-`, so the dot is the only regex character in a valid host. A test sends a host that differs at the dot, and Vite refuses it.

## Why a total length check
- Each label had a limit of 63 characters. Four labels can reach 255 characters, over the DNS limit of 253. The API check, the proxy check and `make dev-certs` now refuse more than 253.
