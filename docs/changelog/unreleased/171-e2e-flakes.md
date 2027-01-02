### Fixed
- The browser smoke test no longer shows a blank page after a sign-in because of an nginx GOAWAY. The e2e proxy keeps one HTTP/2 connection for 1000000 requests (packet `171-e2e-flakes`).
