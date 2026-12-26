# Packet 134: DEC-59, approver confirmations

## 2026-12-26: numbering, sources and placement

- DEC-59 is the next free number. No "DEC-59" text exists in the requirement documents on `origin/main`. Section 5.38 follows section 5.37 (DEC-58).
- DEC-59.1: 04, section 6.2, names desktop Edge, Chrome, Firefox and Safari, Firefox ESR and mobile Safari and Chrome. DEC-57.2 states that Edge and Chrome use the Chromium engine. The confirmed list matches the other browsers. The browser list goes into the "Deferred evidence" cell of the DEC-57 deferral, with a "Superseded by DEC-59.1" note. The DEC-57.2 row keeps the words of the answer. The impact cell keeps "Firefox and Safari", because the confirmation keeps the impact as recorded.
- DEC-59.2: section 12 of the acceptance record lists five deferrals, and section 12.3 counts them as the Deferred cases. The register also holds deferrals of other evidence: DEC-50.17 (outbox lock wait on the central instance) and the DEC-37.13 deferrals before Increment 6. The confirmation does not name them. DEC-59.2 keeps the words of the confirmation and does not change them. The PR draft lists this point for the approver.
- DEC-59.3: `test_bk02_last_of_hundred_hidden` sends the preview with the hidden task and with a missing task ID. Both get the same `422` answer. So the code on main agrees. The new AT-141 bullet goes directly after the DEC-58.1 bullet. No existing bullet changes.
- DEC-59.4: the C note goes directly after the P sentence in 01, section 6.3. It replaces no text, so it needs no "Superseded" note. Section 14.8 gets a row, as DEC-56.4 did for ON-02.
- Register section 5.37 gets "Answers on DEC-58 in DEC-59" after the DEC-58 table, as DEC-58 added notes to section 5.35.
- 06, section 2.1: a C note after the DEC-57.5 note. The DEC-57.5 note keeps its words.
- Test plan: this packet changes two doc tests and adds a log file. `validate_pr.py` counts them as code and asks for a test plan, so the packet has one, as packets 131 and 132 did.
- Tests: only the range strings of the two doc tests change, as the brief allows. Their comments still name packet 124.
