# Packet 103: sync ARCHITECTURE.md and CLAUDE.md with packets 069-102

## 2026-12-24: sources, scope limits and markers

- Source of each fact: the code on `main` at `242af88`. The specs, PR drafts and logs of packets 069-102 gave the packet of each fact. A route diff between `e6ff7be` (packet 068) and `HEAD` lists 26 new routes and no removed route.
- Spec 065 section i proposed `0012` for I3-09 and `0013` for I3-11. The merge order swapped them. ARCHITECTURE.md names the merged revisions: `0012` field definitions (packet 084), `0013` the bulk activity action (packet 087).
- Packet 068 applied every ARCHITECTURE.md item of the spec 065 "Follow-ups" list as design text. This packet adds "built" sentences next to that text. It does not rewrite the design text, because the design text stays true.
- One item of the spec 065 list is still open. It is the P marker of the queue library in JOB-01 and section 7 (DEC-52, "Not changed by DEC-52"). The worker is not built on `main`, and packet 104 can build it in parallel. The brief says to keep the DEC-52 status of the worker. So the marker stays, and the PR draft lists it.
- Markers: every built fact is P, with an "(added 2026-12-24, packet NNN)" mark. One new C sentence: the retirement rule of the `team` row, because DEC-53.1 decides it directly. Packet 089 built it, and packet 093 recorded it.
- Out-of-date statements: five sentences changed, each with a "Superseded by packet" note. These are the planned `card_field_keys` and `custom_values` columns, the people picker request, the `change` values and the open I3-04 check of the position store key.
- The packet 068 lock note of section 4.5 stays. Two P paragraphs record the built locks. The definition write takes an advisory lock of the field set between the project row and the definition row. The C list of DEC-29.4 does not name this lock. The PR draft lists it for the approver.
- Packet 069 removed `run_notification_purge()`. ARCHITECTURE.md never named it, so nothing changes. The API process still runs the notification purge (`pm.live.purge`), as section 5.5 says.
- Packets with nothing to record: 069, 070, 071, 072, 074, 078, 080, 083, 090 and 092. They change tests, fixtures, requirement documents, the PR validator or type annotations only. Packet 083 goes in CLAUDE.md, "CI enforcement".
- Gaps from packets before 069 stay out of scope. Examples: the actions `task.reorder` (packet 017), `inbox.use` (packet 031) and `task.link_project` (packet 043) are not in the 4.5 list. The 4.5 boundary item still says that the live hub does not exist. The `notification` row still says that no route reads notifications. The PR draft lists them.
- Test: the new test checks from the document to the code. A check from the code to the document fails on the gaps above. The test reads the route tables of 10.2 only, because the design text of sections 5.2 and 5.3 names design routes on purpose.
- CLAUDE.md: "Only Alembic reads `PM_MIGRATION_DATABASE_URL`" was out of date since packet 007. The operator commands read it too (ARCHITECTURE.md 12.3). The sentence now names both. No test checks it.
- No existing test needed a change.
