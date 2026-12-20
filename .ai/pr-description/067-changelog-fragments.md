# feat(changelog): add fragments and one log file per packet (packet 067)

## Summary
- David decided on 2026-12-19 that two packets never edit the same changelog file or the same log file.
- Each packet or branch writes its changelog entry in its own fragment, `docs/changelog/unreleased/<packet file stem>.md`. A branch without a packet number uses its branch name without `hermes/`.
- Each packet writes its reasoning in one log file, `log/<packet file stem>.md`, with a dated heading for each entry. The old daily files `log/changelog-YYYY-MM-DD.md` stay unchanged.
- A fragment records the outcome once. Later rounds edit it in place and never add a "review round N" bullet. The round reasoning goes in the packet log file.
- New script `.github/scripts/changelog_fragments.py`, standard library only:
  - `check`: checks each fragment and the `## Unreleased` section of `CHANGELOG.md`. The rules cover:
    - the file name, the spec of a numbered fragment and the packet reference in its bullets
    - the Keep a Changelog headings, the bullets and their indent
    - an empty file, CRLF, round bullets and symbolic links.
  - `preview`: the existing `## Unreleased` content merged with every fragment, in the order Added, Changed, Deprecated, Removed, Fixed, Security, with the fragments sorted by file name.
  - `release <MAJOR.MINOR.PATCH>`: refuses a bad, an existing or a lower version anywhere in the file. It writes `## <version> - <date>` below an empty `## Unreleased`.
  - `release` moves the used fragments to a staging folder, writes `CHANGELOG.md`, then deletes the staging folder. On a refusal or a failed write, it changes no file.
- Make targets `changelog-check`, `changelog-preview` and `changelog-release VERSION=x.y.z`. The release target passes `VERSION` as raw exported text after `--`, so Make text and option-like values never take effect.
- CI runs the check through `tests/test_changelog_fragments.py::test_real_tree_check`. No workflow file changes.
- `AGENTS.md`, `CLAUDE.md`, the two PR templates in `.ai/templates/`, `.github/PULL_REQUEST_TEMPLATE.md` and the `CHANGELOG.md` release policy state the new rules.
- The existing `## Unreleased` content of `CHANGELOG.md` stays where it is. This packet cuts no release, and its own entry is the first fragment.

## Rule text hits
`git grep -n -i -E 'changelog|log/'` found these rule texts. Old packet files, `log/`, `history/` and the body of `CHANGELOG.md` are records, so they stay unchanged.
- `AGENTS.md:29` (implementation reasoning) and `AGENTS.md:60` (record the reasoning): changed to `log/<packet file stem>.md`. Line 29 keeps the old path as "stay unchanged".
- `AGENTS.md`, "Release Notes": the fragment rule, decision 3, the log file rule and the release command added.
- `AGENTS.md:43` (`MAJOR.MINOR.PATCH` in `CHANGELOG.md`): still true, not changed.
- `CLAUDE.md:87` (the `log/` line of the layout list): changed. A new line names `docs/changelog/unreleased/`.
- `CLAUDE.md`, "Tooling" (`CHANGELOG.md` and the log rule): changed, with decision 3. "Commands" names the three new targets.
- `CLAUDE.md:129` (`CHANGELOG.md` is documentation for the validator): still true, not changed.
- `.ai/templates/pr_draft_template.md:37`, `.ai/templates/pr_description_template.md:38` and `.github/PULL_REQUEST_TEMPLATE.md:32`: the changelog box now points to the fragment.
- `.ai/templates/adoption_agents_template.md:58`: round 3 changed it. It now points to the release notes and the packet log of the adopting repository, without the script.
- `.github/scripts/validate_pr.py:15` and `tests/test_validate_pr.py:28`: out of scope, not changed.
- `tests/test_workflow_docs.py:105`: not changed. `AGENTS.md` keeps the old path in the "stay unchanged" sentence.
- `tests/test_packet_029_docs.py`: reads a packet 029 entry and old daily files. Not changed.
- `docs/ARCHITECTURE.md:1293`, `docs/requirements/00-overview.md:390` and `docs/reviews/increment-2-acceptance.md:383`: not workflow rules. Not changed.
- `.ai/roles/`, `docs/specs/README.md` and `README.md` have no changelog or log rule. Not changed.

