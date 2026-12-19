"""Nginx configuration text -- packet 003-local-stack (AC9, AC10), packet 015 (AC2).

`test_proxy_image.py` runs the configuration in the pinned Nginx image.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

NGINX = Path("deploy/nginx")
MAIN = NGINX / "nginx.conf"
PROD = NGINX / "templates/pm.conf.template"
HEADERS = NGINX / "templates/security-headers.inc.template"
# Packet 015: a template. The image entry point fills in PM_DEV_HTTPS_PORT at start-up.
DEV = NGINX / "dev.conf.template"
PROXY_SNIPPET = NGINX / "snippets/proxy.conf"
WEBSOCKET_SNIPPET = NGINX / "snippets/websocket.conf"
LOCATION = re.compile(r"^\s*location\s+(?P<match>[^{]+?)\s*\{(?P<body>.*?)^\s*\}", re.M | re.S)
QUERY_VARIABLES = re.compile(r"\$(request|request_uri|args|query_string|arg_\w+)\b")
API_ROUTES = ["= /api/v1", "/api/v1/", "/api/v1/live", "= /auth", "/auth/"]
INCLUDE_HEADERS = "include /etc/nginx/conf.d/security-headers.inc;"
# envsubst variables are upper case. Nginx variables such as $host are lower case.
TEMPLATE_VARIABLE = re.compile(r"\$\{?([A-Z_][A-Z0-9_]*)\}?")
DEV_TEMPLATE_VARIABLES = {"PM_DEV_HTTPS_PORT"}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def locations(text: str) -> dict[str, str]:
    return {m["match"]: m["body"] for m in LOCATION.finditer(text)}


def architecture_csp() -> str:
    """The proposed CSP-01 header in ARCHITECTURE.md 9.4, as one header line."""
    text = Path("docs/ARCHITECTURE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    match = re.search(r"Proposed header \(set by the proxy.*?\n```\n(.*?)```", text, re.S)
    assert match, "CSP-01 proposed header not found in ARCHITECTURE.md"
    return " ".join(match.group(1).split())


def csp_header(text: str) -> str:
    match = re.search(r'add_header Content-Security-Policy "([^"]*)" always;', text)
    assert match, "no CSP add_header with always"
    return match.group(1)


def header_problems(prod: str) -> list[str]:
    """Each production location must include the security headers. An add_header in a location
    drops the add_header lines that the location would otherwise inherit."""
    return [match for match, body in locations(prod).items() if INCLUDE_HEADERS not in body]


def log_problems(main: str) -> list[str]:
    formats = re.findall(r"log_format\s+\w+(.*?);", main, re.S)
    problems = [
        f"query variable in log_format: {v}" for f in formats for v in QUERY_VARIABLES.findall(f)
    ]
    if not re.search(r"^\s*access_log\s+/dev/stdout\s+pm_path;", main, re.M):
        problems.append("access log does not use pm_path")
    return problems


# AC9 (CSP-01): the production header is the ARCHITECTURE.md 9.4 header, with the service host
def test_csp_matches_architecture() -> None:
    expected = architecture_csp().replace("<service-host>", "${PM_SERVICE_HOST}")
    assert csp_header(_read(HEADERS)) == expected


# AC9: HSTS, nosniff and Referrer-Policy on every response, also on errors (`always`)
def test_other_security_headers() -> None:
    text = _read(HEADERS)
    for header in [
        'add_header Strict-Transport-Security "max-age=31536000" always;',
        'add_header X-Content-Type-Options "nosniff" always;',
        'add_header Referrer-Policy "same-origin" always;',
    ]:
        assert header in text, header


# AC9: every production location includes the security headers
def test_every_prod_location_has_headers() -> None:
    assert header_problems(_read(PROD)) == []


# AC9: the routes of ARCHITECTURE.md 4.1, the SPA and the cache rules
def test_prod_routes_and_cache() -> None:
    found = locations(_read(PROD))
    assert list(found) == ["= /index.html", "/assets/", "/", *API_ROUTES]
    for route in API_ROUTES:
        assert "proxy_pass http://pm_api;" in found[route], route
        assert "include /etc/nginx/snippets/proxy.conf;" in found[route], route
    assert "include /etc/nginx/snippets/websocket.conf;" in found["/api/v1/live"]
    assert all("websocket" not in found[r] for r in API_ROUTES if r != "/api/v1/live")
    assert 'add_header Cache-Control "no-store" always;' in found["= /index.html"]
    assert 'Cache-Control "public, max-age=31536000, immutable"' in found["/assets/"]
    assert "try_files $uri /index.html;" in found["/"]
    text = _read(PROD)
    assert "listen 8443 ssl;" in text and "server_name ${PM_SERVICE_HOST};" in text
    assert "ssl_protocols TLSv1.2 TLSv1.3;" in text


# AC10: the development routes match production, plus Vite on / and Dex on /dex/
def test_dev_routes() -> None:
    found = locations(_read(DEV))
    assert list(found) == ["/", *API_ROUTES, "/dex/"]
    for route in API_ROUTES:
        assert "proxy_pass http://pm_api_dev;" in found[route], route
        assert "include /etc/nginx/snippets/proxy.conf;" in found[route], route
    assert "proxy_pass http://pm_web_dev;" in found["/"]
    assert "include /etc/nginx/snippets/websocket.conf;" in found["/"]
    assert "include /etc/nginx/snippets/websocket.conf;" in found["/api/v1/live"]
    assert "proxy_pass http://pm_dex;" in found["/dex/"]
    text = _read(DEV)
    assert "listen ${PM_DEV_HTTPS_PORT} ssl;" in text and "server_name pm.localhost;" in text
    assert "Content-Security-Policy" not in text
    assert 'add_header X-Content-Type-Options "nosniff" always;' in text


def template_variable_problems(text: str) -> list[str]:
    found = set(TEMPLATE_VARIABLE.findall(text))
    return [f"template variable {name}" for name in sorted(found - DEV_TEMPLATE_VARIABLES)]


# Packet 066 AC9: the server block includes the file of the public host, which the start-up
# check writes. Vite gets Host pm.localhost, with the other lines of snippets/proxy.conf.
def test_dev_public_include_and_vite_host() -> None:
    text = _read(DEV)
    (scope,) = server_scopes(text)
    assert "include /etc/nginx/conf.d/pm-dev-public.inc;" in scope
    assert text.count("pm-dev-public.inc;") == 1
    # Round 3: `location /` takes its proxy lines from the include that the start-up check
    # writes. Without the public origin, that file holds only the snippet include, so the
    # location equals the location of the template before packet 066.
    vite = locations(text)["/"]
    lines = [line.strip() for line in vite.splitlines() if line.strip()]
    assert [line for line in lines if not line.startswith("#")] == [
        "include /etc/nginx/conf.d/pm-dev-vite.inc;",
        "include /etc/nginx/snippets/websocket.conf;",
        "proxy_pass http://pm_web_dev;",
    ]
    unset = vite.replace(
        "include /etc/nginx/conf.d/pm-dev-vite.inc;", "include /etc/nginx/snippets/proxy.conf;"
    )
    assert [ln.strip() for ln in unset.splitlines() if ln.strip() and "#" not in ln] == (
        PRE_066_VITE_LOCATION
    )
    assert "pm.localhost" not in vite


# Round 3: the body of `location /` in deploy/nginx/dev.conf.template before packet 066
PRE_066_VITE_LOCATION = [
    "include /etc/nginx/snippets/proxy.conf;",
    "include /etc/nginx/snippets/websocket.conf;",
    "proxy_pass http://pm_web_dev;",
]


# Packet 015 AC2: the development template has exactly one variable, the port, in the listen line
def test_dev_template_has_one_variable() -> None:
    text = _read(DEV)
    assert template_variable_problems(text) == []
    lines = [line.strip() for line in text.splitlines() if "${PM_DEV_HTTPS_PORT}" in line]
    assert lines == ["listen ${PM_DEV_HTTPS_PORT} ssl;"]


# Packet 015 AC2 adversarial: a second template variable is detected
@pytest.mark.parametrize("variable", ["${PM_SERVICE_HOST}", "$PM_OTHER", "${HOSTNAME}"])
def test_adversarial_dev_template_variable_detected(variable: str) -> None:
    changed = _read(DEV).replace("server_name pm.localhost;", f"server_name {variable};")
    assert template_variable_problems(changed) != []


# AC9 (ARCHITECTURE.md 13): the access log has the path without the query string
def test_access_log_has_no_query_string() -> None:
    assert log_problems(_read(MAIN)) == []
    assert '"~^(?<path>[^?]*)" $path;' in _read(MAIN)


# AC9 (ARCHITECTURE.md 4.1): the proxy replaces X-Forwarded-For and keeps errors quiet
def test_proxy_snippet() -> None:
    text = _read(PROXY_SNIPPET)
    assert "proxy_set_header X-Forwarded-For $remote_addr;" in text
    assert "proxy_add_x_forwarded_for" not in text
    assert "proxy_set_header X-Forwarded-Proto https;" in text
    assert "error_log /dev/stderr crit;" in text
    assert "proxy_set_header Upgrade $http_upgrade;" in _read(WEBSOCKET_SNIPPET)


# AC9 adversarial: a location without the security headers is detected
def test_adversarial_location_without_headers_detected() -> None:
    changed = _read(PROD).replace(
        "location = /auth {\n        " + INCLUDE_HEADERS, "location = /auth {", 1
    )
    assert changed != _read(PROD)
    assert header_problems(changed) == ["= /auth"]


# AC9 adversarial: each query-string variable in the log format is detected
@pytest.mark.parametrize("variable", ["$request", "$request_uri", "$args", "$query_string"])
def test_adversarial_query_in_log_detected(variable: str) -> None:
    changed = _read(MAIN).replace("$pm_request_path '", f"{variable} '", 1)
    assert changed != _read(MAIN)
    assert log_problems(changed) != []


# AC9 adversarial: a weaker CSP no longer matches the architecture
@pytest.mark.parametrize(
    ("old", "new"),
    [("script-src 'self'", "script-src 'self' 'unsafe-inline'"), ("object-src 'none';", "")],
)
def test_adversarial_weaker_csp_detected(old: str, new: str) -> None:
    changed = _read(HEADERS).replace(old, new)
    assert changed != _read(HEADERS)
    expected = architecture_csp().replace("<service-host>", "${PM_SERVICE_HOST}")
    assert csp_header(changed) != expected


UPSTREAM = re.compile(r"^upstream\s+(?P<name>\w+)\s*\{(?P<body>[^}]*)\}", re.M)
PROXY_PASS = re.compile(r"^\s*proxy_pass\s+(?P<target>[^;]+);", re.M)
RESOLVER = re.compile(r"^\s*resolver\s+127\.0\.0\.11\s+valid=10s\s+ipv6=off;", re.M)


def upstream_problems(main: str, site: str) -> list[str]:
    """Every proxy_pass goes to an upstream group that resolves its names at run time
    (AC19). A plain host name in proxy_pass is resolved once, at start-up."""
    problems = [] if RESOLVER.search(main) else ["nginx.conf: no Docker resolver"]
    groups = {m["name"]: m["body"] for m in UPSTREAM.finditer(site)}
    for name, body in groups.items():
        servers = re.findall(r"^\s*server\s+([^;]+);", body, re.M)
        if not servers:
            problems.append(f"upstream {name}: no server")
        problems += [
            f"upstream {name}: {s} without resolve" for s in servers if not s.endswith(" resolve")
        ]
        if not re.search(rf"^\s*zone\s+{name}\s+\d+k;", body, re.M):
            problems.append(f"upstream {name}: no shared-memory zone")
    for target in (m["target"].strip() for m in PROXY_PASS.finditer(site)):
        host = target.removeprefix("http://")
        if host not in groups:
            problems.append(f"proxy_pass {target} is not a resolving upstream group")
    return problems


# AC19: both proxies resolve their backends at run time through the Docker DNS server
@pytest.mark.parametrize(
    ("site", "groups"),
    [(PROD, {"pm_api"}), (DEV, {"pm_web_dev", "pm_api_dev", "pm_dex"})],
    ids=["prod", "dev"],
)
def test_proxy_pass_targets_resolving_upstreams(site: Path, groups: set[str]) -> None:
    text = _read(site)
    assert upstream_problems(_read(MAIN), text) == []
    assert {m["name"] for m in UPSTREAM.finditer(text)} == groups
    assert len(PROXY_PASS.findall(text)) == (5 if site == PROD else 7)


# AC19 adversarial: a server without `resolve`, a direct proxy_pass and a missing resolver are
# each detected
@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        (PROD, "server api:8000 resolve;", "server api:8000;"),
        (DEV, "server dex:5556 resolve;", "server dex:5556;"),
        (PROD, "proxy_pass http://pm_api;", "proxy_pass http://api:8000;"),
        (DEV, "proxy_pass http://pm_web_dev;", "proxy_pass http://web-dev:5173;"),
        (DEV, "    zone pm_api_dev 64k;\n", ""),
        (MAIN, "    resolver 127.0.0.11 valid=10s ipv6=off;\n", ""),
    ],
    ids=[
        "prod-no-resolve",
        "dev-no-resolve",
        "prod-direct",
        "dev-direct",
        "no-zone",
        "no-resolver",
    ],
)
def test_adversarial_static_upstream_detected(file: Path, old: str, new: str) -> None:
    texts = {MAIN: _read(MAIN), PROD: _read(PROD), DEV: _read(DEV)}
    assert old in texts[file]
    texts[file] = texts[file].replace(old, new, 1)
    site = DEV if file == DEV else PROD
    assert upstream_problems(texts[MAIN], texts[site]) != []


def server_scopes(text: str) -> list[str]:
    """The body of each `server` block, without its nested blocks (the locations)."""
    scopes = []
    for match in re.finditer(r"^server\s*\{", text, re.M):
        depth, position, own = 1, match.end(), []
        while depth:
            char = text[position]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
            elif depth == 1:
                own.append(char)
            position += 1
        scopes.append("".join(own))
    return scopes


def server_header_problems(prod: str, dev: str, headers: str) -> list[str]:
    """AC20: the headers at server scope in each server block, and `always` on every add_header."""
    problems = []
    for scope in server_scopes(prod):
        if INCLUDE_HEADERS not in scope:
            problems.append("prod server: no security headers at server scope")
    for scope in server_scopes(dev):
        for header in ("X-Content-Type-Options", "Referrer-Policy"):
            if f"add_header {header} " not in scope:
                problems.append(f"dev server: no {header} at server scope")
    for text in (prod, dev, headers):
        lines = re.findall(r"^\s*add_header\s.*$", text, re.M)
        problems += [line.strip() for line in lines if not line.rstrip().endswith(" always;")]
    return problems


# AC20: each server block sets the headers at server scope, and every add_header has `always`
def test_server_scope_headers() -> None:
    prod, dev = _read(PROD), _read(DEV)
    assert len(server_scopes(prod)) == 1 and len(server_scopes(dev)) == 1
    assert server_header_problems(prod, dev, _read(HEADERS)) == []


# AC20 adversarial: removing the server-scope headers or an `always` is detected
@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        (PROD, "    " + INCLUDE_HEADERS + "\n\n    root", "    root"),
        (DEV, '    add_header Referrer-Policy "same-origin" always;\n', ""),
        (HEADERS, '"nosniff" always;', '"nosniff";'),
        (
            PROD,
            'add_header Cache-Control "no-store" always;',
            'add_header Cache-Control "no-store";',
        ),
    ],
    ids=["prod-server-include", "dev-server-header", "no-always", "location-no-always"],
)
def test_adversarial_server_scope_headers_removed(file: Path, old: str, new: str) -> None:
    texts = {PROD: _read(PROD), DEV: _read(DEV), HEADERS: _read(HEADERS)}
    assert old in texts[file]
    texts[file] = texts[file].replace(old, new, 1)
    assert server_header_problems(texts[PROD], texts[DEV], texts[HEADERS]) != []
