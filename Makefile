SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

.PHONY: sync lint test security precommit

sync:
	uv sync --locked
	npm --prefix web ci

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	npm --prefix web run typecheck
	npm --prefix web run lint

test:
	uv run pytest
	npm --prefix web test
	npm --prefix web run build
	npm --prefix web run check:no-eval

security:
	uv run bandit -q -r .github/scripts api/src
	uv export --locked --format requirements-txt --no-hashes --no-emit-project \
		| uv run pip-audit --no-deps --disable-pip -r /dev/stdin
	npm --prefix web audit --omit=dev --audit-level=high

precommit:
	uv run pre-commit run --all-files
