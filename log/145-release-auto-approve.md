# Packet 145: auto-approve release branches of the owner

## 2026-12-29: why a new prefix and not a hermes/ release branch

- David decided that release PRs use `release/X.Y.Z`, with no `hermes/` prefix. The first release PR, #210, is blocked only by the missing approval.
- The smallest change is one more `startsWith()` term in the existing prefix group. The owner check, the trigger and the permission stay.

## 2026-12-29: the owner check and forks

- The owner check stays. Without it, any collaborator with write access can push a `release/` branch and get an automatic approval.
- A fork PR runs with a read-only token under `pull_request`. So a fork branch named `release/...` cannot get an approval, even from a fork of the owner.
- The branch name only reaches `startsWith()` in the `if:` expression. It never reaches a `run:` script, so it gives no script injection.

## 2026-12-29: the tests

- The old test pinned the full condition string. It still does, with the new term.
- The new test file reads the prefix group into a list. It refuses any other shape, so `||` before the group or a lost owner check fails.
- The prefix parser accepts an empty prefix `''`. So an empty prefix shows as a wrong prefix list, not as a parse error.
- The old spec 001 names only `hermes/` and `codex/`. It records the state of packet 001, so it stays unchanged.
