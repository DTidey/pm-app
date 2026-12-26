# Test plan: catalogue round for AT-140 to AT-145

**Spec:** `docs/specs/127-i3-catalogue-new-parents.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only. The checks are a catalogue check script, the repository checks, the PR validator and the changelog check. The packet runs no acceptance case and records no result.

## Mapping to the acceptance tests of 06

This packet derives the child cases of AT-140 to AT-145 (06, section 5.15). It runs none of them. The Increment 3 acceptance run gives their states.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC3, AC4 | The catalogue check below: 57 parents, 623 cases, 0 problems | Script |
| AC2 | Read each case of section 8 against its parent bullet in 06, section 5.15, and the DEC that the basis names | Manual |
| AC1 | Each expected outcome of AT-140 to AT-145 holds no "and", "but", "also", comma or second sentence | Script and manual |
| AC2 | For each expected outcome of AT-140 to AT-145, name the parent bullet or DEC sentence that states it. No outcome names a request parameter, a key name, a link target or a DOM detail | Manual |
| AC2 | Each Source cell names every requirement or DEC that the setup or the outcome uses. A case that rests on a P sentence is P | Manual |
| AC3 | Read each cited test. It asserts the expected outcome of the case, not only an activity entry or a notification | Manual |
| AC5 | Read the AT-141 and AT-143 rows of section 10 | Manual |
| AC6 | Each item of "Content that the sources do not state (DEC-55.2)" in 07 has an open item (33 to 37) and a question D1 to D5 in the spec | Manual |
| AC7 | `git diff --stat origin/main` names only the catalogue and the packet files. A diff of the case rows outside section 8 is empty | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Catalogue check

The script is the check of test plan 115 with these changes:

- `EXPECTED` also holds AT-140 to AT-145.
- The cases of AT-140 to AT-145 are checked against main at `9a86c0d`. The other cases stay at `db2de8c`.

Build it from the script of test plan 115 and run it from the repository root with `python3 -I`:

```python
# Replace these lines of the script of test plan 115.
COMMIT = "db2de8c"  # the commit on main that sections 4 to 7 cite
NEW_COMMIT = "9a86c0d"  # the commit on main that section 8 cites (packet 127)
NEW_PARENTS = {f"AT-{n}" for n in range(140, 146)}
EXPECTED = {f"AT-{n}" for n in (INDEXED + " " + ACCESS).split()} | NEW_PARENTS

# at_commit(file) takes the commit as a second argument:
# def at_commit(file: str, commit: str = COMMIT) -> str | None
# In the row loop, before the reference checks:
#     commit = NEW_COMMIT if parent in NEW_PARENTS else COMMIT
# and each reference check calls at_commit(file, commit).
```

Expected output: `parents 57, cases 623`, basis C 581 and P 42, evidence 510 tests on main, 108 gaps and 5 manual, and `problems: 0`.

## Adversarial cases

1. No expected outcome states the NT-01 omission of the actor or the BK-01 limit. No expected outcome states the BK-02 transaction rules or the anchor that left the board.
2. Each test named in section 8 exists on main at `9a86c0d`. A wrong file name fails the script, for example a concurrency test cited in `test_bulk_api.py`.
3. The same script with `COMMIT = "9a86c0d"` also gives 0 problems, so no citation of the other parents is lost on current main.
4. No new case has an ID that collides with an Increment 2 catalogue ID. The parents have no Increment 2 case, so `k` starts at 1 with no hole.
5. AT-141.1 cites a test that checks only the activity entry. It is a partial gap, not evidence. AT-141.3 cites a Playwright test that reads the cards after the write.
6. A `grep` over the added lines finds no semicolon, no contraction and none of the forbidden words.

## Results

Refer to the PR draft, "Checks".
