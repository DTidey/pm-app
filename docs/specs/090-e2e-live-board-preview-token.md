# Send the preview token in the live team board browser test

**Spec file:** `docs/specs/090-e2e-live-board-preview-token.md`  
**Spec slug:** e2e-live-board-preview-token  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-23

## Problem statement
- `e2e/tests/live-team-board.spec.ts:55` (packet 081) fails on `main` from `85bf841`. The `E2E` run 51186957440 shows it.
- Its project link step sends `POST /api/v1/tasks/<id>/project-link` with no `preview_token`. The API answers `428 preview_token_required`.
- The e2e stack runs comment deploy step 2 from packet 082. In step 2, a project link needs the preview token of the destination (packet 077).
- `e2e/tests/purge-invalidation.spec.ts` already reads the token from `project-link-options` and sends it.
- Goal: the test sends the token, as the API requires. No assertion becomes weaker.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-86 | C | docs/requirements/06-delivery-and-acceptance.md | The team board departure step of the browser test runs again |

The packet changes no requirement, no API, no web code and no migration.

## Scope
In scope:
- `e2e/tests/live-team-board.spec.ts`: the project link step reads `project-link-options`, then sends the preview token and the revision of the options snapshot.
- A search of every e2e test for the project link route. Only `live-team-board.spec.ts` and `purge-invalidation.spec.ts` use it. `purge-invalidation.spec.ts` already sends the token.
- The packet files: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A change of the API, the web code or a migration.
- A change of `e2e/tests/at108-*`. They do not use the project link route.
- A shared e2e helper for the project link. Two tests use the route, and `support.ts` has no write helper.

## Proposed behavior / API
- The test reads `GET /api/v1/tasks/<id>/project-link-options` as user A.
- It finds the destination of the restricted project and reads its `preview_token`. The test fails if the token is missing.
- It sends `POST /api/v1/tasks/<id>/project-link` with `project_id`, `preview_token` and `If-Match` of the options `detail_revision`.
- The token is a digest of the task ID, `detail_revision`, `discussion_revision`, the destination scope and its audience (`api/src/pm/modules/tasks/preview.py`).
- The save computes the token again in its write transaction and compares it. It also checks the `If-Match` revision. The test takes both from the same options read, so they agree.

## Acceptance criteria
- AC1: The project link step of `live-team-board.spec.ts` sends the preview token of the restricted project from `project-link-options`. It sends the revision of the options snapshot. The test fails if the token is missing.
- AC2: No other e2e test sends a project link without a preview token.
- AC3: All E2E tests pass in `make e2e-dev`. No assertion of the test becomes weaker.

## Security considerations
- No meaningful security impact. The change is in a browser test only.
- The test now follows the packet 077 rule: a project link needs a preview token. No check of the API changes.

## Edge cases
- The options do not list the restricted project: the test fails at the token check, not at the link.
- The task changed after the options read: the link answers 412, and the test fails. Nothing else writes the task in this step.

## Test guidance
- AC1 -> `e2e/tests/live-team-board.spec.ts` "the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)".
- AC2 -> a search of `e2e/` for `project-link`. Refer to the log file.
- AC3 -> `make e2e-dev`.

## Follow-ups
- Run the `E2E` workflow before merge. Packets 048 and 085 propose it. Packets 081 and 082 each passed alone, and their merge failed on `main`.
- Watch two keyboard-only `manual-sessions` tests for intermittent failures under host load. Each failed once in a different full run. Refer to the PR draft, "Not in this PR (Follow-ups)".

## Decision log
- 2026-12-23: test fault, not API fault. The 428 answer is the packet 077 rule in step 2. The test is older than step 2 in the e2e stack.
