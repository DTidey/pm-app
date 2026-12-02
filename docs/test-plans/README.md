# Test plans

This folder holds one test plan for each change packet. The rules are in `AGENTS.md`.

A test plan uses the same three-digit `<nnn>-<slug>` name as its spec and PR draft:
- Spec: `docs/specs/<nnn>-<slug>.md`
- Test plan: `docs/test-plans/<nnn>-<slug>.md`
- PR draft: `.ai/pr-description/<nnn>-<slug>.md`

Make a test plan from `.ai/templates/test_plan_template.md`. Every test plan:
- maps each acceptance criterion of the spec to tests
- maps tests to the acceptance tests (`AT-nn`) in `docs/requirements/06-delivery-and-acceptance.md`, where one exists
- lists the edge cases and at least three adversarial cases.

A test plan is not evidence that a test ran. Record the actual results in the PR draft.
