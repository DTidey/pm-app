# Changelog fragments and packet log files

**Spec file:** `docs/specs/067-changelog-fragments.md`  
**Spec slug:** changelog-fragments  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-20

## Problem statement
- Parallel packets all add text to the same two places:
  - the end of `## Unreleased` / `### Added` in `CHANGELOG.md`, which has about 450 lines now
  - the one `log/changelog-YYYY-MM-DD.md` file for the day.
- So the second PR of each pair gets a merge conflict.
- Each review round also adds a "review round N" bullet to the changelog. This causes more conflicts.
- Goal: two packets never edit the same changelog file or the same log file.
- David decided the approach on 2026-12-19. Refer to "Decision of 2026-12-19".

## Decision of 2026-12-19
David Tidey decided this on 2026-12-19. This packet must obey it.

1. Changelog fragments:
   - Each packet writes its changelog entry in its own file, `docs/changelog/unreleased/<packet file stem>.md`.
   - An example is `docs/changelog/unreleased/067-changelog-fragments.md`.
   - A branch without a packet number uses its branch name without `hermes/`.
   - A small script assembles the fragments into `CHANGELOG.md` only when David asks for a release.
2. One reasoning log file for each packet:
   - The file is `log/<packet file stem>.md`, for example `log/067-changelog-fragments.md`.
   - It replaces the daily file `log/changelog-YYYY-MM-DD.md` for new entries.
   - Each entry in it starts with a dated heading.
   - The old daily files stay as they are. Nobody renames, moves or edits them.
3. The changelog records the outcome of a packet, not its history:
   - A packet writes its fragment once. In later rounds, it edits the fragment in place.
   - A fragment never gets "review round N" bullets.
   - The round-by-round reasoning goes in the log file of the packet. The PR draft keeps its review section.

## Requirements covered
This is a workflow packet. It implements no product requirement ID of `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. It changes no product behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| None | Not applicable | Not applicable | Workflow packet: the changelog and the reasoning log of the spec-first workflow only |

## Scope
In scope:
- This spec, the test plan and the PR draft.
- `.github/scripts/changelog_fragments.py`: a new script with the commands `check`, `preview` and `release`.
- `Makefile`: the targets `changelog-check`, `changelog-preview` and `changelog-release`.
- `tests/test_changelog_fragments.py`: the tests of the script, and the check of the real tree in CI.
- `tests/test_repo_config.py` and `tests/test_workflow_docs.py`: the new Make targets and the new rule text.
- `docs/changelog/unreleased/README.md`: the folder note with the fragment format.
- The rule text that tells an agent where to write changelog and log entries:
  - `AGENTS.md` and `CLAUDE.md`
  - `.ai/templates/pr_draft_template.md` and `.ai/templates/pr_description_template.md`
  - `.github/PULL_REQUEST_TEMPLATE.md`
- The release policy text at the top of `CHANGELOG.md`.
- The fragment `docs/changelog/unreleased/067-changelog-fragments.md` and the log file `log/067-changelog-fragments.md` of this packet.

Out of scope / non-goals:
- Moving or rewriting the existing `## Unreleased` content of `CHANGELOG.md`.
- A release. This packet runs `release` on temporary copies only.
- A change to `.github/scripts/validate_pr.py` or to a workflow YAML file.
- A CI rule that refuses a PR that edits `CHANGELOG.md`. Refer to "Follow-ups".
- Renaming, moving or editing the old `log/changelog-*.md` files.
- Splitting `README.md`.
- A change to `api/`, `web/`, `e2e/`, `deploy/`, `docs/requirements/`, `docs/adr/`, `docs/ARCHITECTURE.md`, the dependencies or the migrations.

## Assumptions
- `validate_pr.py` treats every `.md` file under `docs/` as documentation. So a fragment alone needs no spec, and the validator needs no change.
- `validate_pr.py` exempts `README.md` and `.gitkeep` only in the three packet folders. `docs/changelog/unreleased/` is not a packet folder, so the exemption does not apply there. The folder keeps a `README.md`, which is documentation under `docs/`.
- A `.gitkeep` has no `.md` suffix. Under `docs/`, the validator therefore counts it as code. This is one more reason for the `README.md`.
- The real `## Unreleased` section uses only `### Added`, `### Changed` and `### Fixed`, `- ` bullets, nested bullets with 2 or 4 spaces and blank lines before the headings. The script parses it with the fragment rules.
- The CI job runs `make test`, so a test under `tests/` runs the check on every PR. No workflow change is necessary.

