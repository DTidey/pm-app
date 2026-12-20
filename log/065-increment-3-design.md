# Packet 065: Increment 3 design and build plan

## 2026-12-20: first version

Scope and sources:
- The scope is the Increment 3 row of 06 section 2.3 and every DEC that names Increment 3. `grep -rn "Increment 3" docs/` found DEC-41.1, DEC-42.3, DEC-44.9, DEC-45.15, DEC-45 conditions 3 and 4, DEC-47.2, DEC-47.4, DEC-47.7 and DEC-47.17. The catalogue, section 10, gave the 03 test parts that wait for Increment 3.
- Packet 061 (DEC-50) runs in parallel. This packet does not edit the register, the requirement documents or ARCHITECTURE.md.

Readiness:
- 06 section 2.2 has three rules for Increment 3. DEC-31.4 and DEC-37.3 meet them. The DEC-05 due date "Bulk details before Increment 3" is met for the rules, but three details stay open. Decisions 5, 6 and 7 ask them.

No new ADR:
- ARCHITECTURE.md 5.2 already holds the custom field storage model with C and P parts. A new ADR for it repeats that section.
- The job worker is ADR-0008. The team board topic and the job's live event extend ADR-0009. The DEC docs packet records these extensions.

Job worker:
- AT-58 (C) asks for "a background job" in one transaction. So a synchronous request is not an option. DEC-45.4 keeps ADR-0008 Proposed until the first job needs it, and CF-10 is that job.
- `uv pip compile` on 2026-12-20 resolves `procrastinate` to 3.12.0, the version of the spike group in `pyproject.toml`. Its dependencies are already in `uv.lock` for the spike group.
- The spike failures (points 5, 8 and 10) are export cases. CF-10 renders nothing and stores no file, so they do not block it.

Live events of the CF-10 job:
- One outbox row for each changed task holds the DEC-37.10 commit lock for the whole insert. At 50,000 tasks other writers can reach the 2-second `lock_timeout`. A grouped event keeps the insert to one row. `OutQueue` already folds frames at its limit, so option B stays possible.

Lock order for custom field values:
- A value edit that read an option before a mapping commits can store the removed option after it. A `FOR SHARE` lock on the named definitions, before the task row, orders the edit with the job. ARCHITECTURE.md 4.5 needs the addition.

Bulk archive:
- BK-01 lists bulk archive. DEC-46.4 (C) places the archive writes in Increment 4. The recommendation keeps bulk archive with them. Decision 5 asks David.

Decision 4 changed during the draft:
- A first draft asked whether status notifications cover every state change. NT-01 (C) already says "workflow-state change", so an option against it is not a real choice. The draft now asks for the discussion order, which no document decides.

Validator and the test plan:
- `.github/scripts/validate_pr.py` treats only Markdown under `docs/`, `.ai/` and `.github/` as documentation. `log/065-increment-3-design.md` therefore counts as code. A PR with code needs a linked spec, its test plan and its PR draft. This packet adds the test plan so that the validator passes. Packet 025 had no log file and so needed no test plan.

Name check (AC3):
- A script listed every backticked name of the spec. Each name that the spec calls existing was found on main at `2ac535e` (files, functions, constants, constraints and the procrastinate pin). The other names are New and carry the New marker.
