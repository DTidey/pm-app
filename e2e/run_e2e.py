"""Browser smoke test runner -- packet 015 (`make e2e-dev` and `make e2e-clean`).

`make e2e-dev` builds the images under a unique tag, starts a throwaway PostgreSQL 17 test
container and a separate dev stack in its own Compose project, migrates, seeds, runs Playwright
in the runner image (e2e/Dockerfile) and removes everything that it created.

Isolation rules:
- The Compose project is always `pm-app-e2e-<id>`, never `pm-app`.
- The port is never 8443, and the image tag is never `local`.
- The run never reads the developer's env file, the certificates of `make dev-certs` or the
  local root CA. It makes a throwaway CA.
- The cleanup removes only objects with the label of the run's project and its image tags.
Standard library only, so pytest can test the functions without Docker.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import secrets
import shutil
import signal
import socket
import ssl
import stat
import subprocess  # nosec B404 - fixed argument lists, no shell
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E2E = ROOT / "e2e"
COMPOSE_FILE = ROOT / "deploy/compose/compose.yaml"
OVERRIDE_FILE = E2E / "compose.e2e.yaml"
# The parent of the result folders. Each run writes only into its own folder RESULTS/<run id>,
# so two runs at the same time keep their own traces, screenshots and stack.log. Git ignores
# the parent. The folders stay after the run for debugging, and `make e2e-clean` keeps them.
RESULTS = E2E / "test-results"
CONFTEST = ROOT / "api/tests/conftest.py"

PROJECT_PREFIX = "pm-app-e2e-"
TAG_PREFIX = "e2e-"
RUNNER_REPOSITORY = "pm-app-e2e-playwright"
# The repositories that the run tags: the three dev images of the Compose file and the runner.
REPOSITORIES = ("pm-app", "pm-app-web-dev", "pm-app-proxy-dev", RUNNER_REPOSITORY)
PROFILES = ("--profile", "dev", "--profile", "migrate", "--profile", "operator")
DEVELOPER_PORT = 8443  # The developer's own dev stack. The smoke test never uses it.
HOST = "pm.localhost"
PROXY_SERVICE = "proxy-dev"
DATABASE_HOST = "db"
DATABASE_NAME = "pm_e2e"
RUNTIME_ROLE = "pm_e2e_runtime"
PROJECT_LABEL = "com.docker.compose.project"
TEMP_PREFIX = "pm-app-e2e-"
REQUIRED_TOOLS = ("docker", "openssl")
# The only variables that a child process gets. PM_* values of the shell would override the
# env file in Compose interpolation, so they never pass.
ENVIRONMENT_KEEP = (
    "PATH",
    "HOME",
    "DOCKER_HOST",
    "DOCKER_CONTEXT",
    "DOCKER_CONFIG",
    "DOCKER_CERT_PATH",
    "DOCKER_TLS_VERIFY",
)
READY_PATHS = ("/dex/.well-known/openid-configuration", "/auth/signed-out", "/")
NETWORK_ERRORS = (OSError, http.client.HTTPException)
NETWORK_ATTEMPTS = 20
BUILD_TIMEOUT = 1800
PULL_TIMEOUT = 900
STEP_TIMEOUT = 600
# An image that the run pulls: a full reference with a sha256 digest, as DEC-11 requires.
PINNED_REFERENCE = re.compile(r"[^@\s]+@sha256:[0-9a-f]{64}")
READY_TIMEOUT = 300
PLAYWRIGHT_TIMEOUT = 1800
# Packet 070 (AT-64.8, AT-64.10): the purge channel. The runner asks the host to age the
# notifications of one task title and to run the `notifications-purge` operator command.
CHANNEL_MOUNT = "/run/pm-e2e/channel"
CHANNEL_POLL_SECONDS = 0.2
CHANNEL_REQUEST = re.compile(r"[a-z0-9-]{1,40}\.request")
CHANNEL_REQUEST_BYTES = 1024
# Only the task titles of the purge test: letters, digits, spaces, dots and hyphens.
CHANNEL_TITLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .-]{0,119}")
# 2184 hours (91 days) is older than the 2160 hours of RETENTION in
# api/src/pm/modules/notifications/purge.py. psql quotes the title (:'title'), never Python.
AGE_SQL = (
    "WITH aged AS (UPDATE notification SET created_at = now() - interval '2184 hours'\n"
    "  WHERE task_id IN (SELECT id FROM task WHERE title = :'title') RETURNING id)\n"
    "SELECT count(*) FROM aged;\n"
)
# Packet 034 (AT-108 session expiry): the shortest idle limit that the API accepts
# (MIN_IDLE_SECONDS in api/src/pm/config.py). Only the e2e stack uses it.
SESSION_IDLE_SECONDS = 60


class E2EError(Exception):
    """A step failed. The message names the step. It never holds a password."""


# A failed or stalled step. Both end the run, and the cleanup still runs.
STEP_ERRORS = (E2EError, subprocess.TimeoutExpired)


@dataclass(frozen=True)
class Run:
    run_id: str
    port: int
    folder: Path
    # Packet 063: the arguments after `--` go to `playwright test` unchanged, for example
    # `-- --project manual-sessions --repeat-each 5`. `make e2e-dev` gives none.
    playwright_args: tuple[str, ...] = ()

    @property
    def project(self) -> str:
        return check_project(PROJECT_PREFIX + self.run_id)

    @property
    def tag(self) -> str:
        return TAG_PREFIX + self.run_id

    @property
    def base_url(self) -> str:
        return f"https://{HOST}:{self.port}"

    @property
    def issuer(self) -> str:
        return f"{self.base_url}/dex"

    @property
    def ca_file(self) -> Path:
        return self.folder / "tls" / "ca.pem"

    @property
    def env_file(self) -> Path:
        return self.folder / "e2e.env"

    @property
    def results(self) -> Path:
        """The result folder of this run only: traces, screenshots and stack.log."""
        return RESULTS / self.run_id

    @property
    def channel(self) -> Path:
        """Packet 070: the purge channel folder, in the private folder of the run."""
        return self.folder / "channel"

    @property
    def channel_host(self) -> Path:
        """Packet 070: the host-only folder of the channel answers. The runner never sees it.
        It is on the same file system as `channel`, so a rename moves an answer at once."""
        return self.folder / "channel-host"

    @property
    def network(self) -> str:
        """The network of the base Compose file (`pm`) in the run's project."""
        return f"{self.project}_pm"

    @property
    def runner_image(self) -> str:
        return f"{RUNNER_REPOSITORY}:{self.tag}"

    @property
    def runner_container(self) -> str:
        return f"{self.project}-playwright"

    def image_tags(self) -> list[str]:
        return [f"{repository}:{self.tag}" for repository in REPOSITORIES]


