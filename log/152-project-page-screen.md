# Packet 152: project page screen

## 2026-12-30: build choices

- Edit control: the read answer holds `revision` only for a manager (`ProjectManagerView`). `project.update` is a manager on a project that is not archived. So the page shows "Edit project" when `revision` is present and `archived` is false. No new field in the read answer was necessary.
- Counts: spec 147 section a and DEC-62.7 (C) say that the page counts use Unarchived only, and that an archived project then shows zero. On main, `counted_project_tasks()` ignores the archive flag of the project, so the read of an archived project gave non-zero counts.
  - The change is in `get_project()` and `manager_view()` (`_page_counts()`), not in the selector. The list in the Include archived scope must still count the tasks of an archived project.
  - The build plan row of I4-02 names "Unarchived only counts". The scope choice and the Include archived counts of the page stay with I4-13.
- Notice "Project archived": DEC-62.7 (C) names it for the page. It costs one line, so the page shows it now. No route archives a project on main yet.
- Limits: no `maxLength` on the boxes, because a paste into a box with `maxLength` is cut with no message. The counter and the local check follow `CommentForm.tsx` (packet 082). The counter counts code points, as Python `len()` does on the server.
- Conflict: the form follows the task page (packet 019). It keeps the draft, takes the `current` body as the new base and lists the changed current values. The page also reads the project again, so the facts above the form are current.
- `403` and `404` on a save also read the page again. When the new answer is the viewer schema, the form closes. Access loss closes the draft, as the task page does after a purge.
- A failed background read keeps the last shown project. A read that gives `404` or `403` drops it.
- New result kind `dates-not-valid` in `api.ts` for `422 project_dates_not_valid`. Without it, the problem body became `failed`, and the form showed "The save failed".
- "Open board" on the page for Contributors and administrators: spec 147 does not name it. It is a link only, and a Contributor who came from the board needs a way back. The spec records it as a P statement of this packet.
- Visibility shows read only. The change has its own route in I4-11 (DEC-62.4).
- E2E: `walk-through.spec.ts` expected no project link for a viewer. Spec 147 section a now links the viewer to the project page, so the step checks that the link goes to `/overview`.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1` and `PYTHONPATH=api/src`.

## 2026-12-30: check results

- The full `make test` run gave 5,060 passed and 521 setup errors. Every error was `FileNotFoundError` for the pytest temporary folder under `/dev/shm`. The folder disappeared during the run, outside this packet.
- The 19 files with errors passed in full with a new temporary folder. Vitest, the web build and the no-eval check then passed.
- `make e2e-dev` passed 145 tests, the two new `project-page` tests included.

## 2026-12-30: review round 2

- After a `200` save, the page dropped the answer and waited for the reread. A failed reread then showed "Saved." beside the old values. The page now shows the answer at once, when `isProjectDetail()` accepts it.
- A `409` whose `current` failed `isProjectDetail()` kept the old base revision, so every later Save got `409`. The form now takes the next page project, the reread, as its base.
- `editing` stayed true after a reread hid the form. A later manager view then opened the form with no click. The page now resets `editing` when the form is not available.
- The list and board link tests named AC4. The spec and the test plan name AC7. The comments now say AC7.
- New tests: a `404` save, a network error, a failed reread after a save and a `409` with an invalid `current`.
- Against the round 1 code, the tests of the first three findings failed, and the `404` and network tests passed.
- Round 2 checks: `make test` gave pytest 5,581 passed and Vitest 1,615 passed, with no setup error. `make e2e-dev` passed 145 tests.
