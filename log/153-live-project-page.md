# Packet 153: live project page

## 2026-12-30: build choices

- Viewer skip: spec 147 says that the hub skips a viewer "as the internal `fields` key of `task.changed` on main". Main stores that key, but no code reads it to skip a viewer. Task pages have no viewers (AC-27 rule 3), so the task topic never needed the skip. This packet builds the skip for the project topic only.
- The skip is part of the frame check (`Check.keys`), not of the fan-out. `event_frames()` has no database access. The check runs in the hand-off transaction, so the "Contributors only" flags are the committed flags at hand-off. One query reads the flags of the keys of the viewer's checks. No query runs for a Contributor or for a check without keys.
- A key that names no field definition is not "Contributors only". The standard field keys of packet 150 never name a definition, because a field key has the form `f_` and six characters.
- No write puts a custom field key in `changed_keys` on main. The skip tests write `project.changed` rows through `publish()`, with field definitions inserted by SQL. Organisation project fields come with I4-15.
- Counts mapping: only events that name the project board in `boards` map. A team board only event does not change the project counts. Examples are a team reorder and the departure from the old team board of a team change.
- The archive change of the counts mapping: `Change` has no value `archive` on main. I4-12a adds it and adds it to `COUNT_CHANGES`. The spec records this change of the P text.
- `change` of a `project.changed` row must parse as `Change`. So a frame never carries a text that the row writer did not choose from the enum.
- `AccessWatcher`: the existing `permitted_many()` path checks the new `Check.project` with `_readable_boards()` and the action `project.read`. The function took the action as a new parameter, so the two project reads share one query form.
- `AccessWatcher` does not add project pages to the field refetch views. `_shows()` of `field_affected.py` returns "shown" for every organisation field on a topic kind that it does not know. With project pages as views, a task field retirement refetches every project page. I4-16a adds the project branch.
- The drain of a closing subscription now also reads `project.changed` rows (`FRAME_EVENTS`). Its query filters by `payload.project_id`, which both `project.changed` and the board events hold. So the counts frames of the board events drain too.
- `project.read` passes for every reader of a visible project, so the page check is the visibility check alone, as `get_project()` does it.

## 2026-12-30: web choices

- `projectPurge.ts` uses the `pm-purge` channel name of `discussionPurge.ts`, as the brief and spec 147 say. Each purge class ignores the messages of the other view.
- The board header holds no project page data. With a purge listener, it opens one more `BroadcastChannel` on every board. The App session channel tests count the open channels. So the header has no `purge` action: a closure or a refetch reloads the board, and the board read decides.
- The board header does not reload on the project `subscribed`. Its board subscription is sent first on the same connection, and the board reloads on that `subscribed`. A board reload for each project `subscribed` doubles the board reads of every mount.
- Found while testing: a purge in a second tab can come while an answer of an earlier request is resolved but not rendered yet. The render-time sync of `useShownProject()` then showed that answer again after the purge. The page now tags each answer with the purge generation of its request, and shows only answers of the current generation.
- Existing tests that pinned one subscribe for each board (`BoardLive.test.tsx`, `LiveGap.test.tsx`) now count the board topic, or name both topics.

## 2026-12-30: review round 2

- Finding 1: `Queued.merge()` and `_collapse_refetches()` replaced more than 64 checks with the topic check. That dropped `Check.keys`, so a viewer got a frame of hidden keys alone. It was latent, because no write names a custom field key yet.
  - Fix: `collapsed_check()` in `checks.py`. For a project page, it keeps the project and the union of the keys. A check with no keys, or of another form, gives the topic check.
  - It is exact. A frame leaves when one of its checks passes. For a viewer, that is the case exactly when the union holds a key that is not "Contributors only".
  - A collapsed keyed check still widens with later checks. `check_bytes()` counts the keys. Other topics keep the topic check.
- Finding 2: the board stays shown after a header closure, so the flag `loaded` never changed and the header never subscribed again. `loaded` is now the data of the newest ok answer. Each ok answer is a new object, so the renew effect runs after it.
- Finding 3: `test_project_changed_gives_no_frame` is now `test_project_changed_gives_one_page_frame`. The test plan and the spec of packet 150 keep the old name. They record packet 150, and this packet does not edit them.

## 2026-12-30: check results

- `make lint`, `make security` and `make changelog-check` pass.
- `make test` in its parts: pytest exits 0, Vitest 1,623 tests in 83 files pass, and the web build and the no-eval check pass. The parts ran separately, so the e2e stack saw no change to `web/` during its run.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 145 passed and 1 failed. The new `live-project-page` test passed.
  - The failure is `field-admin.spec.ts:86`. The promotion committed (audit line `field.promoted`), but the "Active organisation fields" table did not show the field within 20 seconds. This packet changes no field code, API or screen.
  - A rerun of `field-admin` and `live-project-page` alone on a new stack passed (7 tests). It is possibly a flake under the load of the full run, with the parallel field tests.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1`, `uv run --no-sync` and `PYTHONPATH=api/src`.

Round 2:

- `make lint`, `make security` and `make changelog-check` pass.
- `make test` as one command passes: pytest 5,628 passed, Vitest 1,630 tests in 83 files, the web build and the no-eval check. The build ran after the e2e run ended.
- `make e2e-dev`: 145 passed and 1 failed. The failure is `at108-two-tabs.spec.ts:46`, a Dex sign-in that took longer than 20 seconds. `make test` ran at the same time. A rerun of the `at108` project alone passed (52 tests).
