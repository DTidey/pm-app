"""The test PostgreSQL keeps its data in memory and runs without durability -- packet 108."""

from __future__ import annotations

from sqlalchemy import create_engine, text
from testcontainers.community.postgres import PostgresContainer

from conftest import NON_DURABLE_OPTIONS, PGDATA, POSTGRES_IMAGE, TLS_COMMAND

NON_DURABLE = {
    "fsync": "off",
    "synchronous_commit": "off",
    "full_page_writes": "off",
    "wal_level": "minimal",
    "max_wal_senders": "0",
}


def _show(owner_url: str, names: list[str]) -> dict[str, str]:
    engine = create_engine(owner_url)
    try:
        with engine.connect() as connection:
            show = connection.exec_driver_sql
            return {name: str(show(f"SHOW {name}").scalar()) for name in names}
    finally:
        engine.dispose()


# AC1: PGDATA of the pinned image is a tmpfs mount with a size limit
def test_pgdata_is_bounded_tmpfs(postgres: PostgresContainer, owner_url: str) -> None:
    host_config = postgres.get_wrapped_container().attrs["HostConfig"]
    assert set(host_config["Tmpfs"]) == {PGDATA}
    assert host_config["Tmpfs"][PGDATA].startswith("size=")
    assert _show(owner_url, ["data_directory"]) == {"data_directory": PGDATA}


# AC2: the server runs with the non-durable settings
def test_server_runs_without_durability(owner_url: str) -> None:
    assert _show(owner_url, list(NON_DURABLE)) == NON_DURABLE


# AC3: TLS stays on, and the test connection uses it (DEC-31.5)
def test_tls_unchanged(owner_url: str) -> None:
    assert owner_url.endswith("?sslmode=require")
    assert _show(owner_url, ["ssl"]) == {"ssl": "on"}
    engine = create_engine(owner_url)
    try:
        with engine.connect() as connection:
            in_use = "SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()"
            assert connection.execute(text(in_use)).scalar() is True
    finally:
        engine.dispose()


# AC4 adversarial: a commit with synchronous_commit=off is visible to a new connection at once
def test_adversarial_commit_visible_to_next_connection(owner_url: str) -> None:
    writer = create_engine(owner_url)
    reader = create_engine(owner_url)
    try:
        with writer.begin() as connection:
            connection.exec_driver_sql("CREATE TABLE p108_probe (n int)")
            connection.exec_driver_sql("INSERT INTO p108_probe VALUES (108)")
        with reader.connect() as connection:
            assert connection.exec_driver_sql("SELECT n FROM p108_probe").scalar() == 108
    finally:
        with writer.begin() as connection:
            connection.exec_driver_sql("DROP TABLE IF EXISTS p108_probe")
        writer.dispose()
        reader.dispose()


# AC4 adversarial: the TLS command that the packet 033 measurement reuses stays durable
def test_adversarial_tls_command_has_no_durability_option() -> None:
    assert TLS_COMMAND.startswith("postgres -c ssl=on")
    for name in NON_DURABLE:
        assert name not in TLS_COMMAND
        assert f"-c {name}=" in NON_DURABLE_OPTIONS


# AC4 adversarial: the running container uses the image of the pinned digest. Docker reports the
# image ID of the container, and the repository digests of that image hold the pinned digest.
def test_adversarial_image_pin_unchanged(postgres: PostgresContainer) -> None:
    assert POSTGRES_IMAGE.startswith("postgres:17.12@sha256:")
    pinned_digest = "postgres@" + POSTGRES_IMAGE.split("@", 1)[1]
    image_id = postgres.get_wrapped_container().attrs["Image"]
    client = postgres.get_docker_client().client
    assert pinned_digest in client.images.get(image_id).attrs["RepoDigests"]
