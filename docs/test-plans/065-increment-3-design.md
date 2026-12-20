# Test Plan: increment-3-design

Path: `docs/test-plans/065-increment-3-design.md`

## What changed
- New design spec `docs/specs/065-increment-3-design.md`: the Increment 3 design, the build plan, the acceptance mapping and the decisions for David.
- New PR draft, changelog fragment `docs/changelog/unreleased/065-increment-3-design.md` and log file `log/065-increment-3-design.md`.
- No change to code, tests, dependencies, `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- Reason for this test plan: `.github/scripts/validate_pr.py` counts `log/` as code. A PR with code needs the spec, the test plan and the PR draft. David allows this file as a scope exception (PM-189 A).

## Acceptance tests (06)
This packet runs no acceptance test. The spec, "Acceptance mapping", is the complete list. It maps every Increment 3 rule, AT part and regression to a build packet. The main parents are:
- 06 parents: AT-04, AT-06, AT-08–AT-11, AT-29, AT-31, AT-54–AT-62, AT-64, AT-95, AT-97, AT-99, AT-122, AT-123 and AT-139.
- 03 parents: AT-15, AT-16, AT-18, AT-38, AT-41, AT-70–AT-73, AT-75, AT-78–AT-84, AT-86, AT-87, AT-92, AT-100, AT-101 and AT-104–AT-107 (AT-105 included).
- Regressions: AT-28, AT-37, AT-65 and AT-66.

## Acceptance criteria coverage
| AC | Check | Method |
|---|---|---|
| AC1 | One recommended option and at least one rejected alternative for each real choice | Review of sections a–j and "Decisions for David" |
| AC2 | Every design statement has a C, P or New basis | Review. Each bullet of the design starts with or holds its marker |
| AC3 | Every existing name is on main at `2ac535e` | A `grep` of each file, function, route, table, column and constant in `api/`, `web/` and `pyproject.toml`. The log file records the search |
| AC4 | Readiness states each 06 section 2.2 rule for Increment 3, met or not, with its DEC | Review against 06 section 2.2, lines with "before Increment 3 begins" |
| AC5 | Ordered packets with scope, migrations, AT-nn, dependencies and the PR grouping | Review of the build plan table |
| AC6 | Every Increment 3 rule and AT part maps to a packet. The spec lists the cases with no packet | Review against the Increment 3 row, the 06 index, `grep -rn "Increment 3" docs/` and `docs/acceptance/increment-2-catalogue.md`, section 10 |
| AC7 | The decisions include the ADR-0008 dependency, the pin, the comment rules and the bulk scope and limits, each with 2-4 options | Review of "Decisions for David" |
| AC8 | The spec states that no new ADR is necessary, and why | Review of "Summary" and "Decision log" |
| AC9 | Only the five packet files change, the test plan included by the PM-189 A exception | `git diff --name-only origin/main...HEAD` |

## Adversarial checks
- A name that the spec marks as existing but that main does not have. Method: the AC3 search, with each miss fixed or marked New.
- A design statement with a C marker whose source is P. Method: check each C citation of the spec against the marker of its source.
- An option in "Decisions for David" that contradicts a C rule. Method: check each option against the rule that it names. Round 1 removed one such option (a status notification only for some states, against NT-01). Round 2 moved the history-state option of Decision 15 to B, with the DEC that it needs.
- A design path that closes a subscription for a user who still passes the policy, or sends a control frame to an unaffected view. Method: the round 3 generalising check.
- A preview token that misses an input of what it shows, or a build window between two packets that exposes data. Method: the round 4 generalising check.
- A decision on a cached access value, a server and client deploy window, or an image rollback that skips a safeguard. Method: the round 5 generalising check.
- A live-event or client-purge edge case. Method: the round 7 review. Each build packet runs its AC-27 and AC-29 tests as the binding control.
- A design path that shows data to a user without access. Method: the round 2 generalising check of team boards, comments, history, fields, notifications, bulk results, live frames and the history state.
- An AT part of Increment 3 that the mapping misses. Method: compare the mapping with the catalogue, section 10, rows with "3".

## Commands
- `make lint`
- `make test`
- `make changelog-check`
- A local run of `.github/scripts/validate_pr.py` with a synthetic event for this branch.
- A Python check of the documentation style: sentence length, semicolons, modal verbs, Latin abbreviations and contractions.
