### Added
- Changelog fragments and one reasoning log file for each packet, so that parallel packets do not edit the same file (packet `067-changelog-fragments`):
  - each packet writes its entry in `docs/changelog/unreleased/<packet file stem>.md` and its reasoning in `log/<packet file stem>.md`
  - the script `.github/scripts/changelog_fragments.py` with the commands `check`, `preview` and `release`
  - `release` refuses symbolic links and changes no file when it refuses or when its write fails
  - the targets `make changelog-check`, `make changelog-preview` and `make changelog-release VERSION=x.y.z`
  - a test that runs the fragment check on every PR.

### Changed
- `AGENTS.md`, `CLAUDE.md`, the `.ai/` templates, the PR template and the release policy of `CHANGELOG.md` send new entries to the fragment and the packet log file. A fragment records the outcome once and never gets review round bullets (packet `067-changelog-fragments`).