## Spec
- Spec: `docs/specs/067-changelog-fragments.md`
- Test plan: `docs/test-plans/067-changelog-fragments.md`
- PR draft path: `.ai/pr-description/067-changelog-fragments.md`
- Requirements covered: none. This is a workflow packet. It changes no product behaviour, so no product requirement ID and no `AT-nn` acceptance test applies.

## Acceptance Criteria
- [x] AC1: The spec, the test plan and the PR draft exist with the prefix 067. The spec states that the packet covers no product requirement ID and that it has no meaningful security impact.
- [x] AC2: `check` accepts a valid fragment tree. It refuses each broken rule of "Fragment format" and of the `check` output rules with a clear message and exit 1.
- [x] AC3: `preview` prints the existing Unreleased content merged with all fragments. The headings follow the fixed order Added, Changed, Deprecated, Removed, Fixed, Security. The fragments are sorted by file name. With no fragment, the output holds the same bullets in the same order inside each heading.
- [x] AC4: `release` on a temporary copy writes `## <version> - <date>` with the merged content below an empty `## Unreleased`. It deletes the fragments that it used. It refuses a bad, an existing or a lower version, a bad date, a bad fragment and an empty release. After a refusal or a failed write, it changes no file.
- [x] AC5: The Make targets `changelog-check`, `changelog-preview` and `changelog-release` exist, and `CLAUDE.md` names them. A test under `tests/` runs `check` and `preview` on the real tree, so CI fails on a bad fragment.
- [x] AC6: `AGENTS.md`, `CLAUDE.md`, the `.ai/` templates, the PR template and the `CHANGELOG.md` release policy state the new rules. These are the fragment rule, the log file rule and decision 3. `AGENTS.md` and `CLAUDE.md` no longer send new entries to `log/changelog-YYYY-MM-DD.md` or to `CHANGELOG.md`.
- [x] AC7: This packet writes its own entry as the fragment `docs/changelog/unreleased/067-changelog-fragments.md` and its reasoning in `log/067-changelog-fragments.md`. It adds no entry to `CHANGELOG.md` and does not edit any old daily log file.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `release` stages the fragments, then writes `CHANGELOG.md` through a temporary file and an atomic rename. It deletes only the fragment files that it parsed, never the folder `README.md`.
  - `release` refuses symbolic links on the fragment path and as fragments. So it cannot delete files outside the checkout.
  - `make changelog-release` never expands `VERSION` as Make text, and `--` stops option parsing. `test_make_release_refuses_bad_values` runs on a temporary copy. No file appears, and nothing changes.
  - The script runs no shell and evaluates no input. It uses fixed regular expressions with ASCII classes.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Round 6 runs, on the round 6 commits:
  - Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change.
  - `make lint`: Ruff found no issue, and 692 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
  - `make test`: one full run in the worktree passed. pytest passed 4235 tests with no failure. Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
  - `make changelog-preview`: 446 lines. It starts with `## Unreleased`, `### Added` and the packet 001 bullet, that is, the existing Unreleased content.
  - Scratch runs, not committed: with each of the two fixes removed in turn, its new test failed. Refer to the test plan, "Scratch runs".
  - `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.
- Round 5 runs, on the round 5 commits:
  - Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change.
  - `make lint`: Ruff found no issue, and 692 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
  - `make test`: one full run in the worktree passed. pytest passed 4232 tests with no failure. Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
  - `make changelog-preview`: 446 lines. It starts with `## Unreleased`, `### Added` and the packet 001 bullet, that is, the existing Unreleased content.
  - Scratch runs, not committed: with each of the three fixes removed in turn, its new tests failed. Refer to the test plan, "Scratch runs".
  - `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.
- Round 4 runs, on the round 4 commits:
  - Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change.
  - `make lint`: Ruff found no issue, and 692 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
  - `make test`: one full run in the worktree passed. pytest passed 4226 tests with no failure. Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
  - `make changelog-preview`: 446 lines. It starts with `## Unreleased`, `### Added` and the packet 001 bullet, that is, the existing Unreleased content.
  - Scratch runs, not committed: with each fix for findings 1, 2, 3, 4 and 6 removed, its new tests failed. Refer to the test plan, "Scratch runs".
  - `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.
- Round 3 runs, on the round 3 commits:
  - Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change. `web/node_modules` came from the round 2 `npm ci`.
  - `make lint`: Ruff found no issue, and 692 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
  - `make test`: one full run in the worktree passed. pytest passed 4215 tests with no failure. Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
  - `make changelog-preview`: 446 lines. It starts with `## Unreleased`, `### Added` and the packet 001 bullet, that is, the existing Unreleased content.
  - Scratch runs, not committed: the round 2 script failed 9 of the new tests. A mutation of each pinned behaviour failed the finding 3 and finding 4 tests. Refer to the test plan, "Scratch runs".
  - `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.
- Round 2 runs, on the round 2 commits:
  - Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change.
  - `npm ci` filled `web/node_modules` in the worktree from the existing lock file. No lock file changed.
  - `make lint`: Ruff found no issue, and 692 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
  - `make test`: one full run in the worktree passed. pytest passed 4203 tests with no failure. Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
  - `make precommit`: passed.
  - `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
  - `make changelog-preview`: 446 lines. It starts with `## Unreleased`, `### Added` and the packet 001 bullet, that is, the existing Unreleased content.
  - Scratch runs, not committed: the round 1 script failed 14 of the new tests. The round 1 recipe failed 3 cases of the Make test. Refer to the test plan, "Scratch runs".
  - A release ran on a temporary copy:
    - `release -- --help` exit 1, "must be MAJOR.MINOR.PATCH".
    - `release 0.1.0 --date 2026-12-20` exit 0. The diff adds 9 lines and removes none: the version heading, a blank line and the 7 lines of the 067 bullets.
    - The fragment folder then holds only `README.md`, and no staging folder stays. A second `release 0.1.0` exit 1, "already exists".
  - `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.
- Round 1 runs, on the round 1 commits. No full `make test` passed in round 1:
  - The worktree had no `web/node_modules`. The web steps ran in the main checkout, which was clean at `39b789b`.
  - The full pytest run passed 4174 tests and failed 8. The 8 were the ESLint tests of `tests/test_web_config.py`, which import `eslint` from `web/node_modules`. They passed in the main checkout.
  - Vitest passed 1005 tests in 44 files. The build and the no-eval check passed.
  - `make lint`, `make security`, `make precommit` and `make changelog-check` passed.
  - A release on a temporary copy added 8 lines and removed none. A second `release 0.1.0` exit 1, "already exists".

## Review rounds
- Round 2 (Codex review of `dd63024`):
  - Finding 1: the real-tree tests name no packet, so a release does not break CI. The 067 fragment assertions run on a temporary copy.
  - Finding 2: `release` stages the fragments before it writes `CHANGELOG.md`. On a failure, they move back. Two fault-injection tests prove that no file changes.
  - Finding 3: the script refuses a symbolic link at `docs`, `docs/changelog`, `docs/changelog/unreleased`, `CHANGELOG.md` or as a fragment.
  - Finding 4: the Make tests run `make -C` on a temporary copy of the `Makefile` and the script. A guard in the tests refuses a root inside the repository.
  - Finding 5: the version checks read the whole file. The text after the new section stays byte for byte.
  - Finding 6: the recipe passes `--` before the version. `VERSION=--help`, `-x` and `--date` exit non-zero and change no file.
  - Finding 7: a numbered fragment must name its packet file stem in a top-level bullet. The spec and the folder README state the rule.
  - Finding 8: the release policy, `AGENTS.md` and the folder README say that new entries go only in fragments. The README lists every rule that CI checks.
  - Finding 9: the title has 71 characters. The AC4 sentences have 25 words or fewer.
  - Finding 10: the spec says "This packet must obey it."
  - Not done: `preview` with no fragment keeps the fixed heading order. The brief defines it as the section that the release writes.
  - The 067 fragment is edited in place. The round reasoning is in `log/067-changelog-fragments.md`.
- Round 3 (Codex review of `dc1ed97`):
  - Finding 1: every command checks the guarded paths for links before it opens a file. A test links `CHANGELOG.md` to a FIFO, and no command reads it.
  - Finding 2: version headings allow spaces or tabs after `##`. The duplicate and lower-version checks see them.
  - Finding 3: AC3 now describes the fixed heading order with no fragment. A new test puts `### Fixed` before `### Added`.
  - Finding 4: the real preview test reads the exact `## Unreleased` heading line and compares every bullet line, so it cannot pass vacuously.
  - Finding 5: the adoption template points to the release notes of the adopting repository. The repeated `git grep` found no other old rule text.
  - Not done: a release lock, and a check of an unnumbered fragment name against the PR branch. The second one is a follow-up.
  - The 067 fragment does not change, because its outcome text stays true.
