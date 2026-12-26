# Packet 129: DEC-56, rules for AT-140 to AT-145

## 2026-12-26: numbering, sources and wording

- DEC-56 is the next free number. No "DEC-56 is reserved" line exists in the register or in the other requirement documents. Section 5.35 follows section 5.34 (DEC-55).
- Each part gives the answer in the option words of spec 127, "Questions for David", as DEC-55 did with the acceptance record.
- The new rules are added bullets with "(added 2026-12-26, DEC-56.n)" marks. The test headings get a revision mark. No existing bullet changes, so section 5.15 needs no "Superseded" note.
- DEC-56.1: the bullet follows the NT-01 words "another person's ... workflow-state change. Omit the actor."
- DEC-56.2: no requirement lists the roles of a bulk action. BK-02 checks the "per-action permission" of each task. DEC-56.2 reads it as the permission of the single change. The register lists this under "Derived content in DEC-56".
- DEC-56.3: the AT-143 bullet does not use positions ("bullets 2 to 4"), because new bullets follow. It names the flag, the filter and the list.
- DEC-56.4: the whole eligibility sentence becomes C, because the six cases also rest on the suspended and the operational parts. The sentence speaks of "who can currently read the task". For an owner, DEC-56.4 applies the role part through the C queue words "role-ineligible". The code agrees: `inactive_owners.py` lists owners that are suspended or not a Contributor or an administrator. `needs_active_assignee()` in `policy/selectors.py` uses the same eligibility for assignees.
- DEC-56.4: TK-03.P keeps its "P: ON-02/ON-03 flag them." The brief does not ask for that change. The PR draft lists it for the approver.
- DEC-56.5: the test on main checks only the scroll call to the stored offset. Its stored count is one page, so AT-144 states no rule on the loaded counts for this case.
- The DEC-55.2 list of content that the sources do not state gets one added note. It keeps its text.
- 06 section 1 runs its DEC range to DEC-56, because this packet changes 06. 01 keeps its header range, as DEC-52 and DEC-53 did.
- Tests: the two doc tests pin the DEC-55 ranges. Only the range strings change, as the brief allows. Their comments still name packet 124.

## 2026-12-26: review round 2, source words in AT-141

- Finding: the AT-141 role bullet said that AC-08 lets a Contributor or an administrator "change its assignees or its responsible team". AC-08 says "edit it or change workflow state". It also names the AC-15 exception and the AC-19 and AC-17 rules. The bullet also left out the AC-17 rule on new operational assignees.
- Fix: the bullets quote the AC-08 sentence, the AC-08 sentence on AC-15, AC-19 and AC-17, and the two AC-17 sentences. No paraphrase stays.
- Finding: the viewer bullet said "every selected task is denied". `test_viewer_forbidden` refuses a viewer with `403` before it reads a task. Fix: the bullet states only the outcome, the refusal of the whole batch, with AC-02 ("No business-data writes") and the test.
- Generalising check: the check compared each added bullet in 06 and each DEC-56 part in 07 with its cited source. Two more cases changed:
  - AT-141: "No selected task changes." is not in the words of BK-02. It is removed. The bullet keeps the BK-02 sentence "One stale, denied or invalid item prevents the whole batch."
  - AT-143: the eligibility bullet said "Contributor or administrator". It now uses the ON-02 words "Contributor/administrator".
  - The C (DEC-56) note of section 5.15 now names AC-02, AC-08 and AC-17 as sources too. The DEC-56 record fields and the "Not changed" list name AC-15 and AC-19.
- Not changed, as the review judged: the AT-143 owner bullet, and the "Packet 124" comments in the two doc tests.
