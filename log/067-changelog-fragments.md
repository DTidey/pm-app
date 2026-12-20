# Packet 067: changelog fragments and packet log files

## 2026-12-20: script place, folder note and checks

- The script is `.github/scripts/changelog_fragments.py`.
  - `.github/scripts/` already holds the stdlib-only workflow script `validate_pr.py`.
  - `make security` runs Bandit on the folder, and the tests load scripts from there with `importlib`.
  - A new top-level `scripts/` folder needs a new entry in the folder list tests and in `CLAUDE.md`, for one file.
- The fragment folder keeps a `README.md`, not a `.gitkeep`.
  - `validate_pr.py` exempts both names only in the three packet folders. The fragment folder is not one of them, so the exemption does not matter.
  - A `.gitkeep` has no `.md` suffix, so the validator counts it as code under `docs/`. A PR that changes only the `.gitkeep` then needs a spec.
- The script reads files as bytes and decodes them. Text mode turns CRLF into LF, and the CRLF rule then never fires.
- The check refuses "round" followed by a number in fragments only. The old `## Unreleased` content keeps its 78 round bullets, because this packet does not rewrite it. "round trip" and "Around 3 seconds" stay allowed.
- A numbered fragment needs a spec with the same name. A typo in the packet stem then fails the check, not the release.
- `release` refuses a version lower than the newest release, as well as an existing one. A typo such as `0.0.2` after `0.1.0` then fails early.
- `release` writes `CHANGELOG.md` through a temporary file and `os.replace`, then deletes the fragments. If a deletion fails after the write, the next check shows the leftover fragment, and a person deletes it.
- `make changelog-release` uses the `override export VERSION := $(value VERSION)` pattern of `make dev-certs`. Make then never expands a command-line value such as `$(...)` in the shell line. The script refuses everything that is not `MAJOR.MINOR.PATCH`.
- With no fragment, `preview` prints the current Unreleased section byte for byte, with one more blank line at the end. The extra line is there because the real section ends the file. The current section has blank lines only before its headings, so the render rule keeps every other byte. A scratch run on a copy confirmed it.
- `tests/test_workflow_docs.py::test_agents_product_section` pins the phrase `log/changelog-YYYY-MM-DD.md`. `AGENTS.md` keeps it in the sentence that says the old daily files stay unchanged.

## 2026-12-20: round 2, Codex review of `dd63024`

- Finding 1: the real-tree tests asserted that the 067 fragment exists and that `CHANGELOG.md` does not name packet 067. The first real release makes both false.
  - The real-tree tests now run `check` and `preview` on whatever exists and name no packet.
  - The 067 fragment assertions run on a temporary copy. The log assertions stay on the real tree, because a release never touches `log/`.
  - Generalising check: the other real-tree reads are the policy text above `## Unreleased` and the Unreleased lines in `preview`. A release keeps both true.
- Finding 2: `release` wrote `CHANGELOG.md` first and deleted the fragments after it. A failed delete left a half-done release.
  - `release` now moves the fragments into a staging folder in `docs/changelog/` first. It then writes the changelog and deletes the staging folder.
  - The staging folder is on the same file system, so `os.replace` moves each file atomically.
  - On a failure before or during the write, the fragments move back. A failed move back or a failed cleanup gives its own message with the staging folder path, not "changed no file".
  - The fault tests patch `os.replace` and `Path.unlink` to fail on the second fragment. The round 1 code then wrote the changelog and failed on the delete, so the test fails on it.
- Finding 3: `is_dir()` and `is_file()` follow links. The script now refuses a link at `docs`, `docs/changelog`, `docs/changelog/unreleased` or `CHANGELOG.md`, and a fragment that is a link.
  - `CHANGELOG.md` is in the list too. `os.replace` replaces a link with a file, which hides the link target.
- Finding 4: the Make test ran from the real repository root. It now copies the `Makefile` and the script into `tmp_path` and runs `make -C <copy>`.
  - The copied script finds its root from its own path, so it works on the copy.
  - The test sets `UV_PYTHON` to the test interpreter. The copy has no `pyproject.toml`, so `uv run` needs no project.
  - `_run`, `_make_release` and the fault tests assert that the root is outside the repository. A future test that points at the real tree then fails before it runs.
