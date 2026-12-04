"""The canonical origin for the `Origin` check -- packet 007, review round 2.

AC25 (finding 6). The allowed origin is the canonical form of the callback origin. The request
`Origin` is brought to the same form before the comparison, so another spelling of the same
origin passes and anything that is not an origin fails. No Docker.
"""

from __future__ import annotations

import pytest
from starlette.datastructures import Headers

from identity_support import identity_settings
from pm.auth.csrf import request_allowed
from pm.auth.tokens import csrf_token
from pm.config import canonical_origin

SESSION = "session-token-1"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://pm.example.org", "https://pm.example.org"),
        ("https://PM.Example.ORG", "https://pm.example.org"),
        ("HTTPS://pm.example.org", "https://pm.example.org"),
        ("https://pm.example.org:443", "https://pm.example.org"),
        ("http://pm.localhost:80", "http://pm.localhost"),
        ("https://pm.localhost:8443", "https://pm.localhost:8443"),
        ("http://pm.localhost:443", "http://pm.localhost:443"),
        ("https://[::1]:8443", "https://[::1]:8443"),
        ("https://[::1]:443", "https://[::1]"),
    ],
)
def test_canonical_origin(value: str, expected: str) -> None:
    assert canonical_origin(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "null",
        "",
        "https://",
        "https://pm.example.org/",
        "https://pm.example.org/path",
        "https://pm.example.org?x=1",
        "https://user@pm.example.org",
        "https://pm.example.org:port",
        "ftp://pm.example.org",
    ],
)
def test_non_origins_refused(value: str) -> None:
    with pytest.raises(ValueError):
        canonical_origin(value)


# AC25: the allowed origin comes from the callback in canonical form
@pytest.mark.parametrize(
    ("redirect_uri", "allowed"),
    [
        ("https://PM.Example.org/auth/callback", "https://pm.example.org"),
        ("https://pm.example.org:443/auth/callback", "https://pm.example.org"),
        ("https://pm.example.org:8443/auth/callback", "https://pm.example.org:8443"),
    ],
)
def test_allowed_origin_is_canonical(redirect_uri: str, allowed: str) -> None:
    assert identity_settings(oidc_redirect_uri=redirect_uri).allowed_origin == allowed


def _headers(origin: str) -> Headers:
    return Headers(
        {
            "origin": origin,
            "x-pm-csrf-token": csrf_token(SESSION),
            "cookie": f"__Host-session={SESSION}",
        }
    )


# AC25: the browser form of the origin passes against an upper-case, :443 configuration.
# Other ports, hosts and schemes still fail.
@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        ("https://pm.example.org", True),
        ("https://PM.EXAMPLE.org:443", True),
        ("https://pm.example.org:8443", False),
        ("http://pm.example.org", False),
        ("https://evil.example.org", False),
        ("https://pm.example.org.evil.example", False),
        ("null", False),
    ],
)
def test_origin_check_uses_canonical_forms(origin: str, allowed: bool) -> None:
    settings = identity_settings(oidc_redirect_uri="https://PM.Example.org:443/auth/callback")
    assert request_allowed(_headers(origin), settings.allowed_origin) is allowed
