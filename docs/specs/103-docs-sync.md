# Sync ARCHITECTURE.md and CLAUDE.md with packets 069-102

**Spec file:** `docs/specs/103-docs-sync.md`  
**Spec slug:** docs-sync  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- Packet 068 synced `docs/ARCHITECTURE.md` last, on 2026-12-20. Packet 067 changed `CLAUDE.md` last.
- Since then, `main` merged packets 069-097, 099 and 102. Both files now describe an older repository.
- ARCHITECTURE.md describes the Increment 3 design of DEC-52 as design only. Packets 075-102 built a large part of it. The document does not name the built routes, actions, migrations, grants, problem types, live change values, client purges, web files and the new setting.
- Some ARCHITECTURE.md sentences are now out of date. Examples are the planned `custom_values` and `card_field_keys` columns, the people picker request and the list of `change` values.
- CLAUDE.md does not name the Increment 2 and 3 features, the `docs/acceptance/` and `docs/design/` folders and the changelog checks of packet 083.
- Goal: both files describe what `main` builds at `242af88`. Each new fact names the packet that built it.
- Expected outcome: a reader of ARCHITECTURE.md and CLAUDE.md sees the current repository. The worker and the CF-10 job stay design, as on `main`.

`validate_pr.py` counts `CLAUDE.md`, the packet log file and the tests as code. So this packet has a spec, a test plan and a PR draft.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| POL-01, POL-02 | C | docs/ARCHITECTURE.md, section 4.5 | Records the built action names of packets 077, 084 and 094, and the runtime grants of revisions `0011` and `0012` (P) |
| CF-02, CF-06, CF-11, CF-16, CF-17 | C / P | docs/ARCHITECTURE.md, sections 5.1 and 5.2 | Records the built field definitions, values, people search and card fields (P). The C rules do not change |
| KX-11, CF-15 | C | docs/ARCHITECTURE.md, section 5.3 | Records the built custom field filters and sort of packet 097 (P) |
| CO-01 | C / P | docs/ARCHITECTURE.md, sections 5.1 and 10.2 | Records the built comment table and routes of packet 077 (P) |
| NT-01 | C / P | docs/ARCHITECTURE.md, section 5.1 | Records the status and comment notifications of packet 088 (P) |
| BK-01, BK-02 | C | docs/ARCHITECTURE.md, section 10.2 | Records the built bulk routes of packet 087 (P) |
| RT-01, AC-27 | C | docs/ARCHITECTURE.md, section 6.1 | Records the built team board topic and the `fields` change value (P) |
| KX-07 | C | docs/ARCHITECTURE.md, section 6.6 | Records the built position store of packet 079 (P) |
| DEC-53.1 | C | docs/ARCHITECTURE.md, sections 5.1 and 10.2 | Restates the retirement rule that packet 089 built (C, DEC-53.1) |
| JOB-01 (durable job) | C / P | docs/ARCHITECTURE.md, sections 7 and 12.1 | No change. The worker is not built. Its DEC-52 status stays |

The packet adds no requirement ID and removes none.

## Scope
In scope:
- `docs/ARCHITECTURE.md` (CRLF): sections 4.5, 5.1, 5.2, 5.3, 6.1, 6.2, 6.6, 9.1, 10.1, 10.2, 12.3 and 19.
- `CLAUDE.md` (LF): "What the repository holds now", "CI enforcement" and "Commands", where `main` makes a statement out of date.
- A new test file, `tests/test_architecture_names.py`. It checks that the routes, actions and problem types that ARCHITECTURE.md names exist in the code.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- `docs/requirements/`, including the decision register, the ADRs, the specs of other packets, AGENTS.md, README.md and `.github/`.
- Application code, dependencies and migrations.
- The parallel packets 098, 100, 101 and 104 and their files. ARCHITECTURE.md does not describe them.
- The job worker, the CF-10 job, `field_change`, `outbox_relay_progress`, `outbox_job_effect` and `field.values_changed`. They are not built. Their text stays as packet 068 left it.
- The P marker of the queue library in JOB-01 and section 7 (DEC-52, "Not changed by DEC-52"). The worker is not built, so this packet does not apply it.
- Gaps from packets before 069, for example action names of packets 017, 031 and 043 that section 4.5 does not list. The PR draft lists them for the approver.

