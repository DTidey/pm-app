"""The database root certificate in Compose -- packet 011-compose-db-ca (AC4, AC5).

A PostgreSQL 17 test container serves TLS with a certificate from a throwaway private CA. The
real `docker compose run --rm migrate` connects with `sslmode=verify-full` and the CA file that
PM_DATABASE_CA_FILE names. No test connects to a shared database.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from container_support import (
    COMPOSE_FILE,
    compose_environment,
    postgres_test_image,
    remove_container,
    remove_image_tag,
    remove_network,
    run,
    unique_name,
    wait_until,
)

DATABASE_HOST = "database.p011.test"  # a network alias, and the name in the server certificate
PASSWORD = "not-a-real-password-p011"  # throwaway test container only
COMPOSE_TIMEOUT = 300


def _openssl(*args: str) -> None:
    run(["openssl", *args])


def _make_ca(folder: Path, name: str) -> tuple[Path, Path]:
    key, cert = folder / f"{name}.key", folder / f"{name}.crt"
    _openssl(
        *("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-noenc"),
        *("-days", "1", "-subj", f"/CN=pm-p011-test-{name}"),
        *("-addext", "basicConstraints=critical,CA:TRUE"),
        *("-addext", "keyUsage=critical,keyCertSign,cRLSign"),
        *("-keyout", str(key), "-out", str(cert)),
    )
    cert.chmod(0o644)
    return key, cert


def _make_server_cert(folder: Path, ca_key: Path, ca_cert: Path) -> None:
    """server.crt for DATABASE_HOST, signed by the CA. Root in the container copies the key."""
    _openssl(
        *("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-noenc"),
        *("-days", "1", "-subj", f"/CN={DATABASE_HOST}"),
        *("-CA", str(ca_cert), "-CAkey", str(ca_key)),
        *("-addext", f"subjectAltName=DNS:{DATABASE_HOST}"),
        *("-keyout", str(folder / "server.key"), "-out", str(folder / "server.crt")),
    )
    (folder / "server.key").chmod(0o644)
    (folder / "server.crt").chmod(0o644)


@dataclass
class Stack:
    project: str
    image_tag: str
    folder: Path
    ca_file: Path
    other_ca_file: Path
    postgres: str
    network_prefix: str = ""


# PostgreSQL refuses a key that the server user does not own, so root copies the mounted files
# first. Then the image entry point starts the server with TLS.
POSTGRES_START = (
    "install -o postgres -g postgres -m 600 /certs/server.key /tmp/server.key"
    " && install -o postgres -g postgres -m 644 /certs/server.crt /tmp/server.crt"
    " && exec docker-entrypoint.sh postgres -c ssl=on"
    " -c ssl_cert_file=/tmp/server.crt -c ssl_key_file=/tmp/server.key"
)


def _url() -> str:
    return f"postgresql+psycopg://postgres:{PASSWORD}@{DATABASE_HOST}:5432/postgres"


def _env_file(stack: Stack, ca_file: Path | str, sslrootcert: Path | str) -> Path:
    url = f"{_url()}?sslmode=verify-full&sslrootcert={sslrootcert}"
    path = stack.folder / f"dev-{unique_name('env')}.env"
    values = {
        "PM_DATABASE_URL": url,
        "PM_MIGRATION_DATABASE_URL": url,
        "PM_DATABASE_CA_FILE": str(ca_file),
        "PM_IMAGE_TAG": stack.image_tag,
        "PM_COMPOSE_NETWORK_PREFIX": stack.network_prefix,
    }
    path.write_text("".join(f"{k}={v}\n" for k, v in values.items()), "utf-8")
    return path


def _compose(stack: Stack, env_file: Path, *args: str):
    command = ["docker", "compose", "-p", stack.project, "-f", str(COMPOSE_FILE)]
    command += ["--env-file", str(env_file), "--profile", "migrate", *args]
    return run(command, check=False, env=compose_environment(), timeout=COMPOSE_TIMEOUT)


def _create_compose_network(stack: Stack) -> None:
    """`compose create` makes the project network. A random /24 avoids other networks."""
    for attempt in range(20):
        stack.network_prefix = f"172.28.{(os.getpid() + attempt * 41) % 250 + 2}"
        env_file = _env_file(stack, stack.ca_file, stack.ca_file)
        created = _compose(stack, env_file, "create", "--pull", "never", "migrate")
        if created.returncode == 0:
            return
        if "overlap" not in created.stderr and "Pool" not in created.stderr:
            pytest.fail(created.stderr)
    pytest.fail("no free /24 for the Compose network")


def _postgres_ready(name: str) -> bool:
    ready = run(
        ["docker", "exec", name, "pg_isready", "-h", "127.0.0.1", "-U", "postgres"], check=False
    )
    return ready.returncode == 0


@pytest.fixture(scope="module")
def stack(images: dict[str, str], tmp_path_factory: pytest.TempPathFactory) -> Iterator[Stack]:
    folder = tmp_path_factory.mktemp("p011")
    folder.chmod(0o755)
    ca_key, ca_cert = _make_ca(folder, "ca")
    _, other_ca = _make_ca(folder, "other-ca")
    _make_server_cert(folder, ca_key, ca_cert)
    image_tag = unique_name("tag")
    stack = Stack(unique_name("compose"), image_tag, folder, ca_cert, other_ca, unique_name("pg"))
    run(["docker", "tag", images["app"], f"pm-app:{image_tag}"])
    try:
        _create_compose_network(stack)
        run(
            [
                *("docker", "run", "--detach", "--name", stack.postgres),
                *("--network", f"{stack.project}_pm", "--network-alias", DATABASE_HOST),
                *("--env", f"POSTGRES_PASSWORD={PASSWORD}"),
                *("--volume", f"{folder}:/certs:ro", "--entrypoint", "sh"),
                *(postgres_test_image(), "-c", POSTGRES_START),
            ]
        )
        wait_until(lambda: _postgres_ready(stack.postgres), timeout=90, what="PostgreSQL")
        yield stack
    finally:
        remove_container(stack.postgres)
        env_file = _env_file(stack, stack.ca_file, stack.ca_file)
        _compose(stack, env_file, "down", "--volumes", "--remove-orphans")
        remove_network(f"{stack.project}_pm")
        remove_image_tag(f"pm-app:{image_tag}")


def _migrate(stack: Stack, ca_file: Path | str, sslrootcert: Path | str | None = None):
    env_file = _env_file(stack, ca_file, ca_file if sslrootcert is None else sslrootcert)
    result = _compose(stack, env_file, "run", "--rm", "--pull", "never", "migrate")
    assert PASSWORD not in result.stdout + result.stderr
    return result


def _psql(stack: Stack, sql: str) -> str:
    command = ["docker", "exec", stack.postgres, "psql", "-U", "postgres", "-tAc", sql]
    return run(command).stdout.strip()


# AC4: `docker compose run --rm migrate` reaches the database with verify-full and the CA file
# that PM_DATABASE_CA_FILE names, at the same path as on the host. As in the README, the file
# has mode 644 in a folder with mode 700, like ~/.config/pm-app.
def test_migrate_connects_with_verify_full(stack: Stack) -> None:
    private = stack.folder / "config-pm-app"
    private.mkdir(mode=0o700, exist_ok=True)
    private.chmod(0o700)
    ca_file = private / "db-ca.crt"
    ca_file.write_bytes(stack.ca_file.read_bytes())
    ca_file.chmod(0o644)
    result = _migrate(stack, ca_file)
    assert result.returncode == 0, result.stderr
    assert _psql(stack, "SELECT version_num FROM alembic_version") != ""


# AC4: without the mount, the same URL fails. This is the failure of the 2026-12-05 sign-in.
def test_migrate_fails_without_the_mount(images: dict[str, str], stack: Stack) -> None:
    name = unique_name("migrate")
    url = f"{_url()}?sslmode=verify-full&sslrootcert={stack.ca_file}"
    try:
        result = run(
            [
                *("docker", "run", "--name", name, "--network", f"{stack.project}_pm"),
                *("--env", f"PM_MIGRATION_DATABASE_URL={url}", images["app"], "migrate"),
            ],
            check=False,
        )
    finally:
        remove_container(name)
    assert result.returncode != 0
    assert "root certificate file" in result.stdout + result.stderr
    assert PASSWORD not in result.stdout + result.stderr


# AC4 adversarial: a CA that did not sign the server certificate fails. verify-full verifies.
def test_adversarial_other_ca_refused(stack: Stack) -> None:
    result = _migrate(stack, stack.other_ca_file)
    assert result.returncode != 0
    assert "certificate verify failed" in result.stdout + result.stderr


# AC4 adversarial: a wrong path stops the run. Compose does not create the missing host path.
def test_adversarial_missing_path_not_created(stack: Stack) -> None:
    missing = stack.folder / "absent" / "db-ca.crt"
    result = _migrate(stack, missing)
    assert result.returncode != 0
    assert "bind source path does not exist" in result.stderr, result.stderr
    assert not missing.parent.exists()


# AC4 adversarial: a directory instead of a file fails. libpq needs a certificate file.
def test_adversarial_directory_refused(stack: Stack) -> None:
    directory = stack.folder / "ca-directory"
    directory.mkdir(mode=0o755, exist_ok=True)
    result = _migrate(stack, directory)
    assert result.returncode != 0
    assert "root certificate file" in result.stdout + result.stderr, result.stderr


# AC4 adversarial: a file that UID 10001 cannot read fails. The README asks for mode 644.
def test_adversarial_unreadable_file_refused(stack: Stack) -> None:
    private = stack.folder / "ca-600.crt"
    private.write_bytes(stack.ca_file.read_bytes())
    private.chmod(0o600)
    if os.getuid() in (0, 10001):
        pytest.skip("the test user can read the file in the container")
    result = _migrate(stack, private)
    assert result.returncode != 0
    assert "could not read root certificate file" in result.stdout + result.stderr
