# Test plan: catalogue cases for DEC-56

**Spec:** `docs/specs/130-i3-catalogue-dec-56-cases.md`  
**Date:** 2026-12-26

## Scope

This packet changes documents only. The checks are a catalogue check script, a row comparison, the repository checks, the PR validator and the changelog check. The packet runs no acceptance case and records no result.

## Mapping to the acceptance tests of 06

This packet derives the DEC-56 child cases of AT-140, AT-141, AT-143 and AT-144 (06, section 5.15). It runs none of them. The Increment 3 acceptance run gives their states.

## Checks

| AC | Check | Kind |
|---|---|---|
| AC1, AC3, AC4, AC5 | The catalogue check below: 57 parents, 664 cases, 0 problems | Script |
| AC1 | Each new expected outcome holds no "and", "but", "also" or second sentence, except where one actor list gets the same outcome | Script and manual |
| AC2 | For each new case, name the DEC-56 bullet of 06, section 5.15, and the requirement that states its outcome | Manual |
| AC3 | The row comparison below: the old case rows, without their basis cell, are unchanged | Script |
| AC4 | Read each cited test at `572d242`. It asserts the expected outcome of the case | Manual |
| AC6 | Read open items 33 to 40 of section 13 against questions E1 to E3 of the spec | Manual |
| AC7 | `git diff --stat origin/main` names only the catalogue and the packet files | Script |
| All | `make lint`, `make test`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Catalogue check

The script is the check of test plan 127 with one more commit:

- The cases of AT-140 to AT-145 are checked against main at `9a86c0d`.
- The cases that packet 130 adds are checked against main at `572d242`.
- The other cases stay at `db2de8c`.

Build it from the script of test plan 115 and run it from the repository root with `python3 -I`:

```python
# Replace these lines of the script of test plan 115.
COMMIT = "db2de8c"  # the commit on main that sections 4 to 7 cite
NEW_COMMIT = "9a86c0d"  # the commit on main that section 8 cites (packet 127)
P130_COMMIT = "572d242"  # the commit on main that the cases of packet 130 cite
NEW_PARENTS = {f"AT-{n}" for n in range(140, 146)}
P130 = (
    {"AT-140.8", "AT-144.12"}
    | {f"AT-141.{k}" for k in range(12, 47)}
    | {f"AT-143.{k}" for k in range(16, 20)}
)
EXPECTED = {f"AT-{n}" for n in (INDEXED + " " + ACCESS).split()} | NEW_PARENTS

# at_commit(file) takes the commit as a second argument:
# def at_commit(file: str, commit: str = COMMIT) -> str | None
# In the row loop, after `parent, k = cid.split(".")`:
#     commit = P130_COMMIT if cid in P130 else NEW_COMMIT if parent in NEW_PARENTS else COMMIT
# and each reference check calls at_commit(file, commit).
```

Expected output: `parents 57, cases 664`, basis C 628 and P 36, evidence 543 tests on main, 116 gaps and 5 manual, and `problems: 0`.

## Row comparison

Run from the repository root. It strips the basis cell from each case row and compares `origin/main` with the working tree. The output lists the old rows that changed. It must be empty.

```bash
strip() { grep -E '^\| AT-[0-9]+\.[0-9]+ \|' | sed 's/^\(| AT-[0-9.]* \)| [^|]* |/\1|/'; }
diff <(git show origin/main:docs/acceptance/increment-3-catalogue.md | strip) \
  <(strip < docs/acceptance/increment-3-catalogue.md) | grep '^<'
```

## Adversarial cases

1. The same script with every commit set to `572d242` also gives 0 problems, so no citation of the other cases is lost on current main.
2. A new case that cites a test that exists only after `572d242` fails the script, because the script reads the file with `git show`.
3. The new IDs continue after the last ID of each parent with no hole: AT-140.8, AT-141.12 to AT-141.46, AT-143.16 to AT-143.19 and AT-144.12. The numbering check of the script proves it.
4. No new case says that a hidden task gets the same answer as a missing task ID. That rule is P (question E1).
5. AT-141.40 cites a test that adds a concurrent grant removal. It is a partial gap, not evidence.
6. A `grep` over the added lines finds no semicolon, no contraction and none of the forbidden words.

## Results

Refer to the PR draft, "Checks".
