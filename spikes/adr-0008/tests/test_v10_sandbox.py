"""Validation 10 (R-015, JOB-05): the render subprocess in the deployed container runtime.

The runtime is Docker (ARCHITECTURE.md 12). The probe runs in the application image built from
the repository Dockerfile (`--target app`), with the export-worker limits of ARCHITECTURE.md
7.6 and 12.1: non-root user, read-only root file system, private tmpfs, all capabilities
dropped, no-new-privileges, memory, CPU and process limits. The TCP target is the test
PostgreSQL container, reached through the host gateway, as the worker reaches the database.

Configurations:
- deployed: Docker's default seccomp and AppArmor profiles (the deployed runtime)
- seccomp_unconfined and seccomp_apparmor_unconfined: informative, to find the blocking control
- fallback: the separate render container mechanism of ARCHITECTURE.md 7.6 (`--network none`,
  no secret). This is a mechanism check only. The packet builds no render container.
"""

from __future__ import annotations

import json
import os
import subprocess  # nosec B404: runs the docker command line with fixed arguments
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from spike_support import write_result
from testcontainers.community.postgres import PostgresContainer

REPO_ROOT = Path(__file__).resolve().parents[3]
PROBE_DIR = Path(__file__).resolve().parents[1] / "spike0008"
SECRET_PATH = "/run/secrets/pm_database_password"
LIMITS = [
    "--user",
    "10001:10001",
    "--read-only",
    "--tmpfs",
    "/tmp:rw,size=16m",
    "--cap-drop",
    "ALL",
    "--security-opt",
    "no-new-privileges",
    "--memory",
    "512m",
    "--cpus",
    "1",
    "--pids-limit",
    "128",
]
CONFIGS = {
    "deployed": [],
    "seccomp_unconfined": ["--security-opt", "seccomp=unconfined"],
    "seccomp_apparmor_unconfined": [
        "--security-opt",
        "seccomp=unconfined",
        "--security-opt",
        "apparmor=unconfined",
    ],
}


def docker(*args: str, timeout: float = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,  # nosec B603 B607
        timeout=timeout,
        check=False,
    )


@pytest.fixture(scope="module")
def image() -> Iterator[str]:
    """The application image. SPIKE_SANDBOX_IMAGE reuses an image and skips the build."""
    given = os.environ.get("SPIKE_SANDBOX_IMAGE")
    if given:
        yield given
        return
    tag = f"spike0008-app:{uuid.uuid4().hex[:10]}"
    built = docker("build", "-q", "--target", "app", "-t", tag, str(REPO_ROOT))
    assert built.returncode == 0, built.stderr[-2000:]
    try:
        yield tag
    finally:
        docker("rmi", tag)


def run_probe(
    image: str, extra: list[str], env: list[str], mounts: list[str], target: str, port: str
) -> dict[str, object]:
    name = f"spike0008-probe-{uuid.uuid4().hex[:8]}"
    try:
        done = docker(
            "run",
            "--rm",
            "--name",
            name,
            *LIMITS,
            *extra,
            *env,
            *mounts,
            "-v",
            f"{PROBE_DIR}:/spike:ro",
            "--entrypoint",
            "python",
            image,
            "-I",
            "/spike/sandbox_probe.py",
            target,
            port,
            SECRET_PATH,
            timeout=120,
        )
    finally:
        docker("rm", "-f", name)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def denied(child: dict[str, object], key: str) -> bool:
    value = child[key]
    return isinstance(value, dict) and value["allowed"] is False


def summary(child: dict[str, object]) -> dict[str, object]:
    return {k: (v["allowed"] if isinstance(v, dict) else v) for k, v in child.items()}


def test_render_subprocess_sandbox(image: str, postgres: PostgresContainer, tmp_path: Path) -> None:
    secret = tmp_path / "pm_database_password"
    secret.write_text("spike-fake-secret")  # a fake value: no real credential exists here
    secret.chmod(0o444)
    port = str(postgres.get_exposed_port(5432))
    gateway = ["--add-host", "host.docker.internal:host-gateway"]
    env = ["-e", "PM_DATABASE_URL=postgresql://fake:fake@db/pm"]
    mounts = ["-v", f"{secret}:{SECRET_PATH}:ro"]

    runs = {
        name: run_probe(image, [*gateway, *extra], env, mounts, "host.docker.internal", port)
        for name, extra in CONFIGS.items()
    }
    fallback = run_probe(image, ["--network", "none"], [], [], "172.17.0.1", port)

    deployed = runs["deployed"]
    worker = deployed["worker"]
    assert worker["network_connect"]["allowed"] and worker["secret_file"]["allowed"], (  # type: ignore[index]
        "the control failed: the worker itself must reach the target and the secret"
    )
    held = deployed["held_fds"]
    for name, run in runs.items():
        for mode in ("plain", "namespaces", "nodump"):
            child = run[mode]["child"]  # type: ignore[index]
            for fd in held:  # type: ignore[union-attr]
                assert denied(child, f"inherited_fd_{fd}"), (name, mode, fd)
            assert child["env_has_pm_secret"] is False, (name, mode)
        nodump = run["nodump"]["child"]  # type: ignore[index]
        assert denied(nodump, "parent_environ"), name
    sandbox = deployed["namespaces"]["sandbox"]  # type: ignore[index]
    deployed_child = deployed["namespaces"]["child"]  # type: ignore[index]
    sandbox_runs = (
        bool(sandbox["ok"])
        and denied(deployed_child, "network_connect")
        and denied(deployed_child, "secret_file")
    )
    fallback_child = fallback["plain"]["child"]  # type: ignore[index]
    fallback_ok = (
        denied(fallback_child, "network_connect")
        and denied(fallback_child, "secret_file")
        and fallback["worker"]["secret_file"]["allowed"] is False
    )  # type: ignore[index]

    version = docker("version", "--format", "json").stdout
    info = docker("info", "--format", "{{json .SecurityOptions}}").stdout.strip()
    server = json.loads(version)["Server"]
    write_result(
        "v10",
        {
            "result": "Pass" if sandbox_runs else "Fail",
            "recommendation": None
            if sandbox_runs
            else ("the separate render container of ARCHITECTURE.md 7.6"),
            "docker": {
                "server": server["Version"],
                "components": {c["Name"]: c["Version"] for c in server["Components"]},
                "security_options": json.loads(info),
            },
            "image": "application image, Dockerfile target app"
            if not os.environ.get("SPIKE_SANDBOX_IMAGE")
            else os.environ["SPIKE_SANDBOX_IMAGE"],
            "limits": " ".join(LIMITS),
            "held_fds": held,
            "worker_control": summary(worker),  # type: ignore[arg-type]
            "configs": {
                name: {
                    "namespace_setup": run["namespaces"]["sandbox"],  # type: ignore[index]
                    "plain": summary(run["plain"]["child"]),  # type: ignore[index]
                    "namespaces": summary(run["namespaces"]["child"]),  # type: ignore[index]
                    "nodump": summary(run["nodump"]["child"]),  # type: ignore[index]
                }
                for name, run in runs.items()
            },
            "fallback_network_none": {
                "worker": summary(fallback["worker"]),  # type: ignore[arg-type]
                "render_child": summary(fallback_child),
                "mechanism_ok": fallback_ok,
            },
        },
    )
    assert sandbox_runs or fallback_ok, "neither the sandbox nor the fallback mechanism holds"
