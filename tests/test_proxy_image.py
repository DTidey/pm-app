"""The proxy images in the pinned Nginx image -- packet 003-local-stack (AC9, AC10).

`nginx -t` checks both configurations. A request through the production proxy to the real
application image checks the headers, the cache rules and the routing.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from container_support import (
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


# AC9: the production configuration passes `nginx -t` in the pinned image
def test_prod_config_passes_nginx_t(images: dict[str, str], tls_dir: Path) -> None:
    result = _nginx_test(images["proxy"], tls_dir, ["api"], {"PM_SERVICE_HOST": SERVICE_HOST})
    assert result.returncode == 0, result.stderr
    assert "test is successful" in result.stderr


# AC10: the development configuration passes `nginx -t` in the pinned image
def test_dev_config_passes_nginx_t(images: dict[str, str], tls_dir: Path) -> None:
    result = _nginx_test(images["proxy-dev"], tls_dir, ["api-dev", "web-dev", "dex"], {})
    assert result.returncode == 0, result.stderr
    assert "test is successful" in result.stderr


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
                *("--env", f"PM_FORWARDED_ALLOW_IPS={subnet}", images["app"], "api"),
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
@pytest.mark.parametrize("path", ["/", "/projects/42", "/api/v1foo", "/authx"])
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


# AC9: /api/v1 and /auth reach the API. It answers 404 until later packets add routes.
@pytest.mark.parametrize(
    "path",
    ["/api/v1", "/api/v1/projects", "/api/v1/live", "/auth", f"/auth/callback?code={SECRET}"],
)
def test_api_routes_reach_api(stack: dict[str, str | int], path: str) -> None:
    response = _get(stack, path)
    assert response.status == 404
    assert json.loads(response.body) == {"detail": "Not Found"}
    _assert_security_headers(response.headers)


# AC9 (ARCHITECTURE.md 13) adversarial: the access log holds the path, never the query string
def test_access_log_without_query(stack: dict[str, str | int]) -> None:
    _get(stack, f"/auth/callback?code={SECRET}&state={SECRET}")
    logs = run(["docker", "logs", str(stack["proxy"])])
    assert '"GET /auth/callback HTTP/' in logs.stdout
    assert SECRET not in logs.stdout + logs.stderr