def check_project(name: str) -> str:
    """Refuse every project name that could be the developer's stack."""
    suffix = name.removeprefix(PROJECT_PREFIX)
    if not name.startswith(PROJECT_PREFIX) or not re.fullmatch(r"[0-9a-f]{12}", suffix):
        raise E2EError(f"refused Compose project name {name!r}: it must be {PROJECT_PREFIX}<id>")
    return name


def new_run_id() -> str:
    return secrets.token_hex(6)


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def choose_port(
    environ: Mapping[str, str],
    is_free: Callable[[int], bool] = port_is_free,
    pick: Callable[[], int] = free_port,
) -> int:
    """PM_E2E_HTTPS_PORT, or a free loopback port. Never the developer's port 8443."""
    value = environ.get("PM_E2E_HTTPS_PORT", "")
    if value:
        if not re.fullmatch(r"[1-9][0-9]{3,4}", value) or not 1024 <= int(value) <= 65535:
            raise E2EError("PM_E2E_HTTPS_PORT must be a port from 1024 to 65535")
        port = int(value)
        if port == DEVELOPER_PORT:
            raise E2EError("PM_E2E_HTTPS_PORT must not be 8443, the port of the dev stack")
        if not is_free(port):
            raise E2EError(f"port {port} on 127.0.0.1 is in use")
        return port
    for _ in range(20):
        port = pick()
        if port != DEVELOPER_PORT:
            return port
    raise E2EError("no free port")


def child_environment(environ: Mapping[str, str]) -> dict[str, str]:
    return {name: environ[name] for name in ENVIRONMENT_KEEP if name in environ}


def postgres_image(conftest: Path = CONFTEST) -> str:
    """The pinned PostgreSQL 17 test image (DEC-11). api/tests/conftest.py is the one source."""
    text = conftest.read_text(encoding="utf-8")
    match = re.search(r"^POSTGRES_IMAGE = \(\s*\"([^\"]+)\"\s*\)", text, re.M)
    if match is None:
        raise E2EError(f"POSTGRES_IMAGE not found in {conftest}")
    return match.group(1)


def database_url(role: str, password: str, ca_file: Path) -> str:
    return (
        f"postgresql+psycopg://{role}:{password}@{DATABASE_HOST}:5432/{DATABASE_NAME}"
        f"?sslmode=verify-full&sslrootcert={ca_file}"
    )


