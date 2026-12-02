SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

.PHONY: sync lint test security precommit

sync:
	uv sync --locked

lint:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run pytest

security:
	uv run bandit -q -r .github/scripts
	uv export --locked --format requirements-txt --no-hashes --no-emit-project \
		| uv run pip-audit --no-deps --disable-pip -r /dev/stdin

precommit:
	uv run pre-commit run --all-files
