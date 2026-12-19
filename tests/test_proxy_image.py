"""The proxy images in the pinned Nginx image -- packet 003-local-stack (AC9, AC10, AC19).

`nginx -t` checks both configurations. A request through the production proxy to the real
application image checks the headers, the cache rules and the routing.
"""

from __future__ import annotations

import json
import os
import re
import socket
import ssl
from collections.abc import Iterator
from pathlib import Path

import pytest
from container_support import (
    IDENTITY_ENV_ARGS,
    answers,
    health_status,
    https_get,
    published_port,
    remove_container,
    remove_network,
    run,
    self_signed_cert,
    unique_name,
    wait_until,
)
from test_nginx_config import architecture_csp

SERVICE_HOST = "pm.test"
SECRET = "p003-query-secret"


@pytest.fixture(scope="module")
def tls_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("tls") / "certs"
    return self_signed_cert(folder, [SERVICE_HOST, "pm.localhost"])


def _nginx_test(image: str, tls_dir: Path, hosts: list[str], env: dict[str, str]):
    command = ["docker", "run", "--rm", "--name", unique_name("nginx-t")]
    command += [f"--add-host={host}:127.0.0.1" for host in hosts]
    command += [arg for name, value in env.items() for arg in ("--env", f"{name}={value}")]
    command += ["--volume", f"{tls_dir}:/etc/nginx/tls:ro", image, "nginx", "-t"]
    return run(command, check=False)


# AC9, AC19: the production configuration passes `nginx -t` in the pinned image. The backend
# name need not resolve at start-up, because Nginx resolves it at run time.
def test_prod_config_passes_nginx_t(images: dict[str, str], tls_dir: Path) -> None:
    result = _nginx_test(images["proxy"], tls_dir, [], {"PM_SERVICE_HOST": SERVICE_HOST})
    assert result.returncode == 0, result.stderr
    assert "test is successful" in result.stderr


# AC10, AC19: the development configuration passes `nginx -t` in the pinned image, without
# resolvable backend names
def test_dev_config_passes_nginx_t(images: dict[str, str], tls_dir: Path) -> None:
    result = _nginx_test(images["proxy-dev"], tls_dir, [], {})
    assert result.returncode == 0, result.stderr
    assert "test is successful" in result.stderr


def _nginx_dump(image: str, tls_dir: Path, env: dict[str, str]):
    command = ["docker", "run", "--rm", "--name", unique_name("nginx-dump")]
    command += [arg for name, value in env.items() for arg in ("--env", f"{name}={value}")]
    command += ["--volume", f"{tls_dir}:/etc/nginx/tls:ro", image, "nginx", "-T"]
    return run(command, check=False)


# Packet 015 AC2: the development proxy listens on PM_DEV_HTTPS_PORT, by default 8443
@pytest.mark.parametrize(("env", "port"), [({}, "8443"), ({"PM_DEV_HTTPS_PORT": "18443"}, "18443")])
def test_dev_proxy_listens_on_custom_port(
    images: dict[str, str], tls_dir: Path, env: dict[str, str], port: str
) -> None:
    result = _nginx_dump(images["proxy-dev"], tls_dir, env)
    assert result.returncode == 0, result.stderr
    listens = re.findall(r"^\s*listen\s+([^;]+);", result.stdout, re.M)
    assert listens == [f"{port} ssl"]
    assert "$host" in result.stdout


# Packet 015 AC1 adversarial (review round 2): the development proxy refuses a port that Compose
# accepts but that is not one plain port: 0, 65536 and a leading zero. Also an empty value.
@pytest.mark.parametrize("port", ["0", "65536", "08443", "", "8443 1"])
def test_adversarial_dev_proxy_refuses_bad_port(
    images: dict[str, str], tls_dir: Path, port: str
) -> None:
    result = _nginx_dump(images["proxy-dev"], tls_dir, {"PM_DEV_HTTPS_PORT": port})
    assert result.returncode != 0
    assert "PM_DEV_HTTPS_PORT must be a port from 1 to 65535" in result.stderr