- Finding 5: the version checks now read the whole file, also headings above `## Unreleased`. Only the new section is normalised. The text after it stays byte for byte.
- Finding 6: the recipe puts `--` before `"$$VERSION"`. Python 3.14 argparse then takes `--help` as the version. The script refuses it, because it is not `MAJOR.MINOR.PATCH`.
- Finding 7: a numbered fragment must name its packet file stem in a top-level bullet. A nested bullet does not count. The existing entries name the packet on the top-level line, which a reader scans first.
- Finding 8: the release policy, `AGENTS.md` and the folder README now say that new entries go only in fragments. The next release moves the old Unreleased content with the fragments.
- Not done: `preview` with no fragment does not return the original Unreleased text. The brief defines `preview` as the section that the release writes, in the fixed heading order.
- `npm ci` filled `web/node_modules` in the worktree from the existing lock file, so the full `make test` runs here this round.

## 2026-12-20: round 3, Codex review of `dc1ed97`

- Finding 1: `gather` collected the link errors from `load_fragments`, but it still opened `CHANGELOG.md`. A link to a FIFO then blocked the command.
  - `link_errors()` now runs first in `gather`. When a guarded path is a link, `gather` raises at once and opens or lists no file.
  - Generalising check: `check`, `preview` and `release` all call `gather` first. `release` reads `CHANGELOG.md` and moves files only after `gather` returns.
  - The test links `CHANGELOG.md` to a FIFO. A read blocks, so a 10-second subprocess limit turns a read into a failure.
- Finding 2: version headings now match `##`, one or more spaces or tabs, then the first word. `split_changelog` uses the same pattern to end the Unreleased section, so `##<TAB>0.1.0` ends it too.
- Finding 3: AC3 now describes the fixed heading order with no fragment. The code does not change. A new test puts `### Fixed` before `### Added` and checks the fixed order and the unchanged bullets.
- Finding 4: the real preview test used `index("## Unreleased")`. That found the inline mention in the release policy, and the loop stopped before any check.
  - The test now finds the exact heading line. The bullet lines of the preview must equal the section bullets plus the fragment bullets, as multisets.
  - A plain "not empty" assertion is not used on the real tree. After a release with no new fragment, the section and the preview are both empty, and CI must still pass.
  - A fixture test pins that the helper skips an inline mention and returns content.
  - Generalising check: the other `index` and `split` calls in the packet 067 tests now anchor on a line start. The daily-log loop asserts that at least one daily file exists.
- Finding 5: the generic adoption template now points to the release notes and the packet log of the adopting repository. The repeated `git grep` covered `.ai/`, `AGENTS.md`, `CLAUDE.md`, the PR templates, `docs/specs/README.md` and `README.md`. It found no other rule text that sends entries to `CHANGELOG.md` or to a daily log file.
- Not done: a lock against two parallel releases, and a check of an unnumbered fragment name against the PR branch. The spec names the second one as a follow-up.
- The 067 fragment does not change, because its outcome text stays true.

## 2026-12-20: round 4, Codex review of `73171d1`

- Finding 1: the fragment parser split on LF, but `split_changelog` and `_versions` used `str.splitlines()`. A U+2028 in a bullet then became a line break in the released file, and the next check failed.
  - Choice: one line rule, LF only, in every command. Refusing separators was the other option, but it refuses input that the rest of the script can keep.
  - `lines_of()` is the one split. Generalising check of the script:
    - `parse_sections`: `lines_of(text)`
    - `_add_bullet`: `lines_of(items[-1])[-1]`, was `rsplit("\n", 1)`
    - `round_errors`: `lines_of(item)`, was `split("\n")`
    - `reference_errors`: `lines_of(item)[0]`, was `split("\n", 1)[0]`
    - `split_changelog`: `lines_of(text)`, was `splitlines(keepends=True)`
    - `_versions`: `lines_of(text)`, was `splitlines()`
    - `_parser`: `lines_of(__doc__)[0]`, was `splitlines()[0]`.
  - The regular expressions use `.`, which also matches U+2028. So the heading and bullet patterns agree with the split.
