# Unreleased changelog fragments

This folder holds one changelog fragment for each packet or branch (packet 067). `make changelog-release VERSION=x.y.z` moves them into `CHANGELOG.md`. Only an explicit release request runs it.

File name:
- For a packet: the packet file stem, for example `067-changelog-fragments.md`.
- For a branch without a packet number: the branch name without `hermes/`, with `-` for each `/`.
- Lower-case ASCII letters, digits and hyphens only, then `.md`.

Content:
- Only the headings `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security`.
- Each heading is followed by `- ` bullets. A nested bullet uses 2 more spaces for each level.
- No other text, no title and no CRLF.
- The packet reference stays in the bullet text, for example "(packet `067-changelog-fragments`)".

Rules:
- A fragment records the outcome of the packet. Write it once and edit it in place in later rounds.
- Never add a "review round N" bullet. The reasoning of each round goes in `log/<packet file stem>.md`.
- `make changelog-check` checks every fragment. CI runs the same check.
- `make changelog-preview` prints the Unreleased section as the next release writes it.

This `README.md` is not a fragment. The script skips it.