PUBLIC_HOST = "demo.example.org"
PUBLIC_ENV = {"PM_DEV_PUBLIC_ORIGIN": f"https://{PUBLIC_HOST}", "PM_DEV_PUBLIC_HOST": PUBLIC_HOST}
# Round 5 (Codex point 1): the public host is an anchored regex with escaped dots, in the
# server_name and in the Vite map. Regex names need no hash bucket, so a long name fits.
PUBLIC_NAME = r"~^demo\.example\.org$"
# Round 5 (Codex point 2): the longest host that the checks accept (253 characters), a host
# with three labels of 63 characters, and one character over the total limit.
HOST_253 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 61])
HOST_LABELS_63 = ".".join(["a" * 63, "b" * 63, "c" * 63])
HOST_254 = ".".join(["a" * 63, "b" * 63, "c" * 63, "d" * 62])


def _dev_server(dump: str) -> str:
    """The development server block of an `nginx -T` dump, from the start-up include onwards."""
    return dump.split("# configuration file /etc/nginx/conf.d/pm-dev.conf:", 1)[1]


# Packet 066 AC9 (DEC-51): without the variables the include file is empty and the proxy listens
# on PM_DEV_HTTPS_PORT only. With both, it also listens on 443 in the container and names the
# public host. Vite gets Host pm.localhost, and the server-scope headers stay.
@pytest.mark.parametrize(
    ("env", "listens", "names"),
    [
        ({}, ["8443 ssl"], ["pm.localhost"]),
        ({"PM_DEV_PUBLIC_ORIGIN": "", "PM_DEV_PUBLIC_HOST": ""}, ["8443 ssl"], ["pm.localhost"]),
        (PUBLIC_ENV, ["8443 ssl", "443 ssl"], ["pm.localhost", PUBLIC_NAME]),
        (
            {**PUBLIC_ENV, "PM_DEV_HTTPS_PORT": "18443"},
            ["18443 ssl", "443 ssl"],
            ["pm.localhost", PUBLIC_NAME],
        ),
        # Round 2 (Codex finding 1): the template already listens on 443. The include adds only
        # the server_name, so `nginx -t` passes and the proxy listens on 443 once.
        (
            {**PUBLIC_ENV, "PM_DEV_HTTPS_PORT": "443"},
            ["443 ssl"],
            ["pm.localhost", PUBLIC_NAME],
        ),
    ],
    ids=["unset", "empty", "public", "public-custom-port", "public-port-443"],
)
def test_dev_proxy_public_origin(
    images: dict[str, str],
    tls_dir: Path,
    env: dict[str, str],
    listens: list[str],
    names: list[str],
) -> None:
    check = _nginx_test(images["proxy-dev"], tls_dir, [], env)
    assert check.returncode == 0, check.stderr
    dump = _nginx_dump(images["proxy-dev"], tls_dir, env)
    assert dump.returncode == 0, dump.stderr
    server = _dev_server(dump.stdout)
    assert re.findall(r"^\s*listen\s+([^;]+);", server, re.M) == listens
    assert re.findall(r"^\s*server_name\s+([^;]+);", server, re.M) == names
    assert 'add_header Referrer-Policy "same-origin" always;' in server
    # Round 3: the Vite location rewrites the Host of the public host only.
    vite = _dumped_file(dump.stdout, "/etc/nginx/conf.d/pm-dev-vite.inc")
    host_map = _dumped_file(dump.stdout, "/etc/nginx/conf.d/pm-dev-public-map.conf")
    if PUBLIC_NAME not in names:
        assert vite.strip() == "include /etc/nginx/snippets/proxy.conf;"
        assert host_map is None
        assert "$pm_vite_host" not in dump.stdout
        return
    snippet = [ln for ln in _read_snippet() if ln and not ln.startswith("#")]
    assert [ln.strip() for ln in vite.splitlines() if ln.strip()] == [
        ln.replace("Host $host;", "Host $pm_vite_host;") for ln in snippet
    ]
    assert host_map is not None
    assert [ln.strip() for ln in host_map.splitlines() if ln.strip()] == [
        "map $host $pm_vite_host {",
        "default $host;",
        f"{PUBLIC_NAME} pm.localhost;",
        "}",
    ]


