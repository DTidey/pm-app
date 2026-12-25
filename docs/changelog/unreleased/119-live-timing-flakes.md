### Fixed
- A Move to by keyboard pressed just after the board renders no longer loses the focus to the page body. The focus goes to the moved card or to the column selector (KX-09, packet `119-live-timing-flakes`).
- Two Vitest tests of the live board and the AT-87 preview wait for the final state, not an intermediate state. They no longer fail under load (packet `119-live-timing-flakes`).
