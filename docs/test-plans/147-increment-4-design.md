# Test Plan: increment-4-design

Path: `docs/test-plans/147-increment-4-design.md`

## What changed
- New design spec `docs/specs/147-increment-4-design.md`: the Increment 4 design, the build plan, the acceptance mapping and the decisions for David.
- New PR draft, changelog fragment `docs/changelog/unreleased/147-increment-4-design.md` and log file `log/147-increment-4-design.md`.
- No change to code, tests, dependencies, `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- Reason for this test plan: `.github/scripts/validate_pr.py` counts `log/` as code. A PR with code needs the spec, the test plan and the PR draft.

## Acceptance tests (06)
This packet runs no acceptance test. The spec, "Acceptance mapping", is the complete list. It maps every Increment 4 rule, AT part and regression to a build packet. The main parents are:
- 06 parents: AT-02, AT-03, AT-12, AT-25–AT-27, AT-51, AT-54–AT-60, AT-62, AT-93, AT-95, AT-98, AT-120, AT-121, AT-130, AT-137, AT-141 and AT-143. AT-141 and AT-143 have Increment 4 parts that Increment 3 catalogue section 10 defers (DEC-52.5, DEC-52.9). I4-18 writes their child cases.
- 03 parents: AT-14, AT-15, AT-19, AT-24, AT-38, AT-39, AT-70, AT-71, AT-74, AT-76–AT-78, AT-83, AT-85, AT-87, AT-88, AT-91, AT-102, AT-103, AT-106 and AT-107.
- Regressions: AT-28, AT-37 and AT-45 sentence 3.

## Acceptance criteria coverage
| AC | Check | Method |
|---|---|---|
| AC1 | One recommended option and at least one rejected alternative for each real choice | Review of the "Rejected" lines of sections a–j and of "Decisions for David" |
| AC2 | Every design statement has a C, P or New basis | Review. Each bullet of the design starts with or holds its marker |
| AC3 | Every existing name is on main at `b7e43d7` | A `grep` of each file, function, route, table, column and constant in `api/` and `web/`. The log file records the search |
| AC4 | Readiness states each "before Increment 4 begins" rule, met or not, with its DEC | Review against 06 section 2.2 |
| AC5 | Ordered packets with scope, migrations, AT-nn, dependencies and the PR grouping | Review of the build plan table |
| AC6 | Every Increment 4 rule and AT part maps to a packet. The spec lists the cases with no packet | Review against the Increment 4 row, the 06 index, `grep -rn "Increment 4" docs/` and section 10 of both catalogues |
| AC7 | The decisions cover the open P text, the limits and the runtime dependency question, each with 2-4 options | Review of "Decisions for David" |
| AC8 | The spec states that no new ADR is necessary, and why | Review of "Summary" and "Decision log" |
| AC9 | Only the five packet files change | `git diff --name-only origin/main...HEAD` |

## Adversarial checks
- A name that the spec marks as existing but that main does not have. Method: the AC3 search, with each miss fixed or marked New. Round 1 fixed one wrong path (`PAGE_SIZE`).
- A design statement with a C marker whose source is P. Method: check each C citation against the marker of its source. Owner transfer (D-02, AT-19) is P, so Decision 3 asks for it.
- An option in "Decisions for David" that contradicts a C rule without naming the DEC that it needs. Method: check each option against the rule that it names. Decisions 2 B, 9 B and 10 B name their DEC.
- A design path that shows data to a user without access. Method: check the project page events, the candidate lists, the RAG history, the withdrawn content and the archive event recipients against AC-25, AC-27 and AC-29.
- An Increment 4 AT part that the mapping misses. Method: compare the mapping with section 10 of `docs/acceptance/increment-2-catalogue.md` and `docs/acceptance/increment-3-catalogue.md`, rows with "4".
- A write that changes access state without the disclosure revision bump. Method: check every AC-25 rule 20 trigger in sections c, d and e.
- An access-change write with an exclusive hold that grows with the data size. Method: check every write that calls `bump_disclosure_revision()` against section e. Round 2 added a two-step restore. Round 4 replaced it with one transaction (Decision 13 A).
- A real choice without a rejected alternative. Method: read each subsection of sections a to j for a "Rejected" line. Round 2 added them.
- A name marked New that exists on main. Method: `git grep` of every backticked name on a line with "New". Round 2 found `AccessWatcher`, the affected modules, `ProjectFields.tsx`, `AdminFields.tsx` and the "(archived)" marker, and renamed the selector `project_readers()`.
- A packet that uses an event, action, table, column or route of a later packet. Method: walk the build plan in order. Round 2 moved risk/issue values to I4-15 (I4-15b since round 3) and the `project.changed` whitelist to I4-01.
- An Increment 4 part of a catalogue section 10 row with no mapping row. Method: compare both catalogues, section 10, rows with "4", and the 06 index with the mapping. Round 3 restored AT-141 and AT-143.
- A statement about main that the code does not support. Method: read the code behind each "on main" statement. Round 3 corrected the waits of ordinary writes and the topics of `AccessWatcher`.
- A New item that narrows a C or P rule without a decision. Method: check each New item against its rule. Round 3 allowed the optional RAG rating at creation.
- A packet larger than packet 029. Method: compare each packet with the Increment 3 packets of similar scope. Round 3 split I4-15 into I4-15a and I4-15b.
- A recommended option that departs from C text without saying so. Method: check each recommendation against AC-27, AC-28, ARCHITECTURE.md 4.5, 5.3, 6.1 and 6.3, DEC-29, DEC-31 and DEC-37. Round 4 changed Decision 13 to the one-transaction restore.
- A cited source that does not say what the spec claims. Method: open each cited line. Round 4 corrected the 01 section 6.5 and CF-05 citations and added Decision 14.
- A number with no source. Method: check each timeout, retry, page size, target and cap against main or Decisions 11, 15 and 16. Round 4 corrected the retry count to 4 attempts.
- A gate on main that checks the record type or tier and stays closed for a newly opened type. Method: `git grep RecordType.TASK` in the fields module. Round 5 listed each gate.
- A live payload key that `PAYLOAD_KEYS` does not allow. Method: compare each payload of the spec with `api/src/pm/live/outbox.py`. Round 5 added the owner transfer keys.
- A `Timeouts` value with a failure in one direction only. Method: check the new write behind existing holders and existing writers behind the new holder. Round 5 added the reverse case.
- A decision-log statement that a later round retracted. Method: read the log in order. Round 5 marked the superseded bullets.
- A C or P label that its source does not carry. Method: open each source. Round 6 corrected Decision 13 (ARCHITECTURE.md 5.3 is P) and the 01 section 6.4 archive row.
- A read-side role gate that stays closed for a new record type. Method: read `_listed()`, `_field_read()` and `_people_read()`. Round 6 added Decision 17.
- A decision that bundles several questions. Method: read each option. Round 6 split Decision 11 into Decisions 11, 15 and 16.
- A test with no rule behind it. Method: match each test of the test guidance with a spec rule. Round 6 added the grant and owner refusal codes.
- A concurrency pair with a result that the authority cannot give. Method: for each AT-106 pair, check whose authority the revocation removes. Round 7 limited rejection to downgrades and owner transfers and cited DEC-50.6.
- A live frame that holds a field key or a "Contributors only" marker. Method: compare each frame with its payload keys. Round 7 kept `changed_keys` inside the server.
- An access removal with no affected-view trigger. Method: check role, grant, owner, visibility and field mark changes. Round 7 added the role downgrade and the field mark purge.
- A count, board or list statement against D-06 and LIF-03. Method: check each against the D-06 table and the LIF-03 rows. Round 2 changed the counts of an archived project page.

## Commands
- `make lint`
- `make test`
- `make changelog-check`
- A local run of `.github/scripts/validate_pr.py` with a synthetic event for this branch.
- A Python check of the documentation style: sentence length, semicolons, modal verbs, Latin abbreviations and contractions.