## Assumptions
- `main` at `242af88` is the source for every fact.
- The specs, PR drafts and log files of packets 069-102 are the source for the packet that built each fact.
- A sentence is C only where a selected DEC decides it directly. Built detail is P, with "(added 2026-12-24, packet NNN)" or "(revised 2026-12-24, packet NNN)".

## Proposed behavior / API
### Public interface
- No code change. No API change.

### Inputs / outputs
- Inputs: the code on `main`, and the specs of packets 069-102.
- Outputs: the changed ARCHITECTURE.md and CLAUDE.md, and one new doc test file.
- Error handling: not applicable.

### Examples
Not applicable.

## Acceptance criteria
- AC1: ARCHITECTURE.md records what packets 075-102 built, and names the packet of each fact. This covers the action names, the runtime grants of revisions `0011` and `0012`, and the columns and checks of revisions `0011`, `0012` and `0013`. It also covers the built field, filter, sort and card field design. It also covers the team board topic, the `fields` change value, the client purges and the position store. It also covers the web files, the modules, the routes with their problem types and `PM_COMMENTS_ENABLED`.
- AC2: each ARCHITECTURE.md statement that these packets made out of date keeps its old text in a "Superseded by packet NNN" note. Existing revision marks do not change. Quoted table text escapes `|` as `\|`.
- AC3: ARCHITECTURE.md does not describe the worker, the CF-10 job, `field_change`, the relay tables or `field.values_changed` as built. The DEC-52 status of the worker does not change.
- AC4: section 19 has one row for this sync. It lists the packets with nothing to record.
- AC5: CLAUDE.md "What the repository holds now" names the Increment 2 and 3 features, `docs/acceptance/` and `docs/design/`. "CI enforcement" names the changelog checks of packets 067 and 083. Every test that checks CLAUDE.md or ARCHITECTURE.md passes without a change.
- AC6: a new test checks three lists against the code. These are the routes of the section 10.2 route tables, the section 4.5 action list and the problem types of the Errors row. At least three adversarial cases show that an invented name fails.
- AC7: no requirement, AT, DEC or OI ID of `origin/main` disappears from the changed files. The changed lines keep the line endings of each file. No added line holds a `PM-nnn` reference.

## Security considerations
- Auth/authz impact: none. The packet changes no code. The text restates the built access rules. It adds no new rule.
- Input handling or injection risk: none.
- Secrets or credential handling: none. `PM_COMMENTS_ENABLED` is a deploy step flag, not a secret.
- Data exposure or privacy impact: none.
- File system access impact: none. The new test reads repository files only.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: check that no text describes an access rule that the code does not build, and that the worker stays design.

## Edge cases
- Spec 065 section i proposed revision `0012` for I3-09 and `0013` for I3-11. The merge order made `0012` the field definitions (packet 084) and `0013` the bulk activity action (packet 087). ARCHITECTURE.md names the merged numbers.
- Packet 086 added `person_values_not_available`. Packet 094 removed it. ARCHITECTURE.md does not name it.
- Packet 076 said that the team board subscribes to no live topic and has no drag. Packets 079 and 081 added both. ARCHITECTURE.md records the result.
- The people picker sentence of section 5.2 is C / P. Only its P request form changes. The C sentences stay.

## Test guidance
- AC1, AC2, AC3, AC4 -> manual read, and the grep checks of the test plan.
- AC5 -> `tests/test_workflow_docs.py` (existing CLAUDE.md checks) and a manual read.
- AC6 -> `tests/test_architecture_names.py`.
- AC7 -> the ID-loss script and the line-ending script of the test plan.

## Follow-ups
- The P marker of the queue library in JOB-01 and section 7. A docs packet aligns it with DEC-52.1 and DEC-52.2 when the worker packet (I3-18) merges.
- The worker, the CF-10 job and their tables. The I3-18 and later packets record them as built.
- Gaps from packets before 069 (refer to the PR draft, "Items for the approver").

## Decision log
- 2026-12-24: David's decision 2026-12-24: one docs packet syncs ARCHITECTURE.md and CLAUDE.md with packets 069-102. It records only what `main` builds.
- 2026-12-24: the new routes go in new "(P)" route tables in section 10.2, as packets 012, 019, 024 and 037 did. Each table names the packet.
- 2026-12-24: the new test checks the direction from the document to the code. A check from the code to the document fails on gaps from packets before 069, which are out of scope.