## Proposed behavior / API
### Public interface
- Script: `.github/scripts/changelog_fragments.py`, Python standard library only.
- The place: `.github/scripts/` already holds the stdlib-only workflow script `validate_pr.py`. The tests load scripts from there, and `make security` runs Bandit on the folder.
- Commands:
  - `python .github/scripts/changelog_fragments.py check`
  - `python .github/scripts/changelog_fragments.py preview`
  - `python .github/scripts/changelog_fragments.py release <MAJOR.MINOR.PATCH> [--date YYYY-MM-DD]`
  - `--root <folder>` (before the command) runs on another copy of the repository. The tests use it with temporary copies.
- Make targets:
  - `make changelog-check`
  - `make changelog-preview`
  - `make changelog-release VERSION=x.y.z`
  - The release target exports the raw `VERSION` text with the `override export` pattern of `make dev-certs`. The script checks the value. Make never expands it as Make text in the shell line.
  - The recipe puts `--` before `"$VERSION"`. So a value such as `--help` is a version for the script, not an option.

### Fragment format
- Path: `docs/changelog/unreleased/<name>.md`.
- Name rule:
  - lower-case ASCII letters, digits and hyphens, then `.md`. The first character is a letter or a digit.
  - For a packet: the packet file stem, for example `067-changelog-fragments.md`. A spec with the same name must exist in `docs/specs/`.
  - For a branch without a packet number: the branch name without `hermes/`, with each `/` written as `-`.
- Content rule:
  - Only these headings: `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security`.
  - Each heading has one or more `- ` bullets. A heading occurs once in a fragment.
  - A nested bullet is indented by 2 spaces for each level. It is at most one level deeper than the line above.
  - Blank lines are allowed. Nothing else is allowed: no title, no text line, no tab indent and no CRLF.
  - Line rule: the script splits every text on LF only. A Unicode separator, for example U+2028 or a form feed, stays inside its line.
  - So a release never makes a new line from a separator, and the released file passes the next check.
  - No line contains "round", one or more spaces or tabs, then a number, for example "Review round 2" (decision 3).
  - The round check reads the raw lines. So it reports a round line also when another line has a syntax error. Each message has the line number.
  - The packet reference stays in the bullet text, for example "(packet `067-changelog-fragments`)".
  - A numbered fragment names its complete packet file stem in at least one top-level bullet. A nested bullet does not count.
  - The stem must not touch a letter, a digit or a hyphen on either side. So `067-x-v2` and `1067-x` do not name `067-x`.
- The folder `README.md` is not a fragment. The script skips it. Any other file or folder in the folder fails the check.
- No symbolic link is allowed:
  - `docs`, `docs/changelog`, `docs/changelog/unreleased` and `CHANGELOG.md` must not be symbolic links.
  - Every command checks these four paths first. When one is a link, the command stops with the link errors and opens no file.
  - A fragment entry must not be a symbolic link.
  - Reason: `release` deletes files in the fragment folder, and a link can point outside the checkout.

### Inputs / outputs
- `check`:
  - Checks every fragment and the `## Unreleased` section of `CHANGELOG.md`.
  - `CHANGELOG.md` needs exactly one `## Unreleased` line. The section body follows the content rule, but it can be empty and it can contain round bullets.
  - Success: one summary line on stdout, exit 0.
  - Failure: one line for each problem on stderr, `<file>: line <n>: <rule>` where a line applies, exit 1.
  - The parser reports every bad line of a fragment, not only the first one.