def _read_snippet() -> list[str]:
    path = Path("deploy/nginx/snippets/proxy.conf")
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


def _dumped_file(dump: str, path: str) -> str | None:
    """The text of one file in an `nginx -T` dump, or None when nginx did not read it."""
    marker = f"# configuration file {path}:\n"
    if marker not in dump:
        return None
    return dump.split(marker, 1)[1].split("\n# configuration file ", 1)[0]


VITE_CLIENT = """
const https = require("https");
const hosts = JSON.parse(process.argv[1]);
const target = process.argv[2];
const results = {};
let left = hosts.length;
for (const host of hosts) {
  const request = https.request(
    { host: target, port: 8443, path: "/", servername: "pm.localhost", rejectUnauthorized: false,
      headers: { Host: host } },
    (response) => {
      let body = "";
      response.on("data", (chunk) => { body += chunk; });
      response.on("end", () => {
        results[host] = [response.statusCode, body.includes("Blocked request")];
        if (--left === 0) console.log(JSON.stringify(results));
      });
    },
  );
  request.on("error", (error) => {
    results[host] = [0, String(error)];
    if (--left === 0) console.log(JSON.stringify(results));
  });
  request.end();
}
"""
# Round 5: demoxexample.org differs from the public host at the dot only. The map must not
# treat the dot as any character, so Vite refuses it.
GUARD_HOSTS = ["pm.localhost", PUBLIC_HOST, "evil.example.net", "demoxexample.org"]


def _vite_answers(client: str, proxy: str) -> dict[str, list]:
    result = run(
        ["docker", "exec", client, "node", "-e", VITE_CLIENT, json.dumps(GUARD_HOSTS), proxy],
        check=False,
    )
    return json.loads(result.stdout) if result.returncode == 0 and result.stdout else {}


# Packet 066 round 3 (Codex point 1): the real Vite server of the web-dev image behind the real
# proxy. Vite still refuses an unknown Host (evil.example.net) with 403 "Blocked request" in both
# cases. Without the public origin, the public host is unknown too. With it, only the public
# host reaches Vite as pm.localhost. No dev stack and no database: two containers on a network.
@pytest.mark.parametrize(
    ("env", "allowed"),
    [({}, {"pm.localhost"}), (PUBLIC_ENV, {"pm.localhost", PUBLIC_HOST})],
    ids=["unset", "public"],
)
def test_dev_proxy_vite_host_guard(
    images: dict[str, str], tls_dir: Path, env: dict[str, str], allowed: set[str]
) -> None:
    network, vite, proxy = (unique_name(part) for part in ("vite-net", "web-dev", "proxy-dev"))
    command = ["docker", "run", "--detach", "--name", proxy, "--network", network]
    command += [arg for key, value in env.items() for arg in ("--env", f"{key}={value}")]
    command += ["--volume", f"{tls_dir}:/etc/nginx/tls:ro", images["proxy-dev"]]
    try:
        run(["docker", "network", "create", network])
        alias = ["--network", network, "--network-alias", "web-dev", images["web-dev"]]
        run(["docker", "run", "--detach", "--name", vite, *alias])
        answers_now: dict[str, list] = {}

        def ready() -> bool:
            answers_now.update(_vite_answers(vite, proxy))
            return answers_now.get("pm.localhost", [0])[0] == 200

        run(command)
        wait_until(ready, timeout=90, what="Vite behind the proxy")
        for host in GUARD_HOSTS:
            status, blocked = answers_now[host]
            if host in allowed:
                assert (status, blocked) == (200, False), host
            else:
                assert (status, blocked) == (403, True), host
    finally:
        remove_container(proxy)
        remove_container(vite)
        remove_network(network)


