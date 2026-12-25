# Packet 125: ESLint test timeout

## 2026-12-25: why a per-test timeout of 30 seconds

- CI run 51838921064 on `a0fbc40` failed the whole-tree ESLint test at 5,204 milliseconds. The default Vitest timeout is 5,000 milliseconds.
- The test lints all of `web/src` and `web/scripts` with a real ESLint pass. Its time grows with the code and with the host load. No wait, event or order is involved, so it is not a race.
- Local evidence before the change:
  - alone: 3,382 to 3,844 milliseconds
  - in the full Vitest suite: 4,028 to 5,568 milliseconds. The 5,568-millisecond run failed with the CI message.
- Options:
  - Raise the global `testTimeout`. Rejected: it hides slow tests everywhere, and the brief forbids it.
  - Lint fewer files. Rejected: the test proves that the normal lint run of the whole tree finds no error.
  - A per-test timeout for the whole-tree test. Chosen, as David approved.
- Why 30 seconds: the largest measured time is 5,831 milliseconds at load 16.9. So 30 seconds gives about 5 times the margin. A hung ESLint pass still fails in 30 seconds.
- Only one test in the file calls `lintFiles(["src", "scripts"])`. The other five lint one fixture or one text, so they keep the default.
- The timeout goes after the closing brace of the test, so the body and its lines do not change.
- Packet 119, AC4, says that no test of that packet gets a longer timeout. That rule covers the four race tests of packet 119 only. This test has no race, and David approved the timeout.
