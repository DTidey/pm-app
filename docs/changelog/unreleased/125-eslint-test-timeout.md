### Fixed
- The Vitest test that lints the whole web tree with ESLint has a timeout of 30 seconds. It no longer fails on a busy host at the default 5 seconds (packet `125-eslint-test-timeout`).