def _listening_ports(name: str) -> list[int]:
    """The TCP ports in LISTEN state in the container, one entry for each socket."""
    table = run(["docker", "exec", name, "cat", "/proc/net/tcp", "/proc/net/tcp6"], check=False)
    rows = [line.split() for line in table.stdout.splitlines()[1:]]
    return sorted(
        int(row[1].rsplit(":", 1)[1], 16) for row in rows if len(row) > 3 and row[3] == "0A"
    )


# Packet 066 round 2 AC9 (Codex finding 1): the running proxy starts with PM_DEV_HTTPS_PORT=443
# and the public origin, as UID 101, and has exactly one listening socket on 443. With another
# port, it listens on that port and on 443 inside the container.
@pytest.mark.parametrize(
    ("port", "expected"), [("443", [443]), ("8443", [443, 8443])], ids=["port-443", "port-8443"]
)
def test_dev_proxy_public_origin_starts(
    images: dict[str, str], tls_dir: Path, port: str, expected: list[int]
) -> None:
    name = unique_name("proxy-dev-public")
    env = {**PUBLIC_ENV, "PM_DEV_HTTPS_PORT": port}
    command = ["docker", "run", "--detach", "--name", name]
    command += [arg for key, value in env.items() for arg in ("--env", f"{key}={value}")]
    command += ["--volume", f"{tls_dir}:/etc/nginx/tls:ro", images["proxy-dev"]]
    try:
        run(command)
        wait_until(lambda: _listening_ports(name) == expected, timeout=30, what="the proxy ports")
        state = run(["docker", "inspect", "-f", "{{.State.Running}}", name]).stdout.strip()
        assert state == "true"
        assert run(["docker", "exec", name, "id", "-u"]).stdout.strip() == "101"
    finally:
        remove_container(name)


# Packet 066 AC9 adversarial: the proxy stops for one variable alone, a mismatch and every host
# that is not a plain public DNS name. No value reaches the Nginx configuration.
BAD_PUBLIC_ENV = {
    "origin-only": {"PM_DEV_PUBLIC_ORIGIN": f"https://{PUBLIC_HOST}"},
    "host-only": {"PM_DEV_PUBLIC_HOST": PUBLIC_HOST},
    "mismatch": {**PUBLIC_ENV, "PM_DEV_PUBLIC_HOST": "other.example.org"},
    "http": {**PUBLIC_ENV, "PM_DEV_PUBLIC_ORIGIN": f"http://{PUBLIC_HOST}"},
    "path": {**PUBLIC_ENV, "PM_DEV_PUBLIC_ORIGIN": f"https://{PUBLIC_HOST}/"},
    "port": {**PUBLIC_ENV, "PM_DEV_PUBLIC_ORIGIN": f"https://{PUBLIC_HOST}:443"},
    **{
        name: {"PM_DEV_PUBLIC_ORIGIN": f"https://{host}", "PM_DEV_PUBLIC_HOST": host}
        for name, host in {
            "upper-case": "Demo.example.org",
            "wildcard": "*.example.org",
            "semicolon": "demo.example.org;evil",
            "space": "demo.example.org evil",
            "ipv4": "192.0.2.10",
            "no-dot": "demo",
            "localhost": "pm.localhost",
            "leading-hyphen": "-demo.example.org",
            "label-hyphen": "demo-.example.org",
            "long-label": f"{'a' * 64}.example.org",
            "total-254": HOST_254,
        }.items()
    },
}


@pytest.mark.parametrize("env", BAD_PUBLIC_ENV.values(), ids=BAD_PUBLIC_ENV.keys())
def test_adversarial_dev_proxy_public_origin_refused(
    images: dict[str, str], tls_dir: Path, env: dict[str, str]
) -> None:
    result = _nginx_dump(images["proxy-dev"], tls_dir, env)
    assert result.returncode != 0
    assert "05-pm-check-dev-public-origin.sh" in result.stderr
    assert "listen 443" not in result.stdout


