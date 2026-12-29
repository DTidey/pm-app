# AGENTS.md

## Purpose
This repository uses a spec-first, multi-agent workflow. The spec in `docs/specs/<nnn>-<slug>.md` is the source of truth.

The spec is the source of truth for one change. The product source of truth is the requirement set. Refer to "Product requirements and decisions".

## Workflow Order
1. Spec Writer: create or update a spec from `.ai/templates/spec_template.md`.
2. Orchestrator: break spec into tasks and a small commit plan.
3. Implementer: ship minimal code changes strictly against acceptance criteria.
4. Tester: add/update tests mapped to acceptance criteria. Add at least 3 adversarial cases beyond the spec edge cases.
5. Reviewer: validate spec alignment, correctness, maintainability, and security.
6. Orchestrator: approve merge only when CI is green and behavior matches spec.

## Product requirements and decisions
- The product source of truth is:
  - the requirement set in `docs/requirements/` (00-07)
  - `docs/ARCHITECTURE.md`
  - the ADRs in `docs/adr/`.
- A packet spec implements part of these documents. It must not contradict them.
- Every packet spec lists the requirement IDs that it implements, with their C/P/O status, in a "Requirements covered" section. Examples of IDs are WM-03, AC-12 and RT-02.
- Every test plan maps its tests to the acceptance tests (`AT-nn`) in `docs/requirements/06-delivery-and-acceptance.md`, where one exists.
- A packet must never change a confirmed (C) requirement. If the work conflicts with a C requirement or with an ADR, stop with `Blocked on:`. The change goes through the decision register (07) first.
- Packet acceptance criteria `AC1`, `AC2` ... are local to the packet. They are not the access-control requirement IDs `AC-01` ... in `docs/requirements/03-access-control.md`.
- Where decisions go:
  - Product decisions: `docs/requirements/07-decision-register.md`. The requester records them.
  - Architecture decisions: ADRs in `docs/adr/`.
  - Implementation reasoning: one log file for each packet, `log/<packet file stem>.md` (packet 067). The old daily files `log/changelog-YYYY-MM-DD.md` stay unchanged.
- The requirement documents use their own house rules. Follow them when a packet must edit these documents:
  - Keep every requirement ID and its C/P/O marker.
  - Keep superseded confirmed text in a "Superseded by DEC-nn" note.
  - Add a revision mark, for example "(revised YYYY-MM-DD, DEC-nn)".
  - Write "To record" for an approver that is not known yet.
  - Use British spelling.
  - Keep CRLF line endings. `.gitattributes` keeps these files unchanged.

## Non-Negotiable Rules
- No implementation before spec.
- No behavior beyond spec without first updating the spec.
- Every new spec/test-plan/PR-draft change packet must use the same three-digit prefix, such as `003-my-change.md`.
- Assign the next available prefix and never renumber old packets after they land.
- Release versions use `MAJOR.MINOR.PATCH` formatting in `CHANGELOG.md`.
- Do not create a new release unless the user explicitly asks for one.
- Label acceptance criteria `AC1`, `AC2`, `AC3`, ...
- Acceptance criteria must be testable and mapped to tests.
- Understand first: restate the problem, goal, affected area, and expected outcome before writing code or a spec. Do not assume silently.
- Surface uncertainty with options: if requirements are unclear, ask. Present two or three reasonable approaches and recommend the simplest sustainable one. If the request is risky, say so.
- Surface ambiguities explicitly. Do not guess silently.
- Fix root causes: never hide errors, silence failures, add fake success paths, or patch symptoms. Find why the problem happens and fix that.
- For domain-specific code, do not guess. Verify business/domain context from current code, data, and behavior, then make the smallest accurate fix.
- Keep changes surgical: touch only what the task requires, match existing style, and do not refactor, rename, reformat, or clean unrelated code.
- Test before trusting: for bugs, reproduce with a failing test first. For features, define expected behavior with tests. Follow: test fails -> minimal fix -> test passes.
- Verify before claiming done: run relevant tests, lint, type checks, build, and integration checks. Report exactly what you verified. Do not claim success without evidence.
- Code-changing specs must document security considerations or explicitly state no meaningful security impact.
- Protect the system: consider side effects on data, APIs, permissions, migrations, caching, concurrency, security, and backward compatibility.
- Never hardcode secrets. Confirm with the user before running any destructive deletion command.
- Never use emojis.
- Use current documentation for external libraries and APIs. Do not guess syntax or behavior.
- Record the reasoning behind non-obvious decisions in `log/<packet file stem>.md`. Refer to "Release Notes".

