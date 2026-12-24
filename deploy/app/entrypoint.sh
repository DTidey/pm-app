#!/bin/sh
# Entry point of the application image (packet 003). One explicit command per process type
# (ARCHITECTURE.md 12.1). Packet 104 adds `worker`, the Procrastinate worker and the relay.
# Packet 007 adds the operator commands. They take arguments and run `python -m pm.operator`.
set -eu

fail() {
    echo "pm-entrypoint: $*" >&2
    exit 64
}

require_api_environment() {
    # OI-12: the API process must never hold the migration (owner) credentials.
    if [ -n "${PM_MIGRATION_DATABASE_URL+set}" ]; then
        fail "PM_MIGRATION_DATABASE_URL is set. The API must not receive the migration URL."
    fi
    # Uvicorn trusts X-Forwarded-* only from these addresses. No default, and never '*'.
    case "${PM_FORWARDED_ALLOW_IPS:-}" in
        "") fail "PM_FORWARDED_ALLOW_IPS is not set. Set it to the proxy address." ;;
        *"*"*) fail "PM_FORWARDED_ALLOW_IPS must name the proxy address, not '*'." ;;
    esac
}

require_worker_environment() {
    # OI-12: the worker runs as the runtime role, like the API.
    if [ -n "${PM_MIGRATION_DATABASE_URL+set}" ]; then
        fail "PM_MIGRATION_DATABASE_URL is set. The worker must not receive the migration URL."
    fi
}

serve() {
    exec uvicorn --factory pm.main:create_app --host 0.0.0.0 --port 8000 \
        --proxy-headers --forwarded-allow-ips "$PM_FORWARDED_ALLOW_IPS" --no-access-log \
        --ws-max-size 16384 "$@"
}

COMMANDS="api, api-dev, worker, migrate, admin-bootstrap, sessions-purge, notifications-purge, dev-seed, fixture-scale"

if [ "$#" -lt 1 ]; then
    fail "expected a command: $COMMANDS."
fi

case "$1" in
    admin-bootstrap | sessions-purge | notifications-purge | dev-seed | fixture-scale)
        # Operator commands: one-off steps with the migration role (OI-12). Python parses and
        # checks the arguments. No shell evaluates them.
        exec python -m pm.operator "$@"
        ;;
esac

if [ "$#" -ne 1 ]; then
    fail "expected exactly one command: api, api-dev, worker or migrate."
fi

case "$1" in
    api)
        require_api_environment
        serve --workers 1
        ;;
    api-dev)
        if [ "${PM_ENVIRONMENT:-}" != "development" ]; then
            fail "api-dev needs PM_ENVIRONMENT=development."
        fi
        require_api_environment
        serve --reload --reload-dir /app/api/src
        ;;
    worker)
        require_worker_environment
        exec python -m pm.worker
        ;;
    migrate)
        exec alembic -c /app/api/alembic.ini upgrade head
        ;;
    *)
        fail "unknown command '$1'. Commands: $COMMANDS."
        ;;
esac
