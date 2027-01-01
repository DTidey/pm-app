# CLAUDE.md

This file gives guidance to Claude Code (claude.ai/code) when it works with this repository.

## Project rules

The rules for all agents in this repository are imported below, so they load in every session. They take precedence over general defaults, including attribution formatting. Never use emojis.

@AGENTS.md

## Commands

```bash
# One-time setup (uv creates .venv/ from uv.lock)
make sync       # uv sync --locked and npm ci in web/

# Daily workflow
make lint       # ruff check, ruff format --check, mypy, import-linter, tsc and ESLint
make test       # pytest, Vitest, the web build and the no-eval check of the bundle
make security   # Bandit, pip-audit, and npm audit in web/ and e2e/
make precommit  # run all pre-commit hooks against every file
```

Run a single test:
```bash
uv run pytest tests/test_validate_pr.py::test_spec_link_accepts_three_digit_prefix -q
```

Run one pytest shard of the CI `pytest` job (packet 169). `make test` still runs the whole suite.
```bash
make test-shard SHARD=1 SHARDS=4   # the test files of shard 1, with the 25 slowest tests
```

Run the web checks alone (`make lint` and `make test` also run them):
```bash
npm --prefix web test            # Vitest
npm --prefix web run typecheck   # tsc --noEmit
npm --prefix web run lint        # ESLint
npm --prefix web run build       # production bundle
```

Run the application (refer to README.md for the environment variables):
```bash
uv run python -m pm                              # API on 127.0.0.1:8000
uv run alembic -c api/alembic.ini upgrade head   # migrations, migration role
npm --prefix web run dev                         # web development server
```

Run the local stack in Docker Compose (refer to README.md, "Local stack"):
```bash
make dev-certs   # once: mkcert certificate for https://pm.localhost:8443
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev down
```

The `operator` service runs the one-off commands `admin-bootstrap`, `sessions-purge` and `dev-seed`. Refer to README.md, "Sign in as each synthetic role" and "Operator commands".

Check and assemble the changelog fragments (packet 067). `make test` also runs the check.
```bash
make changelog-check                    # check every fragment in docs/changelog/unreleased/
make changelog-preview                  # print the Unreleased section as a release writes it
make changelog-release VERSION=0.2.0    # only on an explicit release request
```

Run the browser smoke test (refer to README.md, "Browser smoke test"). It needs Docker. `make test` and the `CI` workflow do not run it.
```bash
make e2e-dev     # Playwright against a throwaway stack and database
make e2e-clean   # only after an interrupted run
```

Run the packet 033 live measurements (refer to README.md, "Live acceptance measurement"). They need Docker. `make test`, `make e2e-dev` and CI do not run them.
```bash
make measure-at130   # AT-130 in two browsers on a throwaway e2e stack with FIX-02
make measure-live    # live workload test, outbox lock wait and access-change wait
make measure-fields  # packet 112: field sorts and filters, CF-10 job lock time, EXISTS check
```

Run the ADR-0008 job queue spike (refer to README.md, "ADR-0008 validation spike"). It needs Docker. `make test` and CI do not run it.
```bash
make spike-0008       # all spike tests (packet 010)
make spike-0008-v11   # point 11 only, the check before send (packet 014)
```

## Architecture

### What the repository holds now

This repository holds the documents for an internal project and portfolio management service. It also holds the application skeleton from packet 002 and the container stack from packet 003. Later packets add features to them, two spikes and a browser smoke test.