- `preview`:
  - Prints `## Unreleased` and the merged content on stdout.
  - Merge order: the headings in the order Added, Changed, Deprecated, Removed, Fixed, Security.
  - Under each heading: first the existing bullets of `CHANGELOG.md`, then the bullets of the fragments, with the fragments sorted by file name.
  - A heading with no bullet is left out. Each heading is followed by its bullets and one blank line.
  - With no fragment, the output holds the same bullets in the same order inside each heading. The headings follow the fixed order above.
  - When the current headings already follow the fixed order, the output equals the section. When the section ends the file, the output has one more blank line at the end.
  - It runs the same checks as `check` first. On an error, it prints nothing on stdout and exits 1.
- `release <version>`:
  - Runs the same checks as `check` first.
  - Refuses a version that is not `MAJOR.MINOR.PATCH` with ASCII digits and no leading zero.
  - Refuses a version that already has a `## <version>` heading anywhere in `CHANGELOG.md`, also above `## Unreleased`.
  - A version heading is `##`, one or more spaces or tabs, then the version as the first word.
  - Refuses a version that is lower than the newest existing version anywhere in the file.
  - Refuses a date that is not a real `YYYY-MM-DD` date. The default date is today.
  - Refuses a release with no fragment and an empty Unreleased section.
  - Writes `## Unreleased`, one blank line, then `## <version> - <date>` with the merged content.
  - The new section ends with one newline, then one blank line. The text before `## Unreleased` and the text after the new section stay byte for byte.
  - Order of the file changes:
    1. It moves the used fragments into a new staging folder in `docs/changelog/`, on the same file system. It records each move before the move runs.
    2. It writes `CHANGELOG.md` through a temporary file and an atomic rename. The temporary file gets the permission bits of the existing `CHANGELOG.md`.
    3. It deletes the staging folder.
  - If step 1 or step 2 fails before the rename of step 2, it moves the fragments back and deletes the staging folder. `CHANGELOG.md` and every fragment stay unchanged.
  - The same applies to an interrupt, for example Ctrl+C. A recorded move that did not run is skipped.
  - The rollback deletes the temporary file and moves each fragment back. Each step runs, also when another step fails.
  - If a path still needs manual recovery, the message names it: the temporary file, the staging folder or both. Then the message never says "changed no file".
  - After the rename of step 2, the new `CHANGELOG.md` holds the fragments. Then no fragment goes back, and the message names the staging folder to delete.
  - It keeps the folder `README.md`.
  - On every refusal and every failure of step 1 or step 2, it changes no file and exits 1.
  - If step 3 fails, the message names the staging folder. The staging folder is outside the fragment folder, so the next release does not use those fragments again.

### Rule text
- `AGENTS.md` and `CLAUDE.md` state:
  - the fragment path and the name rule
  - the log file path `log/<packet file stem>.md`, with a dated heading for each entry
  - decision 3: write the outcome once, edit the fragment in place, never add round bullets, and put the rounds in the log file
  - the old daily files stay unchanged
  - only an explicit release request runs `make changelog-release`.
- The templates and the PR template point to the fragment instead of `CHANGELOG.md`.
- The `CHANGELOG.md` release policy says where new entries go and how a release is made.

### Examples
```bash
make changelog-check
make changelog-preview
make changelog-release VERSION=0.2.0   # only on an explicit release request
```

```markdown
### Added
- Changelog fragments in `docs/changelog/unreleased/` (packet `067-changelog-fragments`):
  - the script `.github/scripts/changelog_fragments.py`
```

## Acceptance criteria
- AC1: The spec, the test plan and the PR draft exist with the prefix 067. The spec states that the packet covers no product requirement ID and that it has no meaningful security impact.
- AC2: `check` accepts a valid fragment tree. It refuses each broken rule of "Fragment format" and of the `check` output rules with a clear message and exit 1.
- AC3: `preview` prints the existing Unreleased content merged with all fragments. The headings follow the fixed order Added, Changed, Deprecated, Removed, Fixed, Security. The fragments are sorted by file name. With no fragment, the output holds the same bullets in the same order inside each heading.
- AC4: `release` on a temporary copy writes `## <version> - <date>` with the merged content below an empty `## Unreleased`. It deletes the fragments that it used. It refuses a bad, an existing or a lower version, a bad date, a bad fragment and an empty release. After a refusal or a failed write, it changes no file.
- AC5: The Make targets `changelog-check`, `changelog-preview` and `changelog-release` exist, and `CLAUDE.md` names them. A test under `tests/` runs `check` and `preview` on the real tree, so CI fails on a bad fragment.
- AC6: `AGENTS.md`, `CLAUDE.md`, the `.ai/` templates, the PR template and the `CHANGELOG.md` release policy state the new rules. These are the fragment rule, the log file rule and decision 3. `AGENTS.md` and `CLAUDE.md` no longer send new entries to `log/changelog-YYYY-MM-DD.md` or to `CHANGELOG.md`.
- AC7: This packet writes its own entry as the fragment `docs/changelog/unreleased/067-changelog-fragments.md` and its reasoning in `log/067-changelog-fragments.md`. It adds no entry to `CHANGELOG.md` and does not edit any old daily log file.

