# Unreleased changelog fragments

This folder holds one changelog fragment for each packet or branch (packet 067). New changelog entries go only here, not in `CHANGELOG.md`.

File name:
- For a packet: the packet file stem, for example `067-changelog-fragments.md`. A spec with the same name must exist in `docs/specs/`.
- For a branch without a packet number: the branch name without `hermes/`, with `-` for each `/`. `make changelog-check` tests the syntax of this name. CI compares a new unnumbered fragment name with the PR head branch (packet 083).
- Lower-case ASCII letters, digits and hyphens only, then `.md`. The first character is a letter or a digit.
- The fragment is a plain file. It must not be a symbolic link.

Content:
- Only the headings `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security`.
- Each heading occurs once in a fragment and has one or more `- ` bullets.
- A nested bullet uses 2 more spaces for each level. It is at most one level deeper than the line above.
- Blank lines are allowed. No other text, no title, no tab indent and no CRLF.
- A numbered fragment names its complete packet file stem in at least one top-level bullet, for example "(packet `067-changelog-fragments`)".
- No bullet contains "round", spaces or tabs, then a number, for example "Review round 2".

Rules:
- A fragment records the outcome of the packet. Write it once and edit it in place in later rounds.
- The reasoning of each round goes in `log/<packet file stem>.md`.
- `make changelog-check` checks every rule above, apart from the branch name. CI runs the same check in `make test`.
- CI also runs `.github/scripts/validate_pr.py` on each PR (packet 083):
  - It refuses a PR that adds or changes a non-blank line in the `## Unreleased` section of `CHANGELOG.md`. A release PR passes.
  - It refuses a new unnumbered fragment with a name that does not match the PR head branch.
- `make changelog-preview` prints the next release section.
- Only an explicit release request runs `make changelog-release VERSION=x.y.z`. It moves the existing `## Unreleased` content of `CHANGELOG.md` and all fragments into the version section. Then it deletes the fragments that it used.

This `README.md` is not a fragment. The script skips it.
