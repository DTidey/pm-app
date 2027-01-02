"""Browser smoke test runner and configuration -- packet 015-e2e-smoke (AC4-AC6, AC10, AC11).

These tests never start the smoke test. They check the functions of `e2e/run_e2e.py`, the
Playwright configuration and the e2e Compose model. `make e2e-dev` runs the real test.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import signal
import subprocess  # nosec B404 - the tests run git with fixed arguments
import sys
from pathlib import Path

import pytest
import yaml
from container_support import (
    ROOT,
    compose_environment,
    postgres_test_image,
    require_compose_cli,
    run,
)
from test_dockerfile import external_images, pin_problems


def _load_runner():
    spec = importlib.util.spec_from_file_location("p015_run_e2e", ROOT / "e2e/run_e2e.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # dataclasses look the module up in sys.modules while the class is made.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


runner = _load_runner()
E2E = ROOT / "e2e"
RUN_ID = "0123456789ab"
PROJECT = f"pm-app-e2e-{RUN_ID}"
CONFIG = E2E / "playwright.config.ts"
# Text that turns off or weakens a certificate check, in any file of the smoke test.
CERTIFICATE_BYPASS = re.compile(
    r"ignoreHTTPSErrors|ignore-certificate-errors|NODE_TLS_REJECT_UNAUTHORIZED|CERT_NONE"
    r"|check_hostname\s*=\s*False|rejectUnauthorized|_create_unverified_context"
)
# The developer's files that the smoke test must never read.
DEVELOPER_FILES = re.compile(r"\.config/pm-app|dev\.env|\.dev-certs|mkcert|pm_app_dev|CAROOT")


def _run(tmp_path: Path, port: int = 18443) -> object:
    return runner.Run(RUN_ID, port, tmp_path)


def _smoke_test_files() -> list[Path]:
    files = [CONFIG, E2E / "run_e2e.py", E2E / "run-tests.sh", E2E / "Dockerfile"]
    files.append(E2E / "forward.mjs")
    return files + sorted((E2E / "tests").glob("*.ts")) + [E2E / "compose.e2e.yaml"]


# DEC-38: Playwright is pinned exactly on the 1.65 line. Packet 016: any patch version.
PLAYWRIGHT_LINE = re.compile(r"1\.65\.(0|[1-9][0-9]*)")
PLAYWRIGHT_LOCK_ENTRIES = (
    "node_modules/@playwright/test",
    "node_modules/playwright",
    "node_modules/playwright-core",
)
# Packet 063: the axe-core scans. @axe-core/playwright is pinned exactly on the 4.14 line, as
# Playwright is on its line. axe-core comes with it (MPL-2.0, refer to spec 063).
AXE_LINE = re.compile(r"4\.14\.(0|[1-9][0-9]*)")
AXE_LOCK_ENTRIES = ("node_modules/@axe-core/playwright", "node_modules/axe-core")
NODE_IMAGE = re.compile(r"node:22\.[0-9]+\.[0-9]+-trixie-slim@sha256:[0-9a-f]{64}")


def certificate_bypass_problems(text: str) -> list[str]:
    return sorted(set(CERTIFICATE_BYPASS.findall(text)))


# AC4: the Compose project, the image tag and the container names of a run
def test_project_name(tmp_path: Path) -> None:
    current = _run(tmp_path)
    assert current.project == PROJECT
    assert current.tag == f"e2e-{RUN_ID}"
    assert current.image_tags() == [
        f"pm-app:e2e-{RUN_ID}",
        f"pm-app-web-dev:e2e-{RUN_ID}",
        f"pm-app-proxy-dev:e2e-{RUN_ID}",
        f"pm-app-e2e-playwright:e2e-{RUN_ID}",
    ]
    assert current.runner_container.startswith(PROJECT)
    assert len(runner.new_run_id()) == 12 and runner.new_run_id() != runner.new_run_id()


# AC4 adversarial: every name that could be the developer's project is refused
@pytest.mark.parametrize(
    "name",
    ["pm-app", "pm-app-e2e-", "pm-app-e2e", "pm-app-dev", "pm-app-e2e-0123456789AB", "x"],
)
def test_refuses_main_project(name: str) -> None:
    with pytest.raises(runner.E2EError, match="refused Compose project name"):
        runner.check_project(name)
    with pytest.raises(runner.E2EError):
        _ = runner.Run(name.removeprefix("pm-app-e2e-"), 18443, Path("/nonexistent")).project


# AC4: the image tag is never `local`, so the developer's images stay as they are
def test_image_tag(tmp_path: Path) -> None:
    values = runner.env_values(_run(tmp_path), {"owner": "o", "runtime": "r"}, "172.29.9")
    assert values["PM_IMAGE_TAG"] == f"e2e-{RUN_ID}"
    assert all(not tag.endswith(":local") for tag in _run(tmp_path).image_tags())


# AC4: the port comes from PM_E2E_HTTPS_PORT or the system, and is never 8443
def test_port_choice() -> None:
    assert runner.choose_port({"PM_E2E_HTTPS_PORT": "18443"}, lambda _: True) == 18443
    picks = iter([8443, 8443, 20001])
    assert runner.choose_port({}, lambda _: True, lambda: next(picks)) == 20001
    assert 1024 <= runner.free_port() <= 65535


# AC4 adversarial: 8443, a used port and values that are not ports are refused
@pytest.mark.parametrize(
    ("value", "free", "message"),
    [
        ("8443", True, "must not be 8443"),
        ("18443", False, "in use"),
        ("443", True, "from 1024"),
        ("65536", True, "from 1024"),
        ("18443; rm", True, "from 1024"),
        ("0018443", True, "from 1024"),
    ],
)
def test_adversarial_port_refused(value: str, free: bool, message: str) -> None:
    with pytest.raises(runner.E2EError, match=message):
        runner.choose_port({"PM_E2E_HTTPS_PORT": value}, lambda _: free)


# AC4 adversarial: no PM_* or COMPOSE_* value of the shell reaches Compose or the runner
def test_child_environment() -> None:
    polluted = {
        "PATH": "/usr/bin",
        "HOME": "/home/developer",
        "DOCKER_HOST": "unix:///run/docker.sock",
        "PM_DATABASE_URL": "postgresql+psycopg://shared@pm_app_dev",
        "PM_DEV_HTTPS_PORT": "8443",
        "PM_IMAGE_TAG": "local",
        "COMPOSE_PROJECT_NAME": "pm-app",
        "COMPOSE_FILE": "deploy/compose/compose.yaml",
        "COMPOSE_PROFILES": "dev",
    }
    assert runner.child_environment(polluted) == {
        "PATH": "/usr/bin",
        "HOME": "/home/developer",
        "DOCKER_HOST": "unix:///run/docker.sock",
    }


# AC4: the env file of a run: the throwaway database with verify-full, new passwords, mode 600
def test_env_file(tmp_path: Path) -> None:
    current = _run(tmp_path)
    passwords = {"owner": "owner-secret", "runtime": "runtime-secret"}
    values = runner.env_values(current, passwords, "172.29.40")
    ca_file = str(tmp_path / "tls/ca.pem")
    for name, role in (("PM_DATABASE_URL", "pm_e2e_runtime"), ("PM_MIGRATION_DATABASE_URL", "")):
        url = values[name]
        assert url.startswith(f"postgresql+psycopg://{role or 'postgres'}:")
        assert "@db:5432/pm_e2e?" in url
        assert url.endswith(f"?sslmode=verify-full&sslrootcert={ca_file}")
    assert "runtime-secret" in values["PM_DATABASE_URL"]
    assert "owner-secret" not in values["PM_DATABASE_URL"]
    assert values["PM_DATABASE_CA_FILE"] == ca_file
    assert values["PM_DEV_HTTPS_PORT"] == "18443"
    assert values["PM_E2E_POSTGRES_IMAGE"] == postgres_test_image()
    assert values["PM_RUNTIME_DATABASE_ROLE"] == "pm_e2e_runtime"
    # Packet 034 (AT-108 session expiry): the API minimum idle limit, for the e2e stack only
    assert values["PM_SESSION_IDLE_SECONDS"] == "60"
    # Packet 082: the e2e stack runs comment deploy step 2 (the comment journey)
    assert values["PM_COMMENTS_ENABLED"] == "true"
    path = tmp_path / "e2e.env"
    runner.write_env_file(path, values)
    assert path.stat().st_mode & 0o777 == 0o600
    assert path.read_text("utf-8").count("\n") == len(values)


# AC4: the smoke test never reads the developer's env file, `.dev-certs/` or the mkcert root
def test_never_reads_developer_files() -> None:
    for path in _smoke_test_files():
        assert DEVELOPER_FILES.findall(path.read_text("utf-8")) == [], path
    makefile = (ROOT / "Makefile").read_text("utf-8")
    recipe = makefile.split("\ne2e-dev:", 1)[1].split("\n\n", 1)[0]
    assert recipe.strip() == "uv run python e2e/run_e2e.py"


# AC4: every Compose command names the project of the run, both files and the env file of the run
def test_compose_command(tmp_path: Path) -> None:
    command = runner.compose_command(_run(tmp_path), "ps")
    assert command[:4] == ["docker", "compose", "--project-name", PROJECT]
    assert command[4:8] == [
        "--file",
        str(ROOT / "deploy/compose/compose.yaml"),
        "--file",
        str(E2E / "compose.e2e.yaml"),
    ]
    assert command[8:] == ["--env-file", str(tmp_path / "e2e.env"), "ps"]


# Packet 016 AC5: the server does not log the failed statement of the runtime role step
def test_runtime_role_sql() -> None:
    sql = runner.runtime_role_sql("0123abcd")
    assert sql.splitlines() == [
        "SET log_min_error_statement = panic;",
        "CREATE ROLE pm_e2e_runtime LOGIN PASSWORD '0123abcd';",
    ]


# Packet 016 AC5: a failed runtime role step names no password, also when psql echoes the
# statement, and the password still goes to psql on standard input only
def test_runtime_role_error_hides_password(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    password = "5ec7e75ec7e75ec7e75ec7e75ec7e75ec7e75ec7e75ec7e7"
    calls: list[tuple[list[str], str | None]] = []

    def failing(command, step, *, timeout=0, stdin=None, check=True):
        calls.append((list(command), stdin))
        echo = f"LINE 2: CREATE ROLE pm_e2e_runtime LOGIN PASSWORD '{password}';"
        raise runner.E2EError(f"{step} failed with exit status 3\nERROR: syntax\n{echo}")

    monkeypatch.setattr(runner, "execute", failing)
    with pytest.raises(runner.E2EError) as caught:
        runner.create_runtime_role(_run(tmp_path), password)
    message = str(caught.value)
    assert password not in message
    assert "runtime role failed with exit status 3" in message and "<password>" in message
    assert caught.value.__cause__ is None and caught.value.__suppress_context__
    ((command, stdin),) = calls
    assert password not in " ".join(command) and password in (stdin or "")


# AC4, AC6: the runner gets the run's URL and CA, the host user, and no certificate bypass
def test_runner_command(tmp_path: Path) -> None:
    command = runner.runner_command(_run(tmp_path), 1001, 1002)
    text = " ".join(command)
    assert f"--label com.docker.compose.project={PROJECT}" in text
    # Review round 2: the run's own network, not the host network
    assert f"--network {PROJECT}_pm" in text and "host" not in command
    assert "--user 1001:1002" in text
    assert "--env PM_E2E_BASE_URL=https://pm.localhost:18443" in text
    assert "--env PM_E2E_PORT=18443" in text and "--env PM_E2E_PROXY_HOST=proxy-dev" in text
    assert f"--volume {tmp_path / 'tls/ca.pem'}:/run/pm-e2e/ca.pem:ro" in text
    # Review round 3: only the result folder of this run, never the shared parent
    assert f"--volume {E2E / 'test-results' / RUN_ID}:/e2e/test-results" in text
    assert f"--volume {E2E / 'test-results'}:" not in text
    assert command[-1] == f"pm-app-e2e-playwright:e2e-{RUN_ID}"
    assert certificate_bypass_problems(text) == []


# Packet 063: the arguments after `--` go to `playwright test`, after the image, as separate
# list items. `make e2e-dev` gives none.
def test_runner_command_passes_playwright_arguments(tmp_path: Path) -> None:
    args = ("--project", "manual-sessions", "--repeat-each", "5")
    command = runner.runner_command(runner.Run(RUN_ID, 18443, tmp_path, args), 1001, 1002)
    image = f"pm-app-e2e-playwright:e2e-{RUN_ID}"
    assert command[command.index(image) + 1 :] == list(args)
    assert runner.runner_command(_run(tmp_path), 1001, 1002)[-1] == image


def test_main_passes_playwright_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(runner, "smoke_test", lambda _environ, args: calls.append(args) or 0)
    assert runner.main(["--", "--project", "manual-sessions"]) == 0
    assert runner.main([]) == 0
    assert calls == [["--project", "manual-sessions"], []]


# Packet 063 adversarial: --clean refuses Playwright arguments, and an argument with shell text
# stays one list item (no shell runs it)
def test_adversarial_playwright_arguments(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(runner, "clean_all", lambda: 0)
    with pytest.raises(SystemExit) as refused:
        runner.main(["--clean", "--", "--project", "x"])
    assert refused.value.code == 2
    text = "-g=$(touch /tmp/p063); rm -rf /"
    command = runner.runner_command(runner.Run(RUN_ID, 18443, tmp_path, (text,)), 1001, 1002)
    assert command[-1] == text


@pytest.fixture
def e2e_model(tmp_path: Path) -> dict:
    require_compose_cli(os.environ)
    current = _run(tmp_path)
    passwords = {"owner": "o-placeholder", "runtime": "r-placeholder"}
    runner.write_env_file(current.env_file, runner.env_values(current, passwords, "172.29.77"))
    command = runner.compose_command(current, "--profile", "dev", "config", "--format", "json")
    output = run(command, check=False, env=compose_environment())
    assert output.returncode == 0, output.stderr
    return json.loads(output.stdout)


# AC4: the e2e model: its own project, the throwaway database and certificates, the run's port
def test_e2e_compose_model(e2e_model: dict, tmp_path: Path) -> None:
    services = e2e_model["services"]
    assert e2e_model["name"] == PROJECT
    # Packet 104: the dev profile also starts the job worker.
    assert set(services) == {"db", "dex", "api-dev", "web-dev", "proxy-dev", "worker"}
    assert ".dev-certs" not in json.dumps(e2e_model)
    (ca,) = [v for v in services["api-dev"]["volumes"] if v["target"] == "/etc/pm-app/dev-ca.pem"]
    assert ca["source"] == str(tmp_path / "tls/ca.pem")
    sources = {v["target"]: v["source"] for v in services["proxy-dev"]["volumes"]}
    assert sources == {
        "/etc/nginx/tls/cert.pem": str(tmp_path / "tls/cert.pem"),
        "/etc/nginx/tls/key.pem": str(tmp_path / "tls/key.pem"),
    }
    ports = [(p["host_ip"], p["published"], p["target"]) for p in services["proxy-dev"]["ports"]]
    assert ports == [("127.0.0.1", "18443", 18443)]
    assert services["api-dev"]["environment"]["PM_OIDC_ISSUER"] == "https://pm.localhost:18443/dex"
    # Packet 034: the env file of the run sets the short idle limit of the e2e stack
    assert services["api-dev"]["environment"]["PM_SESSION_IDLE_SECONDS"] == "60"
    # Packet 082: comment deploy step 2 on the e2e stack
    assert services["api-dev"]["environment"]["PM_COMMENTS_ENABLED"] == "true"
    assert all(service["image"].endswith(f":e2e-{RUN_ID}") for service in _built(services))


# Packet 171 AC1: only the e2e proxy keeps one HTTP/2 connection for more than the 1000 requests
# of the nginx default, so no GOAWAY falls inside a page load of a test.
def test_e2e_proxy_keeps_connections_past_default_request_limit(e2e_model: dict) -> None:
    (config,) = e2e_model["services"]["proxy-dev"]["configs"]
    assert config["target"] == "/etc/nginx/conf.d/zz-e2e-keepalive.conf"
    content = e2e_model["configs"][config["source"]]["content"]
    assert content.strip() == "keepalive_requests 1000000;"
    assert "keepalive_requests" not in (ROOT / "deploy/nginx/nginx.conf").read_text("utf-8")
    assert "configs" not in json.dumps(e2e_model["services"]["api-dev"])


# Packet 108 (AC5): throwaway data, so the E2E server runs without durability.
E2E_NON_DURABLE_OPTIONS = (
    "fsync=off",
    "synchronous_commit=off",
    "full_page_writes=off",
    "wal_level=minimal",
    "max_wal_senders=0",
)


# AC4: the database is a PostgreSQL 17 test container with TLS, data on tmpfs, no port
def test_e2e_database_service(e2e_model: dict, tmp_path: Path) -> None:
    database = e2e_model["services"]["db"]
    assert database["image"] == postgres_test_image()
    assert database["image"].startswith("postgres:17.")
    assert database["tmpfs"] == ["/var/lib/postgresql/data"]
    assert "ports" not in database
    assert "ssl=on" in database["command"][0]
    command = " ".join(database["command"][0].split())
    for option in E2E_NON_DURABLE_OPTIONS:
        assert f"-c {option} " in f"{command} ", option
    (certs,) = database["volumes"]
    assert certs["source"] == str(tmp_path / "db-tls") and certs["read_only"] is True


def _built(services: dict) -> list[dict]:
    return [service for service in services.values() if "build" in service]


# AC5: the cleanup runs after a failed step, a stalled step and an interrupt
@pytest.mark.parametrize(
    ("error", "status"),
    [
        (runner.E2EError("migrate failed"), 1),
        (subprocess.TimeoutExpired(["docker"], 1), 1),
        (KeyboardInterrupt(), 130),
    ],
    ids=["failed-step", "timeout", "interrupt"],
)
def test_cleanup_runs_after_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, error: BaseException, status: int
) -> None:
    calls: list[tuple[str, bool]] = []

    def failing_steps(current: object) -> int:
        raise error

    def fake_cleanup(current: object, failed: bool) -> list[str]:
        calls.append((current.project, failed))  # type: ignore[attr-defined]
        return []

    monkeypatch.setattr(runner, "check_tools", lambda: None)
    monkeypatch.setattr(runner, "new_run", lambda environ: _run(tmp_path))
    monkeypatch.setattr(runner, "run_steps", failing_steps)
    monkeypatch.setattr(runner, "cleanup", fake_cleanup)
    signals: dict[int, object] = {}
    monkeypatch.setattr(
        runner.signal, "signal", lambda number, handler: signals.update({number: handler})
    )
    assert runner.smoke_test({}) == status
    assert calls == [(PROJECT, True)]


# AC5: a leftover object fails a passing run, and the output says how to remove it
def test_leftover_check(capsys: pytest.CaptureFixture[str]) -> None:
    assert runner.report(0, ["network abc123"], Path("/results/run")) == 1
    output = capsys.readouterr().out
    assert "make e2e-clean" in output and "network abc123" in output
    assert runner.report(0, [], Path("/results/run")) == 0
    assert (
        "no container, network, volume, image tag or folder of the run remains"
        in capsys.readouterr().out
    )


# AC5 adversarial: `make e2e-clean` selects only smoke test projects and tags, never `pm-app`
def test_clean_selects_only_e2e_projects() -> None:
    labels = [
        "pm-app",
        "",
        f"{PROJECT}",
        f"{PROJECT} ",
        "pm-app-e2e-xyz",
        "pm-app-e2e-",
        "fonrex",
        "pm-app-e2e-fedcba987654",
    ]
    assert runner.e2e_projects(labels) == [PROJECT, "pm-app-e2e-fedcba987654"]
    references = [
        "pm-app:local",
        "pm-app-proxy-dev:local",
        f"pm-app:e2e-{RUN_ID}",
        f"pm-app-e2e-playwright:e2e-{RUN_ID}",
        f"postgres:e2e-{RUN_ID}",
        "pm-app:e2e-latest",
        f"pm-app-web-dev:e2e-{RUN_ID}",
    ]
    assert runner.e2e_tags(references) == [
        f"pm-app-e2e-playwright:e2e-{RUN_ID}",
        f"pm-app-web-dev:e2e-{RUN_ID}",
        f"pm-app:e2e-{RUN_ID}",
    ]


# AC6: no file of the smoke test turns off the certificate check
def test_no_certificate_bypass() -> None:
    for path in _smoke_test_files():
        assert certificate_bypass_problems(path.read_text("utf-8")) == [], path
    script = (E2E / "run-tests.sh").read_text("utf-8")
    assert 'certutil -A -d "sql:$database" -n pm-app-e2e-throwaway-ca -t "C,,"' in script
    assert "ssl.create_default_context(cafile=" in (E2E / "run_e2e.py").read_text("utf-8")
    assert "context.minimum_version = ssl.TLSVersion.TLSv1_2" in (E2E / "run_e2e.py").read_text(
        "utf-8"
    )


# AC6 adversarial: a configuration that turns off the certificate check is detected
@pytest.mark.parametrize(
    "line",
    [
        "    ignoreHTTPSErrors: true,",
        '    launchOptions: { args: ["--ignore-certificate-errors"] },',
        "process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';",
    ],
)
def test_adversarial_certificate_bypass_detected(line: str) -> None:
    changed = CONFIG.read_text("utf-8").replace("    baseURL,", f"    baseURL,\n{line}")
    assert certificate_bypass_problems(changed) != []


# AC10: `make test` and CI do not run the smoke test. Packet 016 AC1: only the `E2E` workflow
# runs it. `ci.yml` still does not name it, and no other workflow runs it
def test_e2e_not_in_make_test_or_ci() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text("utf-8")
    assert 'testpaths = ["tests", "api/tests"]' in pyproject
    assert not list(E2E.rglob("test_*.py")) and not list(E2E.rglob("*_test.py"))
    makefile = (ROOT / "Makefile").read_text("utf-8")
    for target in ("sync", "lint", "test", "security", "precommit"):
        recipe = makefile.split(f"\n{target}:", 1)[1].split("\n\n", 1)[0]
        # `make security` audits the e2e lock file only. It installs and runs nothing.
        recipe = recipe.replace("npm --prefix e2e audit --audit-level=high", "")
        assert "e2e" not in recipe and "playwright" not in recipe.lower(), target
    ci = (ROOT / ".github/workflows/ci.yml").read_text("utf-8").lower()
    assert "e2e" not in ci and "playwright" not in ci
    workflows = sorted((ROOT / ".github/workflows").glob("*.y*ml"))
    for workflow in [path for path in workflows if path.name != "e2e.yml"]:
        # The Dependabot file list names e2e/ files. No other workflow runs the smoke test.
        text = workflow.read_text("utf-8").lower()
        assert "make e2e" not in text and "run_e2e" not in text, workflow
        assert "playwright" not in text, workflow
    web = json.loads((ROOT / "web/package.json").read_text("utf-8"))
    assert not any("playwright" in name for name in web.get("devDependencies", {}))


# AC11: one result line per test with its time, and the failure files in e2e/test-results
def test_report_and_failure_files(capsys: pytest.CaptureFixture[str]) -> None:
    config = CONFIG.read_text("utf-8")
    assert 'reporter: [["list"]],' in config
    assert 'outputDir: "./test-results/playwright",' in config
    assert 'trace: "retain-on-failure",' in config
    assert 'screenshot: "only-on-failure",' in config
    assert runner.RESULTS == E2E / "test-results"
    results = E2E / "test-results" / RUN_ID
    assert runner.report(1, [], results) == 1
    # Review round 3: the message names the folder of this run, not the shared parent
    assert f"Traces, screenshots and stack.log of this run are in {results}" in (
        capsys.readouterr().out
    )


# AC11: the failure files and the installed packages stay out of git
def test_failure_paths_are_ignored() -> None:
    paths = ["e2e/test-results/trace.zip", "e2e/playwright-report/index.html"]
    paths.append("e2e/node_modules/@playwright/test/package.json")
    result = subprocess.run(  # nosec B603 B607 - fixed arguments
        ["git", "check-ignore", *paths], capture_output=True, text=True, cwd=ROOT, check=False
    )
    assert result.stdout.split() == paths


# AC7-AC9: one worker, and the walk-through runs after the sign-in test
def test_playwright_projects() -> None:
    config = CONFIG.read_text("utf-8")
    assert "workers: 1," in config and "forbidOnly: true," in config
    assert '{ name: "sign-in", testMatch: "sign-in.spec.ts" },' in config
    assert 'dependencies: ["sign-in"]' in config
    for name in ("sign-in", "walk-through", "back-after-sign-out", "leak-check"):
        assert (E2E / "tests" / f"{name}.spec.ts").is_file(), name
    # Review round 4: the Back test runs only after its negative control passes
    assert '{ name: "leak-check", testMatch: "leak-check.spec.ts" },' in config
    assert 'dependencies: ["leak-check"],' in config


# AC7-AC9: the tests use roles, labels and text, and no fixed wait
def test_tests_use_roles_and_no_sleep() -> None:
    for path in sorted((E2E / "tests").glob("*.ts")):
        text = path.read_text("utf-8")
        assert "waitForTimeout" not in text and "setTimeout" not in text, path
        assert ".locator(" not in text.replace('.locator("body")', ""), path
        assert "$(" not in text and "querySelector" not in text, path


# DEC-11: Playwright is pinned exactly, with Chromium only, and the runner image is pinned
def playwright_pin_problems(package: dict, lock: dict) -> list[str]:
    """Empty when Playwright is pinned exactly on the 1.65 line (DEC-38) and the lock file has
    the same version. Packet 016 AC8: a Dependabot patch update on the 1.65 line passes.
    Packet 063: @axe-core/playwright is the one other package, pinned exactly on the 4.14 line."""
    version = package.get("devDependencies", {}).get("@playwright/test", "")
    axe = package.get("devDependencies", {}).get("@axe-core/playwright", "")
    problems = []
    if list(package.get("devDependencies", {})) != ["@axe-core/playwright", "@playwright/test"]:
        problems.append(f"devDependencies {package.get('devDependencies')}")
    if "dependencies" in package:
        problems.append("dependencies")
    if not PLAYWRIGHT_LINE.fullmatch(version):
        problems.append(f"@playwright/test {version!r} is not an exact 1.65 version")
    if not AXE_LINE.fullmatch(axe):
        problems.append(f"@axe-core/playwright {axe!r} is not an exact 4.14 version")
    versions = {name: lock[name].get("version") for name in lock if name}
    expected = {name: version for name in PLAYWRIGHT_LOCK_ENTRIES}
    expected[AXE_LOCK_ENTRIES[0]] = axe
    # axe-core must meet the range that the locked @axe-core/playwright entry records (round 3).
    core = str(versions.get(AXE_LOCK_ENTRIES[1]))
    wanted = lock.get(AXE_LOCK_ENTRIES[0], {}).get("dependencies", {}).get("axe-core", "")
    meets = AXE_LINE.fullmatch(core) is not None and satisfies(core, wanted)
    expected[AXE_LOCK_ENTRIES[1]] = core if meets else f"a version in {wanted!r}"
    if versions != expected:
        problems.append(f"lock file {versions}")
    # Packet 063 round 2: the root entry of the lock file records the dev dependencies of
    # package.json. npm ci refuses a lock file whose root disagrees, so the guard checks it too.
    root = lock.get("", {})
    if root.get("devDependencies") != package.get("devDependencies") or "dependencies" in root:
        wanted = package.get("devDependencies")
        problems.append(f"lock file root {root.get('devDependencies')} != {wanted}")
    return problems


def _version(text: str) -> tuple[int, int, int] | None:
    match = re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", text)
    return None if match is None else (int(match[1]), int(match[2]), int(match[3]))


def satisfies(version: str, wanted: str) -> bool:
    """Packet 063 round 3: the npm range forms that the e2e lock file uses: an exact version,
    `~x.y.z` (same major and minor, patch at least z) and `^x.y.z` (same major, at least x.y.z).
    Any other form fails, so a new form needs a review."""
    found = _version(version)
    exact = _version(wanted)
    if found is None:
        return False
    if exact is not None:
        return found == exact
    low = _version(wanted[1:])
    if low is None or wanted[0] not in "~^":
        return False
    same = found[:2] == low[:2] if wanted[0] == "~" else found[0] == low[0]
    return same and found >= low


def _playwright_files() -> tuple[dict, dict]:
    package = json.loads((E2E / "package.json").read_text("utf-8"))
    return package, json.loads((E2E / "package-lock.json").read_text("utf-8"))["packages"]


def test_playwright_pinned_exactly() -> None:
    assert playwright_pin_problems(*_playwright_files()) == []
    dockerfile = (E2E / "Dockerfile").read_text("utf-8")
    # Review round 2: the full Chromium. The headless shell has no back-forward cache.
    assert "npx playwright install --with-deps --no-shell chromium" in dockerfile
    assert '    channel: "chromium",' in CONFIG.read_text("utf-8")


def _set_playwright(package: dict, lock: dict, version: str, lock_version: str) -> None:
    package["devDependencies"]["@playwright/test"] = version
    lock[""]["devDependencies"]["@playwright/test"] = version
    for name in PLAYWRIGHT_LOCK_ENTRIES:
        lock[name]["version"] = lock_version


# Packet 016 AC8: a Dependabot patch update on the 1.65 line passes
@pytest.mark.parametrize("version", ["1.65.3", "1.65.10"])
def test_playwright_pin_accepts_a_patch_update(version: str) -> None:
    package, lock = _playwright_files()
    _set_playwright(package, lock, version, version)
    assert playwright_pin_problems(package, lock) == []


# Packet 016 AC8 adversarial: a range, another line or a lock file that disagrees fails
@pytest.mark.parametrize(
    ("version", "lock_version"),
    [
        ("^1.65.2", "1.65.2"),
        ("~1.65.2", "1.65.2"),
        ("1.66.0", "1.66.0"),
        ("2.0.0", "2.0.0"),
        ("1.65.3", "1.65.2"),
        ("1.65", "1.65"),
        ("1.65.3-beta.1", "1.65.3-beta.1"),
    ],
    ids=["caret", "tilde", "minor", "major", "lock-behind", "no-patch", "prerelease"],
)
def test_adversarial_playwright_pin_drift_detected(version: str, lock_version: str) -> None:
    package, lock = _playwright_files()
    _set_playwright(package, lock, version, lock_version)
    assert playwright_pin_problems(package, lock) != []


# Packet 063 adversarial: a range, another line, a lock file that disagrees, an unpinned
# axe-core or a third package fails. Each case: the file, the entry and the new version (None
# removes the entry).
AXE = "@axe-core/playwright"
AXE_LOCK = "node_modules/@axe-core/playwright"


@pytest.mark.parametrize(
    ("where", "entry", "version"),
    [
        ("package", AXE, "^4.14.1"),
        ("package", AXE, "4.15.0"),
        ("lock", AXE_LOCK, "4.14.0"),
        ("lock", "node_modules/axe-core", "4.15.0"),
        ("package", "axe-core", "4.14.1"),
        ("lock", "node_modules/left-pad", "1.3.0"),
        ("package", AXE, None),
    ],
    ids=["caret", "minor", "lock-behind", "core-minor", "third-package", "extra-lock", "missing"],
)
def test_adversarial_axe_pin_drift_detected(where: str, entry: str, version: str | None) -> None:
    package, lock = _playwright_files()
    if where == "package" and version is None:
        package["devDependencies"].pop(entry)
    elif where == "package":
        package["devDependencies"][entry] = version
    else:
        lock[entry] = {**lock.get(entry, {}), "version": version}
    assert playwright_pin_problems(package, lock) != []


# Packet 063 round 2 adversarial: a root entry of the lock file that disagrees with package.json
@pytest.mark.parametrize(
    ("entry", "version"),
    [
        (AXE, "^4.14.1"),
        (AXE, "4.14.0"),
        ("@playwright/test", "1.65.1"),
        (AXE, None),
        ("axe-core", "4.14.1"),
    ],
    ids=["axe-range", "axe-older", "playwright-older", "axe-missing", "extra-package"],
)
def test_adversarial_lock_root_drift_detected(entry: str, version: str | None) -> None:
    package, lock = _playwright_files()
    root = lock[""]["devDependencies"]
    if version is None:
        root.pop(entry)
    else:
        root[entry] = version
    assert playwright_pin_problems(package, lock) != []


# Packet 063 round 3: the version check of axe-core against the recorded range
@pytest.mark.parametrize(
    ("version", "wanted", "result"),
    [
        ("4.14.1", "~4.14.1", True),
        ("4.14.9", "~4.14.1", True),
        ("4.14.0", "~4.14.1", False),
        ("4.15.0", "~4.14.1", False),
        ("4.15.0", "^4.14.1", True),
        ("5.0.0", "^4.14.1", False),
        ("4.14.1", "4.14.1", True),
        ("4.14.2", "4.14.1", False),
        ("4.14.1", ">=4.14.1", False),
        ("4.14", "~4.14.1", False),
    ],
)
def test_satisfies(version: str, wanted: str, result: bool) -> None:
    assert satisfies(version, wanted) is result


# Packet 063 round 3 adversarial: an axe-core under the minimum of the recorded range fails
def test_adversarial_axe_core_below_range_detected() -> None:
    package, lock = _axe_fixture("4.14.1", "~4.14.1", "4.14.0")
    assert playwright_pin_problems(package, lock) != []


# Packet 063 round 4: fixed metadata for the range logic, so the tests do not depend on the
# versions of the live lock file. `test_playwright_pinned_exactly` checks the real lock file.
def _axe_fixture(adapter: str, core_range: str, core: str) -> tuple[dict, dict]:
    package = {"devDependencies": {"@axe-core/playwright": adapter, "@playwright/test": "1.65.2"}}
    lock = {
        "": {"devDependencies": dict(package["devDependencies"])},
        "node_modules/@axe-core/playwright": {
            "version": adapter,
            "dependencies": {"axe-core": core_range},
        },
        "node_modules/axe-core": {"version": core},
    }
    for name in PLAYWRIGHT_LOCK_ENTRIES:
        lock[name] = {"version": "1.65.2"}
    return package, lock


# Packet 063: a Dependabot patch update of @axe-core/playwright and axe-core passes
def test_axe_pin_accepts_a_patch_update() -> None:
    assert playwright_pin_problems(*_axe_fixture("4.14.2", "~4.14.1", "4.14.3")) == []


# Packet 063 round 4: a patch of the adapter that raises the minimum of axe-core. The old
# axe-core fails, and the axe-core that meets the new minimum passes.
def test_adapter_patch_raises_the_axe_core_minimum() -> None:
    assert playwright_pin_problems(*_axe_fixture("4.14.3", "~4.14.3", "4.14.1")) != []
    assert playwright_pin_problems(*_axe_fixture("4.14.3", "~4.14.3", "4.14.3")) == []


def runner_base_problems(dockerfile: str) -> list[str]:
    """The runner image uses pinned images only, and a Node 22 trixie-slim base, as the root
    Dockerfile. Packet 016 AC8: Dependabot updates the two files in separate PRs, so the
    exact image may differ for a while."""
    problems = pin_problems(dockerfile)
    images = [image for image in external_images(dockerfile) if not image.startswith("docker/")]
    if len(images) != 1 or not NODE_IMAGE.fullmatch(images[0]):
        problems.append(f"base images {images}")
    root = external_images((ROOT / "Dockerfile").read_text("utf-8"))
    syntax = [image for image in external_images(dockerfile) if image.startswith("docker/")]
    if not set(syntax) <= set(root):
        problems.append(f"BuildKit frontend {syntax} is not the one of the root Dockerfile")
    return problems


# AC14 (packet 015), packet 016 AC8: a pinned Node 22 base image and the root frontend
def test_runner_base_image() -> None:
    assert runner_base_problems((E2E / "Dockerfile").read_text("utf-8")) == []
    dockerfile = (E2E / "Dockerfile").read_text("utf-8")
    newer = re.sub(r"node:22\.[0-9]+\.[0-9]+", "node:22.99.0", dockerfile)
    assert runner_base_problems(newer) == [], "a Node 22 update must pass"


# Packet 016 AC8 adversarial: another Node line, a missing digest or another image fails
@pytest.mark.parametrize(
    ("pattern", "replacement"),
    [
        (r"node:22\.", "node:24."),
        (r"(FROM node:\S+)@sha256:[0-9a-f]{64}", r"\1"),
        (r"-trixie-slim", "-alpine"),
        (r"FROM node:\S+", "FROM mcr.microsoft.com/playwright:v1.65.2-noble"),
    ],
    ids=["node-24", "no-digest", "alpine", "other-image"],
)
def test_adversarial_runner_base_image_drift_detected(pattern: str, replacement: str) -> None:
    dockerfile = (E2E / "Dockerfile").read_text("utf-8")
    changed = re.sub(pattern, replacement, dockerfile, count=1)
    assert changed != dockerfile
    assert runner_base_problems(changed) != []


# ---- review round 2: the cleanup never stops early and never reports a false success ----

OTHER_PROJECT = "pm-app"  # the developer's stack: `make e2e-clean` must never touch it


class FakeHost:
    """A fake Docker host behind `run_e2e.execute`. It answers the cleanup commands, records the
    step names, and fails a step once (`fail_once`) or always (`fail_always`)."""

    def __init__(self, project: str = PROJECT, tag: str = f"e2e-{RUN_ID}") -> None:
        self.objects = {
            "container": {"c1": project, "c-dev": OTHER_PROJECT},
            "network": {"n1": project, "n-dev": OTHER_PROJECT},
            "volume": {"v1": project},
        }
        self.tags = {f"{repository}:{tag}" for repository in runner.REPOSITORIES}
        self.tags.add("pm-app:local")
        self.stuck_tags: set[str] = set()
        self.steps: list[str] = []
        self.fail_once: dict[str, BaseException] = {}
        self.fail_always: dict[str, BaseException] = {}
        self.hooks: dict[str, object] = {}

    def __call__(self, command, step, *, timeout=0, stdin=None, check=True):
        self.steps.append(step)
        if step in self.hooks:
            self.hooks[step]()  # type: ignore[operator]
        if step in self.fail_always:
            raise self.fail_always[step]
        if step in self.fail_once:
            raise self.fail_once.pop(step)
        returncode, stdout, stderr = self._answer(list(command))
        if check and returncode != 0:
            raise runner.E2EError(f"{step} failed with exit status {returncode}")
        return subprocess.CompletedProcess(command, returncode, stdout, stderr)

    def _answer(self, command: list[str]) -> tuple[int, str, str]:
        kinds = {"ps": "container", "network": "network", "volume": "volume"}
        verb = command[1]
        if verb == "image":
            return self._image(command)
        if verb == "rm":
            return self._remove("container", command[4:])
        if verb in ("network", "volume") and command[2] == "rm":
            items = [item for item in command[3:] if not item.startswith("--")]
            return self._remove(kinds[verb], items)
        if "--format" in command:  # the label listing of `make e2e-clean`
            labels = self.objects[kinds[verb]].values()
            return 0, "".join(f"{label}\n" for label in labels), ""
        if "--quiet" in command:
            project = command[-1].split("=", 2)[2]
            items = [i for i, p in self.objects[kinds[verb]].items() if p == project]
            return 0, "\n".join(items), ""
        if verb == "compose" and "down" in command:  # removes the objects of its project
            project = command[command.index("--project-name") + 1]
            for kind in self.objects.values():
                for item in [i for i, p in kind.items() if p == project]:
                    kind.pop(item)
        return 0, "", ""  # runner removal, compose down, compose logs

    def _remove(self, kind: str, items: list[str]) -> tuple[int, str, str]:
        for item in items:
            self.objects[kind].pop(item, None)
        return 0, "", ""

    def _image(self, command: list[str]) -> tuple[int, str, str]:
        if command[2] == "ls":
            return 0, "".join(f"{tag}\n" for tag in sorted(self.tags)), ""
        tag = command[3]
        if command[2] == "inspect":
            return (0, "[]", "") if tag in self.tags else (1, "", f"Error: No such image: {tag}")
        if tag in self.stuck_tags:
            return 1, "", "conflict: unable to remove repository reference"
        self.tags.discard(tag)
        return 0, "", ""

    def project_objects(self, project: str = PROJECT) -> list[str]:
        return [i for kind in self.objects.values() for i, p in kind.items() if p == project]


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> FakeHost:
    fake = FakeHost()
    monkeypatch.setattr(runner, "execute", fake)
    monkeypatch.setattr(runner, "RESULTS", tmp_path / "results")
    return fake


def _run_with_folder(tmp_path: Path) -> object:
    folder = tmp_path / "run"
    folder.mkdir()
    (folder / "e2e.env").write_text("PM_E2E_POSTGRES_PASSWORD=secret\n", "utf-8")
    (folder / "tls").mkdir()
    (folder / "tls" / "ca.pem").write_text("certificate\n", "utf-8")
    return runner.Run(RUN_ID, 18443, folder)


def _assert_teardown_finished(host: FakeHost, current: object) -> None:
    """Every Docker step ran after the failed one, and nothing of the run remains."""
    for step in ("runner removal", "down", "container list", "network list", "volume list"):
        assert step in host.steps, step
    assert host.project_objects() == []
    assert host.tags == {"pm-app:local"}
    assert not current.folder.exists()  # type: ignore[attr-defined]
    assert host.project_objects(OTHER_PROJECT) == ["c-dev", "n-dev"]


# Review round 2, finding 1: a failed or stalled step is recorded, and every later step runs
@pytest.mark.parametrize(
    ("step", "error", "message"),
    [
        ("container list", runner.E2EError("Cannot connect to the Docker daemon"), "container"),
        ("down", subprocess.TimeoutExpired(["docker", "compose"], 10), "compose down failed"),
        ("runner removal", OSError("docker: not found"), "runner removal failed"),
    ],
    ids=["listing-error", "timeout", "os-error"],
)
def test_cleanup_continues_after_a_failed_step(
    host: FakeHost, tmp_path: Path, step: str, error: BaseException, message: str
) -> None:
    current = _run_with_folder(tmp_path)
    host.fail_once[step] = error
    remaining = runner.cleanup(current, failed=False)
    _assert_teardown_finished(host, current)
    assert len(remaining) == 1 and message in remaining[0], remaining


# Review round 2, finding 1: a failed write of stack.log stops nothing
def test_cleanup_continues_after_a_log_write_error(host: FakeHost, tmp_path: Path) -> None:
    blocked = tmp_path / "not-a-folder"
    blocked.write_text("a file, so mkdir below it fails\n", "utf-8")
    runner.RESULTS = blocked / "results"
    current = _run_with_folder(tmp_path)
    remaining = runner.cleanup(current, failed=True)
    assert host.steps[0] == "runner removal"  # mkdir failed before `compose logs`
    _assert_teardown_finished(host, current)
    assert [item.split(":")[0] for item in remaining] == ["stack log failed"]


# Review round 2, finding 1: SIGTERM and SIGINT during the cleanup wait. Every step still runs,
# the run fails, and the handlers are back afterwards.
@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGINT], ids=["sigterm", "sigint"])
def test_cleanup_defers_a_signal(host: FakeHost, tmp_path: Path, number: int) -> None:
    current = _run_with_folder(tmp_path)
    before = signal.getsignal(number)
    host.hooks["runner removal"] = lambda: os.kill(os.getpid(), number)
    remaining = runner.cleanup(current, failed=False)
    _assert_teardown_finished(host, current)
    assert remaining == [f"signal {int(number)} came during the cleanup and waited"]
    assert signal.getsignal(number) is before


# Review round 2, findings 1 and 4: a folder that cannot be removed is reported, not hidden
def test_cleanup_reports_a_folder_that_remains(
    host: FakeHost, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current = _run_with_folder(tmp_path)

    def refuse(path: Path) -> None:
        raise PermissionError(f"Permission denied: {path}")

    monkeypatch.setattr(runner.shutil, "rmtree", refuse)
    remaining = runner.cleanup(current, failed=False)
    assert host.project_objects() == [] and host.tags == {"pm-app:local"}
    assert f"temporary folder {current.folder}" in remaining  # type: ignore[attr-defined]
    assert any(item.startswith("temporary folder removal failed") for item in remaining)
    assert runner.report(0, remaining, current.results) == 1  # type: ignore[attr-defined]


# Review round 2, finding 4: an object that cannot be checked counts as remaining
def test_cleanup_reports_an_unchecked_kind_and_tag(host: FakeHost, tmp_path: Path) -> None:
    current = _run_with_folder(tmp_path)
    host.fail_always["volume list"] = runner.E2EError("Cannot connect to the Docker daemon")
    host.stuck_tags.add(f"pm-app:e2e-{RUN_ID}")
    remaining = runner.cleanup(current, failed=False)
    assert f"volumes of {PROJECT}: not checked (E2EError: Cannot connect to the Docker daemon)" in (
        remaining
    )
    assert f"image pm-app:e2e-{RUN_ID}" in remaining
    assert not current.folder.exists()  # type: ignore[attr-defined]


def _temporary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    temporary = tmp_path / "tmp"
    temporary.mkdir()
    (temporary / f"pm-app-e2e-{RUN_ID}").mkdir()
    (temporary / "other-folder").mkdir()
    monkeypatch.setattr(runner.tempfile, "gettempdir", lambda: str(temporary))
    return temporary


# Review round 2, finding 4: `make e2e-clean` lists again after the removal and passes only on an
# empty host. It never touches the developer's `pm-app` objects or the `local` tags.
def test_clean_all_passes_on_an_empty_host(
    host: FakeHost, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    temporary = _temporary(monkeypatch, tmp_path)
    assert runner.clean_all() == 0
    assert host.project_objects() == [] and host.tags == {"pm-app:local"}
    assert host.project_objects(OTHER_PROJECT) == ["c-dev", "n-dev"]
    assert sorted(path.name for path in temporary.iterdir()) == ["other-folder"]
    assert host.steps.count("label list") == 6  # three listings before and three after


# Review round 2, finding 4: a removal that fails makes `make e2e-clean` fail with the list
@pytest.mark.parametrize("failure", ["stuck-tag", "folder", "second-listing"])
def test_clean_all_fails_when_something_remains(
    host: FakeHost,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: str,
) -> None:
    temporary = _temporary(monkeypatch, tmp_path)
    expected = {
        "stuck-tag": f"image pm-app-web-dev:e2e-{RUN_ID}",
        "folder": f"temporary folder {temporary / f'pm-app-e2e-{RUN_ID}'}",
        "second-listing": "second listing of containers failed: E2EError: daemon gone",
    }[failure]
    if failure == "stuck-tag":
        host.stuck_tags.add(f"pm-app-web-dev:e2e-{RUN_ID}")
    elif failure == "folder":
        monkeypatch.setattr(runner.shutil, "rmtree", lambda path: (_ for _ in ()).throw(OSError()))
    else:
        host.hooks["images"] = lambda: host.fail_always.setdefault(
            "label list", runner.E2EError("daemon gone")
        )
    assert runner.clean_all() == 1
    assert expected in capsys.readouterr().out
    assert host.project_objects(OTHER_PROJECT) == ["c-dev", "n-dev"]


# Review round 2, finding 2: only the Back project drops Playwright's default switch
# --disable-back-forward-cache, all tests use the full Chromium (the headless shell has no
# back-forward cache), and the Back test waits for the commit, not for a load event.
# Packet 034: the AT-108 project also drops it (tests/test_e2e_at108.py).
def test_back_project_allows_the_back_forward_cache() -> None:
    config = CONFIG.read_text("utf-8")
    switch = 'ignoreDefaultArgs: ["--disable-back-forward-cache"]'
    assert config.count(switch) == 2
    back = config.split('name: "back-after-sign-out"', 1)[1].split("\n    },", 1)[0]
    assert switch in back
    at108 = config.split('name: "at108"', 1)[1].split("\n    },", 1)[0]
    assert switch in at108
    assert '    channel: "chromium",' in config
    spec = (E2E / "tests/back-after-sign-out.spec.ts").read_text("utf-8")
    assert 'page.goBack({ waitUntil: "commit" })' in spec
    assert 'devtools.on("Page.backForwardCacheNotUsed"' in spec
    assert '"BackForwardCacheDisabledByCommandLine",' in spec
    assert '"BackForwardCacheDisabledForDelegate",' in spec
    assert spec.count("await page.goto(") == 2  # the list and the board as full page loads


# ---- review round 3 ----


# Review round 3, finding 1: a failed Docker listing at the start of `make e2e-clean` stops
# nothing. The other listings still run, the folders with the credentials still go, and the
# command exits 1 with the failed listing named.
def test_clean_all_continues_after_a_failed_container_listing(
    host: FakeHost,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    temporary = _temporary(monkeypatch, tmp_path)
    host.fail_once["label list"] = runner.E2EError("Cannot connect to the Docker daemon")
    assert runner.clean_all() == 1
    output = capsys.readouterr().out
    assert "first listing of containers failed: E2EError: Cannot connect" in output
    # The network and volume listings still found the project, so it is gone completely.
    assert host.project_objects() == []
    assert host.tags == {"pm-app:local"}
    assert sorted(path.name for path in temporary.iterdir()) == ["other-folder"]
    assert host.project_objects(OTHER_PROJECT) == ["c-dev", "n-dev"]


# Review round 3, finding 1: a failed image listing at the start still removes the projects and
# the folders. The tags stay, the second listing names them, and the command exits 1.
def test_clean_all_continues_after_a_failed_image_listing(
    host: FakeHost,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    temporary = _temporary(monkeypatch, tmp_path)
    host.fail_once["images"] = runner.E2EError("Cannot connect to the Docker daemon")
    assert runner.clean_all() == 1
    output = capsys.readouterr().out
    assert "first listing of images failed: E2EError: Cannot connect" in output
    assert f"image pm-app:e2e-{RUN_ID}" in output
    assert host.project_objects() == []
    assert sorted(path.name for path in temporary.iterdir()) == ["other-folder"]
    assert host.project_objects(OTHER_PROJECT) == ["c-dev", "n-dev"]


# Review round 3, finding 1: the folders need no Docker. With every Docker listing failing,
# `make e2e-clean` still removes them, and it exits 1 with each failed listing named.
def test_clean_all_removes_folders_without_docker(
    host: FakeHost,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    temporary = _temporary(monkeypatch, tmp_path)
    host.fail_always["label list"] = runner.E2EError("no daemon")
    host.fail_always["images"] = runner.E2EError("no daemon")
    assert runner.clean_all() == 1
    output = capsys.readouterr().out
    for stage in ("first", "second"):
        for kind in ("containers", "networks", "volumes", "images"):
            assert f"{stage} listing of {kind} failed: E2EError: no daemon" in output
    assert sorted(path.name for path in temporary.iterdir()) == ["other-folder"]


# Review round 3, finding 2: two runs get different result folders under e2e/test-results
def test_each_run_has_its_own_results_folder(tmp_path: Path) -> None:
    first = runner.Run("0123456789ab", 18443, tmp_path / "a")
    second = runner.Run("fedcba987654", 18444, tmp_path / "b")
    assert first.results == E2E / "test-results" / "0123456789ab"
    assert second.results == E2E / "test-results" / "fedcba987654"
    assert first.results != second.results
    assert first.results.parent == second.results.parent == runner.RESULTS
    command = runner.runner_command(second, 1001, 1001)
    assert f"{second.results}:/e2e/test-results" in command
    assert not any(str(first.results) in argument for argument in command)


# Review round 3, finding 2: stack.log goes into the result folder of the run, not the parent
def test_stack_log_goes_into_the_run_folder(host: FakeHost, tmp_path: Path) -> None:
    current = _run_with_folder(tmp_path)
    other = runner.Run("fedcba987654", 18444, tmp_path / "other")
    other.results.mkdir(parents=True)
    (other.results / "stack.log").write_text("the log of another run\n", "utf-8")
    runner.save_stack_log(current)
    assert (current.results / "stack.log").is_file()  # type: ignore[attr-defined]
    assert not (runner.RESULTS / "stack.log").exists()
    assert (other.results / "stack.log").read_text("utf-8") == "the log of another run\n"


# ---- review round 4: the N-017 leak check covers the signed-in user bar ----

SUPPORT = E2E / "tests/support.ts"
LEAKS = E2E / "tests/leaks.ts"
WEB_SOURCE = ROOT / "web/src"
# The constants of support.ts with the signed-in-only texts, and the web source file of each.
SIGNED_IN_ONLY = {
    "SIGNED_IN_PREFIX": "App.tsx",
    "SIGN_OUT": "App.tsx",
    "SIGN_OUT_FAILED": "App.tsx",
    "CREATE_PROJECT": "ProjectList.tsx",
    "CREATE_TASK": "Board.tsx",
    "ALL_PROJECTS": "Board.tsx",
    "MY_TASKS": "App.tsx",  # packet 024: the user-bar link
    "SEARCH_PROJECTS": "SearchForm.tsx",  # packet 037: the user-bar search form
    "TEAM_BOARDS": "App.tsx",  # packet 076: the user-bar link to the team boards
}


def _support_constants() -> dict[str, str]:
    text = SUPPORT.read_text("utf-8")
    return dict(re.findall(r'^export const ([A-Z_]+) = "([^"]+)";$', text, re.M))


def _leak_check_names(text: str) -> set[str]:
    body = text.split("export function signedInOnlyTexts", 1)[1].split("\n}\n", 1)[0]
    return set(re.findall(r"^\s+([A-Za-z_.()]+),$", body, re.M))


# Review round 4 (N-017): each signed-in-only constant is the text that the app renders, so the
# leak check and the steps match the real page. A renamed control in web/src fails this test.
def test_signed_in_texts_match_the_app() -> None:
    constants = _support_constants()
    assert set(SIGNED_IN_ONLY) <= set(constants)
    for name, source in SIGNED_IN_ONLY.items():
        rendered = (WEB_SOURCE / source).read_text("utf-8")
        assert constants[name] in rendered, (name, source)
    roles = (WEB_SOURCE / "api.ts").read_text("utf-8")
    support = SUPPORT.read_text("utf-8")
    for label in re.findall(r'^  [a-z_]+: "([^"]+)",$', roles.split("ROLE_LABELS", 1)[1], re.M)[:3]:
        assert f'"{label}")' in support, label  # each role label of the app is a USERS role


# Review round 4 (N-017): the leak check forbids the user bar (prefix, name, e-mail address, role
# label), the "Sign out" control and the screen controls, next to the session data
def test_leak_check_covers_the_user_bar() -> None:
    names = _leak_check_names(LEAKS.read_text("utf-8"))
    assert names == {
        "signedInText(person)",
        "person.username",
        "person.email",
        "person.role",
        *SIGNED_IN_ONLY,
    }
    back = (E2E / "tests/back-after-sign-out.spec.ts").read_text("utf-8")
    assert "forbidden = forbiddenTexts(person, secrets);" in back
    assert "const leaks = leakingReports(reports, forbidden);" in back
    assert "secrets.some(" not in back
    control = (E2E / "tests/leak-check.spec.ts").read_text("utf-8")
    assert "const forbidden = forbiddenTexts(person, []);" in control
    assert "expect(leakingReports(reports, forbidden)).not.toEqual([]);" in control
    assert "expect(leakingReports(reports, forbidden)).toEqual([]);" in control


# Review round 4 adversarial: a leak check without the user bar texts is detected
@pytest.mark.parametrize("name", ["SIGNED_IN_PREFIX", "person.username", "person.role", "SIGN_OUT"])
def test_adversarial_missing_user_bar_text_detected(name: str) -> None:
    changed = LEAKS.read_text("utf-8").replace(f"    {name},\n", "", 1)
    assert changed != LEAKS.read_text("utf-8")
    assert name not in _leak_check_names(changed)


# ---- packet 022: pull the pinned images before the stack starts ----

# Synthetic references only. The real pins live in the Compose file and the Dockerfiles, so a
# Dependabot update of a pin never breaks these tests (Codex round 1).
DIGEST = "@sha256:" + "0" * 64
DEX_IMAGE = f"ghcr.io/dexidp/dex:v0.0.0{DIGEST}"
PULL_PROFILES = ["--profile", "dev", "--profile", "migrate", "--profile", "operator"]


def compose_dex_image() -> str:
    """The Dex reference exactly as deploy/compose/compose.yaml writes it."""
    services = yaml.safe_load((ROOT / "deploy/compose/compose.yaml").read_text("utf-8"))["services"]
    return str(services["dex"]["image"])


def _model(**services: dict) -> dict:
    return {"name": PROJECT, "services": services}


def _built_service(image: str) -> dict:
    return {"build": {"context": str(ROOT)}, "image": image}


class FakeCompose:
    """A fake `run_e2e.execute` for the pull step. It answers `config` with a model."""

    def __init__(self, model: object, returncode: int = 0, stderr: str = "") -> None:
        self.stdout = model if isinstance(model, str) else json.dumps(model)
        self.returncode, self.stderr = returncode, stderr
        self.calls: list[tuple[list[str], str, int]] = []

    def __call__(self, command, step, *, timeout=runner.STEP_TIMEOUT, stdin=None, check=True):
        self.calls.append((list(command), step, timeout))
        if "config" in command:
            return subprocess.CompletedProcess(command, self.returncode, self.stdout, self.stderr)
        return subprocess.CompletedProcess(command, 0, "", "")


# Packet 022 AC2: the real e2e model of the run, with the profiles of the build. The list is the
# PostgreSQL 17 test image and the pinned Dex image, exactly as the Compose files write them.
@pytest.fixture
def e2e_full_model(tmp_path: Path) -> dict:
    require_compose_cli(os.environ)
    current = _run(tmp_path)
    passwords = {"owner": "o-placeholder", "runtime": "r-placeholder"}
    runner.write_env_file(current.env_file, runner.env_values(current, passwords, "172.29.77"))
    command = runner.compose_command(current, *runner.PROFILES, "config", "--format", "json")
    output = run(command, check=False, env=compose_environment())
    assert output.returncode == 0, output.stderr
    return json.loads(output.stdout)


def test_pulled_images_of_the_e2e_model(e2e_full_model: dict) -> None:
    dex = compose_dex_image()
    assert runner.pulled_images(e2e_full_model) == {"db": postgres_test_image(), "dex": dex}
    # The pins are by digest, whatever version Dependabot moves them to.
    for image in (dex, postgres_test_image()):
        assert runner.PINNED_REFERENCE.fullmatch(image), image
    assert runner.repository(dex) == "ghcr.io/dexidp/dex"
    # Every other service of the run is built under the run's tag.
    built = {name for name, service in e2e_full_model["services"].items() if "build" in service}
    assert built == {"api-dev", "web-dev", "proxy-dev", "migrate", "operator", "worker"}


# Packet 022 AC2: a new pinned service without `build` is in the list with no code change
def test_pulled_images_selects_every_service_without_build() -> None:
    model = _model(
        api=_built_service(f"pm-app:e2e-{RUN_ID}"),
        mailpit={"image": f"axllent/mailpit:v0.0.0{DIGEST}"},
        dex={"image": DEX_IMAGE},
    )
    assert runner.pulled_images(model) == {
        "dex": DEX_IMAGE,
        "mailpit": f"axllent/mailpit:v0.0.0{DIGEST}",
    }
    assert runner.pulled_images({"name": PROJECT}) == {}


# Packet 022 AC4 adversarial: a reference without a full digest is refused, and the service named
@pytest.mark.parametrize(
    "image",
    [
        "ghcr.io/dexidp/dex:v0.0.0",
        "ghcr.io/dexidp/dex:latest",
        "ghcr.io/dexidp/dex",
        "ghcr.io/dexidp/dex:v0.0.0@sha256:" + "0" * 63,
        "ghcr.io/dexidp/dex:v0.0.0@sha256:" + "A" * 64,
        "ghcr.io/dexidp/dex:v0.0.0@sha512:" + "0" * 64,
        "ghcr.io/dexidp/dex:v0.0.0@sha256:" + "0" * 64 + "\n",
        "@sha256:" + "0" * 64,
        "",
    ],
    ids=[
        "tag-only",
        "latest",
        "no-tag",
        "short-digest",
        "upper-case",
        "sha512",
        "trailing-newline",
        "no-name",
        "empty",
    ],
)
def test_adversarial_reference_without_digest_refused(image: str) -> None:
    model = _model(db={"image": postgres_test_image()}, dex={"image": image})
    with pytest.raises(runner.E2EError, match="refused to pull the image of service 'dex'"):
        runner.pulled_images(model)
    with pytest.raises(runner.E2EError, match="service 'idp'"):
        runner.pulled_images(_model(idp={"image": image}))


# Packet 022 AC3 adversarial: an image of a repository that the run builds is never pulled, also
# with a digest and without a `build` key
@pytest.mark.parametrize("repository", list(runner.REPOSITORIES))
def test_adversarial_built_repository_refused(repository: str) -> None:
    model = _model(rogue={"image": f"{repository}:e2e-{RUN_ID}{DIGEST}"})
    with pytest.raises(runner.E2EError, match="service 'rogue': the run builds it"):
        runner.pulled_images(model)
    # A built service with the same image is skipped, not pulled.
    assert runner.pulled_images(_model(api=_built_service(f"{repository}:e2e-{RUN_ID}"))) == {}


def test_repository_name() -> None:
    assert runner.repository(DEX_IMAGE) == "ghcr.io/dexidp/dex"
    assert runner.repository("ghcr.io/dexidp/dex:v0.0.0") == "ghcr.io/dexidp/dex"
    assert runner.repository(f"registry.local:5000/pm-app{DIGEST}") == "registry.local:5000/pm-app"
    assert runner.repository(f"pm-app:e2e-{RUN_ID}") == "pm-app"


# Packet 022 AC3, AC5: one Compose pull of the selected services, with --ignore-buildable, the
# profiles of the build, the pull time limit and a named step in the log
def test_pull_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    model = _model(
        db={"image": postgres_test_image()},
        dex={"image": DEX_IMAGE},
        **{"api-dev": _built_service(f"pm-app:e2e-{RUN_ID}")},
    )
    fake = FakeCompose(model)
    monkeypatch.setattr(runner, "execute", fake)
    current = _run(tmp_path)
    runner.pull_images(current)
    (config, config_step, _), (pull, pull_step, timeout) = fake.calls
    assert config == runner.compose_command(current, *PULL_PROFILES, "config", "--format", "json")
    assert config_step == "image list"
    assert pull == runner.compose_command(
        current, *PULL_PROFILES, "pull", "--ignore-buildable", "--quiet", "db", "dex"
    )
    assert (pull_step, timeout) == ("image pull", runner.PULL_TIMEOUT)
    assert runner.STEP_TIMEOUT < runner.PULL_TIMEOUT <= runner.BUILD_TIMEOUT
    output = capsys.readouterr().out
    assert output.startswith("[e2e] pull the pinned images that the run does not build\n")
    assert f"[e2e]   dex: {DEX_IMAGE}\n" in output and "api-dev" not in output


# Packet 022 AC4: a refused reference stops the step before any pull
def test_pull_refuses_before_any_pull(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeCompose(_model(db={"image": postgres_test_image()}, dex={"image": "dex:v2"}))
    monkeypatch.setattr(runner, "execute", fake)
    with pytest.raises(runner.E2EError, match="service 'dex': no @sha256: digest"):
        runner.pull_images(_run(tmp_path))
    assert [step for _, step, _ in fake.calls] == ["image list"]


# Packet 022: with no image to pull, the step runs no `compose pull`, which would pull everything
def test_pull_skips_an_empty_list(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeCompose(_model(api=_built_service(f"pm-app:e2e-{RUN_ID}")))
    monkeypatch.setattr(runner, "execute", fake)
    runner.pull_images(_run(tmp_path))
    assert [step for _, step, _ in fake.calls] == ["image list"]


# Packet 022 AC5 adversarial: a failed `config` names the step and never shows the model, which
# holds the passwords of the run
def test_adversarial_image_list_error_hides_the_model(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    secret = "5ec7e75ec7e75ec7e75ec7e75ec7e75e"
    leaked = {"services": {"db": {"environment": {"POSTGRES_PASSWORD": secret}}}}
    fake = FakeCompose(leaked, returncode=15, stderr='service "dex" refers to undefined network')
    monkeypatch.setattr(runner, "execute", fake)
    with pytest.raises(runner.E2EError) as caught:
        runner.pull_images(_run(tmp_path))
    message = str(caught.value)
    assert message.startswith("image list failed with exit status 15\n")
    assert "undefined network" in message and secret not in message
    assert [step for _, step, _ in fake.calls] == ["image list"]


# Packet 022 AC5 adversarial: output that is not a JSON model names the step and shows nothing
@pytest.mark.parametrize(
    "stdout",
    [
        "",
        "PM_E2E_POSTGRES_PASSWORD=5ec7e7",
        "[]",
        '"text"',
        "null",
        '{"services": []}',
        '{"services": {"db": "PM_E2E_POSTGRES_PASSWORD=5ec7e7"}}',
    ],
)
def test_adversarial_image_list_without_json(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stdout: str
) -> None:
    monkeypatch.setattr(runner, "execute", FakeCompose(stdout))
    with pytest.raises(runner.E2EError, match="^image list: ") as caught:
        runner.pull_images(_run(tmp_path))
    assert "5ec7e7" not in str(caught.value)


# Packet 022 AC1: the pull step runs after the build and before every step that starts a container
def test_pull_runs_before_the_stack(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    steps: list[str] = []
    for name in ("make_certificates", "write_env_file", "create_runtime_role"):
        monkeypatch.setattr(runner, name, lambda *args, name=name: steps.append(name))
    for name in ("build_images", "pull_images", "migrate_and_seed", "start_stack"):
        monkeypatch.setattr(runner, name, lambda *args, name=name: steps.append(name))
    monkeypatch.setattr(runner, "start_database", lambda *args: steps.append("start_database"))
    monkeypatch.setattr(runner, "run_playwright", lambda *args: steps.append("playwright") or 0)
    monkeypatch.setattr(runner, "env_values", lambda *args: {})
    assert runner.run_steps(_run(tmp_path)) == 0
    assert steps == [
        "make_certificates",
        "write_env_file",
        "build_images",
        "pull_images",
        "start_database",
        "create_runtime_role",
        "migrate_and_seed",
        "start_stack",
        "playwright",
    ]


# Packet 022 AC6: the stack start, `migrate` and `dev-seed` keep `--pull never`
def test_later_steps_keep_pull_never(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeCompose(_model())
    monkeypatch.setattr(runner, "execute", fake)
    monkeypatch.setattr(runner, "https_status", lambda *args: 200)
    current = _run(tmp_path)
    runner.migrate_and_seed(current)
    runner.start_stack(current)
    assert [step for _, step, _ in fake.calls] == ["migrate", "dev-seed", "stack start"]
    for command, step, _ in fake.calls:
        position = command.index("--pull")
        assert command[position + 1] == "never", step
        assert command.count("--pull") == 1, step


# Packet 022 AC7: a pulled image is never an image tag of the run, so the cleanup and
# `make e2e-clean` never remove it
def test_pulled_images_are_not_run_tags(tmp_path: Path) -> None:
    pulled = [compose_dex_image(), postgres_test_image()]
    assert not set(pulled) & set(_run(tmp_path).image_tags())
    references = [*pulled, *(image.split("@", 1)[0] for image in pulled)]
    assert runner.e2e_tags(references) == []


# ---- packet 022, Codex round 2: a failed or stalled pull step stops the run ----

PULL_PASSWORD = "0bad5ec7e70bad5ec7e70bad5ec7e70bad5ec7e70bad5ec7"


class FailingPull(FakeCompose):
    """`config` answers with the model. One step (`image list` or `image pull`) fails: with an
    exit status, or with `subprocess.TimeoutExpired` as `subprocess.run` raises it."""

    def __init__(self, step: str, error: BaseException | None) -> None:
        super().__init__(_model(db={"image": postgres_test_image()}, dex={"image": DEX_IMAGE}))
        self.failing_step, self.error = step, error

    def __call__(self, command, step, *, timeout=runner.STEP_TIMEOUT, stdin=None, check=True):
        if step != self.failing_step:
            return super().__call__(command, step, timeout=timeout, stdin=stdin, check=check)
        self.calls.append((list(command), step, timeout))
        if self.error is not None:
            raise self.error
        stderr = "Error response from daemon: manifest unknown"
        if check:  # the error path of the real `execute`
            raise runner.E2EError(f"{step} failed with exit status 1\n{stderr}")
        return subprocess.CompletedProcess(command, 1, "", stderr)


def _smoke_test_with(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake: FailingPull
) -> tuple[int, list[str], list[tuple[str, bool]]]:
    """Run the real `smoke_test` and `run_steps` with a fake Docker host. Return the status, the
    later steps that started, and the cleanup calls."""
    started: list[str] = []
    cleanups: list[tuple[str, bool]] = []
    current = runner.Run(RUN_ID, 18443, tmp_path / "run")
    current.folder.mkdir()
    monkeypatch.setattr(runner, "execute", fake)
    monkeypatch.setattr(runner, "check_tools", lambda: None)
    monkeypatch.setattr(runner, "new_run", lambda environ: current)
    monkeypatch.setattr(runner, "make_certificates", lambda folder: None)
    monkeypatch.setattr(runner, "build_images", lambda run: None)
    monkeypatch.setattr(runner.secrets, "token_hex", lambda size: PULL_PASSWORD)
    for name in ("start_database", "create_runtime_role", "migrate_and_seed", "start_stack"):
        monkeypatch.setattr(runner, name, lambda *args, name=name: started.append(name))
    monkeypatch.setattr(runner, "run_playwright", lambda run: started.append("playwright") or 0)

    def fake_cleanup(run: object, failed: bool) -> list[str]:
        cleanups.append((run.project, failed))  # type: ignore[attr-defined]
        return []

    monkeypatch.setattr(runner, "cleanup", fake_cleanup)
    monkeypatch.setattr(runner.signal, "signal", lambda number, handler: None)
    return runner.smoke_test({}), started, cleanups


# Packet 022 AC5 (Codex round 2): a failed pull, a stalled pull and a stalled `config` each stop
# the run before the database or the stack starts. The run log names the step, shows no password
# and no command line, and the cleanup still runs with `failed=True`.
@pytest.mark.parametrize(
    ("step", "error", "message"),
    [
        ("image pull", None, "image pull failed with exit status 1\nError response from daemon"),
        (
            "image pull",
            subprocess.TimeoutExpired(["docker", "compose", "pull"], runner.PULL_TIMEOUT),
            f"image pull timed out after {runner.PULL_TIMEOUT} s",
        ),
        ("image list", None, "image list failed with exit status 1\nError response from daemon"),
        (
            "image list",
            subprocess.TimeoutExpired(["docker", "compose", "config"], runner.STEP_TIMEOUT),
            f"image list timed out after {runner.STEP_TIMEOUT} s",
        ),
    ],
    ids=["pull-exit-status", "pull-timeout", "list-exit-status", "list-timeout"],
)
def test_failed_pull_step_stops_the_run(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    step: str,
    error: BaseException | None,
    message: str,
) -> None:
    fake = FailingPull(step, error)
    status, started, cleanups = _smoke_test_with(monkeypatch, tmp_path, fake)
    output = capsys.readouterr().out
    assert status == 1
    assert started == []  # no database, runtime role, migrate, dev-seed, stack or Playwright
    assert cleanups == [(PROJECT, True)]
    assert f"[e2e] error: {message}" in output
    assert "[e2e] FAILED." in output
    assert [s for _, s, _ in fake.calls][-1] == step
    assert PULL_PASSWORD not in output
    assert "Command '" not in output and "--env-file" not in output
    if step == "image pull":
        assert fake.calls[-1][2] == runner.PULL_TIMEOUT


# Packet 022 AC4 (Codex round 2): a refused reference also stops the run before the database
# starts, and the cleanup runs
def test_refused_reference_stops_the_run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = FailingPull("none", None)
    fake.stdout = json.dumps(_model(dex={"image": "ghcr.io/dexidp/dex:v0.0.0"}))
    status, started, cleanups = _smoke_test_with(monkeypatch, tmp_path, fake)
    output = capsys.readouterr().out
    assert (status, started, cleanups) == (1, [], [(PROJECT, True)])
    assert "[e2e] error: refused to pull the image of service 'dex': no @sha256: digest" in output
    assert [s for _, s, _ in fake.calls] == ["image list"]


# ---- packet 070: the purge channel (AT-64.8, AT-64.10) ----

PURGE_OUTPUT = "notifications-purge: deleted 1 notifications, published 1 inbox events\n"


class FakeChannelHost:
    """`execute` of the purge channel: psql prints the aged count, the operator its summary."""

    def __init__(self) -> None:
        self.calls: list[tuple[list[str], str, str | None]] = []

    def __call__(self, command, step, *, timeout=0, stdin=None, check=True):
        self.calls.append((list(command), step, stdin))
        stdout = "1\n" if step == "notification ageing" else PURGE_OUTPUT
        return subprocess.CompletedProcess(list(command), 0, stdout, "")


def _request(run: object, name: str, body: object) -> Path:
    run.channel.mkdir(parents=True, exist_ok=True)  # type: ignore[attr-defined]
    run.channel_host.mkdir(parents=True, exist_ok=True)  # type: ignore[attr-defined]
    path = run.channel / name  # type: ignore[attr-defined]
    path.write_text(body if isinstance(body, str) else json.dumps(body), "utf-8")
    return path


# Packet 070 AC2: only `make e2e-dev` mounts the channel. The measurement runner gets no mount
def test_runner_command_mounts_the_purge_channel(tmp_path: Path) -> None:
    current = _run(tmp_path)
    command = runner.runner_command(current, 1001, 1002, channel=True)
    text = " ".join(command)
    assert f"--volume {tmp_path / 'channel'}:/run/pm-e2e/channel" in text
    assert "--env PM_E2E_CHANNEL=/run/pm-e2e/channel" in text
    assert command[-1] == f"pm-app-e2e-playwright:e2e-{RUN_ID}"
    plain = " ".join(runner.runner_command(current, 1001, 1002))
    assert "channel" not in plain
    assert "channel=True" not in (E2E / "run_measure.py").read_text("utf-8")


# Packet 070 AC2: one request ages the rows of its title with psql and runs the operator purge
def test_purge_channel_answers_a_request(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path)
    request = _request(current, "purge-1.request", {"title": "Purged readable k1"})
    runner.answer_requests(current)
    assert not request.exists()
    answer = json.loads((current.channel / "purge-1.response").read_text("utf-8"))
    assert answer == {"aged": 1, "purge": PURGE_OUTPUT.strip()}
    (age, age_step, sql), (purge, purge_step, _) = host.calls
    assert age_step == "notification ageing" and purge_step == "notifications-purge"
    assert age[age.index("exec") :][:4] == ["exec", "-T", "db", "psql"]
    assert age[age.index("title=Purged readable k1") - 1] == "-v"
    assert sql == runner.AGE_SQL and ":'title'" in sql
    assert purge[-2:] == ["operator", "notifications-purge"]
    assert "PM_ENVIRONMENT=development" in purge
    assert "PM_OIDC_ISSUER=https://pm.localhost:18443/dex" in purge


# Packet 070 AC2: the ageing interval is older than the retention of the purge (NT-03)
def test_age_is_older_than_the_retention() -> None:
    purge = (ROOT / "api/src/pm/modules/notifications/purge.py").read_text("utf-8")
    retention = int(re.search(r"interval '(\d+) hours'", purge)[1])  # type: ignore[index]
    aged = int(re.search(r"interval '(\d+) hours'", runner.AGE_SQL)[1])  # type: ignore[index]
    assert retention == 90 * 24 and aged == 91 * 24


# Packet 070 adversarial: SQL text, a psql meta-command, a newline, extra keys, a long title and
# a non-string title are refused before any command runs
@pytest.mark.parametrize(
    "body",
    [
        {"title": "x'; DELETE FROM notification; --"},
        {"title": "\\! touch /tmp/p070"},
        {"title": "Purged\nreadable"},
        {"title": "Purged readable", "sql": "DELETE FROM task"},
        {"title": "A" * 121},
        {"title": 7},
        ["Purged readable"],
        "not json",
    ],
)
def test_adversarial_purge_request_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, body: object
) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path)
    _request(current, "purge-2.request", body)
    runner.answer_requests(current)
    answer = json.loads((current.channel / "purge-2.response").read_text("utf-8"))
    assert list(answer) == ["error"]
    assert host.calls == []


# Packet 070 adversarial: an oversized request is refused, a file with another name is never
# read, and a failed purge step returns the step name only
def test_adversarial_purge_channel_files(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path)
    _request(current, "big.request", {"title": "A" + " " * runner.CHANNEL_REQUEST_BYTES})
    other = _request(current, "Other.request", {"title": "Purged readable"})
    runner.answer_requests(current)
    assert json.loads((current.channel / "big.response").read_text("utf-8")) == {
        "error": "ValueError: request too large"
    }
    assert other.exists() and not (current.channel / "Other.response").exists()

    def failing(command, step, *, timeout=0, stdin=None, check=True):
        raise runner.E2EError(f"{step} failed with exit status 1\nERROR: details")

    monkeypatch.setattr(runner, "execute", failing)
    _request(current, "purge-3.request", {"title": "Purged readable"})
    runner.answer_requests(current)
    assert json.loads((current.channel / "purge-3.response").read_text("utf-8")) == {
        "error": "E2EError: notification ageing failed with exit status 1"
    }
    assert host.calls == []


# Packet 070 AC2: the host thread answers while Playwright runs and stops after it
def test_purge_channel_thread(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path)
    current.channel.mkdir()  # type: ignore[attr-defined]
    current.channel_host.mkdir()  # type: ignore[attr-defined]
    with runner.PurgeChannel(current) as channel:
        _request(current, "purge-4.request", {"title": "Purged hidden k1"})
        response = current.channel / "purge-4.response"  # type: ignore[attr-defined]
        for _ in range(100):
            if response.exists():
                break
            channel._stop.wait(0.05)
    assert json.loads(response.read_text("utf-8"))["aged"] == 1
    assert not channel._thread.is_alive()


# Packet 070 review round 1 adversarial: a symbolic link as the request is never opened, so the
# host reads no file outside the channel and runs no command
def test_adversarial_symlinked_request_skipped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path / "run")
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"title": "Purged readable"}), "utf-8")
    link = _request(current, "purge-5.request", "placeholder")
    link.unlink()
    link.symlink_to(outside)
    fifo = current.channel / "purge-6.request"  # type: ignore[attr-defined]
    os.mkfifo(fifo)
    runner.answer_requests(current)
    assert host.calls == []
    assert link.is_symlink() and fifo.exists()
    assert sorted(path.name for path in current.channel.iterdir()) == [  # type: ignore[attr-defined]
        "purge-5.request",
        "purge-6.request",
    ]
    assert json.loads(outside.read_text("utf-8")) == {"title": "Purged readable"}


# Packet 070 review round 1 adversarial: a symbolic link planted at the response path or at the
# old temporary path never leads the host to write outside the channel
@pytest.mark.parametrize("planted", ["purge-7.response", "purge-7.partial"])
def test_adversarial_planted_response_link(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, planted: str
) -> None:
    monkeypatch.setattr(runner, "execute", FakeChannelHost())
    current = _run(tmp_path / "run")
    victim = tmp_path / "victim.txt"
    victim.write_text("host file\n", "utf-8")
    _request(current, "purge-7.request", {"title": "Purged readable"})
    (current.channel / planted).symlink_to(victim)  # type: ignore[attr-defined]
    runner.answer_requests(current)
    assert victim.read_text("utf-8") == "host file\n"
    response = current.channel / "purge-7.response"  # type: ignore[attr-defined]
    assert not response.is_symlink() and response.is_file()
    assert json.loads(response.read_text("utf-8"))["aged"] == 1
    assert list(current.channel_host.iterdir()) == []  # type: ignore[attr-defined]


# Packet 070 review round 1 adversarial: a folder at the response path fails the write. The
# request is already gone, so the purge never runs twice, and no temporary file stays
def test_adversarial_response_folder_runs_the_purge_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    host = FakeChannelHost()
    monkeypatch.setattr(runner, "execute", host)
    current = _run(tmp_path)
    request = _request(current, "purge-8.request", {"title": "Purged readable"})
    (current.channel / "purge-8.response").mkdir()  # type: ignore[attr-defined]
    with pytest.raises(OSError):
        runner.answer_requests(current)
    runner.answer_requests(current)
    assert not request.exists()
    assert [step for _, step, _ in host.calls] == ["notification ageing", "notifications-purge"]
    assert list(current.channel_host.iterdir()) == []  # type: ignore[attr-defined]
