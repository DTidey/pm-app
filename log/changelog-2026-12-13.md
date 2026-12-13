# Packet 048, review round 3 (Codex review of 77387ff)

## Why the test holds the task read of B
- The openings of A and B hold the same IDs. Round 2 showed the order of the writes.
- A regression can keep the opening of A and stamp it again after any read of B. That regression gives the same order.
- The test now holds the task reads of tab two after the switch. While they wait, the state of tab two must stay `null`.
- The test releases the reads with the real answer for B, but with Data warehouse as the project. B reads Data warehouse, and the opening of A names Website relaunch.
- So an opening with Data warehouse can come only from the released answer to B.

## Why the hold reads the real answer in the page
- `route.fetch()` reads from Node. Node does not trust the throwaway CA of the run, so the read fails.
- The hold reads the answer with `fetch()` in tab two, with a test header. The route lets that read pass, and the evidence does not count it.
- The constructed answer carries `Cache-Control: no-store`, so the caching check stays meaningful for the real answers.

## Why only 200 answers count
- An error answer of the task read does not load the task, so it cannot write an opening. The evidence records the status of each answer, and only a 200 answer counts.

## Why the hidden-ID check reads the decoded query
- A board return query such as `project=<ID>` names a project. The query passes `URLSearchParams`, which decodes each key and value. The check decodes once more and ignores the letter case.
- Addresses get no hidden-ID check. An address of an entry of A legitimately holds the IDs of A, and DEC-29.5 allows IDs in addresses.

## Why the write log has phases
- Without a session, the check accepted an opening of A after the purge, when a later write cleared it again.
- Each case now splits its log into three phases:
  - the writes of A
  - the signed-out writes, from the purge
  - the writes of B, from the sign-in of B.
- The signed-out phase starts at the purge write, not at the sign-out action. A navigation of A before the purge legitimately carries the account of A.

## Why the account read checks its status
- An error answer of `/me` gave `undefined` as the account, and the account rule then checked nothing. `currentAccount()` now requires the status 200 and a full ID.

## Why `make e2e-clean` did not run
- The run removed every container, network, volume, image tag and folder of its own. No `pm-app-e2e-*` container was left.
