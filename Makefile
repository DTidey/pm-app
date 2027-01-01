SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

.PHONY: sync lint test test-shard security precommit dev-certs spike-0008 spike-0008-v11 e2e-dev e2e-clean measure-live measure-at130 measure-fields changelog-check changelog-preview changelog-release

sync:
	uv sync --locked
	npm --prefix web ci

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run lint-imports --no-cache --no-logo
	npm --prefix web run typecheck
	npm --prefix web run lint

test:
	uv run pytest
	npm --prefix web test
	npm --prefix web run build
	npm --prefix web run check:no-eval

# One pytest shard of the CI `pytest` job (packet 169), for example SHARD=1 SHARDS=4. The script
# splits the test files by the timing table .github/scripts/shard_timings.json. The check for an
# empty list keeps a failed split from running the whole suite. `make test` stays unchanged.
test-shard:
	files=$$(uv run python .github/scripts/test_shards.py --shard "$(SHARD)" --of "$(SHARDS)") \
		&& [ -n "$$files" ] && uv run pytest --durations=25 $$files

security:
	uv run bandit -q -r .github/scripts api/src
	uv export --locked --all-groups --format requirements-txt --no-hashes --no-emit-project \
		| uv run pip-audit --no-deps --disable-pip -r /dev/stdin
	npm --prefix web audit --omit=dev --audit-level=high
	npm --prefix e2e audit --audit-level=high

precommit:
	uv run pre-commit run --all-files

# Development certificate for https://pm.localhost:8443 (packet 003). Run `mkcert -install` once
# first. The key gets mode 644 so that the proxy user (UID 101) can read the mounted file. The
# folder has mode 700 and git ignores it. Packet 007: the API in `api-dev` trusts the mkcert
# root certificate (never its key) for the Dex issuer. Packet 066 (DEC-51): with
# PM_DEV_PUBLIC_HOST=<host>, the certificate also names the public host, so the API trusts the
# public Dex issuer that it reaches through the Compose network alias. The recipe reads the
# value from the shell environment, never as Make text, and refuses other characters.
# Round 2: Make expands a command-line value such as `$(...)` as Make text before the recipe
# runs. The target-specific line below exports the raw text instead, so the check sees it.
# `override` is needed, because a command-line value otherwise wins over the line.
dev-certs: override export PM_DEV_PUBLIC_HOST := $(value PM_DEV_PUBLIC_HOST)
dev-certs:
	@command -v mkcert >/dev/null || { echo "mkcert is not installed. See README.md." >&2; exit 1; }
	@case "$${PM_DEV_PUBLIC_HOST:-}" in *[!a-z0-9.-]*) echo "PM_DEV_PUBLIC_HOST must be a host name, for example demo.example.org." >&2; exit 1;; esac
	@[ "$${#PM_DEV_PUBLIC_HOST}" -le 253 ] || { echo "PM_DEV_PUBLIC_HOST is longer than 253 characters." >&2; exit 1; }
	install -d -m 700 .dev-certs
	mkcert -cert-file .dev-certs/cert.pem -key-file .dev-certs/key.pem pm.localhost $${PM_DEV_PUBLIC_HOST:-}
	chmod 644 .dev-certs/key.pem
	install -m 644 "$$(mkcert -CAROOT)/rootCA.pem" .dev-certs/rootCA.pem

# ADR-0008 validation spike (packet 010). Not part of `make test` or CI: the tests in
# spikes/adr-0008/ run only here. Packet 104 moves Procrastinate to the runtime dependencies, so
# the `spike` dependency group is gone. Needs Docker. Environment variables in
# spikes/adr-0008/README.md set the repetition counts.
spike-0008:
	uv run pytest spikes/adr-0008/tests -p no:cacheprovider -s

# Point 11 of the spike (packet 014): the check before send of ARCHITECTURE.md 6.3, alone. Not
# part of `make test` or CI. Needs Docker. `make spike-0008` also runs it.
spike-0008-v11:
	uv run pytest spikes/adr-0008/tests/test_v11_check_before_send.py -p no:cacheprovider -s

# Browser smoke test (packet 015). Not part of `make test` or the `CI` workflow. The `E2E` workflow
# runs it on push to main and on manual start (packet 016). Needs Docker and network access
# for the first image build. It runs against a throwaway stack in its own Compose project
# (pm-app-e2e-<id>) with a throwaway PostgreSQL 17 test container, on a free port that is not
# 8443, and removes everything after the run. Refer to README.md, "Browser smoke test".
e2e-dev:
	uv run python e2e/run_e2e.py

# Removes the containers, networks, volumes and image tags of interrupted smoke test runs.
e2e-clean:
	uv run python e2e/run_e2e.py --clean

# Packet 033 measurements. Not part of `make test`, `make e2e-dev` or CI. Both need Docker.
# `measure-live`: the live workload test (R-038), the outbox lock wait (DEC-37.10) and the
# access-change wait (DEC-37.15) on a PostgreSQL 17.12 test container with FIX-02. Pass
# MEASURE_ARGS="--database-url <runtime URL>" for a prepared throwaway database instead. The
# recipes start with @, so make prints no command line and no URL with a password (round 3).
measure-live:
	@PYTHONPATH=api/src:api/tests uv run python -m measure live $(MEASURE_ARGS)

# `measure-at130`: AT-130 in two browsers on a throwaway e2e stack with FIX-02 (refer to
# docs/reviews/live-acceptance-measurement.md). Run `make e2e-clean` after an interrupted run.
measure-at130:
	@uv run python e2e/run_measure.py $(MEASURE_ARGS)

# Packet 112 measurement (spec 065 build row I3-20). Not part of `make test`, `make e2e-dev` or
# CI. Needs Docker. `measure-fields`: the Increment 3 board reads with custom field sorts and
# filters, the CF-10 job lock time and the grouped job event check, on a PostgreSQL 17.12 test
# container with FIX-02. MEASURE_ARGS="--database-url <runtime URL>" works as in measure-live.
measure-fields:
	@PYTHONPATH=api/src:api/tests uv run python -m measure fields $(MEASURE_ARGS)

# Changelog fragments (packet 067). Each packet writes docs/changelog/unreleased/<stem>.md.
# `make test` runs the check through tests/test_changelog_fragments.py. Run the release only on
# an explicit release request. VERSION reaches the recipe as raw exported text, as in dev-certs,
# so Make never expands a value such as `$(...)`. The script refuses all but MAJOR.MINOR.PATCH.
# `--` keeps a value such as `--help` from reaching argparse as an option.
changelog-check:
	uv run python .github/scripts/changelog_fragments.py check

changelog-preview:
	@uv run python .github/scripts/changelog_fragments.py preview

changelog-release: override export VERSION := $(value VERSION)
changelog-release:
	uv run python .github/scripts/changelog_fragments.py release -- "$$VERSION"
