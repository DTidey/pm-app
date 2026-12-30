"""The OIDC client: one code path for Okta and Dex (ARCHITECTURE.md 4.1, ID-01, LOCAL-01).

Authlib builds the authorization URL with PKCE and exchanges the code. joserfc verifies the ID
token signature. Authlib's CodeIDToken validates the claims, and `_check_claims` repeats the
ID-01 checks explicitly, so the result does not depend on library defaults. Only configuration
differs between providers.

Errors carry a fixed reason code. They never carry token, code, state or nonce text.
"""

from __future__ import annotations

import ssl
import time
from dataclasses import dataclass
from typing import Any, TypeGuard

import httpx2
from authlib.integrations.httpx_client import AsyncOAuth2Client, OAuthError
from authlib.oauth2.claims import ClaimsOption
from authlib.oidc.core import CodeIDToken
from joserfc import jwt
from joserfc.errors import ClaimError, InvalidKeyIdError, JoseError
from joserfc.jwk import KeySet

from pm.auth.login_requests import LoginRequest
from pm.auth.tokens import same
from pm.config import IdentitySettings, check_https_url

SCOPE = "openid profile email"
# Asymmetric algorithms only. Never "none" and never HS*, where the client secret is the key.
SIGNING_ALGORITHMS = ("RS256", "RS384", "RS512", "PS256", "ES256")
LEEWAY_SECONDS = 60
MAX_SUBJECT_LENGTH = 255
HTTP_TIMEOUT_SECONDS = 10.0
DISCOVERY_PATH = "/.well-known/openid-configuration"
# OIDC Discovery 1.0 section 3: without the list, RS256 is the provider's algorithm.
DEFAULT_ALGORITHMS = ["RS256"]