- Round 4 (Codex review of `73171d1`):
  - Finding 1: the script splits on LF only, in every command. A U+2028 or a form feed in a bullet stays in that bullet, and the released file passes the next check.
  - Finding 2: the test helper uses the line rule and the heading syntax of the script.
  - Finding 3: the round check allows spaces or tabs before the number.
  - Finding 4: the packet reference must be the complete stem. `067-x-v2` and `1067-x` do not name `067-x`.
  - Finding 5: the parser reports every bad line of a fragment.
  - Finding 6: the order test lists the folder in reverse name order, so it fails without the sort.
  - Finding 7: the folder README says that an unnumbered name is checked for its syntax only.
  - The 067 fragment does not change.
- Round 5 (Codex review of `9277b6f`):
  - Finding 1: `release` records each fragment move before it runs, and the rollback skips a move that did not run.
  - After the rename of the new `CHANGELOG.md`, the rollback never moves fragments back. The message names the staging folder to delete.
  - Two fault tests raise `KeyboardInterrupt` at each point on temporary copies.
  - Finding 2: the round check reads the raw lines. `check` reports a round line next to a syntax error, each with its line number.
  - Finding 3: `release` keeps the permission bits of `CHANGELOG.md`.
  - Not done: signal handlers or a release lock. The 067 fragment does not change.