def env_values(run: Run, passwords: Mapping[str, str], network_prefix: str) -> dict[str, str]:
    """The env file of the run. The values are new for each run and hold no shared secret."""
    return {
        "PM_DATABASE_URL": database_url(RUNTIME_ROLE, passwords["runtime"], run.ca_file),
        "PM_MIGRATION_DATABASE_URL": database_url("postgres", passwords["owner"], run.ca_file),
        "PM_DATABASE_CA_FILE": str(run.ca_file),
        "PM_RUNTIME_DATABASE_ROLE": RUNTIME_ROLE,
        "PM_IMAGE_TAG": run.tag,
        "PM_COMPOSE_NETWORK_PREFIX": network_prefix,
        "PM_DEV_HTTPS_PORT": str(run.port),
        "PM_E2E_DIR": str(run.folder),
        "PM_E2E_POSTGRES_IMAGE": postgres_image(),
        "PM_E2E_POSTGRES_PASSWORD": passwords["owner"],
        "PM_SESSION_IDLE_SECONDS": str(SESSION_IDLE_SECONDS),
        # Packet 082: deploy step 2 of packet 077, so the comment journey runs on the stack.
        "PM_COMMENTS_ENABLED": "true",
    }


def write_env_file(path: Path, values: Mapping[str, str]) -> None:
    path.touch(mode=0o600, exist_ok=True)
    path.chmod(0o600)
    path.write_text("".join(f"{name}={value}\n" for name, value in values.items()), "utf-8")


def network_prefix(attempt: int, seed: int) -> str:
    """A /24 in 172.29.x.0 that changes with each attempt. Compose reports an overlap."""
    return f"172.29.{(seed + attempt * 37) % 250 + 3}"


def compose_command(run: Run, *args: str) -> list[str]:
    return [
        *("docker", "compose", "--project-name", run.project),
        *("--file", str(COMPOSE_FILE), "--file", str(OVERRIDE_FILE)),
        *("--env-file", str(run.env_file), *args),
    ]


def runner_command(run: Run, uid: int, gid: int, *, channel: bool = False) -> list[str]:
    """Playwright in the runner image, on the network of the run's own Compose project.

    Chromium resolves pm.localhost to its own loopback address. A TCP pass-through in the
    container (e2e/forward.mjs) forwards that port to the development proxy. The host network
    is not used: Chromium stops a page with ERR_NETWORK_CHANGED when host interfaces change.
    Packet 070: `channel` mounts the purge channel folder (refer to `PurgeChannel`).
    """
    mounts = (
        *("--volume", f"{run.channel}:{CHANNEL_MOUNT}"),
        *("--env", f"PM_E2E_CHANNEL={CHANNEL_MOUNT}"),
    )
    return [
        *("docker", "run", "--rm", "--name", run.runner_container),
        *("--label", f"{PROJECT_LABEL}={run.project}", "--network", run.network),
        *("--user", f"{uid}:{gid}", "--env", "HOME=/home/e2e"),
        *("--tmpfs", f"/home/e2e:rw,uid={uid},gid={gid},mode=700"),
        *("--env", f"PM_E2E_BASE_URL={run.base_url}", "--env", f"PM_E2E_PORT={run.port}"),
        *("--env", f"PM_E2E_PROXY_HOST={PROXY_SERVICE}"),
        *("--volume", f"{run.ca_file}:/run/pm-e2e/ca.pem:ro"),
        *("--volume", f"{run.results}:/e2e/test-results"),
        *(mounts if channel else ()),
        run.runner_image,
        *run.playwright_args,
    ]


# ---- processes ----


def log(message: str) -> None:
    print(f"[e2e] {message}", flush=True)


