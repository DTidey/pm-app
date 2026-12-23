# Packet 092: mypy 2.5.0 type fixes

## 2026-12-23: the four fixes

- The approver chose PM-279 A in chat: fix the errors on `main`, then Dependabot rebases PR #140. The mypy bump stays in PR #140.
- `delete_session`: `session` is a `Table`, so `session.c.id` is `Column[Any]` and `connection.scalar()` returns `Any`. The local variable `deleted` now has the type `uuid.UUID | None`. The `id` column is a UUID primary key, so the annotation is exact.
- `lock_link_projects`: `seen` has the type `Any`, so the set literal minus `{None}` keeps `None` in its type. A typed tuple of the two candidates and a comprehension that drops `None` give `set[uuid.UUID]`. The set holds the same IDs as before. `lock_projects()` sorts the IDs, so the set order is not important.
- The two select functions:
  - SQLAlchemy 2.1 types `Select` with a type variable tuple. `Select[Any]` is a select of one column.
  - mypy 2.4.1 accepted `Select[int, int, int, Any, str]` as `Select[Any]`. mypy 2.5.0 does not.
  - First try: the exact column types. mypy 2.5.0 then reported three new errors in the callers.
  - Two errors are `list.append()` calls in `_branches()`. The third error is the `union_stream()` call in `_frame_rows()`. These callers take selects of different shapes.
  - Fix: `Select[*tuple[Any, ...]]`, a select of any columns. SQLAlchemy uses the same form internally (`Select[Unpack[TupleAny]]`). It passes in both mypy versions, with no change in the callers.
- Pattern search: mypy 2.5.0 reports no other error. There are 17 more `Select[Any]` annotations. mypy 2.5.0 accepts them, so this packet does not change them.
- mypy 2.5.0 ran in a temporary overlay environment: `UV_NO_SYNC=1 uv run --no-sync --with mypy==2.5.0 mypy`. This run did not change `uv.lock`, `pyproject.toml` or the shared `.venv`.
- One `make changelog-check` run without `UV_NO_SYNC=1` re-synced the shared `.venv` (`/home/david/pm-app/.venv`) to the origin/main lock. It also re-pointed `pm_app.pth`.
  - The package moves: authlib 1.9.11 to 1.9.12, fastapi 0.168.0 to 0.168.3, grimp 3.20 to 3.21 and import-linter 2.17 to 2.18.
  - Also: pyyaml 6.0.4 to 6.0.5, ruff 0.17.7 to 0.17.8 and uvicorn 0.56.0 to 0.58.0.
  - Hermes checked afterwards: `pm_app.pth` reads `/home/david/pm-app/api/src` again.