- `docs/requirements/` (00-07): the requirement set. Start with `00-overview.md`. There is no `05` document.
- `docs/ARCHITECTURE.md` (document number 05) and `docs/adr/`: the architecture and the ADRs.
- `docs/reviews/`, `docs/STE-CHECKLIST.md` and `history/`: review records, spike results, gate evidence, wording points and the original sources.
- `docs/acceptance/`: the Increment 2 acceptance catalogue (packet 050). `docs/design/`: the design system mock-ups (packet 064).
- `.ai/`, `docs/specs/`, `docs/test-plans/`, `.github/` and `tests/`: the spec-first workflow and its checks (packet 001).
- `api/`: the backend (packet 002). The `pm` package is in `api/src/pm/`, the Alembic files in `api/alembic.ini` and `api/src/pm/db/migrations/`, the tests in `api/tests/`. Later packets add sign-in, sessions and the operator commands (007), the access model (008, 009) and the demo slice API (012).
  - Increment 2 packets add task detail, My tasks, search, the notification inbox and the live hub in `api/src/pm/live/`.
  - Increment 3 packets add the team board, comments, bulk actions and custom fields (packets 075-102). Migrations run to `0013`.
  - `docs/ARCHITECTURE.md` records the routes, actions and migrations of each packet. The worker of ADR-0008 is not built yet.
- `web/`: the frontend (packet 002). Packet 013 adds the demo slice screens: the project list, the project form and the board. Vitest tests them. Later packets add the screens of the features above and the design system of packet 064.
- `Dockerfile` and `deploy/`: the container images, the Compose stack (`prod`, `dev`, `migrate` and `operator` profiles), Nginx and Dex (packets 003 and 007).
- `e2e/`: the browser smoke test with Playwright (packet 015) and its runner image. The `E2E` workflow runs it (packet 016). Not part of the application.
- `spikes/adr-0008/`: the ADR-0008 job queue validation spike (packets 010 and 014). Not part of the application.
- `log/`: the reasoning for non-obvious decisions. From packet 067, one `<packet file stem>.md` file for each packet. The older `changelog-YYYY-MM-DD.md` files hold one day each and stay unchanged.
- `docs/changelog/unreleased/`: one changelog fragment for each packet or branch (packet 067). A release moves them into `CHANGELOG.md`.

These documents are the product source of truth. A packet must not contradict them. Refer to "Product requirements and decisions" in AGENTS.md.

### Stack (ARCHITECTURE.md sections 3 and 15)

- Backend: Python 3.14 (`.python-version` pins 3.14.11), uv, FastAPI, SQLAlchemy 2.1 async, psycopg 3, Alembic, pydantic-settings and Authlib, in `api/`. One root `pyproject.toml` and `uv.lock` hold the backend and the tooling.
- Frontend: React 19, TypeScript strict and Vite, with npm and `web/package-lock.json`, in `web/`. Node 22 (`web/.nvmrc`).
- Database: the central PostgreSQL 17 instance, with TLS (DEC-31.5). There is no database container. Tests use PostgreSQL 17 in testcontainers.
- Settings come from `PM_` environment variables only. The API reads `PM_DATABASE_URL` (runtime role). Alembic and the operator commands read `PM_MIGRATION_DATABASE_URL` (migration role, OI-12). The API never reads it.
- Spec 002 lists the first pinned versions. Later packets change some of them, for example packet 004 (SQLAlchemy 2.1). `pyproject.toml`, `web/package.json` and `e2e/package.json` hold the current pins.
- A move to a new version line needs a spec packet (DEC-11).

### Numbered packet system

Every change is a numbered packet with a shared three-digit prefix, for example `007`:

| Artifact | Path |
|---|---|
| Spec | `docs/specs/007-my-change.md` |
| Test plan | `docs/test-plans/007-my-change.md` |
| PR draft | `.ai/pr-description/007-my-change.md` |

Assign the next available prefix. Never renumber a packet. The three artifacts of a packet use the same `<nnn>-<slug>` file name. To find the current highest prefix, look in `docs/specs/`.

### Five-role workflow

The roles are in `.ai/roles/`. Run them in this order:

