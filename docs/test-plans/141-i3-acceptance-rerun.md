# Test plan: Increment 3 acceptance rerun

**Spec:** `docs/specs/141-i3-acceptance-rerun.md`  
**Date:** 2026-12-28

## Scope

This packet runs the Increment 3 catalogue on `ac06552` and updates two review records. It changes no code and no test.

## Mapping to the acceptance tests of 06

The packet records the state of every Increment 3 child case of the 57 parents of the catalogue. The parents are AT-04 to AT-145 as the catalogue, section 9, lists them. The packet adds no automated test.

## Tests

| AC | Test | Kind |
|---|---|---|
| AC1 | Read the section "Rerun on `ac06552`" of the run record. It has the run table, the totals, the counts per catalogue section and per parent, and the changed case rows with a dated note. Sections 1 to 9 keep their `c702e18` text | Manual |
| AC2 | A script parses every case row of catalogue sections 4 to 8. It gives each case one state from the JUnit report, the Vitest result, the Playwright log and the manual results. A case that cites a Playwright test gets "`E2E` evidence open" while the `E2E` result is unknown. It counts the states in total, per catalogue section and per parent. The counts match the tables of both records | Script |
| AC3 | A script reads each `` `path::test` `` and each `` `path` "title" `` citation of the catalogue. It finds each one in the pytest, Vitest and Playwright inventories of `ac06552`. A quoted phrase that is not a test title is listed by hand | Script |
| AC4 | `git diff --stat 733ab54 ac06552 -- api web e2e tests` gives no output | Script |
| AC5 | Read the section "Rerun on `ac06552`" of the acceptance record. It has the entry conditions, the feature acceptance rule and the deliverables that changed. It has Q1 to Q7, items 9 to 32, N1 to N6 and the measurements | Manual |
| AC6 | Read section 10 of the acceptance record. The `c702e18` text stays. The new part names each blocking item, and each approver item has options and a recommendation | Manual |
| AC7 | Read the run table. It gives the state of `CI` run 52363998563 and `E2E` run 52363998527. A result that was not read is named | Manual |
| AC8 | `git diff --stat origin/main` names only the packet files and the two review records. `make lint`, `make test`, `make security`, `make changelog-check`, `flock /dev/shm/pm-e2e.lock make e2e-dev` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) pass | Script |

The method of the run record, section 2, gives the commands of each run. The scratch scripts and logs are in `/dev/shm/p141` on the run host. They are not kept.

## Adversarial cases

These cases go beyond the edge cases of the spec.

1. A stale total: the new sections give no count of the `c702e18` run as a count of `ac06552`. A search for "548" in the new sections finds it only next to `c702e18`.
2. A silent catalogue change: `git diff origin/main -- docs/acceptance/` is empty.
3. A false Pass: a case whose evidence needs a quiet-host run is not Pass from a shared-host run. The unit tests of the tool alone do not make it Pass either.
4. A double count: the per-section counts and the per-parent counts each sum to the total of 671.
5. A lost first run: the `c702e18` tables of both records stay unchanged. The diff against `origin/main` of the two records shows only added lines, apart from the header rows that name the rerun.
