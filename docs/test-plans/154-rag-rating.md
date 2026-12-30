# Test Plan: rag-rating

Path: `docs/test-plans/154-rag-rating.md`

## What changed

- Migration `0017`: the four RAG columns of `project`, three checks and the activity action `project.rag_changed`.
- New route `PUT /api/v1/projects/{project_id}/rag` with `If-Match`.
- `ProjectCreate` accepts an optional rating with its reason.
- `ProjectView.rag` holds the current RAG entry.
- New route `GET /api/v1/projects/{project_id}/history`.
- Web: the RAG section, the change Dialog, the history section and the optional rating of Create project.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns these parts to I4-04: AT-91 (project detail), AT-93 (whole test), AT-103 (without an owner transfer route) and AT-106 (the RAG change). It also assigns the regressions AT-28 (stale RAG write) and AT-37 (the RAG reason limit, in AT-93.8 to AT-93.11).
- The test names hold the child case IDs of `docs/acceptance/increment-4-catalogue.md`.
- Cases of other packets:
  - AT-93.27 (restore, then change) is a case of I4-12c.
  - AT-93.32 is a manual case.
  - AT-103.13 to AT-103.17 (owner transfer through the route) are cases of I4-10.

## Acceptance criteria coverage

The API tests are in `api/tests/`. The web tests are in `web/src/ProjectRag.test.tsx`. The browser test is `e2e/tests/project-rag.spec.ts`.

- AC1: `test_project_rag_migration.py`: `test_runtime_role_privileges`, `test_single_head`, `test_lists_match_the_enum`, `test_columns_and_checks`, `test_upgrade_downgrade_upgrade`, `test_adversarial_checks`. `test_database.py::test_alembic_upgrade_and_downgrade` (head `0017`).
- AC2: `test_project_rag_api.py`:
  - `test_at93_2_5_12_owner_sets_amber` (AT-93.2 to AT-93.5, AT-93.12)
  - `test_at93_8_11_reason_limit` (AT-93.8 to AT-93.11, AT-37)
  - `test_at93_13_14_earlier_entries_stay` (AT-93.13, AT-93.14)
  - `test_at93_15_17_no_other_field` (AT-93.15 to AT-93.17)
  - `test_at93_18_tasks_never_change_rating` (AT-93.18)
  - `test_at93_19_21_closed_projects_accept` (AT-93.19 to AT-93.21)
  - `test_at93_28_29_return_to_not_rated` (AT-93.28, AT-93.29)
  - `test_same_colour_new_reason_is_new_entry`, `test_outbox_event`.
- AC3: `test_project_rag_api.py`:
  - `test_at93_6_7_30_reason_required` (AT-93.6, AT-93.7, AT-93.30)
  - `test_at93_22_25_archived_refused` (AT-93.22 to AT-93.25)
  - `test_at91_1_4_26_27_readers_denied` (AT-91.1 to AT-91.4, AT-91.26, AT-91.27)
  - `test_at91_7_8_28_managers_rate` (AT-91.7, AT-91.8, AT-91.28)
  - `test_at91_9_10_downgraded_owner_denied` (AT-91.9, AT-91.10)
  - `test_at91_11_12_suspended_owner_denied` (AT-91.11, AT-91.12)
  - `test_at28_14_16_stale_revision` (AT-28.14 to AT-28.16)
  - `test_not_rated_twice_refused`, `test_if_match_required`, `test_rag_and_history_rules`.
- AC4: `test_project_rag_api.py`: `test_at93_1_new_project_not_rated` (AT-93.1), `test_at93_33_create_with_rating` (AT-93.33), `test_at93_34_35_create_refused` (AT-93.34, AT-93.35).
- AC5: `test_project_rag_api.py`: `test_at91_13_14_readers_read_current` (AT-91.13, AT-91.14, AT-103.5 to AT-103.8), `test_at91_17_19_unreadable_project` (AT-91.17 to AT-91.19). `test_projects_api.py::test_viewer_reads_project_detail` (the key set).
- AC6: `test_project_history_api.py`:
  - `test_at103_11_12_managers_read_history` (AT-103.11, AT-103.12)
  - `test_at103_1_4_readers_denied` (AT-103.1 to AT-103.4)
  - `test_granted_viewer_denied`, `test_unreadable_project_not_found`
  - `test_current_owner_checked_each_request` (AC-10 note 6)
  - `test_entries_of_each_action`, `test_pages_of_fifty`.
