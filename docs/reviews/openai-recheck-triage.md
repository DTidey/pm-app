# Triage of the OpenAI re-check (GPT-6.2 Sol, 2026-12-02)

Raw output: `openai-recheck-raw.md`.

## Result on the 55 original findings

| Verdict | Count |
|---|---|
| Resolved | 17 |
| Resolved differently, acceptable | 4 (R-007, R-015, R-025, R-032) |
| Partly resolved | 32 |
| Resolved differently, not acceptable | 2 (R-003, R-033) |

Plus 22 new problems (N-001–N-022, 7 of them High).

## Diagnosis

Most of the new and "partly resolved" items are not product questions. They are edge cases in the very detailed implementation design that the architecture now spells out in prose: lock orders, file rename races, resume-token provenance, per-connection delivered sets. Each round of prose adds new surface for the next review to attack. Two simplifications remove whole groups of findings instead of patching them.

### S1. Live events become invalidation-only (removes R-001, R-002, R-005, N-003, N-005, N-022, most of N-004)

A live event carries only "task T changed" or "board B column C changed". The server sends it only to recipients entitled to read T, in its old or new scope. The client then refetches through the normal REST endpoints, which already apply POL-01.

- There is no field filtering in the hub and no per-connection delivered sets.
- Resume becomes "refetch the open views".
- AC-27's rule "name only cards already delivered" is relaxed to "name only tasks the recipient is entitled to read". Naming a task the recipient may read is not a disclosure.
- Cost: one extra small REST read per change per viewer. That is trivial at 30 users.

### S2. Export files are stored in PostgreSQL, not a private volume (removes N-007, N-008, most of R-018 and R-019)

Publication becomes one transaction that inserts the file and marks the job done, with the attempt number checked. Expiry is a `DELETE`. There is no rename window, no orphan files and no volume mount question.

- Cost: database size grows by the active exports only (60-minute retention).
- This was already listed as the alternative in JOB-03 (architecture question 4).

## Remaining High items after S1 and S2

| Item | Proposed fix |
|---|---|
| N-001 / R-003 | Before each send, check the recipient's access against committed state. A frame already handed to the network before the revocation committed may still arrive. That is the accepted boundary. Remove the "observation grace period" wording |
| N-002 | One lock order for the whole application: project → board column → task. No lock upgrades. Stated once in §4.5, and the other sections refer to it |
| N-017 | URLs and return state hold IDs only, never names or values. On sign-out or account switch, clear history state and cached pages. `Cache-Control: no-store` on authenticated responses (already in OPS-04) |
| R-033 | Write the display-ID high-water mark to the off-host security log every hour. After a restore, set each sequence to that mark plus 1,000 |

## Medium items

Fix the editorial and test-mapping items in documents: N-010–N-016, N-018–N-021, R-045 DEC-26 label, R-050 DEC-19 wording, R-055 milestones.

Move the implementation-detail items into the foundation spike and acceptance tests as tracked engineering tasks rather than more prose: R-017, R-021, R-022, R-023, R-034, R-038 and N-004, N-006, N-009.

## Recommendation

Apply S1, S2 and the fixes above in one more round. Then stop external document review. Further review rounds will keep finding edge cases in prose. The foundation spike and the acceptance tests are the right place to close the rest.
