# AGENTS.md

## Purpose
This repository uses a spec-first workflow. The spec in `docs/specs/<nnn>-<slug>.md` is the source of truth for behavior changes.

## Workflow Order
1. Spec Writer: create or update a spec from `.ai/templates/spec_template.md`.
2. Orchestrator: break the spec into tasks and a small commit plan.
3. Implementer: ship minimal code changes strictly against acceptance criteria.
4. Tester: add or update tests mapped to acceptance criteria and maintain `docs/test-plans/<nnn>-<slug>.md`.
5. Reviewer: validate spec alignment, correctness, and maintainability.
6. Orchestrator: approve merge only when CI is green and behavior matches the spec.

## Non-Negotiable Rules
- No implementation before spec.
- No behavior beyond spec without first updating the spec.
- Every new spec, test-plan, and PR-draft packet uses the same three-digit prefix, such as `003-my-change.md`.
- Assign the next available prefix and never renumber old packets after they land.
- Label acceptance criteria `AC1`, `AC2`, `AC3`, ...
- Acceptance criteria must be testable and mapped to tests.
- Surface ambiguities explicitly. Do not guess silently.
- Do not create a release unless explicitly requested.

## Required Commands
- `<lint command>`
- `<test command>`

## PR Requirements
- If code changes are present, include or update a spec in `docs/specs/*.md`.
- PR body must link the spec path `docs/specs/<nnn>-<slug>.md`.
- The linked spec must be the spec updated in the PR.
- PR body must check every acceptance criterion defined in the linked spec.
- If code changes are present, include or update a PR draft in `.ai/pr-description/<nnn>-<slug>.md`.
- The PR draft must link the same spec path.
- The PR draft must check every acceptance criterion defined in the linked spec.
- If code changes are present, include or update `docs/test-plans/<nnn>-<slug>.md`.
- Keep PRs small and reviewable.

## Role Handoff Format
When blocked or unclear, use:
- `Blocked on: <question>`
- `Affected AC: <AC id(s) or "missing">`
- `Proposed default: <optional>`

Reviewer blockers must include:
- `File: <path:line>`
- `AC: <AC id or "N/A">`
- `Why this blocks merge: <one sentence>`

## Definition of Done
- All acceptance criteria satisfied.
- Tests added or updated for new behavior.
- Required validation commands pass.
- CI is green.
- Shipped behavior matches the current spec.

## Release Notes
- Record the outcome of each change in the release notes of the repository, as its `AGENTS.md` states. Record it once, and edit it in place in later rounds.
- Record the reasoning of each change in the packet log that the repository names.
