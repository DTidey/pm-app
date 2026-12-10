# Packet 040: deterministic admin access tests

## Why this is a test bug, not an app bug
- A temporary copy of the failing test logged the requests. 15 of 160 runs failed under load, all with the same order.
- At the focus, only one list read had gone out. The first-load effect of the Users screen had not run yet. The heading renders in the first commit, and the read starts in a passive effect.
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
- It checks that nothing starts while `/me` is pending. Nothing is pending to wait on. It cannot fail at random. A slow machine only gives it less proof.
