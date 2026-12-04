# Changelog 2026-12-04: packet 005, the Dependabot rule for the Python base image

Packet: `docs/specs/005-dependabot-python-line.md`

## Why a configuration rule

- Dependabot PR #10 proposes `python:3.15.2-slim-trixie`. David keeps Python on 3.14.
- A `@dependabot ignore this minor version` comment did not close PR #10. A comment also leaves no record in the repository.
- A rule in `.github/dependabot.yml` is reviewed, tested and visible. Hermes closes PR #10 after the merge.

## Update types, not a version range

- The rule ignores `version-update:semver-major` and `version-update:semver-minor` for the `python` image.
- A `versions` range, for example `>=3.15`, also works. But it names a version number, and the TypeScript rule of packet 003 uses update types. One form for both rules is easier to read.
- Patch updates and digest updates of `3.14.10-slim-trixie` still arrive. They carry the CPython and Debian security fixes.
- The `node` and `nginxinc/nginx-unprivileged` images keep all updates. The rule names only `python`.

## Tests

- The ignore assertions moved into `_assert_dependabot_ignores`. The assertions did not change, except one detail: the helper reads the `ignore` key with `get`.
- Without `get`, a removed rule raised `KeyError`. The test then failed for the wrong reason. Now every adversarial case fails with an assertion.
- The adversarial test changes an in-memory copy of the configuration. It covers a removed rule, a narrowed or widened rule, a version range, another image, and an ignore rule on each other ecosystem.
- A manual run with the rule deleted from `.github/dependabot.yml` failed `test_dependabot_config`. We then restored the file.

## Assumption

- Dependabot reads `3.14.10-slim-trixie` as version 3.14.10 with a suffix. A move to 3.15 is then a minor update. The tests cannot show this. If a 3.15 PR still arrives, a `versions` rule is the second option.

# Packet 006: the Dependabot rule for the Node base image

Packet: `docs/specs/006-dependabot-node-line.md`

## Why a configuration rule

- Dependabot PR #9 proposed Node 26. A `@dependabot ignore` comment closed it. The comment stops one version only.
- Dependabot PR #20 then proposed `node` 25.9.0 for the `Dockerfile` `web-deps` stage. David keeps Node on 22.
- A rule in `.github/dependabot.yml` stops every major update. It is reviewed, tested and visible. Hermes closes PR #20 after the merge.

## Major updates only

- The Python rule of packet 005 ignores minor and major updates. A Python minor version is a new language line.
- Node uses semver. A Node major version is a new line, and Node 22 ships its security releases as minor and patch versions.
- The `node` rule therefore ignores `version-update:semver-major` only. Minor, patch and digest updates still arrive.
- The rule uses update types, not a `versions` range. The TypeScript and Python rules use the same form.

## Where Dependabot watches a Node version

- `docker` ecosystem: the `node` image in the `Dockerfile`. This is the only rule.
- `docker-compose` ecosystem: `compose.yaml` names no `node` image.
- `npm` ecosystem: `package.json` has no `node` or `@types/node` dependency. `@types/node` is only an optional peer dependency of `vite` and `vitest` in the lock file. Dependabot does not change `engines.node`.
- `github-actions` ecosystem: `actions/setup-node` reads `web/.nvmrc`. Dependabot does not update `.nvmrc` files.

## Tests

- `_assert_dependabot_ignores` checks the `node` rule after the `python` rule.
- The new adversarial test finds the `node` rule by name, not by position. A case that removes or moves the rule then still changes the correct rule.
- The `moved-to-npm` case is important. The npm registry has a package called `node`, so a rule there looks correct but does not stop the image updates.
- A manual run with the `node` rule deleted from `.github/dependabot.yml` failed `test_dependabot_config`. We then restored the file.
