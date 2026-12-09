# Packet 038: the operator writes that change access are access changes

## Why the lock and the increment are in a new operator module
- `dev-seed` calls `bootstrap_administrator()` for the `admin` user inside its own transaction.
- With an increment inside `bootstrap_administrator()`, one `dev-seed` run gives two increments. The brief asks for one increment for each transaction.
- So `bootstrap_administrator()` only reports `outcome.changes_access`. `pm/operator/access_change.py` holds the two transactions. Each one locks first, writes, and increments once at the end.
- After packet 026 merges, each transaction has one call of `bump_disclosure_revision()`. The new signature changes one line in each.

## Why `lock_disclosure_revision()` comes out of `protected_write()`
- `protected_write()` re-reads an actor. The operator commands have no actor, and the bootstrap target can be a new profile.
- The brief asks to reuse the existing lock helper and not to add a second mechanism. The step 1 statement of `protected_write()` moved into `lock_disclosure_revision()`. Both callers use it, so one statement locks the row everywhere.
- `test_protected_write_lock_statements` checks that the statements of `protected_write()` did not change.

## Why each command locks before it knows whether it changes access
- `admin-bootstrap` knows the outcome only after it reads the profile. `dev-seed` knows it only after its inserts.
- DEC-29.4 forbids `FOR SHARE` first and `FOR UPDATE` later. So the command takes `FOR UPDATE` at once, also for a run that changes nothing.
- The users service of packet 018 does the same for a request that changes nothing.

## Which operator writes count as access changes
- Packet 036 classified the API writes. The operator writes follow the same rules:
  - A role change, a new membership and a new grant are access changes (AC-25 rule 20).
  - A new profile with the default Portfolio viewer role is not, as for `sign_in_profile`.
  - A new team, project or task is not, as for `create_team`, `create_project` and `create_task`.
- The `created` outcome of `admin-bootstrap` is an access change. It writes a new profile and gives it the administrator role. The same result through a sign-in and an API role change increments the revision.
- `sessions-purge` stays outside. AC-25 rule 20 and JOB-04 do not list sessions, and the command changes no access state.

## Why the fixtures count rows with `RETURNING`
- A rerun of a fixture must not increment the revision. So each membership and grant insert must tell whether it wrote a row.
- The async `rowcount` is -1 after `INSERT ... ON CONFLICT DO NOTHING` with psycopg (packet 008). The team insert already uses `RETURNING` for this reason. The membership and grant inserts now do the same.

## Why the operator commands do not retry
- `run_protected_write()` retries a deadlock or a lock timeout. The operator engine sets no lock timeout.
- The first statement of each command is the `disclosure_revision` lock. The command holds no other lock while it waits, so it cannot take part in a deadlock.

## The `dev-seed` lock order exception
- `dev-seed` locks `user` rows in `seed_roles()` (step 5 of DEC-29.4). Later the demo fixture takes column locks (step 3). This order was on `main` before this packet.
- It cannot deadlock. Every transaction that takes column locks is a protected write, and it holds `disclosure_revision` `FOR SHARE` first. `dev-seed` holds the row `FOR UPDATE` for its whole transaction, so no such write runs at the same time.
- The spec lists an ARCHITECTURE.md 4.5 note as a follow-up.

## Why the concurrency tests hold after the increment
- `test_write_waits_for_operator` and `test_operators_never_overlap` patch `bump_disclosure_revision` in `access_change.py` to wait after it runs. At that point the command holds the row `FOR UPDATE` and has written everything. This makes the order of the two transactions certain.
- `main()` runs its own event loop with `asyncio.run()`, so the tests run it in a thread. The hold uses `threading.Event`.
