# Auto-approve release branches of the owner

**Spec file:** `docs/specs/145-release-auto-approve.md`  
**Spec slug:** release-auto-approve  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-29

## Problem statement
- The ruleset `protect-main` requires one approving review on every PR to `main`.
- The repository owner opens all PRs. GitHub does not let the author of a PR approve it.
- The workflow `Auto-approve maintenance PRs` (file `.github/workflows/auto-approve-own-prs.yml`) gives that approval. It approves only same-repo PRs by the owner from branches that start with `hermes/` or `codex/`.
- The first release PR, #210 (`chore(release): 0.3.0`), uses the head branch `release/0.3.0`. All its required checks pass, but it has no approval. So it cannot merge.
- On 2026-12-29, David decided that a release PR uses a `release/X.Y.Z` head branch, with no `hermes/` prefix.
- Goal: the workflow also approves a same-repo PR by the owner from a branch that starts with `release/`.
- Expected outcome: a release PR of the owner gets the approval when it opens. It then merges when the required checks pass and David merges it.

## Requirements covered
This is a workflow packet. It implements no product requirement ID of `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. It changes no product behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| None | Not applicable | Not applicable | Workflow packet: the auto-approve workflow accepts `release/` branches of the owner |

This packet changes no requirement, no ADR and no decision of the register. The decision of David on 2026-12-29 is a workflow decision about branch names. It is not a product decision.

## Scope
In scope:
- File `.github/workflows/auto-approve-own-prs.yml`: one more prefix term in the job `if:` condition, and the comment at the top of the file.
- File `AGENTS.md`:
  - "GitHub Enforcement": the auto-approve bullet names `release/`.
  - "Release Notes": one new bullet. A release PR uses the head branch `release/X.Y.Z`.
- Tests: `tests/test_pull_request_workflows.py`, `tests/test_workflow_docs.py` and the new file `tests/test_auto_approve_release.py`.
- The packet documents.

Out of scope / non-goals:
- The ruleset `protect-main`.
- Other workflows, for example `Auto-manage Dependabot PRs` and `CI`.
- The release script `.github/scripts/changelog_fragments.py` and `CHANGELOG.md`.
- Application code, requirements, ADRs and decisions.
- An approval for any other branch prefix.
- The old spec `001-adopt-spec-first-workflow.md`. It records the state of packet 001 and stays unchanged.

## Assumptions
- An approval by `github-actions[bot]` counts for the ruleset. The workflow already gives the approval for `hermes/` PRs, and these PRs merge.
- The release tooling opens the release PR as the owner, from a branch in this repository.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected: the job `auto-approve` of the workflow `Auto-approve maintenance PRs`.
- CLI entry points (if any): none.

### Inputs / outputs
- Input: a `pull_request` event to `main`.
- The job runs when both of these are true:
  - the PR author is the repository owner (`github.repository_owner`)
  - the head branch starts with `hermes/`, `codex/` or `release/`.
- Output: one approving review by `github-actions[bot]`. In all other cases, GitHub skips the job.
- Error handling: none is new. A fork PR gets a read-only token, so its approval step fails.

### Examples
```yaml
if: >-
  github.event.pull_request.user.login == github.repository_owner &&
  (startsWith(github.event.pull_request.head.ref, 'hermes/') ||
  startsWith(github.event.pull_request.head.ref, 'codex/') ||
  startsWith(github.event.pull_request.head.ref, 'release/'))
```

## Acceptance criteria
- AC1: The workflow `Auto-approve maintenance PRs` approves a PR by the repository owner from a head branch that starts with `release/`.
- AC2: The job condition keeps the owner check, joined with `&&`. It allows exactly the prefixes `hermes/`, `codex/` and `release/`, and no other prefix.
- AC3: The workflow keeps the `pull_request` trigger on `main`, the permission `pull-requests: write` and its single approval step. No workflow uses `pull_request_target`. The workflow does not check out PR code.
- AC4: In AGENTS.md, "GitHub Enforcement" lists `hermes/`, `codex/` and `release/` for auto-approve. "Release Notes" states that a release PR uses the head branch `release/X.Y.Z`.
- AC5: No other workflow, no ruleset, no release script, no `CHANGELOG.md` and no application code changes.

## Security considerations
- Auth/authz impact:
  - Who can trigger an approval: only a PR to `main` that the repository owner opens, from a head branch that starts with `hermes/`, `codex/` or `release/`.
  - Why a fork cannot: GitHub gives a `pull_request` run from a fork a read-only `GITHUB_TOKEN`. So `gh pr review --approve` fails, even when the fork owner names a branch `release/...`.
  - The workflow keeps the `pull_request` trigger. It does not use `pull_request_target`, which runs with a write token for fork PRs.
  - Why the owner check stays: without it, any collaborator with write access, or a bot, can open a `release/` PR and get an automatic approval. That approval replaces the one review that the ruleset requires.
  - The approval does not skip the required status checks. David merges. Agents never merge.
  - Release PRs now have the same trust level as `hermes/` PRs. The owner opens both.
- Input handling or injection risk: the head branch name goes only into the `if:` expression `startsWith()`. It does not go into a `run:` script. The `run:` step uses only `html_url`, as before.
- Secrets or credential handling: none is new. The step uses the run token `github.token`, as before.
- Data exposure or privacy impact: none.
- File system access impact: none. The workflow does not check out code.
- Network or external service impact: one more PR type gets the same `gh pr review` call.
- Dependency or supply-chain impact: none. No new action and no new package.
- Security notes for reviewers/testers: check that the condition keeps `&&` between the owner check and the prefix group.

## Edge cases
- A branch `release-0.3.0`, `releases/0.3.0` or `feature/release/0.3.0`: no approval. The match needs the exact prefix `release/` at the start.
- A `release/` PR by another user or a bot: no approval.
- A `release/` PR from a fork of the owner: the token is read-only, so the approval fails.

## Test guidance
- AC1 -> `tests/test_auto_approve_release.py::test_owner_branches_approved`
- AC2 -> `tests/test_auto_approve_release.py::test_condition_has_owner_check_and_three_prefixes`, the adversarial tests of that file, and `tests/test_pull_request_workflows.py::test_own_prs_workflow_permissions_condition_and_steps`
- AC3 -> `tests/test_pull_request_workflows.py` (trigger, permissions, steps, no checkout, no `pull_request_target`)
- AC4 -> `tests/test_workflow_docs.py::test_agents_github_enforcement` and a review of the AGENTS.md diff
- AC5 -> a review of the diff file list

## Decision log
- 2026-12-29: David decided that release PRs use a `release/X.Y.Z` head branch, with no `hermes/` prefix. This packet lets the auto-approve workflow approve these PRs.