class SignInError(Exception):
    """A refused sign-in. `reason` is a fixed code for the log."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProviderUnavailableError(SignInError):
    """The provider did not answer, or answered with something that is not OIDC."""


@dataclass(frozen=True)
class ProviderMetadata:
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    algorithms: tuple[str, ...]


@dataclass(frozen=True)
class IdentityClaims:
    issuer: str
    subject: str
    name: str
    email: str | None


class OidcClient:
    """The OIDC relying party of the API. One instance for each application."""

    def __init__(
        self, settings: IdentitySettings, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        self._settings = settings
        self._transport = transport
        self._metadata: ProviderMetadata | None = None
        self._keys: KeySet | None = None

    def _client(self) -> AsyncOAuth2Client:
        settings = self._settings
        return AsyncOAuth2Client(
            client_id=settings.oidc_client_id,
            client_secret=settings.oidc_client_secret.get_secret_value(),
            token_endpoint_auth_method="client_secret_basic",  # nosec B106 - a method name
            scope=SCOPE,
            redirect_uri=settings.oidc_redirect_uri,
            code_challenge_method="S256",
            timeout=HTTP_TIMEOUT_SECONDS,
            verify=self._ssl_context(),
            transport=self._transport,
        )

    def _ssl_context(self) -> ssl.SSLContext | bool:
        # Development only (IdentitySettings enforces it): also trust the mkcert root.
        ca_file = self._settings.oidc_ca_file
        if ca_file is None:
            return True
        context = ssl.create_default_context()
        context.load_verify_locations(cafile=ca_file)
        return context

    async def _get_json(self, url: str) -> dict[str, Any]:
        try:
            async with httpx2.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS, verify=self._ssl_context(), transport=self._transport
            ) as client:
                response = await client.get(url)
                response.raise_for_status()
                document = response.json()
        except httpx2.HTTPError, ValueError:
            raise ProviderUnavailableError("provider_unavailable") from None
        if not isinstance(document, dict):
            raise ProviderUnavailableError("provider_document_invalid")
        return document

    async def metadata(self) -> ProviderMetadata:
        """The discovery document. It must name the configured issuer exactly."""
        if self._metadata is None:
            issuer = self._settings.oidc_issuer
            document = await self._get_json(issuer.rstrip("/") + DISCOVERY_PATH)
            if document.get("issuer") != issuer:
                raise ProviderUnavailableError("discovery_issuer_mismatch")
            self._metadata = ProviderMetadata(
                authorization_endpoint=_endpoint(document, "authorization_endpoint"),
                token_endpoint=_endpoint(document, "token_endpoint"),
                jwks_uri=_endpoint(document, "jwks_uri"),
                algorithms=_algorithms(document),
            )
        return self._metadata

    async def _key_set(self, reload: bool) -> KeySet:
        if self._keys is None or reload:
            document = await self._get_json((await self.metadata()).jwks_uri)
            try:
                self._keys = KeySet.import_key_set(document)  # type: ignore[arg-type]
            except JoseError, ValueError, TypeError, KeyError:
                raise ProviderUnavailableError("jwks_invalid") from None
        return self._keys

    async def authorization_url(self, request: LoginRequest) -> str:
        """The provider URL for the code flow with S256 PKCE, the state and the nonce."""
        endpoint = (await self.metadata()).authorization_endpoint
        async with self._client() as client:
            url, _state = client.create_authorization_url(
                endpoint,
                state=request.state,
                code_verifier=request.code_verifier,
                nonce=request.nonce,
            )
        return str(url)

    async def exchange(self, code: str, request: LoginRequest) -> IdentityClaims:
        """Exchange the code (back channel), validate the ID token and discard all tokens."""
        token_endpoint = (await self.metadata()).token_endpoint
        try:
            async with self._client() as client:
                token = await client.fetch_token(
                    token_endpoint,
                    grant_type="authorization_code",
                    code=code,
                    code_verifier=request.code_verifier,
                )
        except httpx2.HTTPError:
            raise ProviderUnavailableError("provider_unavailable") from None
        except OAuthError, ValueError:
            raise SignInError("token_exchange_failed") from None
        id_token = token.get("id_token")
        if not isinstance(id_token, str):
            raise SignInError("id_token_missing")
        return await self.validate_id_token(id_token, request.nonce)

    async def validate_id_token(self, id_token: str, nonce: str) -> IdentityClaims:
        """Verify the signature, then the claims (ID-01)."""
        algorithms = (await self.metadata()).algorithms
        if not algorithms:
            # Guard at the call site too: an empty list makes joserfc use its defaults.
            raise SignInError("no_signing_algorithm")
        try:
            try:
                decoded = jwt.decode(id_token, await self._key_set(False), algorithms)
            except InvalidKeyIdError:
                # A key rotation at the provider: load the key set again, once.
                decoded = jwt.decode(id_token, await self._key_set(True), algorithms)
        except JoseError:
            raise SignInError("id_token_signature_invalid") from None
        except ValueError:
            raise SignInError("id_token_malformed") from None
        claims = dict(decoded.claims)
        self._check_claims(claims, decoded.header, nonce)
        return IdentityClaims(
            issuer=claims["iss"],
            subject=claims["sub"],
            name=_text_claim(claims, "name") or _text_claim(claims, "email") or "",
            email=_text_claim(claims, "email"),
        )

    def _check_claims(self, claims: dict[str, Any], header: dict[str, Any], nonce: str) -> None:
        settings = self._settings
        client_id = settings.oidc_client_id
        now = int(time.time())
        options: dict[str, ClaimsOption] = {
            "iss": {"essential": True, "value": settings.oidc_issuer},
            "aud": {"essential": True, "value": client_id},
            "exp": {"essential": True},
            "iat": {"essential": True},
            "sub": {"essential": True},
            "nonce": {"essential": True, "value": nonce},
        }
        params = {"nonce": nonce, "client_id": client_id}
        library_check = CodeIDToken(claims, header, options, params)
        try:
            library_check.validate(now=now, leeway=LEEWAY_SECONDS)
        except JoseError as exc:
            raise SignInError(f"id_token_claim_invalid:{_claim_name(exc)}") from None
        _explicit_checks(claims, settings.oidc_issuer, client_id, nonce, now)


def _endpoint(document: dict[str, Any], name: str) -> str:
    """A discovered endpoint must be https with a host, without user information or fragment.

    An http token endpoint receives the client secret, the code and the PKCE verifier in clear
    text. An http JWK set URL allows key substitution.
    """
    value = document.get(name)
    if not isinstance(value, str):
        raise ProviderUnavailableError("provider_document_invalid")
    try:
        check_https_url(name, value, allow_query=True)
    except ValueError:
        raise ProviderUnavailableError("provider_document_invalid") from None
    return value


def _algorithms(document: dict[str, Any]) -> tuple[str, ...]:
    """Our allowlist limited to the offered algorithms. Never empty: joserfc would then use
    its own default set."""
    offered = document.get("id_token_signing_alg_values_supported")
    if offered is None or offered == []:
        offered = DEFAULT_ALGORITHMS
    if not isinstance(offered, list):
        raise ProviderUnavailableError("provider_document_invalid")
    algorithms = tuple(a for a in SIGNING_ALGORITHMS if a in offered)
    if not algorithms:
        raise ProviderUnavailableError("provider_document_invalid")
    return algorithms


def _explicit_checks(
    claims: dict[str, Any], issuer: str, client_id: str, nonce: str, now: int
) -> None:
    """ID-01: check signature-independent claims again, without library defaults."""
    if claims.get("iss") != issuer:
        raise SignInError("id_token_claim_invalid:iss")
    audience = claims.get("aud")
    audiences = audience if isinstance(audience, list) else [audience]
    if client_id not in audiences:
        raise SignInError("id_token_claim_invalid:aud")
    if len(audiences) > 1 and claims.get("azp") != client_id:
        raise SignInError("id_token_claim_invalid:azp")
    expiry, issued = claims.get("exp"), claims.get("iat")
    if not _is_time(expiry) or expiry <= now - LEEWAY_SECONDS:
        raise SignInError("id_token_claim_invalid:exp")
    if not _is_time(issued) or issued > now + LEEWAY_SECONDS:
        raise SignInError("id_token_claim_invalid:iat")
    token_nonce = claims.get("nonce")
    if not nonce or not isinstance(token_nonce, str) or not same(token_nonce, nonce):
        raise SignInError("id_token_claim_invalid:nonce")
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject or len(subject) > MAX_SUBJECT_LENGTH:
        raise SignInError("id_token_claim_invalid:sub")


def _is_time(value: object) -> TypeGuard[int | float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _text_claim(claims: dict[str, Any], name: str) -> str | None:
    value = claims.get(name)
    return value if isinstance(value, str) and value else None


def _claim_name(exc: JoseError) -> str:
    # joserfc claim errors carry the claim name only. Keep only safe characters.
    name = exc.claim if isinstance(exc, ClaimError) else exc.error
    return "".join(c for c in name if c.isalnum() or c == "_")[:20] or "unknown"
