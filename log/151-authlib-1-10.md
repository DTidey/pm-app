# Packet 151: Authlib 1.10.0

## 2026-12-30: Type fix, behaviour review and test cover

Context:
- Dependabot PR #219 changes the pin from 1.9.12 to 1.10.0. Its `make lint` failed at `api/src/pm/auth/oidc.py:210` with a mypy `arg-type` error.
- Authlib 1.10.0 ships `py.typed`. mypy now reads its types, although the `authlib` override still sets `ignore_missing_imports`.

Type fix:
- `CodeIDToken.__init__` takes `options: dict[str, ClaimsOption] | None`. `ClaimsOption` is a `TypedDict` in `authlib.oauth2.claims`. It extends the joserfc `ClaimsOption` with a `validate` hook.
- The fix annotates `options` with this type. mypy then checks each option literal against the `TypedDict`. No cast and no `# type: ignore` is necessary.
- `authlib.oauth2.claims.ClaimsOption` also exists in 1.9.12, so the import works on both versions.
- The option values and `_explicit_checks()` do not change.

Lock:
- `uv lock --upgrade-package authlib` changed only the `authlib` entry and its specifier. 1.10.0 depends on `typing-extensions` only for Python 3.11 and 3.12. The project uses Python 3.14, so no new package enters the lock.

Behaviour review:
- I read the 1.10.0 changelog and upgrade guide. I also compared the installed 1.9.12 and 1.10.0 sources of the modules on the app path:
  - `authlib/oidc/core/claims.py` and `authlib/oauth2/claims.py`
  - `authlib/integrations/httpx_client/oauth2_client.py`, `authlib/oauth2/client.py` and `authlib/oauth2/auth.py`
  - `authlib/oauth2/rfc6749/parameters.py` and `authlib/oauth2/rfc7636/challenge.py`.
- `IDToken.validate()` now calls `validate_aud()`. It refuses an `aud` without the client ID. The `aud` option and `_explicit_checks()` already refused it. The existing `wrong-audience` case covers it.
- `validate_azp()` now requires `azp` only for a list `aud` with more than one value. The old rule also required it for a single `aud` that is not the client ID, but `validate_aud()` now refuses that token first. `_explicit_checks()` keeps its own `azp` rule. Existing tests cover both cases.
- `BaseClaims` has a new `CLAIM_TYPES` check that removes `null` claims. `CodeIDToken` sets no `CLAIM_TYPES`, so the check does nothing for the app.
- The leeway, the nonce check and the `exp` and `iat` checks come from joserfc 1.8.0, which does not change.
- The JWK handling and the JOSE errors come from joserfc directly. The app does not use `authlib.jose`.
- `client_secret_basic` now form-encodes the client ID and the secret (RFC 6749 section 2.3.1, Authlib issue 629). This is the only change that alters a request of the app. No test pinned it, because the fake issuer secret has no reserved character.

Test decision:
- A new file `api/tests/test_token_client_auth.py` pins the encoding. It uses `OidcClient` with an `httpx2.MockTransport`, so it needs no database.
- The 5 reserved-character cases failed on 1.9.12 and pass on 1.10.0. The unreserved case passes on both.
- I did not change the fake issuer. Its secret has no reserved character, so its header check is the same on both versions.

Decision on the encoding:
- I kept the 1.10.0 default. RFC 6749 requires the encoding, and Dex decodes the values.
- Dex evidence: `withClientFromStorage` in `server/handlers.go` (v2.41.1) and `server/grants/clientauth.go` (master) call `url.QueryUnescape` on the Basic user name and password. So with 1.9.12, Dex read a `+` in a secret as a space. 1.10.0 removes this mismatch.
- The Okta client authentication page shows `Base64(<client_id>:<client_secret>)`. It does not state the decoding.
- `encode_client_credentials=False` is a change to the sign-in code, which is out of scope. A production secret with a reserved character needs Okta to decode the values. The PR draft names this for the approver.

Not changed:
- The mypy override in `pyproject.toml` still says that Authlib ships no type information. The override has no effect now. Its removal is a follow-up, because this packet changes only the pin in `pyproject.toml`.