def execute(
    command: Sequence[str],
    step: str,
    *,
    timeout: int = STEP_TIMEOUT,
    stdin: str | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run one command with the clean child environment. On failure, show its last lines."""
    result = subprocess.run(  # nosec B603 - fixed argument lists, no shell
        list(command),
        input=stdin,
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=ROOT,
        env=child_environment(os.environ),
        check=False,
        # A terminal Ctrl-C reaches only this script, so a cleanup step always completes.
        start_new_session=True,
    )
    if check and result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).splitlines()[-40:])
        raise E2EError(f"{step} failed with exit status {result.returncode}\n{tail}")
    return result


# ---- certificates ----


def openssl(*args: str) -> None:
    execute(["openssl", *args], "openssl")


def make_ca(folder: Path) -> tuple[Path, Path]:
    key, cert = folder / "ca.key", folder / "ca.pem"
    openssl(
        *("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-noenc"),
        *("-days", "1", "-subj", "/CN=pm-app-e2e throwaway CA"),
        *("-addext", "basicConstraints=critical,CA:TRUE"),
        *("-addext", "keyUsage=critical,keyCertSign,cRLSign"),
        *("-keyout", str(key), "-out", str(cert)),
    )
    cert.chmod(0o644)
    return key, cert


def make_leaf(folder: Path, name: str, ca: tuple[Path, Path], stem: str) -> None:
    """A server certificate for `name`, signed by the throwaway CA, with no CA extension."""
    key, request, cert = folder / f"{stem}.key", folder / f"{stem}.csr", folder / f"{stem}.crt"
    extensions = folder / f"{stem}.ext"
    extensions.write_text(
        f"subjectAltName=DNS:{name}\nbasicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n",
        "utf-8",
    )
    openssl(
        *("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-noenc"),
        *("-subj", f"/CN={name}", "-keyout", str(key), "-out", str(request)),
    )
    openssl(
        *("x509", "-req", "-in", str(request), "-days", "1", "-sha256"),
        *("-CA", str(ca[1]), "-CAkey", str(ca[0]), "-set_serial", str(secrets.randbits(63))),
        *("-extfile", str(extensions), "-out", str(cert)),
    )
    # The proxy (UID 101) reads the key. Root in the database container copies its key.
    key.chmod(0o644)
    cert.chmod(0o644)
    request.unlink()
    extensions.unlink()


def make_certificates(folder: Path) -> None:
    tls, database = folder / "tls", folder / "db-tls"
    tls.mkdir(mode=0o755)
    database.mkdir(mode=0o755)
    ca = make_ca(tls)
    make_leaf(tls, HOST, ca, "proxy")
    (tls / "proxy.crt").rename(tls / "cert.pem")
    (tls / "proxy.key").rename(tls / "key.pem")
    make_leaf(database, DATABASE_HOST, ca, "server")
    # Only the run script needs the CA key, and only here.
    ca[0].unlink()


# ---- stack ----


def build_images(run: Run) -> None:
    log(f"build the dev images with the tag {run.tag} and the runner image")
    execute(compose_command(run, *PROFILES, "build"), "image build", timeout=BUILD_TIMEOUT)
    command = ["docker", "build", "--tag", run.runner_image, str(E2E)]
    execute(command, "runner image build", timeout=BUILD_TIMEOUT)


def repository(reference: str) -> str:
    """The repository of an image reference, without the tag and the digest."""
    name = reference.split("@", 1)[0]
    return re.sub(r":[^:/]*$", "", name)


def pulled_images(model: Mapping[str, object]) -> dict[str, str]:
    """The service name and pinned reference of each service that the run does not build.

    Refuse a reference without a digest and an image of a repository that the run builds.
    """
    services = model.get("services", {})
    if not isinstance(services, Mapping):
        raise E2EError("image list: the Compose model has no service map")
    images: dict[str, str] = {}
    for name, service in sorted(services.items()):
        if not isinstance(service, Mapping):
            raise E2EError(f"image list: service {name!r} is not a map")
        if "build" in service:
            continue
        image = str(service.get("image", ""))
        if not PINNED_REFERENCE.fullmatch(image):
            raise E2EError(f"refused to pull the image of service {name!r}: no @sha256: digest")
        if repository(image) in REPOSITORIES:
            raise E2EError(f"refused to pull the image of service {name!r}: the run builds it")
        images[name] = image
    return images


def compose_model(run: Run) -> Mapping[str, object]:
    """The Compose model of the run. It holds the passwords, so no message ever shows it."""
    command = compose_command(run, *PROFILES, "config", "--format", "json")
    result = execute_pull_step(command, "image list", STEP_TIMEOUT, check=False)
    if result.returncode != 0:
        tail = "\n".join(result.stderr.splitlines()[-20:])
        raise E2EError(f"image list failed with exit status {result.returncode}\n{tail}")
    try:
        model = json.loads(result.stdout)
    except ValueError:
        model = None
    if not isinstance(model, dict):
        raise E2EError("image list: Compose printed no JSON model")
    return model


def pull_images(run: Run) -> None:
    """Pull every image that the run does not build, by its pinned reference. The later steps
    use `--pull never`, so a host without these images in its cache fails without this step."""
    log("pull the pinned images that the run does not build")
    images = pulled_images(compose_model(run))
    if not images:
        log("  no image to pull")
        return
    for service, image in images.items():
        log(f"  {service}: {image}")
    command = compose_command(run, *PROFILES, "pull", "--ignore-buildable", "--quiet", *images)
    execute_pull_step(command, "image pull", PULL_TIMEOUT)


def execute_pull_step(
    command: Sequence[str], step: str, timeout: int, *, check: bool = True
) -> subprocess.CompletedProcess[str]:
    """`execute`, but a stall names the step, not the command line (spec 022, AC5)."""
    try:
        return execute(command, step, timeout=timeout, check=check)
    except subprocess.TimeoutExpired:
        raise E2EError(f"{step} timed out after {timeout} s") from None


def start_database(run: Run, passwords: Mapping[str, str]) -> None:
    """Start `db`. Try another network prefix when the /24 overlaps another network."""
    seed = secrets.randbelow(250)
    for attempt in range(NETWORK_ATTEMPTS):
        write_env_file(run.env_file, env_values(run, passwords, network_prefix(attempt, seed)))
        command = compose_command(run, "up", "--detach", "--wait", "--wait-timeout", "180", "db")
        result = execute(command, "database start", check=False)
        if result.returncode == 0:
            log(f"database: PostgreSQL 17 test container with TLS, project {run.project}")
            return
        if "overlap" not in result.stderr.lower():
            raise E2EError(f"database start failed\n{result.stderr[-2000:]}")
        execute(compose_command(run, "down", "--volumes"), "network reset", check=False)
    raise E2EError("no free /24 for the Compose network")


def runtime_role_sql(password: str) -> str:
    """The password goes to psql on standard input, not on a command line. Packet 016: the CI
    log and stack.log are public, so the server never logs the failed statement."""
    return (
        "SET log_min_error_statement = panic;\n"
        f"CREATE ROLE {RUNTIME_ROLE} LOGIN PASSWORD '{password}';\n"
    )


def create_runtime_role(run: Run, password: str) -> None:
    command = compose_command(
        run, "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d"
    )
    try:
        execute([*command, DATABASE_NAME], "runtime role", stdin=runtime_role_sql(password))
    except E2EError as error:
        # psql can echo the statement in its error output. The message goes to the run log.
        raise E2EError(str(error).replace(password, "<password>")) from None


def migrate_and_seed(run: Run) -> None:
    log("migrate (migration role, sslmode=verify-full)")
    execute(compose_command(run, "run", "--rm", "--pull", "never", "migrate"), "migrate")
    log(f"dev-seed with the issuer {run.issuer}")
    seed = compose_command(
        run,
        *("run", "--rm", "--pull", "never", "--env", "PM_ENVIRONMENT=development"),
        *("--env", f"PM_OIDC_ISSUER={run.issuer}", "operator", "dev-seed"),
    )
    execute(seed, "dev-seed")


def https_status(port: int, path: str, ca_file: Path) -> int | None:
    """GET https://pm.localhost:<port><path> on 127.0.0.1, with the full certificate check."""
    context = ssl.create_default_context(cafile=str(ca_file))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    connection = http.client.HTTPSConnection(HOST, port, context=context, timeout=10)
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=10)
        connection.sock = context.wrap_socket(sock, server_hostname=HOST)
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response.status
    except NETWORK_ERRORS:
        return None
    finally:
        connection.close()


