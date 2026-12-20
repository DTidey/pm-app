## Summary
- Describe the behavior change in 2-4 bullets.

## Spec
- Spec: `docs/specs/<nnn>-<slug>.md`
- Test plan: `docs/test-plans/<nnn>-<slug>.md`
- PR draft path: `.ai/pr-description/<nnn>-<slug>.md`

## Acceptance Criteria
- [ ] AC1: ...
- [ ] AC2: ...
- [ ] AC3: ...

## Security Review
- [ ] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - ...

## Validation
- [ ] `make lint`
- [ ] `make test`
- [ ] `make security`

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [ ] Write or update the fragment `docs/changelog/unreleased/<packet file stem>.md` if the change needs a note before the next explicit release. Record the outcome once. Never add a review round bullet. Do not edit `CHANGELOG.md`.

## Open Risks
- None.
