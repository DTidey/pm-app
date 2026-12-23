# Test Plan: mypy-25-type-fixes

Path: `docs/test-plans/092-mypy-25-type-fixes.md`

## What changed
- `api/src/pm/auth/sessions.py`: the type of `deleted` in `delete_session()`.
- `api/src/pm/modules/tasks/link.py`: a typed tuple and a comprehension that drops `None` in `lock_link_projects()`.
- `api/src/pm/modules/search/service.py`: the return type of `branch()` in `_branches()`.
- `api/src/pm/live/access.py`: the return type of `_Decision._frame_statement()`.
- `docs/changelog/unreleased/092-mypy-25-type-fixes.md` and `log/092-mypy-25-type-fixes.md` (new).

## Acceptance tests (06)
- None. This is a tooling packet. It covers no product requirement, so no `AT-nn` acceptance test of `docs/requirements/06-delivery-and-acceptance.md` applies.

## Acceptance criteria coverage
- AC1: review of the three packet files, and the run of `.github/scripts/validate_pr.py` in the PR draft.
- AC2: the mypy 2.5.0 run. Refer to "Type check runs".
- AC3: the mypy 2.4.1 run in `UV_NO_SYNC=1 make lint`. Refer to "Type check runs".
- AC4: `git diff origin/main...HEAD` shows no `type: ignore`, no `cast(`, no change in `pyproject.toml` and no change in `uv.lock`.
- AC5: `UV_NO_SYNC=1 make test`. These existing tests run the four changed functions:
  - `delete_session()`: `api/tests/test_sign_out.py`, `api/tests/test_outbox_sessions.py` and `api/tests/test_live_handoff.py`.
  - `lock_link_projects()`: `api/tests/test_project_link_api.py`, `api/tests/test_project_link_access.py`, `api/tests/test_project_link_denials.py` and `api/tests/test_lock_inventory.py`.
  - `branch()`: `api/tests/test_search_api.py` and `api/tests/test_search_plans.py`.
  - `_frame_statement()`: `api/tests/test_live_examine_pacing.py` and `api/tests/test_live_set_stream.py`.
- AC6: `make changelog-check` and review.

## Type check runs
Both runs use the `[tool.mypy]` configuration of `pyproject.toml`, with no arguments, in the repository root. That is the same call as `make lint`.
- Before the fix, mypy 2.5.0: `UV_NO_SYNC=1 uv run --no-sync --with mypy==2.5.0 mypy`. Result: the four errors of the spec, `Found 4 errors in 4 files (checked 435 source files)`.
- After the fix, mypy 2.5.0, the same command. Result: `Success: no issues found in 435 source files`.
- After the fix, mypy 2.4.1, through `UV_NO_SYNC=1 make lint`. Result: `Success: no issues found in 435 source files`.
- `--with` makes a temporary overlay environment. The run changes no lock file and does not install into the shared `.venv`.

## Edge cases
- From spec:
  - A task without a project and no destination: the existing tests that edit an operational task without a link change.
  - The same project as source and destination: the existing link tests.
  - A sign-out with no session row: `api/tests/test_sign_out.py`.
- Additional adversarial cases:
  - The exact column types on the two select functions: mypy 2.5.0 reported three new errors in the callers. The log records this. The packet uses `Select[*tuple[Any, ...]]`.
  - A select of several typed columns passed through `list[Select[Any]]` and `union_stream()`: mypy 2.5.0 accepts the `Select[*tuple[Any, ...]]` values with no change in the callers.
  - The lock order in `lock_link_projects()`: the set order can differ from before. `lock_projects()` sorts the IDs, so the lock order does not change. `api/tests/test_lock_inventory.py` covers the lock sequence.

## Validation commands
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `make changelog-check`
- `UV_NO_SYNC=1 uv run --no-sync --with mypy==2.5.0 mypy`
- `.github/scripts/validate_pr.py` with a fake event.
