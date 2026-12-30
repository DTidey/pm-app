## Summary

- Spec: `docs/specs/151-authlib-1-10.md`
- Test plan: `docs/test-plans/151-authlib-1-10.md`
- PR draft: `.ai/pr-description/151-authlib-1-10.md`
- This PR supersedes Dependabot PR #219.
- It updates Authlib from 1.9.12 to 1.10.0. David approved the change on 2026-12-30.
- The CI of PR #219 failed in `make lint`. Authlib 1.10.0 ships type hints, and mypy refused the claim options of `CodeIDToken`.
- One type annotation fixes the error. The claim rules do not change.
- A new test pins the one change of 1.10.0 that alters a request of the app: the encoding of the client credentials.

## Changes

- File `pyproject.toml`: `authlib==1.9.12` becomes `authlib==1.10.0`.
- File `uv.lock`: `uv lock --upgrade-package authlib`. Only the `authlib` entry and its specifier change. No new package.
- File `api/src/pm/auth/oidc.py`:
  - new import `from authlib.oauth2.claims import ClaimsOption`
  - `options: dict[str, ClaimsOption]` in `_check_claims`. The values and `_explicit_checks()` do not change.
- New file `api/tests/test_token_client_auth.py`: the client ID and the secret in the Basic header of the token request.
- Packet documents: spec, test plan, this draft, `log/151-authlib-1-10.md` and the changelog fragment.

## Tests

- New test `test_reserved_characters_are_form_encoded` (5 cases). It failed on 1.9.12 and passes on 1.10.0.
- New test `test_unreserved_secret_unchanged`. It passes on both versions.
- Adversarial cases: a secret with `:`, with `+`, `/` and `=`, with `%`, with a space, and with `&`, `?` and `#`. A client ID with `:` and a space.
- The existing ID token tests pass on 1.10.0 without change. For example, `test_callback_refuses_invalid_id_token` (16 cases) and `test_adversarial_explicit_checks_without_library_check` (4 cases).
- All checks ran in a throwaway environment, `/dev/shm/p151-venv`. In it, `import authlib; print(authlib.__version__)` printed `1.10.0`.

## Acceptance criteria

- [x] AC1: `pyproject.toml` pins `authlib==1.10.0`. The `uv.lock` diff changes only the `authlib` entry and its specifier.
- [x] AC2: `make lint` passes on Authlib 1.10.0. The fix is one type annotation with the public `ClaimsOption` type, with no `# type: ignore`. The claim options and `_explicit_checks()` do not change.
- [x] AC3: A test proves the client credential encoding of 1.10.0. Reserved characters are form-encoded. An unreserved secret is sent unchanged.
- [x] AC4: `make test`, `make security` and the e2e sign-in test pass on Authlib 1.10.0.

## Security review

- The ID token checks do not change. `CodeIDToken` gets the same options, and `_explicit_checks()` runs after it.
- joserfc stays on 1.8.0. The signature check, the key set, the leeway and the JOSE errors do not change.
- The token request form-encodes the client ID and the secret in the Basic header (RFC 6749 section 2.3.1). Dex decodes them with `url.QueryUnescape`.
- `make security` passes. pip-audit finds no known vulnerability.

## Items for the approver

- The pin: `authlib==1.10.0`, a new version line (DEC-11).
- The lock diff: the `authlib` version, sdist, wheel and specifier. 1.10.0 needs `typing-extensions` only on Python 3.11 and 3.12, so no package is added.
- The behaviour changes of 1.10.0 that touch the app:
  - `CodeIDToken` refuses an `aud` without the client ID. The app already refused it. Covered by the `wrong-audience` case.
  - `azp` is required only for a list `aud` with more than one value. `_explicit_checks()` keeps its own rule. Covered by the two `azp` tests.
  - The clients raise `ValueError` for a PKCE method other than `S256` or `plain`. The app uses `S256`. Covered by the PKCE tests.
  - `AsyncOAuth2Client.fetch_token` awaits the token internally. The app awaits it. Covered by every code exchange test.
  - `client_secret_basic` form-encodes the client ID and the secret. Covered by the new tests.
- The credential encoding changes the header only for a reserved character, for example `+`, `%`, `:` or a space. The development secret has none.
  - Please confirm that the production Okta client secret has only letters, digits, `-`, `_`, `.` and `~`. The Okta documentation does not state that Okta decodes the values.
  - If the secret has other characters and Okta refuses them, a follow-up can set `encode_client_credentials=False`.
- The web client changes of 1.10.0 (`InvalidIDTokenError`, the discovery issuer check, `jwks_refresh_interval`) and the `authlib.jose` changes do not apply. The app does not use these modules.

## Not in this PR (Follow-ups)

- The mypy override for `authlib` in `pyproject.toml` says that Authlib ships no type information. That is no longer true, and the override has no effect. A later packet can remove it.
- The shared `.venv` stays on 1.9.12 until the merge and the next sync.
- No change to sign-in behaviour, session code, settings or the claim rules.

## Checks

All Python checks ran with `UV_PROJECT_ENVIRONMENT=/dev/shm/p151-venv` (Authlib 1.10.0).

- Lint, `make lint`: passed (ruff check, ruff format, mypy strict on 516 files, import-linter 4 contracts kept, tsc, ESLint).
- Tests, `make test`: passed. pytest 5499 passed. Vitest 1584 passed in 81 files. The web build and the no-eval check passed.
- Security, `make security`: passed. Bandit clean. pip-audit and both npm audits found no known vulnerability.
- Changelog, `make changelog-check`: passed.
- Browser smoke test, `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 143 tests. The image builds from this lock file, so it runs 1.10.0. The sign-in tests of `sign-in.spec.ts`:
  - admin signs in through Dex, sees the section 6.2 lists and signs out
  - owner signs in through Dex, sees the section 6.2 lists and signs out
  - contributor signs in through Dex, sees the section 6.2 lists and signs out
  - viewer signs in through Dex, sees the section 6.2 lists and signs out.
- PR check, `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): passed.
