### Fixed
- A live connection whose access check of a frame is still running at the session deadline now closes with `session_ended`, not `unavailable` (AT-89, packet `111-live-timing-flakes`).
- The AC10 bound test of packet 056 counts loop turns after the due time of the bound, not wall-clock seconds. A slow host no longer fails it (packet `111-live-timing-flakes`).
