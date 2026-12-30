# Test Plan: authlib-1-10

Path: `docs/test-plans/151-authlib-1-10.md`

## What changed
- File `pyproject.toml`: the pin `authlib==1.10.0`.
- File `uv.lock`: the `authlib` entry and its specifier. No other package changes.
- File `api/src/pm/auth/oidc.py`: the `options` variable of `_check_claims` has the type `dict[str, ClaimsOption]`. The values do not change.
- New file `api/tests/test_token_client_auth.py`: the client credential encoding of Authlib 1.10.0 at the token endpoint.

## Environment
- All checks ran in a throwaway environment, `UV_PROJECT_ENVIRONMENT=/dev/shm/p151-venv`, made with `uv sync --frozen`.
- `uv run python -c "import authlib; print(authlib.__version__)"` printed `1.10.0` in that environment.
- The shared `.venv` stayed on 1.9.12.
- `make e2e-dev` builds its images from the worktree, so the e2e stack also runs 1.10.0.

## Acceptance tests (06)
- AT-20 (C): `test_sign_in.py::test_callback_creates_session_and_cookie` and the other admission tests pass on 1.10.0 without change.
- AT-23 (C / P): `test_sign_in.py::test_callback_refuses_invalid_id_token` (16 cases) passes on 1.10.0 without change.
- The packet adds no AT. It proves that the existing AT evidence still holds on the new library.

## Acceptance criteria coverage
- AC1: the review of `git diff origin/main -- pyproject.toml uv.lock`. The lock diff changes the version, the sdist, the wheel and the specifier of `authlib` only.
- AC2: `make lint` (mypy strict). The review of the diff of `oidc.py` shows one import and one annotation.
- AC3:
  - the test `test_token_client_auth.py::test_reserved_characters_are_form_encoded` (5 cases)
  - the test `test_token_client_auth.py::test_unreserved_secret_unchanged`.
- AC4: `make test`, `make security` and `make e2e-dev`. The e2e test `sign-in.spec.ts` signs in through Dex with each synthetic user.

## Behaviour changes and their cover
- `aud` without the client ID: `test_callback_refuses_invalid_id_token[wrong-audience]`.
- `azp` for a list `aud`: `test_callback_refuses_invalid_id_token[audience-list-without-azp]` and `test_callback_accepts_audience_list_with_azp`.
- The claim checks without the library check: `test_adversarial_explicit_checks_without_library_check` (4 cases).
- The PKCE method check: `test_login_redirects_with_pkce_state_and_nonce` and `test_provider_document.py::test_valid_endpoints_accepted`.
- The awaited `fetch_token`: every sign-in test that exchanges a code.
- The leeway, the nonce and the key rotation: the `expired`, `issued-in-future`, `wrong-nonce` and `missing-nonce` cases and `test_key_rotation_reloads_keys`.
- The client credential encoding: the new tests of AC3. No test covered it before.

## Adversarial cases
- A secret with `:`, the separator of the Basic header: the password holds no `:`.
- A secret with `+`, `/` and `=`, which base64 and form encoding treat in a special way.
- A secret with `%`, which an unencoded value can make a decoding server misread.
- A secret with a space, and a secret with `&`, `?` and `#`.
- A client ID with `:` and a space.

## Failing test first
- The new tests ran on Authlib 1.9.12 first, with the shared `.venv` read only and `PYTHONPATH=api/src:api/tests`.
- The 5 cases of `test_reserved_characters_are_form_encoded` failed. Authlib 1.9.12 sent the raw values.
- `test_unreserved_secret_unchanged` passed on 1.9.12 and on 1.10.0.
- On 1.10.0, all 6 cases pass.
