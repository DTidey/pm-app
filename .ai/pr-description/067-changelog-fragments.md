# feat(changelog): add changelog fragments and packet log files (packet 067)

## Summary
- David decided on 2026-12-19 that two packets never edit the same changelog file or the same log file.
- Each packet or branch writes its changelog entry in its own fragment, `docs/changelog/unreleased/<packet file stem>.md`. A branch without a packet number uses its branch name without `hermes/`.
- Each packet writes its reasoning in one log file, `log/<packet file stem>.md`, with a dated heading for each entry. The old daily files `log/changelog-YYYY-MM-DD.md` stay unchanged.
- A fragment records the outcome once. Later rounds edit it in place and never add a "review round N" bullet. The round reasoning goes in the packet log file.
- New script `.github/scripts/changelog_fragments.py`, standard library only:
  - `check`: checks each fragment and the `## Unreleased` section of `CHANGELOG.md`. The rules cover:
    - the file name, and the spec of a numbered fragment
    - the Keep a Changelog headings, the bullets and their indent
    - an empty file, CRLF and round bullets.
  - `preview`: the existing `## Unreleased` content merged with every fragment, in the order Added, Changed, Deprecated, Removed, Fixed, Security, with the fragments sorted by file name.
  - `release <MAJOR.MINOR.PATCH>`: refuses a bad, an existing or a lower version, writes `## <version> - <date>` below an empty `## Unreleased` and deletes the fragments it used. On a refusal, it changes no file.
- Make targets `changelog-check`, `changelog-preview` and `changelog-release VERSION=x.y.z`. The release target passes `VERSION` as raw exported text, as `make dev-certs` does.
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
- `.ai/templates/adoption_agents_template.md:58`: not changed. It is a generic template for other repositories, which do not have the script.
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
- [x] AC3: `preview` prints the existing Unreleased content merged with all fragments. The heading order is Added, Changed, Deprecated, Removed, Fixed, Security, and the fragments are sorted by file name. With no fragment, the output equals the current section. Only one blank line at the end differs, when the section ends the file.
- [x] AC4: `release` on a temporary copy writes `## <version> - <date>` with the merged content below an empty `## Unreleased` and deletes the fragments it used. It refuses a bad, an existing or a lower version, a bad date, a bad fragment and an empty release, and then changes no file.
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
  - `release` writes `CHANGELOG.md` through a temporary file and an atomic rename. It deletes only the fragment files that it parsed, never the folder `README.md`.
  - `make changelog-release` never expands `VERSION` as Make text. `test_make_release_refuses_make_text` runs a `$(shell touch ...)` value. No file appears, and nothing changes.
  - The script runs no shell and evaluates no input. It uses fixed regular expressions with ASCII classes.

## Validation
- [x] `make lint`
- [ ] `make test`: no single full run passed in this worktree, because it has no `web/node_modules`. Every step passed in parts. Refer to the split results below.
- [x] `make security`
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`. The shared `.venv` did not change. No npm install ran, as the brief requires.
- The worktree has no `web/node_modules`. The web steps of `make lint` and `make test` ran in the main checkout. That checkout was clean at `39b789b`, the base of this branch, and this packet changes no file in `web/`.
- `make lint`: Ruff found no issue, and 691 files were formatted. mypy found no issue in 365 source files. Import-linter kept 4 of 4 contracts. tsc and ESLint passed.
- `make test`: the full pytest run in the worktree passed 4174 tests and failed 8. The 8 are the ESLint tests of `tests/test_web_config.py`. They import `eslint` from `web/node_modules`, which the worktree does not have.
- The same 8 tests passed in the main checkout. Neither `web/` nor `tests/test_web_config.py` changes in this packet.
- Vitest passed 1005 tests in 44 files. `vite build` wrote to `/dev/shm`, not to the `web/dist` of the main checkout. The no-eval check passed on that output.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make changelog-check`: passed, "1 fragment file(s) and the Unreleased section pass the check."
- `make changelog-preview`: 445 lines. It starts with the packet 001 bullets under `### Added`. The packet 067 bullets end `### Added` and `### Changed`, and the packet 062 bullets end `### Fixed`.
- Without the packet 067 fragment, the preview equals the current section, with one more blank line at the end.
- A release ran on a temporary copy of `CHANGELOG.md`, `docs/specs/`, the fragment folder and the script:
  - `release 0.1` exit 1, "must be MAJOR.MINOR.PATCH".
  - `release 0.1.0 --date 2026-12-20` exit 0. The diff adds 8 lines and removes none:
    - `## 0.1.0 - 2026-12-20` and a blank line below `## Unreleased`
    - the 5 lines of the 067 `### Added` bullet
    - the 1 line of the 067 `### Changed` bullet.
  - The fragment folder then holds only `README.md`. A second `release 0.1.0` exit 1, "already exists". `check` passes with 0 fragments.
- `.github/scripts/validate_pr.py` passed on this PR draft as the PR body, with a fake event for base `39b789b` and the branch head.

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
- If a fragment deletion fails after `release` writes `CHANGELOG.md`, the leftover fragment stays. The next `check` shows it, and a person deletes it.
- The round bullet rule matches "round" followed by a number. A real outcome bullet with these words, for example "round 2 of the import", fails the check and needs other words.

## Follow-ups
- A CI rule in `validate_pr.py` that refuses a PR that adds lines to the `## Unreleased` section of `CHANGELOG.md` outside a release.
- The next release runs `make changelog-release VERSION=x.y.z`. It moves the existing `## Unreleased` content and the fragments into the version section.
