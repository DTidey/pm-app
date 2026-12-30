"""The client authentication at the token endpoint -- packet 151 (authlib 1.10.0).

AC3. From authlib 1.10.0, client_secret_basic form-encodes the client ID and the secret before
the Basic header (RFC 6749 section 2.3.1). Dex and Okta decode them. A secret with only
unreserved characters gives the same header as before.
"""

from __future__ import annotations

import base64
from urllib.parse import quote

import httpx2
import pytest

import fake_issuer
from identity_support import identity_settings
from pm.auth.login_requests import LoginRequest
from pm.auth.oidc import OidcClient, ProviderMetadata, SignInError

TOKEN_URL = fake_issuer.ISSUER + "/token"


async def _basic_credentials(client_id: str, secret: str) -> tuple[str, str]:
    """Send one token request and return the decoded user name and password of its header."""
    seen: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.headers.get("authorization", ""))
        return httpx2.Response(200, json={"access_token": "a", "token_type": "Bearer"})

    settings = identity_settings(oidc_client_id=client_id, oidc_client_secret=secret)
    client = OidcClient(settings, transport=httpx2.MockTransport(handler))
    client._metadata = ProviderMetadata(
        fake_issuer.AUTHORIZE_URL, TOKEN_URL, fake_issuer.ISSUER + "/keys", ("RS256",)
    )
    request = LoginRequest(state="s", nonce="n", code_verifier="v" * 43)
    # The answer has no ID token, so the exchange stops after the one token request.
    with pytest.raises(SignInError, match="id_token_missing"):
        await client.exchange("code-1", request)
    (header,) = seen
    scheme, _, value = header.partition(" ")
    assert scheme == "Basic"
    user, _, password = base64.b64decode(value).decode().partition(":")
    return user, password


# AC3: reserved characters in the client ID and the secret are form-encoded (RFC 6749 2.3.1)
@pytest.mark.parametrize("secret", ["a:b", "p+q/r=", "100%-sure", "space here", "x&y?z#"], ids=repr)
async def test_reserved_characters_are_form_encoded(secret: str) -> None:
    user, password = await _basic_credentials("pm:web app", secret)
    assert user == quote("pm:web app", safe="")
    assert password == quote(secret, safe="")
    assert ":" not in password


# AC3: an unreserved secret, as Dex and Okta generate, is sent unchanged
async def test_unreserved_secret_unchanged() -> None:
    secret = "Ab9-_.~" + fake_issuer.CLIENT_SECRET
    user, password = await _basic_credentials(fake_issuer.CLIENT_ID, secret)
    assert (user, password) == (fake_issuer.CLIENT_ID, secret)
