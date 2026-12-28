# Packet 140: record the Increment 3 manual session results

## 2026-12-28: source of the results

- David Tidey reported the results of sessions S1 to S5 in chat on 2026-12-28. The brief of the job copies them.
- David gave no note for a step and no NVDA speech text. Each notes cell says "Run by David Tidey, 2026-12-28. No notes." The S5 notes say that David reported no announcement that moved the focus or interrupted the input, and gave no speech text.
- The S5 step table covers all three runs, so its step cells hold one Pass each. The run table holds the result of each run.

## 2026-12-28: commit of the manual cases

- The session script allows `c702e18` or a later commit of main. The demo ran `733ab54`.
- The run record keeps `c702e18` as the acceptance commit. One sentence in section 4.1, the AT-31 count line and each of the five rows name `733ab54`.

## 2026-12-28: recount

- A scratch script in `/dev/shm/p140/tools` read each case row of section 9 and compared the counts with tables 4.1, 4.2 and 4.3. It is not kept.
- Before: Pass 448, Fail 0, Manual pending 5, Gap 95, Deferred 0, total 548. No mismatch.
- After: Pass 453, Fail 0, Manual pending 0, Gap 95, Deferred 0, total 548. No mismatch. Section 4 changes from 84 to 89 Pass. AT-31 changes from 3 to 8 Pass.

## 2026-12-28: text outside the counts

- Section 3 said "A manual case keeps Manual pending." That contradicted the five Pass rows, so it now ends with "until its session passes".
- Section 5.2 keeps its heading and its table of partial checks. It gains a Result column and states that no case is Manual pending.
- `docs/reviews/increment-3-acceptance.md` still shows 448 Pass and 5 Manual pending. The brief limits the packet to the two review files. The later acceptance packet updates that record.
- Catalogue section 12 has no status or result field, so the catalogue does not change.

## 2026-12-28: checks

- The full `make e2e-dev` run gave 142 passed and 1 failed. The failed test is `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it". The promoted row did not show in "Active organisation fields" within 20 seconds.
- The test passed alone with `--project field-admin --grep`. The packet changes only Markdown, so the packet does not cause it. The PR draft names it as a follow-up.

## 2026-12-28: review round 2

- The intro of the session script said that a later docs packet copies the results. This packet is that packet, so the intro now names packet 140.
- A search for "pending", "later packet" and "not yet run" in both review files found no other sentence that this packet made untrue. The other hits are state names, column headings, a set-up step or unrelated text.
- AC1 and AC3 had more than 25 words. Each now has two sentences, with the same meaning in the spec and the PR draft.
- Adversarial case 1 of the test plan had 27 words. It now has two sentences.

## 2026-12-28: review round 3

- The AC3 row of the test plan had a sentence of 30 words. It now has two sentences, with the same meaning and totals.
- The round 2 check split table cells on the pipe character before it protected code spans. The code span of the AC3 row holds pipes, so the check missed the sentence.
- The round 3 check replaces each code span with one word, then splits cells and sentences. It found no other sentence over 25 words in the added lines.

## 2026-12-28: review round 4

- AC6 said that `make e2e-dev` passes. The full run had one intermittent failure that passed alone, so AC6 now says so. The spec and the PR draft use the same wording.
- The header of table 4.1 now names the five manual cases on `733ab54`. No count changed.
- A check found each sentence that starts with a code span and is not the first in its line or table cell. Two lines of AC6 and the AT-31.11 row of the run record had one.
- The AT-31.11 Partial text now starts with "The Vitest test", the wording of section 5.2. Its meaning does not change.