def start_stack(run: Run) -> None:
    log(f"start the dev profile on {run.base_url}")
    command = compose_command(
        run, "--profile", "dev", "up", "--detach", "--wait", "--wait-timeout", "300"
    )
    execute([*command, "--pull", "never"], "stack start", timeout=READY_TIMEOUT + 60)
    deadline = time.monotonic() + READY_TIMEOUT
    waiting = list(READY_PATHS)
    while waiting and time.monotonic() < deadline:
        waiting = [path for path in waiting if https_status(run.port, path, run.ca_file) != 200]
        if waiting:
            time.sleep(1)
    if waiting:
        raise E2EError(f"the stack did not answer {waiting} within {READY_TIMEOUT} s")


def run_playwright(run: Run) -> int:
    log("run Playwright (Chromium, one worker)")
    run.results.mkdir(parents=True, exist_ok=True)
    run.channel.mkdir(mode=0o700, exist_ok=True)
    run.channel_host.mkdir(mode=0o700, exist_ok=True)
    command = runner_command(run, os.getuid(), os.getgid(), channel=True)
    with PurgeChannel(run):
        completed = subprocess.run(  # nosec B603 - fixed argument list, no shell
            command,
            cwd=ROOT,
            env=child_environment(os.environ),
            timeout=PLAYWRIGHT_TIMEOUT,
            start_new_session=True,
        )
    return completed.returncode


# ---- purge channel (packet 070) ----


def channel_title(text: str) -> str:
    """The task title of one request file. ValueError for anything but {"title": "<title>"}."""
    request = json.loads(text)
    if not isinstance(request, dict) or list(request) != ["title"]:
        raise ValueError("a request holds only a title")
    title = request["title"]
    if not isinstance(title, str) or CHANNEL_TITLE.fullmatch(title) is None:
        raise ValueError("refused title")
    return title


def age_notifications(run: Run, title: str) -> int:
    """Set the notifications of the tasks with this title to 91 days old. Return their count."""
    command = compose_command(
        run, "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-At", "-U", "postgres"
    )
    command += ["-v", f"title={title}", "-d", DATABASE_NAME]
    return int(execute(command, "notification ageing", stdin=AGE_SQL).stdout.strip())


def purge_notifications(run: Run) -> str:
    """One run of the operator command. Return its last output line. The operator settings
    refuse the Dex issuer outside development, as for `dev-seed`."""
    command = compose_command(
        run,
        *("run", "--rm", "--pull", "never", "--env", "PM_ENVIRONMENT=development"),
        *("--env", f"PM_OIDC_ISSUER={run.issuer}", "operator"),
    )
    result = execute([*command, "notifications-purge"], "notifications-purge")
    lines = result.stdout.strip().splitlines()
    return lines[-1] if lines else ""