## Security considerations
- Auth/authz impact: none. The packet changes no application code.
- Input handling or injection risk:
  - The script reads Markdown files from the repository and parses them with fixed regular expressions. It runs no shell and evaluates nothing.
  - `make changelog-release` passes `VERSION` as an exported variable, not as Make text in the shell line. `--` stops option parsing. The script refuses every value that is not `MAJOR.MINOR.PATCH`.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The script prints only repository text.
- File system access impact:
  - `check` and `preview` only read.
  - `release` writes `CHANGELOG.md` and deletes files in `docs/changelog/unreleased/` only. It never deletes the folder `README.md`.
  - `release` refuses symbolic links on the fragment path and as fragments, so it cannot delete files outside the checkout.
  - Only a person runs `release`, on an explicit release request. CI runs `check` and `preview` only.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. The script uses the Python standard library only.
- Security notes for reviewers/testers: no meaningful security impact. The packet changes workflow files, a local tool and tests only.

## Edge cases
- No fragment: `check` passes. `preview` prints the same bullets in the fixed heading order.
- A fragment with only a heading: refused, "heading with no bullet".
- A fragment that repeats a heading: refused.
- Two fragments with the same heading: both sets of bullets go under one heading, in file name order.
- A numbered fragment with a typo in its packet stem: refused, because no spec has that name.
- A release with no previous release section: the version section ends the file with one newline.
- Two releases in a row: the second release sees an empty Unreleased section and only the new fragments.

## Test guidance
- AC1 -> the validation run of `validate_pr.py` in the PR draft, and review
- AC2 -> `test_parse_valid_fragment`, `test_parse_errors`, `test_round_bullets_refused`, `test_round_lookalikes_allowed`, `test_name_accepted`, `test_name_refused`, `test_check_good_tree`, `test_check_bad_tree`, `test_check_numbered_fragment_needs_spec`, `test_check_refuses_other_entries`, `test_check_refuses_crlf_file`, `test_check_bad_changelog`, `test_check_needs_one_unreleased`, `test_check_numbered_fragment_needs_reference`, `test_check_branch_fragment_needs_no_reference`, `test_linked_folder_refused`, `test_linked_fragment_refused`, `test_linked_changelog_never_read`, `test_parse_reports_every_bad_line`, `test_check_reports_round_next_to_syntax_error`
- AC3 -> `test_preview_without_fragments_keeps_bullets`, `test_preview_without_fragments_uses_fixed_order`, `test_preview_order`, `test_preview_refuses_bad_fragment`
- AC4 -> `test_release_rollback_steps_run_independently`, `tests/test_packet_029_docs.py::test_changelog_entry_ends_before_released_fragment`, `test_release`, `test_release_twice`, `test_release_first_version`, `test_release_refuses_version`, `test_release_refuses_bad_input`, `test_release_refuses_empty`, `test_release_existing_version_with_suffix`, `test_release_fault_on_fragment_changes_nothing`, `test_release_fault_on_write_changes_nothing`, `test_release_sees_versions_above_unreleased`, `test_release_keeps_later_sections`, `test_release_sees_spaced_version_headings`, `test_release_keeps_unicode_separator_in_bullet`, `test_release_interrupt_at_fragment_move`, `test_release_interrupt_after_changelog_write`, `test_release_keeps_changelog_mode`, `test_linked_folder_refused`, `test_linked_fragment_refused`
- AC5 -> `test_real_tree_check`, `test_real_preview_keeps_unreleased`, `test_section_lines_skips_inline_mention`, `test_section_lines_ends_at_tab_heading`, `test_make_release_refuses_bad_values`, `test_make_release_on_copy`, `tests/test_repo_config.py::test_makefile_targets`, `tests/test_workflow_docs.py::test_claude_md_names_every_make_target`
- AC6 -> `tests/test_workflow_docs.py::test_changelog_fragment_rules`, `test_agents_product_section`
- AC7 -> `test_packet_067_log`, `test_packet_067_fragment_on_copy`, and review of the fragment

