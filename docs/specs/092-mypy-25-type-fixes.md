# mypy 2.5.0 type fixes

**Spec file:** `docs/specs/092-mypy-25-type-fixes.md`  
**Spec slug:** mypy-25-type-fixes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-23

## Problem statement
- Dependabot PR #140 bumps mypy from 2.4.1 to 2.5.0.
- The `CI` job of PR #140 fails. mypy 2.5.0 reports four errors on `main`:
  - `api/src/pm/auth/sessions.py:230`: `Returning Any from function declared to return "UUID | None"  [no-any-return]`.
  - `api/src/pm/modules/tasks/link.py:58`: `Argument 1 to "fromkeys" of "dict" has incompatible type "set[UUID | Any | None]"; expected "Iterable[UUID]"  [arg-type]`.
  - `api/src/pm/modules/search/service.py:104`: `Incompatible return value type (got "Select[int, int, int, Any, str]", expected "Select[Any]")  [return-value]`.
  - `api/src/pm/live/access.py:520`: `Incompatible return value type (got "Select[int, Any, Any, Any]", expected "Select[Any]")  [return-value]`.
- Goal: `main` passes mypy 2.4.1 and mypy 2.5.0. Then Dependabot rebases PR #140, and its `CI` job passes.
- The approver decided this scope on 2026-12-23 (PM-279 A): fix the errors on `main`. The mypy bump stays in PR #140.

## Requirements covered
This is a tooling packet. It implements no product requirement ID of `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. It changes no product behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| None | Not applicable | Not applicable | Tooling packet: four type annotations, so that mypy 2.5.0 passes |

## Scope
In scope:
- This spec, the test plan and the PR draft.
- The four type errors in the problem statement. Each fix is a type annotation or a narrowing step, with no change in behaviour.
- The fragment `docs/changelog/unreleased/092-mypy-25-type-fixes.md` and the log file `log/092-mypy-25-type-fixes.md`.

Out of scope / non-goals:
- The mypy version bump. Dependabot PR #140 holds it.
- A change to `uv.lock`, to a dependency pin in `pyproject.toml` or to a requirements file.
- A change to the mypy configuration or to its strictness.
- `# type: ignore` comments and `cast()` calls.
- Other `Select[Any]` annotations that mypy 2.5.0 does not report.
- Migrations, screens, routes and runtime behaviour.

## Assumptions
- SQLAlchemy 2.1 types `Select` with a variadic type parameter (`Select[*_Ts]`). `Select[Any]` names a select of one column of any type.
- `Select[*tuple[Any, ...]]` names a select of any number of columns of any type. SQLAlchemy uses the same form internally (`Select[Unpack[TupleAny]]`).
- mypy 2.5.0 no longer accepts a select of several typed columns as `Select[Any]`.

## Proposed behavior / API
### Public interface
- Functions affected. Only their type annotations change:
  - `pm.auth.sessions.delete_session`: the local variable `deleted` gets the type `uuid.UUID | None`.
  - `pm.modules.tasks.link.lock_link_projects`: a typed tuple of the two candidate project IDs, then a set comprehension that drops `None`. The set has the type `set[uuid.UUID]`.
  - `pm.modules.search.service._branches`: the inner function `branch()` returns `Select[*tuple[Any, ...]]`.
  - `pm.live.access._Decision._frame_statement`: returns `Select[*tuple[Any, ...]]`.
- CLI entry points: none.

### Inputs / outputs
- Inputs and outputs of every function do not change.
- Error handling does not change.

## Acceptance criteria
- AC1: The spec, the test plan and the PR draft exist with the prefix 092. The spec states that the packet covers no product requirement ID and documents the security review.
- AC2: mypy 2.5.0, run with `uv run --no-sync --with mypy==2.5.0 mypy` in the repository root, reports no error.
- AC3: The pinned mypy 2.4.1 passes in `make lint`. All of `make lint` passes.
- AC4: The fixes use no `# type: ignore`, no `cast()`, no change to the mypy configuration and no change to `uv.lock` or to a dependency pin.
- AC5: Runtime behaviour does not change. The existing tests of the four functions pass in `make test`.
- AC6: This packet writes its entry as the fragment `docs/changelog/unreleased/092-mypy-25-type-fixes.md` and its reasoning in `log/092-mypy-25-type-fixes.md`.

## Security considerations
- Auth/authz impact: none. `lock_link_projects` locks the same project IDs in the same order. The access checks do not change.
- Input handling or injection risk: none. The SQL statements do not change.
- Secrets or credential handling: none. `delete_session` still sends only the session row ID.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No dependency changes. The mypy 2.5.0 check runs in a temporary `uv run --with` environment.
- Security notes for reviewers/testers: no meaningful security impact. The packet changes type annotations only.

## Edge cases
- `lock_link_projects` with a task without a project and no destination: the set is empty, as before.
- `lock_link_projects` with the same project as source and destination: the set holds one ID, as before.
- `delete_session` with no matching row: `deleted` is `None`, and no notification goes out, as before.

## Test guidance
- AC1 -> review, and the run of `validate_pr.py` in the PR draft
- AC2 -> the mypy 2.5.0 run in the test plan
- AC3 -> `make lint`
- AC4 -> `git diff` review
- AC5 -> `make test`, with `test_sign_out.py`, `test_outbox_sessions.py`, the `test_project_link_*.py` files, `test_search_api.py`, `test_search_plans.py`, `test_live_examine_pacing.py` and `test_live_set_stream.py`
- AC6 -> `make changelog-check` and review

## Decision log
- 2026-12-23: The approver chose PM-279 A. Fix the errors on `main`, then Dependabot rebases PR #140.
- 2026-12-23: The two select functions return `Select[*tuple[Any, ...]]`, not their exact column types. Reason: their callers collect selects of different shapes in `list[Select[Any]]` and in `union_stream()`. An exact type gives new errors in those callers.
