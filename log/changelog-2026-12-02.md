# Changelog 2026-12-02: packet 001, adopt the spec-first workflow

Packet: `docs/specs/001-adopt-spec-first-workflow.md`

## Source

The source is the root of David's aidev repository (branch `main`). The packet does not use `aidev/.ai/bootstrap/`, because that copy is out of date. The packet does not change aidev.

## Three-digit packet prefix

- pm-app has a long build ahead:
  - the increments in 06-delivery-and-acceptance
  - the foundation spike
  - the ADRs from ARCHITECTURE.md section 18.
- aidev reached packet 15 with docs only. pm-app can possibly pass 99 packets.
- A two-digit prefix that overflows needs a rename of old packets. AGENTS.md forbids renumbering. Three digits from the start avoid that problem.
- The validator accepts exactly three digits. A two-digit or a four-digit name fails. This keeps one sort order and one name form.
- The packet changes every `<nn>`, "two-digit" and `03-my-change.md` text to `<nnn>`, "three-digit" and `003-my-change.md`. The `AT-nn` and `DEC-nn` forms stay, because they are requirement IDs, not packet names.

## uv tooling

- ARCHITECTURE.md section 3.2 selects uv for packaging. aidev uses pip-tools and four requirements files. The packet uses uv now, so packet 002 does not need to move the tooling.
- `make sync` runs `uv sync --locked`. A stale `uv.lock` fails CI. There are no `venv` and `compile` targets, because uv creates `.venv/` and `uv lock` replaces `pip-compile`.
- `make security` exports the locked dependencies and pipes them to pip-audit. The Makefile sets `pipefail`, so a failed `uv export` fails the target. A check with `urllib3==1.26.0` confirmed that pip-audit exits with status 1 for a vulnerable pin.
- `requires-python = ">=3.13"`. ARCHITECTURE.md section 3.2 proposes Python 3.14 (P). The lower bound lets both versions work. The local checks ran on Python 3.13.18. The version choice stays with the architecture.
- The dev group adds `pyyaml` and `pre-commit` to the four tools in the packet brief. The workflow tests read YAML files. The `precommit` target runs pre-commit.
- CI uses `astral-sh/setup-uv@v10.4.1` and `actions/checkout@v7`. These were the current versions on 2026-12-02. setup-uv publishes only full version tags and no `v10` major tag, so CI uses the full tag. CI does not use `actions/setup-python`, because uv installs a Python that satisfies `requires-python`.

## CodeQL

- The brief asks for `python`, `javascript-typescript` and `actions`. The repository has no Python application or TypeScript source yet.
- The CodeQL documentation that was read does not say what happens for a language without source files. CodeQL analysis is known to fail when it finds no code for a language. The packet therefore runs only `actions` now, as the brief allows. A comment in `codeql.yml` says that packet 002 adds the other two languages.
- The matrix uses `build-mode: none` and has no autobuild step.
- The job name is `analyze (${{ matrix.language }})`. A bare `analyze` with this matrix makes GitHub report `analyze (actions, none)`. That name never matches the ruleset (Codex review of 64d1513).
- AGENTS.md lists all five required checks for the `protect-main` ruleset. It also says that `analyze (python)` and `analyze (javascript-typescript)` join the ruleset when packet 002 merges. Without that note, the ruleset blocks every merge.

## Workflows

- `pr-title-check.yml` is copied without change.
- `auto-approve-own-prs.yml` accepts the `hermes/` and `codex/` branch prefixes. woody uses the same two prefixes.
- `auto-manage-dependabot-prs.yml` allows `pyproject.toml`, `uv.lock` and workflow YAML files. The validator uses the same root-file set. Packet 002 adds the web dependency files.
- The two approval workflows keep `pull_request`, their `if:` guards, and no checkout of PR code.
- `ci.yml` lists the `pull_request` types `opened`, `edited`, `synchronize` and `reopened`. The default types omit `edited`. Without `edited`, a green result stays after someone unchecks an AC in the PR body (Codex review of 64d1513). The job does not check the draft state, so it needs no `ready_for_review`.

## Packet file names

- The validator checks the names of all changed files in `docs/specs/`, `docs/test-plans/` and `.ai/pr-description/`. Before the Codex review, it checked only the spec folder. A test plan or PR draft with a bad name passed.
- The check also runs for docs-only PRs. `README.md` and `.gitkeep` are exempt.
- The validator reads the changed paths with `git diff --name-only -z` and splits them on NUL. Line output quotes non-ASCII paths and loses trailing spaces. Before this fix, a valid packet plus `docs/test-plans/01-café.md` passed (Codex re-review of 047ea76).
- The validator reads the paths as bytes and decodes them with `os.fsdecode()`. Text mode turned a carriage return in a name into a newline. The changed name then did not exist on disk, and the check skipped it (Codex review of 28c8f79).
- The validator skips only the paths that git reports as deleted. Any other changed path that is not a file on disk fails. A name that the validator cannot check must not pass.
- The name pattern uses `[0-9]`, the slug class `[a-z0-9-]` and `fullmatch()`, with no case-insensitive flag. Before, `\d`, case folding and `$` let `٠٠١-x.md`, `001-caſe.md`, `001-Upper.md` and a trailing newline pass. aidev used the case-insensitive flag. The spec already required a lowercase slug, so pm-app drops the flag.
- The check skips files that the PR deletes. A PR that renames a badly named old file to a good name therefore passes.
- The aidev tests for the Dependabot filter and the workflow guards are adapted. The filter tests read the JavaScript from the workflow and run it on file lists. Mutation cases prove that the tests find an extra allowed path, `every` changed to `some`, and a removed extension check.

## Requirement links

- AGENTS.md has a new section "Product requirements and decisions". The requirement set, ARCHITECTURE.md and the ADRs are the product source of truth.
- The spec template has a "Requirements covered" table. The test plan template has an "Acceptance tests (06)" line.
- Packet acceptance criteria `AC1` ... are not the access-control IDs `AC-01` ... in 03-access-control. AGENTS.md says so, because the two forms are close.
- This packet implements part of DEV-01, DEV-03 and DEV-04, and supports AT-40. It changes no requirement document.

## Line endings

- `.gitattributes` now normalises text to LF, except for the requirement documents, the architecture, the ADRs, the reviews, the STE checklist and `history/`.
- `git add --renormalize .` changed no existing file. The CRLF documents keep CRLF.

## Documentation style

- The new text follows the STE-based rules in AGENTS.md.
- After the review of 64d1513, the STE checker found 31 errors in the copied aidev text and in this log. The fixes keep every fact and rule:
  - Semicolons became two sentences.
  - "should" became "must" for a rule, or the sentence changed.
  - Complex passives became the imperative.
- The aidev wording stays where the checker found no error.

## Left out

These aidev items are not copied:
- aidev packets: `docs/specs/00-15`, their test plans and PR drafts
- the aidev logs in `log/`
- the aidev-only tests: `test_bootstrap.py`, `test_claude_md.py`, `test_conventional_commits.py`, `test_security_workflow_docs.py`, `test_smoke.py`
- `.ai/skills/`, `.ai/bootstrap/`, `.vscode/` and `.codex`
- `requirements*.in` and `requirements*.txt` (uv replaces them).
