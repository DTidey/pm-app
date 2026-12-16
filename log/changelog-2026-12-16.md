# Packet 033, review round 3

## Why the reconnect step closes with 1000
- A browser takes a close code from a page only when it is 1000 or 3000 to 4999. Code 1001 broke the routed close.
- The live client treats 1000 as a lost connection and reconnects with its backoff (`lost()` in `web/src/live.ts`). Only 4001 and 4003 stop it.

## Why the miss deadline starts at the acknowledgement
- The watch of B starts before A saves. A timer from that moment counts the save time against B, and a delayed save shortens the time that B has.
- The watch now has no timer. The deadline is 10 seconds after the acknowledgement, the start of the interval.

## Why the burst count leaves out the viewers
- A viewer has no topic, so its open waits for no `subscribed`. Its time is only the handshake, so it made the timings look shorter.
- The viewer connections still open in the burst, so the load stays the same.

## Why only `pm_measure` databases
- A URL with no database name lets libpq take `PGDATABASE` or the role name. A shell with `PGDATABASE=pm_app_dev` then reaches the shared database.
- A fixed name pattern makes a wrong target fail before any connection.

## Why the lock timing uses a connection wrapper
- `publish()` runs the constraint check, the lock and the inserts. A failure in an insert is not a lock wait.
- The wrapper times only the statement with `pg_advisory_xact_lock`, and passes every other call through.

## Why the burst fix is a separate packet
- David chose PM-131 B on 2026-12-16. A separate packet spreads the web-client reconnects over a longer random delay, then repeats the burst.
- Packet 033 changes no production code, so the burst stays a recorded Fail.
