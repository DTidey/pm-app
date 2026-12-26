# Test plan: catalogue cases for DEC-58

**Spec:** `docs/specs/133-i3-catalogue-dec-58-cases.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only. The checks are a catalogue check script, a row comparison, the repository checks, the PR validator and the changelog check. The packet runs no acceptance case and records no result.

## Mapping to the acceptance tests of 06

This packet derives the DEC-58 child cases of AT-141 and AT-144 (06, section 5.15). It runs none of them. The Increment 3 acceptance run gives their states.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC3, AC4 | The catalogue check below: 57 parents, 669 cases, 0 problems | Script |
| AC1 | Each new expected outcome holds no "and", "but", "also" or second sentence | Script and manual |
| AC2 | For each new case, name the DEC-58 bullet of 06, section 5.15, and the requirement that states its outcome | Manual |
| AC3 | Read each cited test at `a999ba5`. It asserts the expected outcome of the case | Manual |
| AC5 | Read open items 38 to 40 of section 13 against the new cases | Manual |
| AC6 | The row comparison below, and `git diff --stat origin/main` names only the catalogue and the packet files | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Catalogue check

The script is the check of test plan 130 with one more commit:

- The cases that packet 133 adds are checked against main at `a999ba5`.
- The cases that packet 130 adds stay at `572d242`.
- The other cases of AT-140 to AT-145 stay at `9a86c0d`.
- The other cases stay at `db2de8c`.

Build it from the script of test plan 115 with the changes of test plan 130. Then add these lines. Run it from the repository root with `python3 -I`.

```python
P133_COMMIT = "a999ba5"  # the commit on main that the cases of packet 133 cite
P133 = {"AT-141.47", "AT-141.48", "AT-141.49", "AT-141.50", "AT-144.13"}

# In the row loop, after `parent, k = cid.split(".")`:
#     commit = (
#         P133_COMMIT if cid in P133
#         else P130_COMMIT if cid in P130
#         else NEW_COMMIT if parent in NEW_PARENTS
#         else COMMIT
#     )
```

Expected output: `parents 57, cases 669`, basis C 633 and P 36, evidence 544 tests on main, 120 gaps and 5 manual, and `problems: 0`.

## Row comparison

Run from the repository root. It compares the case rows of `origin/main` with the working tree. Every output line must start with `>`, so the packet only adds rows.

```bash
strip() { grep -E '^\| AT-[0-9]+\.[0-9]+ \|'; }
diff <(git show origin/main:docs/acceptance/increment-3-catalogue.md | strip) \
  <(strip < docs/acceptance/increment-3-catalogue.md) | grep '^<'
```

The `grep '^<'` output must be empty.

## Adversarial cases

1. The same script with every commit set to `a999ba5` also gives 0 problems, so no citation of the other cases is lost on current main.
2. AT-141.47 does not cite `test_bk02_last_of_hundred_hidden` as full evidence. The test sends no bulk change with a missing task ID.
3. AT-144.13 does not cite the project board anchor test. That test proves AT-144.12 only.
4. AT-141.49 and AT-141.50 are partial gaps. Their tests read the task row, not the activity entries.
5. No new case states a preview outcome. Item 1 of the approver items of packet 132 is open.
6. The new IDs continue after the last ID of each parent with no hole: AT-141.47 to AT-141.50 and AT-144.13. The numbering check of the script proves it.
7. A `grep` over the added lines finds no semicolon, no contraction and none of the forbidden words.

## Results

Refer to the PR draft, "Checks".
