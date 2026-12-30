# Add the manual RAG rating

**Spec file:** `docs/specs/154-rag-rating.md`  
**Spec slug:** rag-rating  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- The owner and administrators must set a manual RAG rating with a reason on each project (PR-02, PR-05, DEC-22). Main has no RAG columns and no RAG route.
- Every reader of a project must read the current rating, its reason, the date and who set it (AC-10 note 6, AT-91). Only the owner and administrators read the earlier entries (AT-103).
- Main writes project history entries (packet 150), but no route reads them.
- This packet is build packet I4-04 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| PR-02 (RAG row) | C | 01-work-management | Red, Amber, Green or Not rated. Optional at creation. A nonblank reason of at most 500 characters. Who and when are stored |
| PR-05 | C | 01-work-management | Each change is a new history entry with the value, reason, actor and time. No change of status, priority or dates. Completed and Cancelled projects accept a change. An archived project refuses it. Return to Not rated with a reason |
| AC-10 notes 1 to 7 | C | 03-access-control | Only the owner with the Contributor role and administrators set the rating. Viewers and non-owner Contributors read the current entry only. The history follows the current owner at each request |
| AC-10 note 8 | C (DEC-61.1) | 03-access-control | A RAG change never grants or removes access. The note 8 proof test |
| AC-02, AC-04 | C | 03-access-control | A viewer reads the current rating. A user who cannot read the project gets the missing-project answer |
| AC-28 rules 1, 5 and 8 | C | 03-access-control | The check runs inside the write transaction. AT-106 RAG pairs |
| D-05, CON-01 | C | 01-work-management | The change uses `If-Match` on `project.revision` |
| DEC-22, DEC-27 | C | 07-decision-register | Manual rating, no change while archived, return to Not rated |
| DEC-47.2, DEC-50.6 | C | 07-decision-register | The AT-106 RAG pairs and the grant-dependent regression pair |
| DEC-62.11 | C | 07-decision-register | Not rated is the default. The reason limit is 500. History pages of 50 |
| DEC-62.12 | C | 07-decision-register | The project history holds the project entries, for the owner and administrators |
| DEC-62.14 | C | 07-decision-register | The RAG route is exempt from the CF-05 "next edit" rule. Main has no project custom field values, so nothing applies yet |
| DEC-62.18 | C | 07-decision-register | Builds I4-04 as spec 147 designs it |
| CF-12 | C | 01-work-management | The project history is the place of the later custom value entries (I4-15b) |

## Scope

In scope:

- Migration `0017`, as the `0017` row of spec 147, section i.
- `PUT /api/v1/projects/{project_id}/rag` with `If-Match`.
- The optional `rag` and `rag_reason` of `ProjectCreate`.
- The current RAG entry `rag` on `ProjectView`, in the project read and the project list.
- `GET /api/v1/projects/{project_id}/history`.
- The note 8 proof test, the AT-106 RAG pairs and the rerun of the DEC-50.6 regression test.
- The web: the RAG section, the change Dialog, the history section and the optional rating of Create project.

Out of scope / non-goals:

- Written updates, risks/issues, grants, the visibility and owner routes, archive and restore, custom fields (I4-05 and later). Their history entries.
- The AT-106 pairs through the grant route (I4-09b) and the transfer route (I4-10). AT-103 with an owner transfer through a route (I4-10).
- The purge of the RAG history from an open page after a transfer or a downgrade (I4-10).
- Any migration other than `0017`. Any new dependency.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Assumptions

