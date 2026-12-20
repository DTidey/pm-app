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
