# Language pass: points for the requester to check (2026-12-02)

The STE-based (advisory) pass changed only wording. Each document has an "STE-based (advisory) language pass, 2026-12-02" section that lists every changed confirmed (C) statement as before → after. In total, 111 C statements changed: 00: 12, 01: 15, 02: 25, 03: 16, 04: 4, 06: 11, 07: 11, ARCHITECTURE: 12, ADR-0000: 5.

The items below are the readings where a writer was not certain. Please confirm or correct each one.

## Modal verbs

| Doc | Where | Before | After | Question |
|---|---|---|---|---|
| 03 | §4 audience (C) | "200–300 **may** read the portfolio" | kept "may" | Permission ("can read") or an estimate of the readers? |
| ARCH | §4.5, §5.2 | "may not change" / "may not edit" | "must not" | OK, or "cannot"? |
| ADR-0000 | must-have 10 | "legal **should** confirm" | "legal must confirm" | Obligation, or only a recommendation? |
| 04 | live-update delivery row | "Every change that **should** appear" | "must appear" | OK? |
| 02 | §3 intro (P) | "should identify" | "must identify" | OK? |
| 06 | AT-08 (C) | "an admin may hide it while retaining it" | "an administrator can hide it, and the comment stays retained" | OK? |
| 01 | ON-03 | "may overlap" / "must not be summed" | "can possibly overlap" / "Do not sum them" | OK? |

## Actors that the writers added (the source did not name one)

- **00:** "The service refuses a larger request" (export maximum). "When a user clears it" (board sort).
- **01:** CF-10 "the server checks". RT-03 "the client discards".
- **02:** "Users can group…" (RCF-02).
- **03 and 06:** "the server / the system must reject …" where the source had "must be rejected".
- **07:** DEC-15 "the team builds the administration screens". DEC-24 "a user clears the sort".

## Meanings to confirm

- **01, UX-01:** "The number of participants is to record" was rewritten as "The review records the number of participants". Does it mean "not decided yet"?
- **03, AC-25:** "A custom field value follows its record". It was kept as is. The intended meaning is "the same access rules as its record".
- **ARCH, POL-02:** "project-field authority". Does it mean the standard project fields (AC-10)?
- **ADR-0008, validation 9:** "Not needed if OI-10 removes Redis" now covers only the Redis part.

## Terms made consistent across the set

- "sign in / sign-out", not log in / logout. Okta labels and the `/auth/logout` route stay unchanged.
- "administrator", not admin. Code such as `pm admin bootstrap` stays unchanged.
- "Refer to …" for cross-references.
- "build-or-buy" in ADR-0000 prose. The file name is unchanged.

## Deliberate deviations (all documents)

- British spelling is kept.
- Requirement paragraphs over 6 sentences are kept, so that each ID keeps its whole scope.
- Quoted superseded text is not rewritten.
- The result is **STE-based (advisory)**, not STE-compliant.

## Small content items that the writers noticed (not changed, for later)

- 04 uses three names for the RTO ("four-business-hour", "four-supported-hour", "four-hour"). We recommend one name.
- 04 §5.1 "It exceeds the confirmed RPO" means "it gives a better RPO than required".
- 02 uses both "Viewers" and "Portfolio viewers", and both "show" and "display".
- ADR-0008 says periodic tasks run "exactly once per period", but item 4 allows a bounded catch-up delay.
- The check date for references [35]–[42] in 00 §7 is still "to record".
