## Summary
- Spec: `docs/specs/092-mypy-25-type-fixes.md`
- Test plan: `docs/test-plans/092-mypy-25-type-fixes.md`
- PR draft path: `.ai/pr-description/092-mypy-25-type-fixes.md`
- Requirements covered: none. This is a tooling packet.
- mypy 2.5.0 reports four errors on `main`, so Dependabot PR #140 (mypy 2.4.1 to 2.5.0) fails. This packet fixes the four errors with type annotations only.
- No behaviour change, no migration, no dependency change and no screen change.

## Changes
- `api/src/pm/auth/sessions.py`: `deleted` in `delete_session()` has the type `uuid.UUID | None`.
- `api/src/pm/modules/tasks/link.py`: `lock_link_projects()` builds the ID set from a typed tuple with a comprehension that drops `None`. The set has the type `set[uuid.UUID]` and holds the same IDs.
- `api/src/pm/modules/search/service.py`: `branch()` returns `Select[*tuple[Any, ...]]`, a select of any columns.
- `api/src/pm/live/access.py`: `_Decision._frame_statement()` returns `Select[*tuple[Any, ...]]`.
- `docs/changelog/unreleased/092-mypy-25-type-fixes.md` and `log/092-mypy-25-type-fixes.md` (new).
- No `# type: ignore`, no `cast()`, no mypy configuration change. `uv.lock` and `pyproject.toml` do not change.

## Tests
- [x] AC1: The spec, the test plan and the PR draft exist with the prefix 092. The spec states that the packet covers no product requirement ID and documents the security review.
- [x] AC2: mypy 2.5.0, run with `uv run --no-sync --with mypy==2.5.0 mypy` in the repository root, reports no error.
- [x] AC3: The pinned mypy 2.4.1 passes in `make lint`. All of `make lint` passes.
- [x] AC4: The fixes use no `# type: ignore`, no `cast()`, no change to the mypy configuration and no change to `uv.lock` or to a dependency pin.
- [x] AC5: Runtime behaviour does not change. The existing tests of the four functions pass in `make test`.
- [x] AC6: This packet writes its entry as the fragment `docs/changelog/unreleased/092-mypy-25-type-fixes.md` and its reasoning in `log/092-mypy-25-type-fixes.md`.
- mypy 2.5.0 before the fix: `Found 4 errors in 4 files (checked 435 source files)`.
- mypy 2.5.0 after the fix: `Success: no issues found in 435 source files`.
- mypy 2.4.1 after the fix (`make lint`): `Success: no issues found in 435 source files`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: `lock_link_projects()` locks the same project IDs. `lock_projects()` sorts them, so the lock order does not change.

## Items for the approver
- The approver decided this scope on 2026-12-23 (PM-279 A). The decision is in chat only.
- After this PR merges, comment `@dependabot rebase` on PR #140. Its `CI` job then runs mypy 2.5.0 on the fixed code.
- The two select functions use `Select[*tuple[Any, ...]]`, not their exact column types. The exact types gave three new errors in callers that take selects of different shapes. The log records the details.

## Not in this PR (Follow-ups)
- The mypy 2.5.0 bump. Dependabot PR #140 holds it.
- 17 other `Select[Any]` annotations. mypy 2.5.0 accepts them. A later packet can change them to `Select[*tuple[Any, ...]]` where they hold several columns.

## Checks
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `make changelog-check`
- [x] `UV_NO_SYNC=1 uv run --no-sync --with mypy==2.5.0 mypy`: no error.
- [x] `.github/scripts/validate_pr.py` with a fake event of `base.sha` = `origin/main` and `head.sha` = `HEAD`: passes.