def _regex_name(host: str) -> str:
    return "~^" + host.replace(".", "\\.") + "$"


# Packet 066 round 5 AC9 (Codex points 1 and 2): the pinned proxy image runs the start-up check
# and `nginx -t` with the longest host that the check accepts and with labels of 63 characters.
# A plain name of this length is longer than the default hash bucket of `map` and `server_name`.
@pytest.mark.parametrize("host", [HOST_253, HOST_LABELS_63], ids=["total-253", "labels-63"])
def test_dev_proxy_long_public_host(images: dict[str, str], tls_dir: Path, host: str) -> None:
    assert len(HOST_253) == 253 and len(HOST_254) == 254
    env = {"PM_DEV_PUBLIC_ORIGIN": f"https://{host}", "PM_DEV_PUBLIC_HOST": host}
    check = _nginx_test(images["proxy-dev"], tls_dir, [], env)
    assert check.returncode == 0, check.stderr
    dump = _nginx_dump(images["proxy-dev"], tls_dir, env)
    assert dump.returncode == 0, dump.stderr
    names = re.findall(r"^\s*server_name\s+([^;]+);", _dev_server(dump.stdout), re.M)
    assert names == ["pm.localhost", _regex_name(host)]
    host_map = _dumped_file(dump.stdout, "/etc/nginx/conf.d/pm-dev-public-map.conf") or ""
    assert f"{_regex_name(host)} pm.localhost;" in host_map


# AC9 adversarial: the production proxy refuses a missing or unsafe service host name
@pytest.mark.parametrize(
    "host",
    ["", "PM.test", "pm.test;evil", 'pm.test" always; add_header X "y', ".pm.test", "localhost"],
    ids=["empty", "upper-case", "semicolon", "quote", "leading-dot", "no-dot"],
)
def test_adversarial_bad_service_host_refused(
    images: dict[str, str], tls_dir: Path, host: str
) -> None:
    result = _nginx_test(images["proxy"], tls_dir, ["api"], {"PM_SERVICE_HOST": host})
    assert result.returncode != 0
    assert "PM_SERVICE_HOST must be" in result.stderr


@pytest.fixture(scope="module")
def stack(images: dict[str, str], tls_dir: Path) -> Iterator[dict[str, str | int]]:
    """The application image as `api` and the production proxy, on a private network."""
    network, api, proxy = unique_name("net"), unique_name("api"), unique_name("proxy")
    try:
        run(["docker", "network", "create", network])
        inspect = ["docker", "network", "inspect", "-f", "{{(index .IPAM.Config 0).Subnet}}"]
        subnet = run([*inspect, network]).stdout.strip()
        url = "postgresql+psycopg://pm_app:unused@db.invalid:5432/pm?sslmode=require"
        run(
            [
                *("docker", "run", "--detach", "--name", api, "--network", network),
                *("--network-alias", "api", "--env", f"PM_DATABASE_URL={url}"),
                *("--env", f"PM_FORWARDED_ALLOW_IPS={subnet}", *IDENTITY_ENV_ARGS),
                *(images["app"], "api"),
            ]
        )
        wait_until(lambda: health_status(api) == "healthy", what="the API container")
        run(
            [
                *("docker", "run", "--detach", "--name", proxy, "--network", network),
                *("--publish", "127.0.0.1::8443", "--env", f"PM_SERVICE_HOST={SERVICE_HOST}"),
                *("--volume", f"{tls_dir}:/etc/nginx/tls:ro", images["proxy"]),
            ]
        )
        port = published_port(proxy, 8443)
        cafile = tls_dir / "cert.pem"
        wait_until(
            lambda: answers(lambda: https_get(port, SERVICE_HOST, "/", cafile)), what="proxy"
        )
        yield {"proxy": proxy, "port": port, "cafile": str(cafile)}
    finally:
        remove_container(proxy)
        remove_container(api)
        remove_network(network)


def _get(stack: dict[str, str | int], path: str):
    return https_get(int(stack["port"]), SERVICE_HOST, path, Path(str(stack["cafile"])))


