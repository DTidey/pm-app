# Packet 050, review round 3 (Codex review of de511dd)

## Why a test that asserts something else is a gap
- 06, 03 and 07 decide each expected outcome. A case that follows a test hides a gap. So AT-106.7 keeps the rejection of 03 AT-106, and `test_at106_grant_removal` contradicts it.
- A test that proves only a part stays in the evidence cell as "Gap. Partial:". The acceptance run then sees what exists and what is missing.

## Why four parallel reviews
- Rounds 1 to 3 found the same two classes: evidence that does not match, and parent parts with no case. One systematic pass over all 45 parents closes both classes.
- Each review read the tests of one parent group and walked each C sentence of 06 and 03. The catalogue check then verified every cited name at `dfc61a1`.

## Why the gap count rose to 65
- 38 cited tests did not fully prove their case. 22 of these cases became gaps. Many new parts have no test on main. The catalogue now shows these as gaps, not as evidence.

## Why the checker compares the derived tables
- A deleted coverage row or a wrong packet count passed the round 2 check. The check now compares the coverage, packet and evidence tables with the case rows.

# Packet 050, review round 4 (final, Codex review of a954475)

## Why the purge before render has its own cases
- AC-29 asks the client to clear cached pages and stored query data before it renders. A frame check cannot see data that stays stored but unshown.
- The sign-out test shows that tab two keeps its session storage until its focus. So the sign-out purge cases are gaps with contradicting evidence.

## Why AT-111.8 stays a case
- 03 AT-111 (P) asks for an audit of the downgrade. DEC-41.2 refuses the downgrade. Only a decision can remove the part, so the case waits for Q5.

## Why new findings become open items
- David made round 4 the final round (PM-110 B). The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.