## Coding Standards
- One file = one purpose. One function = one job.
- Functions <= 50 lines, nesting <= 4 levels. Split by feature/domain, not by type, when a file mixes concerns or grows unwieldy. Cohesion beats line count.
- Read the relevant code before proposing or making changes. Break work into verifiable steps. Each step includes its own check.
- Search for existing utilities and patterns before writing new code.
- Write the minimum code that correctly solves the problem. Avoid speculative features, generic or unnecessary abstractions, and unnecessary configurability.

## Style & Communication
- Lead with the decision or answer. State the reason briefly after, in one short clause.
- Keep prose tight: prefer keywords over sentences, and cut anything obvious from context.
- Use terms a junior engineer can follow. Explain a jargon term the first time it appears.
- The *what* belongs in code. The *why* belongs in responses, commit messages, or comments.
- Comments: write only when the reasoning is not obvious from the code. One line is usually enough.
- Delegate independent work to fresh-context subagents. Batch parallel reads in one turn.
- Between unrelated tasks, clear context. Accumulated failed attempts poison the next attempt.

## Documentation style
Every Markdown document, spec, test plan and PR draft uses STE-based English. Code comments and commit messages are excluded. The rules:
- Write sentences of 25 words or fewer.
- Write one topic in each sentence. Split a long sentence into a vertical list.
- Do not use semicolons, contractions or Latin abbreviations. Write "for example" and "that is" in full. Write the full list, not an abbreviation for "and so on".
- Use the active voice when the actor is known. Use simple tenses.
- Do not use "should", "may", "might", "would" or "could" for possibility. Use "must", "can", "possibly" or "we recommend".
- Use one name for one thing.

## Required Commands
- `make lint`
- `make test`
- `make security`

## Commit and PR Title Convention
- Every commit message and every PR title follows Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/): `<type>(<optional scope>): <subject>`.
- Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
- Subject: imperative mood, starts with a lowercase letter, no trailing period. The whole header is 72 characters or fewer.
- Breaking changes: add `!` after the type or scope, and add a `BREAKING CHANGE:` footer.
- Optional body: after one blank line, explain what changed and why.
- Squash merges use the PR title as the commit subject on `main`, so the PR title must follow the same format.
- Dependabot PRs are exempt from the title check. Their titles start with "Bump" (upper case).

## PR Requirements
- PR title follows the Commit and PR Title Convention (checked by `PR Title Check`).
- If code changes are present, include/update a spec in `docs/specs/*.md`.
- PR body must link the spec path (`docs/specs/<nnn>-<slug>.md`).
- The linked spec must be the spec updated in the PR.
- PR body must check every acceptance criterion defined in the linked spec.
- For code changes, the spec and PR materials must document the security review disposition.
- If code changes are present, include/update a PR draft in `.ai/pr-description/<nnn>-<slug>.md`.
- The PR draft must link the spec path (`docs/specs/<nnn>-<slug>.md`).
- The PR draft must check every acceptance criterion defined in the linked spec.
- The PR draft must summarize the behavior change, validation run, and any open risks.
- If code changes are present, include/update `docs/test-plans/<nnn>-<slug>.md`.
- Keep PRs small and reviewable.
- Exception: Dependabot PRs that only touch dependency files skip spec validation.