- Finding 2: the test helper `_section_lines` now uses `MOD.lines_of` and `MOD.LEVEL2_HEADING`. The real preview test also uses `MOD.lines_of`.
- Finding 3: `ROUND_PATTERN` is `\bround[ \t]+[0-9]+\b`, case-insensitive.
- Finding 4: the reference must be the complete stem, with no letter, digit or hyphen next to it.
- Finding 5: the parser collects every line error. A bad heading still owns the bullets below it, and an empty bullet stays in place. So one bad line does not cause more messages.
- Finding 6: the order test runs in process with `Path.iterdir` patched to list in reverse name order.
- Finding 7: the folder README says that the check tests an unnumbered name for its syntax only.
- The 067 fragment does not change, because its outcome text stays true.

## 2026-12-20: round 5, Codex review of `9277b6f`

- Finding 1: two interrupt windows in `release`.
  - (a) The move was recorded after `os.replace`. An interrupt between the two left a fragment in the staging folder. Each move is now recorded first, and `_restore` skips a staged file that does not exist.
  - (b) `write_atomic` did the rename. An interrupt after the rename made `write_and_remove` move the fragments back, so the next release repeated them.
  - The rename now runs in `write_and_remove`. The rollback reads the state from the file system: when the temporary file no longer exists, the rename is done.
  - A flag set after the rename has its own window, one statement long. The file system check has none.
  - After the rename, the rollback raises the existing "delete the staging folder" error from the interrupt. No signal handler is used.
- Finding 2: `round_errors` now reads the raw lines of the fragment, with line numbers, in the syntax error format. `_fragment_errors` reports the syntax errors and the round errors together.
- Finding 3: `write_temporary` copies the permission bits of `CHANGELOG.md` to the temporary file before the rename. `mkstemp` creates mode 0600.
- The fault test wrapper raises only once. A real interrupt happens once, and a second raise inside the rollback hid the result.
- The 067 fragment does not change, because its outcome text stays true.

## 2026-12-20: round 6, Codex review of `0e482cd`

- Finding 1: the rename of `CHANGELOG.md` failed, and then the delete of the temporary file failed too. The second `OSError` left the rollback before the fragments moved back.
  - `release` then said "changed no file", which was false.
  - `_roll_back` now deletes the temporary file and restores the fragments as two separate steps. Each step runs, also when the other fails.
  - `_restore` moves each fragment on its own. It deletes the staging folder only when every fragment is back.
  - When a path still needs manual recovery, `_roll_back` raises a `FragmentError` that names it. `release` only says "changed no file" for an `OSError`, so it no longer says it in this case.
- Generalising check of every error path in `write_and_remove`:
  - `mkdtemp` fails: nothing exists yet, so "changed no file" is true.
  - A fragment move fails: the rollback runs. A clean rollback re-raises the first error, and "changed no file" is true. A partial rollback names the paths.
  - The temporary write fails: `write_temporary` deleted its own file, and a failed delete there replaced the first error before the rollback. The temporary file now belongs to `write_and_remove` from `mkstemp` on, so the rollback deletes it with the other steps.
  - The rename fails: as above.
  - After the rename: no fragment goes back, and the message names the staging folder.
  - The staging folder delete after a good write fails: the message names the staging folder.
- Finding 2: `_changelog_entry` in `tests/test_packet_029_docs.py` now ends at the next top-level bullet or heading. A release puts fragment bullets after the 029 entry, and the old slice read them as packet 029 text.
  - Generalising check: no other test slices `CHANGELOG.md` from a fixed bullet. `tests/test_workflow_docs.py` reads the policy text above `## Unreleased`, which a release keeps byte for byte.
- A release lock is a follow-up. A person runs `release` once, on request.
- The 067 fragment does not change, because its outcome text stays true.
