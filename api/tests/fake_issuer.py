"""A local fake OIDC issuer with real RSA-signed ID tokens -- packet 007-identity-sessions.

The API reaches it through an httpx2 MockTransport, so the tests need no network. It checks
what a real provider checks: client authentication, single-use codes, the redirect URI and the
S256 PKCE verifier. Tests can change claims, the header or the signing key of one token.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
from joserfc import jwt
from joserfc.jwk import KeySet, RSAKey

ISSUER = "https://issuer.test.invalid"
CLIENT_ID = "pm-test-client"
CLIENT_SECRET = "test-only-client-secret"  # nosec B105 - fake issuer only
ORIGIN = "https://pm.test.invalid"
REDIRECT_URI = f"{ORIGIN}/auth/callback"
AUTHORIZE_URL = f"{ISSUER}/authorize"
TOKEN_URL = f"{ISSUER}/token"
JWKS_URL = f"{ISSUER}/keys"
REMOVE = object()  # a claim override that removes the claim


@dataclass
class Grant:
    state: str
    nonce: str
    code_challenge: str
    redirect_uri: str
    claims: dict[str, Any]
    header: dict[str, Any] = field(default_factory=lambda: {"alg": "RS256", "kid": "key-1"})
    key: Any = None
    raw: str | None = None  # a complete ID token that replaces the signed one


class FakeIssuer:
    def __init__(self) -> None:
        self.key = RSAKey.generate_key(2048, parameters={"kid": "key-1", "use": "sig"})
        self.published: list[Any] = [self.key]
        self.grants: dict[str, Grant] = {}
        self.authorization_requests: list[dict[str, str]] = []
        self.token_requests: list[dict[str, str]] = []
        self.discovery: dict[str, Any] = {
            "issuer": ISSUER,
            "authorization_endpoint": AUTHORIZE_URL,
            "token_endpoint": TOKEN_URL,
            "jwks_uri": JWKS_URL,
            "id_token_signing_alg_values_supported": ["RS256"],
        }
        self.unavailable = False
        self.issued: list[str] = []  # every ID token and access token, for the log tests
        self.token_error: str | None = None

    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        if self.unavailable:
            raise httpx2.ConnectError("fake issuer is down", request=request)
        url = str(request.url).split("?")[0]
        if url == f"{ISSUER}/.well-known/openid-configuration":
            return httpx2.Response(200, json=self.discovery)
        if url == JWKS_URL:
            keys = KeySet(self.published).as_dict(private=False)
            return httpx2.Response(200, json=keys)
        if url == TOKEN_URL and request.method == "POST":
            return self._token(request)
        return httpx2.Response(404, json={"error": "not_found"})

    def authorize(self, authorization_url: str, subject: str, **claims: Any) -> dict[str, str]:
        """Act as the provider after a successful login. Return the callback parameters."""
        query = {k: v[0] for k, v in parse_qs(urlsplit(authorization_url).query).items()}
        self.authorization_requests.append(query)
        now = int(time.time())
        base = {
            "iss": ISSUER,
            "sub": subject,
            "aud": CLIENT_ID,
            "exp": now + 300,
            "iat": now,
            "nonce": query.get("nonce", ""),
            "email": f"{subject}@example.invalid",
            "name": f"User {subject}",
        }
        for name, value in claims.items():
            if value is REMOVE:
                base.pop(name, None)
            else:
                base[name] = value
        code = secrets.token_urlsafe(16)
        self.grants[code] = Grant(
            state=query.get("state", ""),
            nonce=query.get("nonce", ""),
            code_challenge=query.get("code_challenge", ""),
            redirect_uri=query.get("redirect_uri", ""),
            claims=base,
        )
        return {"code": code, "state": query.get("state", "")}

    def sign(self, claims: dict[str, Any], header: dict[str, Any], key: Any = None) -> str:
        return jwt.encode(header, claims, key or self.key, algorithms=[header["alg"]])

    def _token(self, request: httpx2.Request) -> httpx2.Response:
        form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        self.token_requests.append(form)
        expected = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        if request.headers.get("authorization") != f"Basic {expected}":
            return httpx2.Response(401, json={"error": "invalid_client"})
        if self.token_error is not None:
            return httpx2.Response(400, json={"error": self.token_error})
        grant = self.grants.pop(form.get("code", ""), None)
        if grant is None or form.get("redirect_uri") != grant.redirect_uri:
            return httpx2.Response(400, json={"error": "invalid_grant"})
        verifier = form.get("code_verifier", "")
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        if challenge.decode().rstrip("=") != grant.code_challenge:
            return httpx2.Response(400, json={"error": "invalid_grant"})
        id_token = grant.raw or self.sign(grant.claims, grant.header, grant.key)
        access_token = "fake-access-token-" + secrets.token_hex(8)
        self.issued += [id_token, access_token]
        body = {"access_token": access_token, "token_type": "Bearer", "expires_in": 300}
        body["id_token"] = id_token
        return httpx2.Response(200, json=body)

    def tamper(self, code: str, change: Callable[[Grant], None]) -> None:
        change(self.grants[code])


def callback_query(params: dict[str, str]) -> str:
    return urlencode(params)


def decode_part(token: str, index: int) -> dict[str, Any]:
    part = token.split(".")[index]
    loaded: dict[str, Any] = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    return loaded
