### Added
- The PR validator checks two changelog rules of packet 067 (packet `083-changelog-ci-checks`):
  - It refuses a PR that adds or changes a non-blank line in the `## Unreleased` section of `CHANGELOG.md`. A release PR passes.
  - It refuses a new unnumbered fragment with a name that does not match the PR head branch.
  - An event with no head branch skips the branch check with a notice line.