def _assert_security_headers(headers: dict[str, str]) -> None:
    expected_csp = architecture_csp().replace("<service-host>", SERVICE_HOST)
    assert headers["content-security-policy"] == expected_csp
    assert headers["strict-transport-security"] == "max-age=31536000"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "same-origin"


# AC9: / and an SPA route give index.html with the CSP-01 header and no caching
# Packet 013 AC2: the demo screen paths /projects and /projects/<uuid> also give index.html.
@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/projects",
        "/projects/0190a000-0000-7000-8000-000000000001",
        "/projects/42",
        "/api/v1foo",
        "/authx",
    ],
)
def test_spa_index(stack: dict[str, str | int], path: str) -> None:
    response = _get(stack, path)
    assert response.status == 200
    assert b'<div id="root"></div>' in response.body
    assert response.headers["cache-control"] == "no-store"
    _assert_security_headers(response.headers)


# AC9: a hashed asset is cached as immutable. A missing asset is 404, not index.html.
def test_hashed_asset_immutable(stack: dict[str, str | int]) -> None:
    index = _get(stack, "/").body.decode()
    (asset,) = re.findall(r'src="(/assets/[^"]+\.js)"', index)
    response = _get(stack, asset)
    assert response.status == 200
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    _assert_security_headers(response.headers)
    assert _get(stack, "/assets/missing-0000.js").status == 404


# AC9: /api/v1 and /auth reach the API. It answers 404 where no route exists yet.
# Packet 008: /api/v1/projects exists now, so the nested path is one without a route.
@pytest.mark.parametrize("path", ["/api/v1", "/api/v1/no-such-route", "/api/v1/live", "/auth"])
def test_api_routes_reach_api(stack: dict[str, str | int], path: str) -> None:
    response = _get(stack, path)
    assert response.status == 404
    assert json.loads(response.body) == {"detail": "Not Found"}
    _assert_security_headers(response.headers)


# Packet 008: a protected route answers through the proxy with the fixed 401 body of the API
def test_protected_route_reaches_api(stack: dict[str, str | int]) -> None:
    response = _get(stack, "/api/v1/projects")
    assert response.status == 401
    assert json.loads(response.body)["type"] == "unauthenticated"
    _assert_security_headers(response.headers)


# Packet 007: the callback route of the API answers through the proxy. Without a sign-in in
# progress it gives the fixed failure page, and the query string reaches no log.
def test_callback_reaches_api(stack: dict[str, str | int]) -> None:
    response = _get(stack, f"/auth/callback?code={SECRET}")
    assert response.status == 400
    assert b"<h1>Sign-in failed</h1>" in response.body
    assert response.headers["cache-control"] == "no-store"
    _assert_security_headers(response.headers)


# AC9 (ARCHITECTURE.md 13) adversarial: the access log holds the path, never the query string
def test_access_log_without_query(stack: dict[str, str | int]) -> None:
    _get(stack, f"/auth/callback?code={SECRET}&state={SECRET}")
    logs = run(["docker", "logs", str(stack["proxy"])])
    assert '"GET /auth/callback HTTP/' in logs.stdout
    assert SECRET not in logs.stdout + logs.stderr


# A stub backend: answers every request with 200 and its STUB_ID. It runs in the app image.
STUB_SERVER = """
import http.server, os
class Stub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = os.environ["STUB_ID"].encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Stub).serve_forever()
"""


def _create_network_with_subnet(name: str) -> str:
    """A network with its own /24, so the test can give the two stubs different addresses.
    A random third octet avoids other networks. Docker refuses an overlap, then we retry."""
    for attempt in range(20):
        prefix = f"172.29.{(os.getpid() + attempt * 37) % 250 + 2}"
        created = run(
            ["docker", "network", "create", "--subnet", f"{prefix}.0/24", name], check=False
        )
        if created.returncode == 0:
            return prefix
    pytest.fail("no free /24 for the test network")