## Decision log
- 2026-12-19: David chose fragments, one log file for each packet and the outcome-only rule (decision of 2026-12-19).
- 2026-12-20: The script lives in `.github/scripts/`, next to `validate_pr.py`. Reason: the existing place for stdlib-only workflow scripts, with Bandit and the importlib test pattern already in place.
- 2026-12-20: The folder keeps a `README.md`, not a `.gitkeep`. Reason: the validator counts a `.gitkeep` under `docs/` as code, and the README states the format.
- 2026-12-20: The check refuses "round N" bullets in fragments only. The old `## Unreleased` content keeps its round bullets, because this packet does not rewrite it.
- 2026-12-20: A numbered fragment needs a spec with the same name. Reason: a typo in the packet stem fails early.
- 2026-12-20, round 2 (Codex review of `dd63024`):
  - The real-tree tests name no packet. A release removes the 067 fragment, so the 067 assertions run on a temporary copy.
  - `release` stages the fragments before it writes `CHANGELOG.md`. A failure then changes no file.
  - The script refuses symbolic links on the fragment path and as fragments.
  - No test runs `release` or `make changelog-release` with the real repository as root.
  - The version checks read the whole file. Only the new section is normalised.
  - The release recipe puts `--` before the version.
  - A numbered fragment must name its packet file stem in a top-level bullet.
  - Not done: `preview` with no fragment keeps the fixed heading order. The brief defines it as the section that the release writes.
- 2026-12-20, round 3 (Codex review of `dc1ed97`):
  - Every command checks the guarded paths for links before it opens a file.
  - Version headings allow spaces or tabs after `##`.
  - AC3 describes the fixed heading order with no fragment. The code does not change.
  - The real preview test reads the exact `## Unreleased` heading line and compares every bullet line.
  - The generic adoption template points to the release notes of the adopting repository.
  - Not done: a lock against two parallel releases. A person runs `release` once, on request.
  - Not done: a check of an unnumbered fragment name against the PR branch. Refer to "Follow-ups".
- 2026-12-20, round 4 (Codex review of `73171d1`):
  - The script splits on LF only, in every command. Reason: one rule for the check and the release, with no new input refused.
  - The round check allows spaces or tabs before the number.
  - The packet reference must be the complete stem.
  - The parser reports every bad line of a fragment.
- 2026-12-20, round 5 (Codex review of `9277b6f`):
  - `release` records each fragment move before it runs. After the rename of the new `CHANGELOG.md`, it never moves fragments back.
  - The round check reads the raw lines, with line numbers.
  - `release` keeps the permission bits of `CHANGELOG.md`.
  - Not done: signal handlers or a release lock.
- 2026-12-20, round 6 (Codex review of `0e482cd`):
  - The rollback steps run independently. A path that needs manual recovery is in the message, and the message does not say "changed no file".
  - The packet 029 changelog check ends at the next top-level bullet or heading. Reason: a release adds fragment bullets after the 029 entry.
  - Not done: a release lock. Refer to "Follow-ups".

## Follow-ups
- A release lock, so that two `release` runs in the same checkout cannot overlap. A person runs `release` once, on request, so this packet adds none.
- An unnumbered fragment name is checked for its syntax only. A CI check can compare it with the PR head branch. That needs PR event data and a workflow change, which are out of scope here.
- A CI rule that refuses a PR that adds lines to the `## Unreleased` section of `CHANGELOG.md` outside a release. This needs a change to `validate_pr.py`, which is out of scope here.
- The next release moves the existing `## Unreleased` content into the version section with `make changelog-release`.