1. **Spec Writer** (`00_spec_writer.md`): writes `docs/specs/<nnn>-<slug>.md` from `.ai/templates/spec_template.md`. The spec lists the requirement IDs that it implements.
2. **Orchestrator** (`01_orchestrator.md`): breaks the spec into a task checklist and a commit plan.
3. **Implementer** (`02_implementer.md`): writes the minimum code for the acceptance criteria.
4. **Tester** (`03_tester.md`): writes `docs/test-plans/<nnn>-<slug>.md` and the pytest tests. The test plan maps tests to the `AT-nn` acceptance tests in 06.
5. **Reviewer** (`04_reviewer.md`): sorts findings into Blockers, Important and Suggestions.

### CI enforcement

The `CI` workflow has parallel jobs (packet 169):
- `checks`: the PR validator, `make lint` and `make security`.
- `pytest`: four shards. `.github/scripts/test_shards.py` splits the test files with the timing table `.github/scripts/shard_timings.json`.
- `web`: Vitest, the web build and the no-eval check.
- `test`: the required check. It fails unless every other job passed.

`.github/scripts/validate_pr.py` runs on every PR, in the `CI` workflow. For a PR that changes code, it checks that:
- the PR body links a spec that matches `docs/specs/\d{3}-[a-z0-9][a-z0-9-]*.md`
- the PR changes the linked spec, its test plan and its PR draft
- the PR body and the PR draft check every AC of the linked spec.

For every PR, it also checks two changelog rules (packet 083):
- the PR adds no line in the `## Unreleased` section of `CHANGELOG.md`
- an added changelog fragment without a packet number carries the name of the PR head branch.

A PR that changes only Markdown under `docs/`, `.ai/` or `.github/`, or `README.md` or `CHANGELOG.md`, needs no spec. A Dependabot PR that changes only `pyproject.toml`, `uv.lock`, `web/package.json`, `web/package-lock.json`, `Dockerfile`, `deploy/compose/compose.yaml`, `e2e/package.json`, `e2e/package-lock.json`, `e2e/Dockerfile` or workflow YAML files needs no spec. `CLAUDE.md` and `AGENTS.md` count as code, so a change to them needs a spec.

The other workflows are `PR Title Check`, `CodeQL`, `E2E`, `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs`. The workflow `E2E` (job `e2e`) runs the browser smoke test on push to `main` and on manual start. It does not run on pull requests. It is not a required status check. Refer to "GitHub Enforcement" in AGENTS.md for the required checks.

### Tooling

- uv manages Python and the dependencies. Edit `pyproject.toml`, then run `uv lock` and `make sync`. Commit `uv.lock`.
- Ruff: line length 100, rule sets `E F I B UP`. mypy runs in strict mode on `api/`. import-linter checks the module boundaries in `api/src/pm/` (packet 008).
- npm manages the frontend. Edit `web/package.json` with exact versions, then run `npm --prefix web install` and commit `web/package-lock.json`.
- `e2e/` has its own `package.json` and `package-lock.json`. Playwright is pinned exactly, on the 1.65 line (DEC-38).
- The pre-commit hooks run `ruff check --fix` and `ruff format` through `uv run`.
- `CHANGELOG.md` uses `MAJOR.MINOR.PATCH`. Do not edit it in a packet. Write the changelog entry in `docs/changelog/unreleased/<packet file stem>.md` (packet 067).
  - A branch without a packet number uses its branch name without `hermes/`, with `-` for each `/`.
  - Only `### Added`, `### Changed`, `### Deprecated`, `### Removed`, `### Fixed` and `### Security` headings, each with `- ` bullets. `docs/changelog/unreleased/README.md` states the format.
  - Record the outcome once and edit the fragment in place in later rounds. Never add a "review round N" bullet. The reasoning of each round goes in the packet log file.
  - Only an explicit release request runs `make changelog-release VERSION=x.y.z`.
- Record the reasoning for non-obvious decisions in `log/<packet file stem>.md`, one file for each packet. Start each entry with a dated heading. Do not edit the old `log/changelog-YYYY-MM-DD.md` files.
- Never use emojis.