def read_request(request: Path) -> bytes | None:
    """The bytes of a regular request file, opened without following a symbolic link. None for
    a symbolic link, a FIFO, a folder or any other file type. The runner can write the channel
    folder, so the host never follows a name in it (review round 1)."""
    try:
        descriptor = os.open(request, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return None
        return handle.read(CHANNEL_REQUEST_BYTES + 1)


def answer_request(run: Run, data: bytes) -> dict[str, object]:
    """Age the rows of the requested title, run the purge and return what both reported."""
    try:
        if len(data) > CHANNEL_REQUEST_BYTES:
            raise ValueError("request too large")
        title = channel_title(data.decode("utf-8"))
        aged = age_notifications(run, title)
        return {"aged": aged, "purge": purge_notifications(run)}
    except (*STEP_ERRORS, OSError, ValueError) as error:
        return {"error": summary(error)}


def write_response(run: Run, response: Path, answer: Mapping[str, object]) -> None:
    """Write the answer in the host-only folder, then rename it into the channel. A rename
    replaces a symbolic link at `response` and never writes through it."""
    descriptor, temporary = tempfile.mkstemp(suffix=".response", dir=run.channel_host)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(answer, handle)
        os.replace(temporary, response)
    except OSError:
        Path(temporary).unlink(missing_ok=True)
        raise


def answer_requests(run: Run) -> None:
    """Answer each regular request file once: `<name>.request` goes, `<name>.response` comes.
    The request goes before the purge runs, so a failed answer never repeats the purge."""
    for request in sorted(run.channel.glob("*.request")):
        if CHANNEL_REQUEST.fullmatch(request.name) is None:
            continue
        data = read_request(request)
        if data is None:
            continue
        request.unlink()
        write_response(run, request.with_suffix(".response"), answer_request(run, data))


class PurgeChannel:
    """Packet 070: a host thread that answers the purge requests of the runner during the run.

    The runner has no database client and no Docker. It writes a request file into the channel
    folder. The thread runs only the fixed ageing statement and the fixed operator command.
    """

    def __init__(self, run: Run) -> None:
        self._run = run
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="purge-channel", daemon=True)

    def __enter__(self) -> PurgeChannel:
        self._thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self._thread.join()

    def _loop(self) -> None:
        while not self._stop.wait(CHANNEL_POLL_SECONDS):
            try:
                answer_requests(self._run)
            except OSError as error:
                log(f"purge channel: {summary(error)}")


# ---- cleanup ----
#
# Every cleanup step is independent. A failed step is recorded, and the next step still runs.
# The result lists what remains or could not be checked. Only an empty result is a clean run.

CLEANUP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
NO_SUCH_IMAGE = "no such image"


def summary(error: BaseException) -> str:
    lines = str(error).strip().splitlines()
    return f"{type(error).__name__}: {lines[0] if lines else 'no message'}"


def attempt(problems: list[str], step: str, action: Callable[[], object]) -> None:
    """Run one cleanup step. Record any failure, so that teardown never stops early."""
    try:
        action()
    except Exception as error:  # Broad on purpose: every failure is recorded, none is hidden
        problems.append(f"{step} failed: {summary(error)}")


@contextmanager
def deferred_signals() -> Iterator[list[int]]:
    """While cleanup runs, SIGINT and SIGTERM are recorded instead of raising."""
    received: list[int] = []
    previous = {number: signal.getsignal(number) for number in CLEANUP_SIGNALS}
    for number in CLEANUP_SIGNALS:
        signal.signal(number, lambda signum, _frame: received.append(signum))
    try:
        yield received
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)


def labelled(kind: str, project: str) -> list[str]:
    """IDs of the containers, networks or volumes with the label of this project."""
    listing = {"container": ["ps", "--all"], "network": ["network", "ls"]}
    listing["volume"] = ["volume", "ls"]
    command = ["docker", *listing[kind], "--quiet", "--filter", f"label={PROJECT_LABEL}={project}"]
    return execute(command, f"{kind} list").stdout.split()


def tag_exists(tag: str) -> bool:
    """True when the tag exists. Raise when Docker cannot say, so the caller records it."""
    result = execute(["docker", "image", "inspect", tag], "image check", check=False)
    if result.returncode == 0:
        return True
    if NO_SUCH_IMAGE in (result.stdout + result.stderr).lower():
        return False
    raise E2EError(f"image check of {tag} failed with exit status {result.returncode}")


def remove_project(project: str, tags: Sequence[str], problems: list[str]) -> None:
    """Remove the labelled objects of one smoke test project, then its image tags."""
    check_project(project)
    remove = {"container": ["rm", "--force", "--volumes"], "network": ["network", "rm"]}
    remove["volume"] = ["volume", "rm", "--force"]

    def remove_kind(kind: str) -> None:
        items = labelled(kind, project)
        if items:
            execute(["docker", *remove[kind], *items], f"{kind} removal")

    for kind in ("container", "network", "volume"):
        attempt(problems, f"{kind} removal of {project}", lambda kind=kind: remove_kind(kind))
    for tag in tags:
        attempt(problems, f"image tag removal of {tag}", lambda tag=tag: remove_tag(tag))