## GitHub Enforcement
- The repository is public.
- The repository ruleset `protect-main` protects `main`. It is set up after packet 001 merges.
- The ruleset requires a pull request with one approval before merge.
- The ruleset requires these exact status checks before merge:
  - `test` (workflow `CI`)
  - `analyze (python)` (workflow `CodeQL`)
  - `analyze (javascript-typescript)` (workflow `CodeQL`)
  - `analyze (actions)` (workflow `CodeQL`)
  - `Validate PR title` (workflow `PR Title Check`)
- Packet 002 adds Python and TypeScript source. CodeQL therefore reports `analyze (python)` and `analyze (javascript-typescript)` as well as `analyze (actions)`. Add these two checks to the ruleset after packet 002 merges.
- The workflow `E2E` (job `e2e`) runs the browser smoke test on push to `main` and on manual start. It does not run on pull requests. It is not a required status check.
- Dismiss stale approvals when new commits are pushed.
- The ruleset blocks force pushes and deletion of `main`.
- David merges. Agents never merge.
- Keep `.github/CODEOWNERS` current so review ownership is explicit.
- The CodeQL job name is `analyze (${{ matrix.language }})`, so GitHub reports the CodeQL checks with exactly the names above.
- Keep Dependabot enabled for `uv`, GitHub Actions, `npm` (`/web`), `docker` (`/`), `docker-compose` (`/deploy/compose`), `npm` (`/e2e`) and `docker` (`/e2e`) updates.
- The workflows `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs` use `pull_request`, not `pull_request_target`. They never check out PR code. Their `if:` guards limit them:
  - Auto-approve: PRs by the repository owner from branches that start with `hermes/`, `codex/` or `release/`.
  - Dependabot: PRs by `dependabot[bot]` from `dependabot/` branches that change only `pyproject.toml`, `uv.lock`, `web/package.json`, `web/package-lock.json`, `Dockerfile`, `deploy/compose/compose.yaml`, `e2e/package.json`, `e2e/package-lock.json`, `e2e/Dockerfile` or workflow YAML files.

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
- Tests added/updated for new behavior.
- Security considerations reviewed for code-changing work.
- `make security` passes for code-changing work.
- `make lint` and `make test` pass.
- CI is green.
- Shipped behavior matches the current spec.

## Release Notes
- `CHANGELOG.md` tracks intentional release history separately from numbered spec packets.
- A packet does not edit `CHANGELOG.md`. It writes its changelog entry in its own fragment, `docs/changelog/unreleased/<packet file stem>.md` (packet 067).
  - Example: `docs/changelog/unreleased/067-changelog-fragments.md`.
  - A branch without a packet number uses its branch name without `hermes/`, with `-` for each `/`.
  - A fragment holds only the headings `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security`, each with `- ` bullets.
  - `docs/changelog/unreleased/README.md` states the format. `make changelog-check` checks every fragment, and CI runs the same check.
- The changelog records the outcome of a packet, not its history:
  - Write the fragment once. In later review rounds, edit it in place.
  - Never add a "review round N" bullet to a fragment.
  - Write the reasoning of each round in the packet log file. The PR draft keeps its review section.
- A packet writes its implementation reasoning in one log file, `log/<packet file stem>.md`.
  - Start each entry with a dated heading, for example `## 2026-12-20: <topic>`.
  - Do not rename, move or edit the old daily files `log/changelog-YYYY-MM-DD.md`.
- New entries go only in fragments. The existing `## Unreleased` content of `CHANGELOG.md` is from before packet 067, and nobody adds to it.
- A release PR uses the head branch `release/X.Y.Z`. It has no `hermes/` prefix.
- Only an explicit release request runs `make changelog-release VERSION=x.y.z`. It moves the existing `## Unreleased` content and all fragments into the version section. Then it deletes the fragments that it used.
