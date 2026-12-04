# Dependabot: keep Node on the 22 line

**Spec file:** `docs/specs/006-dependabot-node-line.md`  
**Spec slug:** dependabot-node-line  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-04

## Problem statement
- Problem: Dependabot PR #20 proposes the base image `node:25.9.0` for the `web-deps` stage of the `Dockerfile`. The current image is `node:22.23.5-trixie-slim`.
- Before that, Dependabot PR #9 proposed Node 26. A `@dependabot ignore` comment closed PR #9. That comment stops one version only, so PR #20 arrived for another major.
- The project stays on Node 22 (David's decision, 2026-12-04):
  - `engines.node` in `web/package.json` is `^22.22.2`.
  - `web/.nvmrc` is `22.23.5`.
  - The `Dockerfile` `web-deps` stage uses `node:22.23.5-trixie-slim`.
- Goal: Dependabot stops offering Node 23 and later images. Node 22 minor and patch updates still arrive.
- Affected area:
  - `.github/dependabot.yml` (the `docker` ecosystem)
  - `tests/test_repo_config.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-04.md`.
- Expected outcome:
  - The `docker` ecosystem ignores major updates of the `node` image.
  - Dependabot still offers 22.x minor, patch and digest updates.
  - A test fails if the rule changes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: keeps the pinned Node version line. Dependabot offers only updates within the selected line |
| Versions of the other components ("Maintainer and stack" row, DEC-11) | P | docs/requirements/07-decision-register.md | Keeps the frontend image on Node 22. The marker stays P. This packet does not change it |

No acceptance test in 06 applies. This packet changes no confirmed (C) requirement.

## Where Dependabot watches a Node version
- `docker` ecosystem, directory `/`: the `Dockerfile` `web-deps` stage uses the `node` image. This is the only place that gets the new rule.
- The repository has no other `Dockerfile`.
- `docker-compose` ecosystem, directory `/deploy/compose`: `compose.yaml` names the `pm-app` images, which the repository builds, and the `ghcr.io/dexidp/dex` image. It names no `node` image.
- `npm` ecosystem, directory `/web`:
  - `package.json` has no `node` or `@types/node` dependency.
  - `@types/node` occurs in `package-lock.json` only as an optional peer dependency of `vite` and `vitest`. npm does not install it.
  - Dependabot does not change `engines.node`.
- `github-actions` ecosystem: `actions/setup-node@v7` reads the Node version from `web/.nvmrc`. Dependabot updates the action version only, not the Node version. Dependabot does not update `.nvmrc` files.
- `uv` ecosystem: no Node dependency.

## Scope
In scope:
- The ignore rule for the `node` image in the `docker` ecosystem of `.github/dependabot.yml`.
- The test of the rule in `tests/test_repo_config.py`, with adversarial cases.
- `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Any Node, Python or image version change. The `Dockerfile` keeps `node:22.23.5-trixie-slim` and its digest.
- Ignore rules in the `npm`, `docker-compose`, `github-actions` and `uv` ecosystems. None of them watches a Node version.
- Closing PR #20. Hermes closes it after the merge.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`.

## Assumptions
- Dependabot reads the `node` image tag `22.23.5-trixie-slim` as version 22.23.5 with the suffix `-trixie-slim`. A move to 25.9.0 is then a semver major update. A move to 22.24.0 is a semver minor update.
- The `dependency-name` value `node` matches only the `node` image. The `python` and `nginxinc/nginx-unprivileged` images are other dependencies.

## Proposed behavior / API
### Public interface
- The application does not change.
- The `docker` ecosystem in `.github/dependabot.yml` has two ignore rules, in this order:
  - the `python` rule of packet 005, unchanged
  - `dependency-name: "node"` with `update-types: ["version-update:semver-major"]`.
- The `node` rule has no `versions` key. Every 22.x minor and patch update therefore still arrives.
- The `npm` ignore rule for TypeScript major updates (packet 003) does not change.
- No other ecosystem has an ignore rule.

### Inputs / outputs
- Inputs: none new.
- Outputs: Dependabot opens no PR for a Node 23 or later image.
- Error handling: none. A change to the rule fails `test_dependabot_config`.

## Acceptance criteria
- AC1: The `docker` ecosystem in `.github/dependabot.yml` ignores exactly the `version-update:semver-major` updates of the `node` image. The rule ignores no minor or patch updates and has no version range. The `python` rule of packet 005 does not change.
- AC2: The test fails if the `node` rule is removed or widened to minor, patch or all updates. It also fails if the rule gets a version range, is renamed, or moves to another ecosystem. The test also fails if another dependency gets an ignore rule.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. The packet adds no code path.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact:
  - Node 22 minor and patch updates still arrive. Node security releases for the 22 line come as minor or patch updates.
  - Digest updates of the same tag still arrive. These carry the Debian security fixes in the base image.
  - The rule blocks Node 23 and later only. A move to a newer Node line needs a new decision and a check that the target line is an LTS line.
  - That packet changes `engines.node`, `web/.nvmrc`, the `Dockerfile` and this rule together.
- Security notes for reviewers/testers:
  - Check that the rule has no `semver-minor` or `semver-patch` entry and no `versions` key.
  - Check that the rule names only the `node` image.

## Edge cases
- A Node 22.x minor or patch tag, for example `22.24.0-trixie-slim`, still arrives as a Dependabot PR.
- A new digest for `22.23.5-trixie-slim` still arrives.
- A Node 23, 24, 25 or 26 tag does not arrive. Odd lines such as 25 are never LTS lines.
- The `python` image keeps its packet 005 rule. The `nginxinc/nginx-unprivileged` image keeps all updates.
- The `npm`, `docker-compose`, `github-actions` and `uv` ecosystems have no Node rule.

## Test guidance
- AC1 -> `tests/test_repo_config.py::test_dependabot_config`
- AC2 -> `tests/test_repo_config.py::test_adversarial_dependabot_node_rule_drift_detected`

## Follow-ups
- After the merge, Hermes closes Dependabot PR #20.
- Node 22 reaches the end of its LTS support in April 2027. A move to the next LTS line needs a new decision. That packet removes or changes this rule.

## Decision log
- 2026-12-04 (David's decision): Node stays on 22. Dependabot must not offer Node major updates.
- 2026-12-04: the rule lives in `.github/dependabot.yml`, not in a `@dependabot ignore` comment. The comment on PR #9 stopped Node 26 only, and PR #20 then proposed Node 25.
- 2026-12-04: the rule ignores major updates only. Node 22 ships its security fixes as minor and patch releases, so these must arrive. The Python rule of packet 005 also ignores minor updates, because a Python minor version is a new language line.
- 2026-12-04: the rule uses update types, not a version range such as `>=23`. The TypeScript and Python rules use the same form.
- 2026-12-04: only the `docker` ecosystem gets a rule. No other ecosystem watches a Node version. Refer to "Where Dependabot watches a Node version".