- Main ends at `0016_project_edit.py` at `5768f7f`, so `0017` is free. Revision numbers follow the merge order (the `0005` rule).
- The access fixture of the tests has no grant route. The AT-106 pairs use the SQL access changes of `api/tests/test_project_link_access.py`, as packet 120 does.
- The web has no generated API types.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/projects/router.py`: `PUT /api/v1/projects/{project_id}/rag` and `GET /api/v1/projects/{project_id}/history`.
- `api/src/pm/modules/projects/rag.py` (new): `set_rag()`.
- `api/src/pm/modules/projects/history.py` (new): `project_history()`.
- `api/src/pm/modules/projects/schemas.py`: `RagChange`, `RagView`, `ProjectView.rag`, the new fields of `ProjectCreate`, `ProjectHistoryPage` and its entry schemas.
- `api/src/pm/modules/projects/enums.py`: `RagRating`, `RAG_COLOURS` and `RAG_REASON_MAX`.
- `api/src/pm/modules/projects/service.py`: `rag_view()`, `rag_details()` and the rating at creation.
- `api/src/pm/modules/activity/enums.py`: `ActivityAction.PROJECT_RAG_CHANGED`.
- `api/src/pm/policy/actions.py`: the actions `project.set_rag` and `project.history.read`.
- `api/src/pm/common/problems.py`: `422 rag_unchanged` and the OpenAPI responses of the route.
- `api/src/pm/db/migrations/versions/0017_project_rag.py` (new).
- Web: `ProjectRag.tsx` and `ProjectHistory.tsx` (new), `ProjectOverview.tsx`, `ProjectForm.tsx`, `projectsApi.ts`, `api.ts` and `labels.ts`.

### Actions (P, ARCHITECTURE.md 4.5)

- ARCHITECTURE.md 4.5, "Increment 4 actions", says that the build packets name the RAG and history actions.
- `project.set_rag`: an administrator, or the owner with the Contributor role, on a project that is not archived (AC-10 notes 2 to 5, DEC-27). The rule is the rule of `project.update`, but a separate action keeps the RAG rules apart from the edit.
- `project.history.read`: an administrator, or the owner with the Contributor role, in every project state (AC-10 note 6, DEC-62.12).

### The RAG change

- Input: the header `If-Match: "<revision>"` and the body `{"rating": ..., "reason": ...}`.
  - `rating`: `red`, `amber`, `green` or `not_rated`.
  - `reason`: required, nonblank, at most 500 characters. A longer reason gets `422`. It is never cut (PR-02, DEC-62.11).
  - Any other key gets `422`.
- Output: `200` with `ProjectManagerView` and the header `ETag: "<revision>"`.
- One transaction:
  - sets `rag` (null for `not_rated`), `rag_reason`, `rag_set_at` and `rag_set_by`
  - raises `project.revision` by 1 and sets `updated_at` and `updated_by`
  - writes one `project.rag_changed` entry in `activity` with audience `project_owner_and_administrators`
  - writes one outbox row `project.changed {project_id, change: "detail", changed_keys: ["rag"]}`.
- The same colour with a new reason is a new entry. Each accepted change is a new entry.
- The route changes no lifecycle status, priority, date or task (PR-05).

### Order of the checks

1. A body that is not valid: `422` with the FastAPI `detail` list.
2. A missing or malformed `If-Match`: `428 if_match_required`.
3. In `run_protected_write()`, shared mode: `disclosure_revision` `FOR SHARE`, the fresh actor, then the project row `FOR NO KEY UPDATE` through `visible_projects()`. An unreadable project: `404 not_found`.
4. `project.set_rag`: a viewer, a non-owner Contributor, an owner without the Contributor role and every writer on an archived project get `403 forbidden`.
5. A stale `If-Match`: `409 revision_conflict` with `current`.
6. `not_rated` on a project whose `rag` is null: `422 rag_unchanged`. Nothing changes, and the revision does not rise.

### Note 8 (C, DEC-61.1)

- The RAG change runs in the shared mode of `run_protected_write()`. It never calls `bump_disclosure_revision()` and writes no `access.changed`.
- It sets no `Timeouts`. DEC-62.15 applies to access-change writes only.

### The rating at creation

- `ProjectCreate` gets the optional `rag` and `rag_reason`. Both are present or both are absent. Otherwise `422`.
- A rating at creation sets the four columns and writes one `project.rag_changed` entry in the create transaction. The revision stays 1.
- New P detail: `rag: "not_rated"` at creation gets `422`. A new project is already Not rated (DEC-62.11), so this is the creation form of `rag_unchanged`.
- Without a rating, the project is Not rated, with no entry.

### The current entry on `ProjectView`

- `rag` is `{rating, reason, set_at, set_by}`. `set_by` is `{id, name}`.
- A project that was never rated: `{"rating": "not_rated", "reason": null, "set_at": null, "set_by": null}`.
- A project returned to Not rated keeps the reason, the time and the person of that entry.
- Every reader of the project reads it, in the project read and the project list (AC-10 note 6). It holds no earlier entry.

### The project history

- `GET /api/v1/projects/{project_id}/history?limit=&cursor=`: newest first by (`occurred_at`, `id`). `limit` is 50 by default, at most 200 (DEC-62.11).
- An unreadable project: `404 not_found`. A reader without `project.history.read`: `403 forbidden`. The check runs at each request against the current owner and role (AC-10 note 6).
- The read returns the `project.*` entries with audience `project_owner_and_administrators`. `ix_activity_project` serves it. A row of an action that this code does not know is left out of the page and the total.
- The entries:
  - `project.rag_changed`: `rating` and `reason`
  - `project.edited`: `fields`
  - `project.lifecycle_changed`: `fields`, `from_status` and `to_status`.
- Each entry has `id`, `occurred_at`, `action` and `actor {id, name}`.
- A cursor of another project or a forged cursor gets `400`.
- New P detail: the RAG entry holds the reason text. PR-05 says that the entry holds the reason. The ACT-01 rule "never text" is a rule of the task activity. The audience is the owner and administrators only.

### Migration `0017`

- `project.rag` (`text`, null for Not rated), `rag_reason` (`text`), `rag_set_at` (`timestamptz`) and `rag_set_by` (`uuid`, foreign key to `user`).
- `ck_project_rag`: `rag IS NULL OR rag IN ('red', 'amber', 'green')`.
- `ck_project_rag_reason`: `rag_reason IS NULL OR (btrim(rag_reason) <> '' AND char_length(rag_reason) <= 500)`.
- `ck_project_rag_entry`: `num_nonnulls(rag_reason, rag_set_at, rag_set_by) IN (0, 3)`.
- `ck_activity_action` adds `project.rag_changed`.
- No grant. Revision `0005` grants `UPDATE` on `project`, and revision `0004` grants `SELECT, INSERT` on `activity`.
- The downgrade restores the older `ck_activity_action` as `NOT VALID`, so every history entry stays. It drops the three checks and the four columns.
- New P detail: the downgrade drops the current entry columns. Spec 147, section i, lists no data loss for `0017`. Every value stays in `activity`, and the newest entry is the current rating (PR-05). After a downgrade and an upgrade, each project is Not rated until its next change. The runbook allows image rollbacks only.
- Rollback floor: none. An older image does not read the columns, and a new project from it is Not rated.

### Web

- The RAG section of the project page shows a Badge with the rating text. A colour of the option palette of packet 099 is a second signal (PR-05). The reason, the date and the setter follow.
- The owner and administrators get "Change rating" when the answer holds `revision` and the project is not archived. The Dialog has the rating, the reason with a character counter, Save rating and Cancel.
  - A blank reason or a reason over 500 characters shows an error and sends nothing. Nothing is cut.
  - `422 rag_unchanged` and Not rated on a Not rated project show "The project is already Not rated. Choose a colour."
  - `409` keeps the draft, shows the current rating and saves again with the current revision.
  - `403` and `404` show the denial, and the page reads again.
- The history section shows only with the manager view. It reads 50 entries, with "Load more history". A `403` or `404` removes every entry.
- A `project.changed {change: detail}` frame reloads the page (packet 153, `useLiveProject.ts`).
- The history reads page one again only on a new project revision (a save or a `detail` change) or on Refresh. Another reload, for example a `counts` change, keeps the loaded pages.
- Create project gets "RAG rating (optional)" with Not rated as the default. A colour shows "Reason for the rating" and sends both.

### Examples

```http
PUT /api/v1/projects/0190f0a4-0000-7000-8000-000000000201/rag
If-Match: "3"
Content-Type: application/json

