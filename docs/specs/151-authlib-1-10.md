# Update Authlib to 1.10.0

**Spec file:** `docs/specs/151-authlib-1-10.md`  
**Spec slug:** authlib-1-10  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-30

## Problem statement
- Dependabot PR #219 changes the `authlib` pin from 1.9.12 to 1.10.0.
- The `CI` workflow of PR #219 failed in `make lint`. mypy reported an `arg-type` error at `api/src/pm/auth/oidc.py:210`.
- Authlib 1.10.0 ships type hints. `CodeIDToken` now expects `dict[str, ClaimsOption]` for its claim options. The app passes an untyped `dict[str, object]`.
- Lint failed first, so no test ran on 1.10.0.
- David approved the change on 2026-12-30. 1.10 is a new version line, so DEC-11 requires a spec packet.
- Expected outcome:
  - The pin is `authlib==1.10.0`. The lock file changes only for Authlib.
  - mypy passes with one type annotation. The claim rules do not change.
  - The packet records each behaviour change of 1.10.0 that touches the app, and its test cover.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| ID-01 | C (DEC-06, DEC-09, DEC-31.5) | ARCHITECTURE.md 4.1 | The ID token checks stay the same on Authlib 1.10.0. The existing tests prove this |
| DEC-11 | C (DEC-31.1) | 07-decision-register.md | Each component version is pinned. The new Authlib line goes through this spec packet |
| LOCAL-01 | C (DEC-06) | ARCHITECTURE.md | The sign-in through Dex keeps working on 1.10.0. The e2e sign-in test proves this |

AT mapping:
- AT-20 (C) and AT-23 (C / P): `api/tests/test_sign_in.py` covers them. This packet runs these tests on 1.10.0 without change.

## Scope
In scope:
- `pyproject.toml`: `authlib==1.9.12` becomes `authlib==1.10.0`.
- `uv.lock`: `uv lock --upgrade-package authlib`. Only the `authlib` entry and its specifier change. 1.10.0 adds no new package on Python 3.14.
- `api/src/pm/auth/oidc.py`: the `options` variable of `_check_claims` gets the type `dict[str, ClaimsOption]`. `ClaimsOption` comes from `authlib.oauth2.claims`, the type that `CodeIDToken` uses.
- `api/tests/test_token_client_auth.py`: a new test for the new encoding of the client credentials (AC3).
- The packet documents: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- Any other dependency.
- Any change to the sign-in behaviour, the session code, the settings or the claim rules.
- The mypy override for `authlib` in `pyproject.toml`. Refer to "Follow-ups" in the PR draft.
- Requirement documents, `docs/ARCHITECTURE.md`, ADRs and `.github/`.

## Assumptions
- The app uses only these Authlib names: `AsyncOAuth2Client` and `OAuthError` from `authlib.integrations.httpx_client`, and `CodeIDToken` from `authlib.oidc.core`.
- joserfc stays on 1.8.0. joserfc verifies the signature and the key set, so the JWK handling and the JOSE errors do not change.

## Behaviour changes of 1.10.0 that touch the app

| Change in 1.10.0 | Effect on the app | Test cover |
|---|---|---|
| `CodeIDToken` refuses an `aud` without the client ID, also with a matching `azp` | None. The `aud` option and `_explicit_checks()` already refuse it | `test_callback_refuses_invalid_id_token[wrong-audience]` |
| `azp` is required only for a list `aud` with more than one value | None. `_explicit_checks()` requires `azp` for such a list | `[audience-list-without-azp]`, `test_callback_accepts_audience_list_with_azp` |
| `client_secret_basic` form-encodes the client ID and the secret (RFC 6749 section 2.3.1) | The header changes only for a reserved character, for example `+`, `%`, `:` or a space. Dex decodes the values. The development secret has no reserved character | New: `test_reserved_characters_are_form_encoded`, `test_unreserved_secret_unchanged` |
| The clients raise `ValueError` for a `code_challenge_method` other than `S256` or `plain` | None. The app uses `S256` | `test_login_redirects_with_pkce_state_and_nonce`, `test_valid_endpoints_accepted` |
| `AsyncOAuth2Client.fetch_token` is a coroutine that awaits the token | None. The app awaits it | `test_callback_creates_session_and_cookie` |
| Authlib ships type hints | mypy checks the calls into Authlib. One annotation fixes the error | `make lint` |

Changes that do not touch the app:
- `InvalidIDTokenError`, the discovery issuer check, the `at_hash` check and `jwks_refresh_interval` are in the web client integrations (`base_client`). The app does not use them.
- The stricter base64url rules are in `authlib.jose`. The app uses joserfc.
- `MissingTokenError` applies to `refresh_token`, `revoke_token` and `ensure_active_token`. The app does not call them.
- The server-side changes apply to an authorization server. The app is a client only.

## Acceptance criteria
- AC1: `pyproject.toml` pins `authlib==1.10.0`. The `uv.lock` diff changes only the `authlib` entry and its specifier.
- AC2: `make lint` passes on Authlib 1.10.0. The fix is one type annotation with the public `ClaimsOption` type, with no `# type: ignore`. The claim options and `_explicit_checks()` do not change.
- AC3: A test proves the client credential encoding of 1.10.0. Reserved characters are form-encoded. An unreserved secret is sent unchanged.
- AC4: `make test`, `make security` and the e2e sign-in test pass on Authlib 1.10.0.

## Security considerations
- Auth/authz impact: Authlib builds the authorization URL and exchanges the code. The claim rules and `_explicit_checks()` do not change. The ID token tests pass on 1.10.0.
- Input handling or injection risk: No change.
- Secrets or credential handling: The client ID and the secret are form-encoded in the Basic header. A production secret with a reserved character needs a provider that decodes the values, as RFC 6749 requires. Dex decodes them. We recommend that the approver confirm this for the production Okta secret.
- Data exposure or privacy impact: No change.
- File system access impact: No change.
- Network or external service impact: No new request. The token request has the same parameters.
- Dependency or supply-chain impact: One pinned package changes. The lock file holds its hashes. `make security` runs pip-audit.
- Security notes for reviewers/testers: Compare the claim options in `_check_claims` with `main`. Only the annotation changes.

## Edge cases
- A secret with a reserved character, for example `a:b`, `p+q/r=` or `100%-sure`.
- A client ID with `:` or a space.
- A secret with only unreserved characters, for example letters, digits, `-`, `_`, `.` and `~`.

## Test guidance
- AC1 -> `git diff origin/main -- pyproject.toml uv.lock`
- AC2 -> `make lint`
- AC3 -> `test_reserved_characters_are_form_encoded`, `test_unreserved_secret_unchanged`
- AC4 -> `make test`, `make security`, `make e2e-dev` (`sign-in.spec.ts`)

## Decision log
- 2026-12-30: Annotate `options` with `authlib.oauth2.claims.ClaimsOption`. It is the type of the `CodeIDToken` parameter, so no cast and no `# type: ignore` is necessary.
- 2026-12-30: Keep the default credential encoding of 1.10.0. RFC 6749 requires it, and Dex decodes it.
