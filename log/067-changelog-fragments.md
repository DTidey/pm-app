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