def remove_tag(tag: str) -> None:
    if tag_exists(tag):
        execute(["docker", "image", "rm", tag], "image tag removal")


def remove_folder(folder: Path) -> None:
    if folder.exists():
        shutil.rmtree(folder)


def leftovers(project: str, tags: Sequence[str], folders: Sequence[Path] = ()) -> list[str]:
    """What remains of a run. An object that cannot be checked counts as remaining."""
    check_project(project)
    found: list[str] = []
    for kind in ("container", "network", "volume"):
        try:
            found += [f"{kind} {item}" for item in labelled(kind, project)]
        except Exception as error:  # Broad on purpose: an unchecked kind is reported
            found.append(f"{kind}s of {project}: not checked ({summary(error)})")
    for tag in tags:
        try:
            if tag_exists(tag):
                found.append(f"image {tag}")
        except Exception as error:  # Broad on purpose: an unchecked tag is reported
            found.append(f"image {tag}: not checked ({summary(error)})")
    return found + [f"temporary folder {folder}" for folder in folders if folder.exists()]


def save_stack_log(run: Run) -> None:
    run.results.mkdir(parents=True, exist_ok=True)
    result = execute(
        compose_command(run, *PROFILES, "logs", "--no-color", "--timestamps"), "stack logs"
    )
    (run.results / "stack.log").write_text(result.stdout + result.stderr, "utf-8")


def teardown(run: Run, failed: bool, problems: list[str]) -> None:
    """The Docker steps of the cleanup, each one independent of the others."""
    if failed and run.env_file.exists():
        attempt(problems, "stack log", lambda: save_stack_log(run))
    runner = ["docker", "rm", "--force", run.runner_container]
    attempt(problems, "runner removal", lambda: execute(runner, "runner removal"))
    if run.env_file.exists():
        down = compose_command(run, *PROFILES, "down", "--volumes", "--remove-orphans")
        attempt(problems, "compose down", lambda: execute([*down, "--timeout", "10"], "down"))
    remove_project(run.project, run.image_tags(), problems)


def cleanup(run: Run, failed: bool) -> list[str]:
    """Remove everything of the run. Return what remains and every failed step.

    SIGINT and SIGTERM wait until the cleanup ends. The temporary folder with the passwords
    and the CA files goes in its own `finally`, also when a Docker step fails.
    """
    log("clean up")
    problems: list[str] = []
    with deferred_signals() as received:
        try:
            attempt(problems, "teardown", lambda: teardown(run, failed, problems))
        finally:
            attempt(problems, "temporary folder removal", lambda: remove_folder(run.folder))
        try:
            remaining = leftovers(run.project, run.image_tags(), [run.folder])
        except Exception as error:  # Broad on purpose: an unchecked run is not a clean run
            remaining = [f"leftover check failed: {summary(error)}"]
    problems += [f"signal {number} came during the cleanup and waited" for number in received]
    return remaining + problems


# ---- make e2e-clean ----


def e2e_projects(labels: Sequence[str]) -> list[str]:
    """The smoke test projects among Compose project labels. Never `pm-app` or another name."""
    projects = set()
    for label in labels:
        try:
            projects.add(check_project(label.strip()))
        except E2EError:
            continue
    return sorted(projects)


def e2e_tags(references: Sequence[str]) -> list[str]:
    """The image tags of earlier runs: one of the four repositories and the tag e2e-<id>."""
    pattern = re.compile(rf"({'|'.join(map(re.escape, REPOSITORIES))}):{TAG_PREFIX}[0-9a-f]{{12}}")
    return sorted({ref for ref in (r.strip() for r in references) if pattern.fullmatch(ref)})


def e2e_folders(temporary: Path) -> list[Path]:
    """The temporary folders of earlier runs that belong to this user."""
    return sorted(
        folder
        for folder in temporary.glob(f"{TEMP_PREFIX}*")
        if folder.is_dir() and folder.stat().st_uid == os.getuid()
    )


LABEL_LISTINGS = {
    "containers": ["ps", "--all"],
    "networks": ["network", "ls"],
    "volumes": ["volume", "ls"],
}


def project_labels(kind: str) -> list[str]:
    """The Compose project labels of every container, network or volume on this host."""
    label = f'{{{{.Label "{PROJECT_LABEL}"}}}}'
    command = ["docker", *LABEL_LISTINGS[kind], "--format", label]
    return execute(command, "label list").stdout.splitlines()


def image_references() -> list[str]:
    command = ["docker", "image", "ls", "--format", "{{.Repository}}:{{.Tag}}"]
    return execute(command, "images").stdout.splitlines()


