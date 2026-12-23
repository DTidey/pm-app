# Packet 089: team retirement skips closed-project tasks

## 2026-12-23: the rule and where it lives

- Decision: the approver chose option A of PM-274 on 2026-12-22, in chat. A task of a Closed or archived project does not block the team retirement. The register entry follows in the next docs packet.
- Conflict with a C sentence: 01-work-management, section 5.1 (C, DEC-41.1). It says that the service refuses the retirement while the team has a task that is not Done and not archived. This packet narrows that count before the register records the change. The approver ordered this sequence. The PR draft names the sentence for the docs packet.
- One rule for both readers. `blocks_retirement()` in `teams/service.py` returns the WHERE clauses. `retire_team()` wraps them in `EXISTS`. The outstanding route adds them to `visible_tasks()`. So the list and the refusal cannot disagree.
- The open test reuses `OPEN_LIFECYCLE` from `pm.policy.actions`, the set behind `ProjectRecord.open_for_task_work` and LIF-03. Every task that counts is a task whose team move LIF-03 allows to an administrator.
- Subquery, not a join: the outstanding route already joins `project` through `visible_tasks()`, and `retire_team()` reads `task` only. An `IN (SELECT project.id ...)` works in both. A compile check showed that SQLAlchemy keeps its own `FROM project` next to the outer join, so no alias is needed.
- No lock on project rows. A project that reopens during or after the retirement gives the same state: a not-Done task of a retired team. The outstanding route lists it again, and the bulk team change moves it. `test_reopened_project_after_retirement` shows the after case.
- `test_bulk_api.py::test_closed_project_task_blocks_retirement` asserted the old gap. It is removed. Its LIF-03 assertion (the bulk team change gives `denied` to an administrator) moved to `test_open_tasks_still_block`.
- Spec 087 gets a revision line under "Outstanding tasks" and a decision log entry. Its test plan points to the new file. The packet 087 PR draft stays as the record of that PR.
