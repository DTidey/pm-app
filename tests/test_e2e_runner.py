"""Browser smoke test runner and configuration -- packet 015-e2e-smoke (AC4-AC6, AC10, AC11).

These tests never start the smoke test. They check the functions of `e2e/run_e2e.py`, the
Playwright configuration and the e2e Compose model. `make e2e-dev` runs the real test.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess  # nosec B404 - the tests run git with fixed arguments
import sys
from pathlib import Path

import pytest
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
    assert f"--volume {E2E / 'test-results'}:/e2e/test-results" in text
    assert command[-1] == f"pm-app-e2e-playwright:e2e-{RUN_ID}"
    assert certificate_bypass_problems(text) == []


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
    assert set(services) == {"db", "dex", "api-dev", "web-dev", "proxy-dev"}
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
    assert all(service["image"].endswith(f":e2e-{RUN_ID}") for service in _built(services))


# AC4: the database is a PostgreSQL 17 test container with TLS, data on tmpfs, no port
def test_e2e_database_service(e2e_model: dict, tmp_path: Path) -> None:
    database = e2e_model["services"]["db"]
    assert database["image"] == postgres_test_image()
    assert database["image"].startswith("postgres:17.")
    assert database["tmpfs"] == ["/var/lib/postgresql/data"]
    assert "ports" not in database
    assert "ssl=on" in database["command"][0]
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
    assert runner.report(0, ["network abc123"]) == 1
    output = capsys.readouterr().out
    assert "make e2e-clean" in output and "network abc123" in output
    assert runner.report(0, []) == 0
    assert (
        "no container, network, volume or image tag of the run remains" in capsys.readouterr().out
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


# AC10: `make test` and CI do not run the smoke test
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
    for workflow in (ROOT / ".github/workflows").glob("*.yml"):
        text = workflow.read_text("utf-8").lower()
        assert "e2e" not in text and "playwright" not in text, workflow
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
    assert runner.report(1, []) == 1
    assert f"Traces, screenshots and stack.log are in {E2E / 'test-results'}" in (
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
    for name in ("sign-in", "walk-through", "back-after-sign-out"):
        assert (E2E / "tests" / f"{name}.spec.ts").is_file(), name


# AC7-AC9: the tests use roles, labels and text, and no fixed wait
def test_tests_use_roles_and_no_sleep() -> None:
    for path in sorted((E2E / "tests").glob("*.ts")):
        text = path.read_text("utf-8")
        assert "waitForTimeout" not in text and "setTimeout" not in text, path
        assert ".locator(" not in text.replace('.locator("body")', ""), path
        assert "$(" not in text and "querySelector" not in text, path


# DEC-11: Playwright is pinned exactly, with Chromium only, and the runner image is pinned
def test_playwright_pinned_exactly() -> None:
    package = json.loads((E2E / "package.json").read_text("utf-8"))
    assert package["devDependencies"] == {"@playwright/test": "1.65.2"}
    assert "dependencies" not in package
    lock = json.loads((E2E / "package-lock.json").read_text("utf-8"))["packages"]
    versions = {name: lock[name]["version"] for name in lock if name}
    assert versions == {
        "node_modules/@playwright/test": "1.65.2",
        "node_modules/playwright": "1.65.2",
        "node_modules/playwright-core": "1.65.2",
    }
    dockerfile = (E2E / "Dockerfile").read_text("utf-8")
    # Review round 2: the full Chromium. The headless shell has no back-forward cache.
    assert "npx playwright install --with-deps --no-shell chromium" in dockerfile
    assert '    channel: "chromium",' in CONFIG.read_text("utf-8")
    assert pin_problems(dockerfile) == []
    root_images = set(external_images((ROOT / "Dockerfile").read_text("utf-8")))
    assert set(external_images(dockerfile)) <= root_images


# Review round 2, finding 2: only the Back project drops Playwright's default switch
# --disable-back-forward-cache, all tests use the full Chromium (the headless shell has no
# back-forward cache), and the Back test waits for the commit, not for a load event
def test_back_project_allows_the_back_forward_cache() -> None:
    config = CONFIG.read_text("utf-8")
    switch = 'ignoreDefaultArgs: ["--disable-back-forward-cache"]'
    assert config.count(switch) == 1
    back = config.split('name: "back-after-sign-out"', 1)[1].split("},\n  ],", 1)[0]
    assert switch in back
    assert '    channel: "chromium",' in config
    spec = (E2E / "tests/back-after-sign-out.spec.ts").read_text("utf-8")
    assert 'page.goBack({ waitUntil: "commit" })' in spec
    assert 'devtools.on("Page.backForwardCacheNotUsed"' in spec
    assert '"BackForwardCacheDisabledByCommandLine",' in spec
    assert '"BackForwardCacheDisabledForDelegate",' in spec
    assert spec.count("await page.goto(") == 2  # the list and the board as full page loads