- AC7: `test_project_rag_access.py`: `test_at91_20_25_note8_proof` (AT-91.20 to AT-91.25), `test_note8_shared_mode`, `test_note8_never_bumps`. The new entry of `test_write_inventory.py`.
- AC8: `test_project_rag_access.py`:
  - `test_at106_25_29_downgrade` (AT-106.25 to AT-106.29)
  - `test_at106_30_34_owner_transfer` (AT-106.30 to AT-106.34)
  - `test_at106_35_36_grant_removal` (AT-106.35, AT-106.36).
  - The rerun of `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` (AT-106.37, AT-106.38).
- AC9:
  - `ProjectRag.test.tsx`: the cases AT-91.5, AT-91.6, AT-91.15, AT-91.16, AT-93.26 and AT-93.31.
  - `ProjectRag.test.tsx`: the change, the reason errors, `rag_unchanged`, the AT-28 conflict and the denial.
  - `ProjectRag.test.tsx`: the history with Load more and its denial, and AT-103.9 and AT-62.41 (a live `detail` frame).
  - `ProjectRag.test.tsx`: a `counts` reload with the same revision reads no history and keeps the loaded pages. A `detail` reload with a new revision reads page one again.
  - `ProjectRag.test.tsx`: the Create project cases AT-93.1, AT-93.33 and AT-93.34.
  - `project-rag.spec.ts`: the owner sets and changes a rating and reads the history. A Portfolio viewer reads the rating with no control and no history.
  - `test_project_rag_access.py::test_at103_9_10_18_19_live_refetch` (AT-103.9, AT-103.10, AT-103.18, AT-103.19, AT-62.41): the live frame of a viewer and a Contributor, and their refetch.

Shared tests that this packet updates:

- `test_projects_api.py`: `VIEW_KEYS` adds `rag`.
- `test_project_edit_migration.py`: the head check without a number, and the `0016` action list against the `0017` old list.
- `test_database.py`: the head is `0017`.
- `test_read_snapshot_inventory.py`, `test_write_inventory.py`, `test_viewer_team_exposure.py` and `test_session_binding_inventory.py`: the two new routes, appended at the end.
- `web/src/testSupport.ts`: `NOT_RATED_RAG` and an empty default answer for the history read. `ProjectOverview.test.tsx` and `ProjectLive.test.tsx` add `rag` to their fixture.
- `e2e/playwright.config.ts`: the `project-rag` project.

## Edge cases

- From spec:
  - Return to Not rated keeps the reason, time and setter: `test_at93_28_29_return_to_not_rated`.
  - Not rated twice: `test_not_rated_twice_refused`.
  - Completed and Cancelled projects: `test_at93_19_21_closed_projects_accept`.
  - Downgraded owner: `test_at91_9_10_downgraded_owner_denied`, `test_current_owner_checked_each_request`.
  - Former owner and new owner: `test_current_owner_checked_each_request`.
  - Archived project: `test_at93_22_25_archived_refused`, `test_entries_of_each_action` (history readable).
- Additional adversarial cases:
  - An unknown rating, an upper-case rating, a lifecycle status and `rag` in the RAG body get `422`. The project `PATCH` still refuses `rag` and `rag_reason`: `test_adversarial_body_refused`.
  - Two concurrent changes with the same `If-Match`: one `200`, one `409`, one entry: `test_adversarial_concurrent_changes`.
  - A cursor of another project and a forged cursor get `400`: `test_adversarial_cursor_of_other_project`.
  - An entry of another audience and an entry of another project never show: `test_adversarial_other_audience`.
  - A missing project and an unreadable project get the same `404` body for the change: `test_at91_17_19_unreadable_project`.
  - The database checks refuse a wrong colour, a blank or long reason and a partial entry: `test_adversarial_checks`.
  - A live subscriber who cannot read a project gets no frame of it: `test_adversarial_unreadable_page_gets_nothing`.
  - A reason of white space only, also a tab and a new line: `test_at93_6_7_30_reason_required`.

## Regression risks

- Every project answer has the new key `rag`. A client that pins the key set must add it. The web types and fixtures add it.
- The project read joins `user` a second time for the setter name. The list reads one more column for each row.
- The note 8 proof covers six users and the shared lock. An access-change mode in a later change of this route fails `test_note8_shared_mode`.

## Commands

- `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_project_rag_api.py api/tests/test_project_history_api.py api/tests/test_project_rag_access.py api/tests/test_project_rag_migration.py -q`
- `npm --prefix web test -- src/ProjectRag.test.tsx`
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