def e2e_objects(problems: list[str], stage: str) -> tuple[list[str], list[str], list[Path]]:
    """Every smoke test project, image tag and temporary folder on this host.

    Each listing is independent. A failed listing is recorded in `problems`, and the other
    listings still run. The folders need no Docker, so a Docker failure never hides them.
    """
    labels: list[str] = []
    references: list[str] = []
    folders: list[Path] = []
    for kind in LABEL_LISTINGS:
        step = f"{stage} listing of {kind}"
        attempt(problems, step, lambda kind=kind: labels.extend(project_labels(kind)))
    attempt(problems, f"{stage} listing of images", lambda: references.extend(image_references()))
    step = f"{stage} listing of temporary folders"
    attempt(problems, step, lambda: folders.extend(e2e_folders(Path(tempfile.gettempdir()))))
    return e2e_projects(labels), e2e_tags(references), folders


def clean_all() -> int:
    """Remove every smoke test object, then list again. Return 1 when anything remains,
    when a removal failed, or when a listing failed, before or after the removal."""
    problems: list[str] = []
    with deferred_signals():
        projects, tags, folders = e2e_objects(problems, "first")
        for project in projects:
            log(f"remove {project}")
            step = f"removal of {project}"
            attempt(problems, step, lambda project=project: remove_project(project, [], problems))
        for tag in tags:
            log(f"remove image tag {tag}")
            attempt(problems, f"image tag removal of {tag}", lambda tag=tag: remove_tag(tag))
        for folder in folders:
            attempt(problems, f"removal of {folder}", lambda folder=folder: remove_folder(folder))
        projects, tags, folders = e2e_objects(problems, "second")
    remaining = [f"project {p}" for p in projects] + [f"image {t}" for t in tags]
    remaining += [f"temporary folder {folder}" for folder in folders]
    return report_clean(remaining + problems)


def report_clean(remaining: Sequence[str]) -> int:
    if not remaining:
        log("no container, network, volume, image tag or temporary folder of a run remains")
        return 0
    log("these objects remain or could not be checked:")
    for item in remaining:
        log(f"  {item}")
    return 1


# ---- main ----


def check_tools() -> None:
    missing = [tool for tool in REQUIRED_TOOLS if shutil.which(tool) is None]
    if missing:
        raise E2EError(f"missing tools: {', '.join(missing)}. See README 'Browser smoke test'.")
    execute(["docker", "compose", "version"], "docker compose check")


def _terminate(signum: int, _frame: object) -> None:
    raise KeyboardInterrupt(f"signal {signum}")


def new_run(environ: Mapping[str, str]) -> Run:
    port = choose_port(environ)
    folder = Path(tempfile.mkdtemp(prefix=TEMP_PREFIX))
    folder.chmod(0o700)
    return Run(new_run_id(), port, folder)


def run_steps(run: Run) -> int:
    passwords = {"owner": secrets.token_hex(24), "runtime": secrets.token_hex(24)}
    log(f"project {run.project}, port {run.port}, tag {run.tag}")
    log(f"result folder of this run: {run.results}")
    make_certificates(run.folder)
    write_env_file(run.env_file, env_values(run, passwords, network_prefix(0, 0)))
    build_images(run)
    pull_images(run)
    start_database(run, passwords)
    create_runtime_role(run, passwords["runtime"])
    migrate_and_seed(run)
    start_stack(run)
    return run_playwright(run)


def report(status: int, remaining: Sequence[str], results: Path) -> int:
    if remaining:
        log("cleanup left these objects or failed these steps. Run `make e2e-clean`:")
        for item in remaining:
            log(f"  {item}")
        status = status or 1
    else:
        log("cleanup: no container, network, volume, image tag or folder of the run remains")
    if status != 0:
        log(f"FAILED. Traces, screenshots and stack.log of this run are in {results}")
    else:
        log("PASSED")
    return status


def smoke_test(environ: Mapping[str, str], playwright_args: Sequence[str] = ()) -> int:
    check_tools()
    signal.signal(signal.SIGTERM, _terminate)
    run = replace(new_run(environ), playwright_args=tuple(playwright_args))
    status = 1
    try:
        status = run_steps(run)
    except STEP_ERRORS as error:
        log(f"error: {error}")
    except KeyboardInterrupt:
        log("interrupted")
        status = 130
    finally:
        # The cleanup records later signals itself. Until it starts, a signal is ignored.
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        remaining = cleanup(run, failed=status != 0)
    return report(status, remaining, run.results)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--clean", action="store_true", help="remove earlier smoke test runs")
    parser.add_argument(
        "playwright_args",
        nargs="*",
        metavar="PLAYWRIGHT_ARG",
        help="after --, arguments of `playwright test`, for example -- --project manual-sessions",
    )
    arguments = parser.parse_args(argv)
    if arguments.clean and arguments.playwright_args:
        parser.error("--clean takes no Playwright arguments")
    try:
        if arguments.clean:
            return clean_all()
        return smoke_test(os.environ, arguments.playwright_args)
    except STEP_ERRORS as error:
        log(f"error: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
