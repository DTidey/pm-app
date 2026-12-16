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

# Packet 033, review round 4

## Why the move card comes from the server
- After a missed move, B can still show the moved card in To Do. A move of that card again fails, and three failures stopped the sample.
- A now reads the To Do column from the server. That list never holds a card that A moved.

## Why the close is confirmed in the page
- Playwright gives no event when the page side of a routed socket closes.
- An init script keeps each WebSocket of the page of B. A property hook wraps the class that the page holds, also the class that Playwright puts there for the route.
- The close time is the page time after the socket shows CLOSED. It uses the same clock as the save of A.

## Why the stall trigger reads the rows of one connection
- The hand-off counter of the live stats counts every connection. A workload hand-off can end while the stalled connection waits, so the old trigger can start late.
- The rows of the probe name their session, so the trigger counts the hand-offs of the stalled connection only.

## Why PGPASSWORD for measure-live
- libpq reads `PGPASSWORD` when the URL has no password. A test connected the same SQLAlchemy and psycopg path to a throwaway container this way.
- The AT-130 runner gives the URL to the stack in an env file, so the URL needs its password. The record states this limit.

# Packet 033, review round 5

## Why the stdin test runs a real container
- Without `--interactive`, `docker run` gives the container no standard input. psql then reads no SQL, and the external path does nothing.
- A real container shows it without a database: the runner command with `cat` returns the SQL with the flag and nothing without it.

## Why the throwaway container starts before the check
- The SQL client must join the Compose network of the run. The throwaway test container creates that network, and the API does not start yet.
- Its start writes the env file again, so the runner puts the external values back with the network prefix that it chose.

## Why a control character is refused
- A line break in the URL adds a line to the env file, for example a second `PM_DATABASE_URL` for `pm_app_dev`.
- A stripped value differs from the checked value, so the guard refuses the value and writes nothing.