def _start_stub(app_image: str, network: str, name: str, address: str, stub_id: str) -> None:
    run(
        [
            *("docker", "run", "--detach", "--name", name, "--network", network),
            *("--ip", address, "--network-alias", "api", "--env", f"STUB_ID={stub_id}"),
            *("--entrypoint", "python", app_image, "-c", STUB_SERVER),
        ]
    )


def _body_or_none(port: int, cafile: Path) -> str | None:
    try:
        response = https_get(port, SERVICE_HOST, "/api/v1/whoami", cafile)
    except OSError, ConnectionError:
        return None
    return response.body.decode() if response.status == 200 else None


# AC19 adversarial: the backend container is replaced by one at another address while the
# proxy keeps running. Without `resolve`, Nginx keeps the old address and every request fails.
def test_adversarial_replaced_upstream_reached(images: dict[str, str], tls_dir: Path) -> None:
    network, proxy = unique_name("net"), unique_name("proxy")
    first, second = unique_name("stub1"), unique_name("stub2")
    cafile = tls_dir / "cert.pem"
    try:
        prefix = _create_network_with_subnet(network)
        _start_stub(images["app"], network, first, f"{prefix}.10", "first")
        run(
            [
                *("docker", "run", "--detach", "--name", proxy, "--network", network),
                *("--publish", "127.0.0.1::8443", "--env", f"PM_SERVICE_HOST={SERVICE_HOST}"),
                *("--volume", f"{tls_dir}:/etc/nginx/tls:ro", images["proxy"]),
            ]
        )
        port = published_port(proxy, 8443)
        wait_until(lambda: _body_or_none(port, cafile) == "first", what="the first stub")
        remove_container(first)
        _start_stub(images["app"], network, second, f"{prefix}.20", "second")
        wait_until(lambda: _body_or_none(port, cafile) == "second", timeout=60, what="the new stub")
        assert (
            run(["docker", "inspect", "-f", "{{.State.Running}}", proxy]).stdout.strip() == "true"
        )
        restarts = run(["docker", "inspect", "-f", "{{.RestartCount}}", proxy]).stdout.strip()
        assert restarts == "0", "the proxy must keep running, not restart"
    finally:
        for container in (proxy, first, second):
            remove_container(container)
        remove_network(network)


def _raw_tls_exchange(port: int, cafile: Path, request: bytes) -> tuple[str, dict[str, str]]:
    """Send raw bytes over TLS. Return the status line and the response headers."""
    context = ssl.create_default_context(cafile=str(cafile))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection(("127.0.0.1", port), timeout=10) as plain:
        with context.wrap_socket(plain, server_hostname=SERVICE_HOST) as tls:
            tls.sendall(request)
            data = b""
            while b"\r\n\r\n" not in data and (chunk := tls.recv(65536)):
                data += chunk
    status, *lines = data.split(b"\r\n\r\n", 1)[0].decode("latin-1").split("\r\n")
    headers = {}
    for line in lines:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    return status, headers


# AC20 adversarial: errors that Nginx makes before it selects a location carry the headers
@pytest.mark.parametrize(
    ("request_bytes", "status"),
    [
        (b"GET / HTTP/1.1\r\nHost: pm.test/../x\r\nConnection: close\r\n\r\n", "400"),
        (b"GARBAGE\r\n\r\n", "400"),
        (b"GET / HTTP/1.1\r\nHost: pm.test\r\nHost: x\r\nConnection: close\r\n\r\n", "400"),
        (b"GET /" + b"a" * 20000 + b" HTTP/1.1\r\nHost: pm.test\r\n\r\n", "414"),
    ],
    ids=["invalid-host", "malformed-request-line", "two-hosts", "uri-too-long"],
)
def test_adversarial_early_error_has_headers(
    stack: dict[str, str | int], request_bytes: bytes, status: str
) -> None:
    line, headers = _raw_tls_exchange(int(stack["port"]), Path(str(stack["cafile"])), request_bytes)
    assert line.split()[1] == status, line
    _assert_security_headers(headers)