- Round 6 (Codex review of `0e482cd`):
  - Finding 1: the rollback deletes the temporary file and moves each fragment back. A failure of one step does not skip the other.
  - If a path still needs manual recovery, the message names the temporary file, the staging folder or both. It never says "changed no file" then.
  - Generalising check: every error path in `write_and_remove`. The temporary file now belongs to `write_and_remove` from `mkstemp` on, so a failed write is rolled back too.
  - Finding 2: the packet 029 changelog check ends at the next top-level bullet or heading. It was the only test that slices `CHANGELOG.md` from a fixed bullet.
  - Not done: signal handlers or a release lock. The release lock is a follow-up. The 067 fragment does not change.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Write or update the fragment `docs/changelog/unreleased/<packet file stem>.md` if the change needs a note before the next explicit release. Record the outcome once. Never add a review round bullet. Do not edit `CHANGELOG.md`.

## Open Risks
- Open PRs that started before this packet still add bullets to `CHANGELOG.md` and to a daily log file. No PR is open now. A branch that starts from an older `main` can still do it, and no CI rule refuses it yet.
- If the staging folder cannot be deleted after a good write, it stays in `docs/changelog/` with the released fragments. The message names it, and a person deletes it. The next release does not use it.
- A failed move back after a failed write leaves the fragments in the staging folder. The message names the folder, and a person moves them back.
- The round bullet rule matches "round" followed by a number. A real outcome bullet with these words, for example "round 2 of the import", fails the check and needs other words.

## Follow-ups
- A release lock, so that two `release` runs in the same checkout cannot overlap. A person runs `release` once, on request, so this packet adds none.
- An unnumbered fragment name is checked for its syntax only. A CI check can compare it with the PR head branch. That needs PR event data and a workflow change, which are out of scope here.
- A CI rule in `validate_pr.py` that refuses a PR that adds lines to the `## Unreleased` section of `CHANGELOG.md` outside a release.
- The next release runs `make changelog-release VERSION=x.y.z`. It moves the existing `## Unreleased` content and the fragments into the version section.
