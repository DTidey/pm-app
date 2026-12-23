# Test Plan: e2e-live-board-preview-token

Path: `docs/test-plans/090-e2e-live-board-preview-token.md`

## What changed
- `e2e/tests/live-team-board.spec.ts`: the project link step reads `project-link-options` and sends the preview token and the options revision.
- No change in `api/`, `web/` or the migrations.

## Acceptance tests (06)

| AT | Test | Result |
|---|---|---|
| AT-86 | `live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)", step "A links the task to the restricted project: it leaves B's board (AT-86)" | Passed in all three full runs. Refer to the PR draft, "Checks" |

## Acceptance criteria coverage
- AC1: the step checks that the token is defined, then sends it. The `write()` helper still expects a status below 300.
- AC2: a search of `e2e/` for `project-link`. Only `live-team-board.spec.ts` and `purge-invalidation.spec.ts` match. `purge-invalidation.spec.ts` already sends the token.
- AC3: `flock /dev/shm/pm-e2e.lock make e2e-dev`, all projects.

## Adversarial cases
1. No destination for the restricted project in the options: the token check fails with a clear message.
2. A stale revision: the link uses the options `detail_revision`, so a write between the two reads gives 412 and a failed test.
3. A token for another project: the test picks the destination by project ID, so a token of the open project is never sent.

## Commands
- `UV_NO_SYNC=1 make lint`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
- `make changelog-check`