{"rating": "amber", "reason": "Supplier delay on the identity work."}
```

The answer is `200` with `"revision": 4` and `"rag": {"rating": "amber", "reason": "Supplier delay on the identity work.", "set_at": "...", "set_by": {"id": "...", "name": "..."}}`.

## Acceptance criteria

- AC1: Migration `0017` adds the four RAG columns, the three checks and `project.rag_changed`. It upgrades and downgrades as section "Migration `0017`" states. The downgrade keeps every history entry. The runtime privileges on `project` and `activity` do not change.
- AC2: `PUT /api/v1/projects/{project_id}/rag` with `If-Match` sets the rating with a required reason of at most 500 characters. The answer is `200` with `ProjectManagerView` and the new `ETag`. The revision rises by 1. One `project.rag_changed` entry and one `project.changed {change: detail}` row are written. No status, priority, date or task changes.
- AC3: The owner with the Contributor role and administrators set the rating, also on Completed and Cancelled projects. A viewer, a non-owner Contributor and a downgraded owner get `403`. A suspended owner gets `401`. An unreadable project gets `404`. An archived project gives `403` to everyone. A stale `If-Match` gives `409` with the current project. Not rated on a Not rated project gives `422 rag_unchanged`. Nothing changes on a refusal.
- AC4: `ProjectCreate` accepts `rag` and `rag_reason` together. A rating at creation writes one entry in the create transaction. One without the other, `not_rated` and a blank or long reason get `422`, and no project is created. Without a rating the project is Not rated.
- AC5: `ProjectView.rag` holds the current rating, its reason, the date and who set it. The project read and the project list hold it for every reader. No project answer holds an earlier entry.
- AC6: `GET /api/v1/projects/{project_id}/history` returns the `project.*` entries of the owner and administrators audience, newest first, in pages of 50. The current owner with the Contributor role and administrators read it. Others get `403` on a readable project and `404` on an unreadable one. The check follows the current owner at each request.
- AC7: The note 8 proof of spec 147, section g, passes. The RAG change takes `disclosure_revision` `FOR SHARE`, never bumps it and writes no `access.changed`.
- AC8: The AT-106 RAG pairs pass with controlled pauses. Owner downgrade first and owner transfer first reject the RAG change, and nothing commits. RAG change first: it stays, and the next one is denied. A grant removal: the RAG change commits in both orders. `test_at106_7_12_grant_removal_rejects_grantee_edit` passes.
- AC9: The project page shows the RAG section to every reader, with the text and a colour. The owner and administrators change the rating in a Dialog with a reason, and see the `422` and conflict states. Only they see the paged history section. A live `detail` frame reloads the rating. Create project offers an optional rating.

## Security considerations

- Auth/authz impact: two new routes. `project.set_rag` and `project.history.read` run on the project row that the fresh actor reads (AC-28). An unreadable project gives the same `404` as a missing project. The history audience is checked at each request against the current owner (AC-10 note 6).
- Access effect: a RAG change never grants or removes access (DEC-61.1). The write takes the shared lock and never bumps the disclosure revision. The note 8 proof test checks the visible sets of six users.
- Input handling or injection risk: the reason is plain text with `StorableText`, a nonblank check and a limit of 500 characters. A database check is the second guard. Extra keys are refused. SQLAlchemy binds every value.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The current reason is readable by every reader of the project (AC-10 note 6). A user who cannot read the project receives no rating or reason (AC-10 note 7).
  - The earlier entries are only in the history route. `ProjectView` holds the current entry only.
  - The outbox row and the live frame hold no rating and no reason. `changed_keys` stays on the server.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.

## Edge cases

- A project returned to Not rated: `rag` is null, and the reason, the time and the setter stay.
- Not rated on a project returned to Not rated: `422 rag_unchanged`.
- A Completed project whose owner sets a rating: allowed.
- An owner downgraded to Portfolio viewer: the next RAG change gets `403`, and the next history read gets `403`.
- An owner change with SQL: the former owner gets `403` on the history. The new owner reads every entry.
- An archived project: the history is readable, and the change is refused.

## Test guidance

- AC1 -> `api/tests/test_project_rag_migration.py`, `test_database.py::test_alembic_upgrade_and_downgrade`
- AC2 -> `test_project_rag_api.py`: `test_at93_2_5_12_owner_sets_amber`, `test_at93_8_11_reason_limit`, `test_at93_13_14_earlier_entries_stay`, `test_at93_15_17_no_other_field`, `test_at93_18_tasks_never_change_rating`, `test_same_colour_new_reason_is_new_entry`, `test_outbox_event`
- AC3 -> `test_project_rag_api.py`: the AT-91 and AT-93 denial cases, `test_at28_14_16_stale_revision`, `test_not_rated_twice_refused`, `test_if_match_required`
- AC4 -> `test_project_rag_api.py`: `test_at93_1_new_project_not_rated`, `test_at93_33_create_with_rating`, `test_at93_34_35_create_refused`
- AC5 -> `test_project_rag_api.py`: `test_at91_13_14_readers_read_current`, `test_at91_17_19_unreadable_project`
- AC6 -> `api/tests/test_project_history_api.py`
- AC7 -> `test_project_rag_access.py`: `test_at91_20_25_note8_proof`, `test_note8_shared_mode`, `test_note8_never_bumps`
- AC8 -> `test_project_rag_access.py`: `test_at106_25_29_downgrade`, `test_at106_30_34_owner_transfer`, `test_at106_35_36_grant_removal`. `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit`
- AC9 -> `web/src/ProjectRag.test.tsx`, `e2e/tests/project-rag.spec.ts`

## Decision log

- 2026-12-30: Migration `0017` is free on main at `5768f7f`. The number follows spec 147, section i.
- 2026-12-30: The actions `project.set_rag` and `project.history.read` are new. ARCHITECTURE.md 4.5 leaves their names to this packet.
- 2026-12-30: P change of spec 147 (DEC-62.18): the downgrade of `0017` drops the current entry columns. The history stays in `activity`. If the columns stay, the schema is not the `0016` schema, and the next upgrade fails.
- 2026-12-30: P detail: `not_rated` at creation gets `422`, because a new project is Not rated already.
- 2026-12-30: P detail: the RAG entry holds the reason text, as PR-05 requires.
- 2026-12-30: The check order puts the authority before the revision, as packet 150 does. So a denied user never reads the `409` body with the manager view.
