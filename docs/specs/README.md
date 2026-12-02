# Specs

This folder holds one spec for each change packet. The rules are in `AGENTS.md`.

Each packet has three files with the same three-digit `<nnn>-<slug>` name:
- Spec: `docs/specs/<nnn>-<slug>.md`
- Test plan: `docs/test-plans/<nnn>-<slug>.md`
- PR draft: `.ai/pr-description/<nnn>-<slug>.md`

Make a spec from `.ai/templates/spec_template.md`. Every spec has:
- a "Requirements covered" section with the requirement IDs and their C/P/O status
- the scope and the non-goals
- acceptance criteria `AC1`, `AC2` ... (local to the packet, not the `AC-nn` IDs in 03-access-control)
- the security considerations
- the edge cases and the error handling
- test guidance that maps each AC to tests.

A spec implements part of the requirement set in `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. A spec must not contradict these documents.
