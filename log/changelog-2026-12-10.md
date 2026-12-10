# Packet 040: deterministic admin access tests

## Why this is a test bug, not an app bug
- A temporary copy of the failing test logged the requests. 15 of 160 runs failed under load, all with the same order.
- At the focus, only one list read went out. The first-load effect of the Users screen ran later. The heading renders in the first commit, and the read starts in a passive effect.
- The account switch closed the request gate. The delayed effect then sent nothing.
- The second list read, which the test answers with 403, went out from the screen of user B after the clearing. User B was then signed in, so the user bar showed "Bea Admin". That is correct. The loss closes only the admin screens.
- The question for the app was: can the name of user B show after a loss before the re-check answers? No. In the order that the test intends, the generation check after the clearing stops the switch. A mutation without that check makes the fixed test fail.

## Why the wait for "Loading." was wrong
- `AdminUsers` shows its own "Loading." text before its first list answer. The App shows "Loading." while a switch waits on the clearing. The old wait matched either one.
- The fixed test waits for `caches.keys()`, which only the switch calls. It also checks that the Users heading is gone.

## Why `settle()` is one macrotask and not a sleep
- The web app has no timers. Every app step after a test-controlled answer is a promise chain. A body read through the Fetch stream is the one exception.
- So one macrotask runs the rest of the chain, and `watchBody()` covers the body reads. Neither depends on the speed of the machine.

## Why the 50 ms wait of the slow /me test stays
- It checks that nothing starts until the `/me` answer arrives. The test has no open request to wait for. It cannot fail at random. A slow machine only gives it less proof.

# Packet 040, round 2 (Codex review of `7341c2d`)

## Why the early /me test waits for the body read
- The test released the early `/me` answer and checked the screens at once. The App reads the body through the Fetch stream first. Under load, that read can end after `act()` returns.
- Then the checks ran before the stale answer reached the access check, and a broken app passed. A run with a 30 ms delay in the body read showed this.
- The test now waits for the re-check `/me`, then for the body read, then for `settle()`.

## Why the generation-check mutation alone does not fail this test
- Codex asked for a mutation without the generation check. The test still passes then, and that is correct.
- The loss sets `appliedRead.current = sentReads.current`. So the id check drops the early answer before the generation check runs.
- Without the id cancel, or without both checks, the test fails. The test plan lists the three runs.

## Why reload 3 has its own row
- Reload 3 answered the same rows as load 1. The test did not show whether reload 3 answered before reload 2 answered 403.
- Reload 3 now adds "Hedy Lamarr". The test waits for that row.

## Why the Bea Admin test checks the clearing and the hide together
- The switch sets the session to "loading" and then calls `caches.keys()` in the same task. React commits the hide in a later task.
- A separate check of the heading after `waitFor(firstClear)` can therefore run before the commit. One `waitFor` now checks the three conditions together.

## Why AT-108 is in the mapping
- AT-108 (C) repeats its browser-state case "with an account switch instead of sign-out". The App must clear the browser state before it renders anything.
- The Bea Admin test holds the clearing and checks that the App shows only "Loading.". That is part of AT-108.
- The full AT-108 needs a browser. Packet 034 is partial browser evidence. Its gaps are the live parts (packet 029), the focus frame (PM-23 A), hidden tabs and other browsers.

# Packet 040, round 3 (Codex review of `5c589aa`)

## Why the switch test checks the DOM, not only roles
- Role queries skip elements with the `hidden` attribute. A switch that only hides the view of user A passed the heading check.
- DEC-29.5 requires the clearing before any render of user B. The data of user A must not stay in the DOM either. Text queries find hidden elements, so the test uses them for the user bar and the list row.

## Why `expectAdminClosed()` lists more forms
- The member screen renders the bare heading "Team" while it loads and after a refused read. The old list matched only "Team <name>".
- The admin navigation, the Reactivate button and the "Retire team" panel are also parts of the admin screens. A mutation that kept the member screen mounted passed the old checks.

## Why the packet 034 text changed
- Packet 034 runs only the non-live browser cases of AT-108. Its spec lists its own gaps. "Packet 034 covers it" claimed more than that.
