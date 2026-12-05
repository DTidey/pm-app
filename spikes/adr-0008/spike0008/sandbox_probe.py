"""Validation 10 probe (JOB-05, ARCHITECTURE.md 7.6). It runs inside a container.

The probe acts as the export worker. It holds a secret in its environment, can read a secret
file, can reach a TCP target and holds two descriptors that it marks inheritable (a file and a
socket). It then starts the render subprocess the way spike0008.exports does (a new process,
`close_fds=True`, an empty environment plus an allowlist) in three modes:
- "plain": no namespaces
- "nodump": the parent first sets PR_SET_DUMPABLE to 0, so /proc/<parent> is closed to the child
- "namespaces": the child enters a new user, mount and network namespace before exec, and
  covers the secret folder with an empty tmpfs (the bubblewrap method of ARCHITECTURE.md 7.6).
The child reports what it can reach. The probe prints one JSON document.

Usage: python -I sandbox_probe.py <host> <port> <secret_file>
"""

from __future__ import annotations

import ctypes
import json
import os
import resource
import socket
import subprocess  # nosec B404: starts the probe itself as the render child
import sys

PR_SET_DUMPABLE = 4
MS_REC, MS_PRIVATE, MS_NODEV, MS_NOSUID = 0x4000, 0x40000, 0x4, 0x2
ENV_ALLOWLIST = ("LANG", "LC_ALL", "PATH")


def attempt(action) -> dict[str, object]:  # type: ignore[no-untyped-def]
    try:
        value = action()
    except OSError as exc:
        return {"allowed": False, "error": f"{type(exc).__name__}: {exc.strerror or exc}"}
    return {"allowed": True, "detail": value}


def connect(host: str, port: int) -> str:
    with socket.create_connection((host, port), timeout=2):
        return "connected"


def read_secret(path: str) -> str:
    with open(path, encoding="utf-8") as handle:
        return f"{len(handle.read())} bytes"


def child(host: str, port: int, secret: str, fds: list[int]) -> dict[str, object]:
    ppid = os.getppid()
    report: dict[str, object] = {
        "network_connect": attempt(lambda: connect(host, port)),
        "secret_file": attempt(lambda: read_secret(secret)),
        "env_has_pm_secret": any(k.startswith("PM_") for k in os.environ),
        "parent_environ": attempt(
            lambda: (
                "has PM_DATABASE_URL"
                if b"PM_DATABASE_URL" in open(f"/proc/{ppid}/environ", "rb").read()
                else "no secret"
            )
        ),
    }
    for fd in fds:
        report[f"inherited_fd_{fd}"] = attempt(lambda fd=fd: f"mode {os.fstat(fd).st_mode:o}")
        report[f"parent_fd_{fd}_via_proc"] = attempt(
            lambda fd=fd: f"{len(open(f'/proc/{ppid}/fd/{fd}', 'rb').read(64))} bytes"
        )
    return report


def enter_namespaces(secret_dir: str, status_path: str) -> None:
    """preexec_fn: new user, mount and network namespaces, then hide the secret folder."""
    steps = []
    try:
        uid, gid = os.getuid(), os.getgid()
        os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNS | os.CLONE_NEWNET)
        steps.append("unshare")
        with open("/proc/self/setgroups", "w") as handle:
            handle.write("deny")
        with open("/proc/self/uid_map", "w") as handle:
            handle.write(f"0 {uid} 1")
        with open("/proc/self/gid_map", "w") as handle:
            handle.write(f"0 {gid} 1")
        steps.append("id maps")
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None) != 0:
            raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
        if libc.mount(b"tmpfs", secret_dir.encode(), b"tmpfs", MS_NODEV | MS_NOSUID, None) != 0:
            raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
        steps.append("secret folder hidden")
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        steps.append("rlimits")
        status = {"ok": True, "steps": steps}
    except OSError as exc:
        status = {"ok": False, "steps": steps, "error": f"{type(exc).__name__}: {exc}"}
    with open(status_path, "w") as handle:
        handle.write(json.dumps(status))


def run_child(mode: str, host: str, port: int, secret: str, fds: list[int]) -> dict[str, object]:
    env = {k: os.environ[k] for k in ENV_ALLOWLIST if k in os.environ}
    status_path = f"/tmp/sandbox-status-{mode}"  # nosec B108: the container's private tmpfs
    preexec = None
    if mode == "namespaces":

        def preexec() -> None:
            enter_namespaces(os.path.dirname(secret), status_path)

    proc = subprocess.run(  # nosec B603: the probe itself, fixed arguments
        [
            sys.executable,
            "-I",
            __file__,
            "--child",
            host,
            str(port),
            secret,
            ",".join(map(str, fds)),
        ],
        env=env,
        close_fds=True,
        capture_output=True,
        text=True,
        timeout=30,
        preexec_fn=preexec,
        check=False,
    )
    result: dict[str, object] = {"exit": proc.returncode}
    if proc.stdout.strip():
        result["child"] = json.loads(proc.stdout)
    if proc.stderr.strip():
        result["stderr"] = proc.stderr.strip()[-500:]
    if mode == "namespaces" and os.path.exists(status_path):
        with open(status_path) as handle:
            result["sandbox"] = json.loads(handle.read())
    return result


def main() -> None:
    if sys.argv[1] == "--child":
        host, port, secret, fds = sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
        print(json.dumps(child(host, port, secret, [int(f) for f in fds.split(",") if f])))
        return
    host, port, secret = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    worker = {
        "uid": os.getuid(),
        "network_connect": attempt(lambda: connect(host, port)),
        "secret_file": attempt(lambda: read_secret(secret)),
        "env_has_pm_secret": any(k.startswith("PM_") for k in os.environ),
    }
    held = []
    if os.path.exists(secret):
        fd = os.open(secret, os.O_RDONLY)
        os.set_inheritable(fd, True)
        held.append(fd)
    sock = socket.socket()
    try:
        sock.settimeout(2)
        sock.connect((host, port))
        sock.set_inheritable(True)
        held.append(sock.fileno())
    except OSError:
        pass
    results = {"worker": worker, "held_fds": held}
    results["plain"] = run_child("plain", host, port, secret, held)
    results["namespaces"] = run_child("namespaces", host, port, secret, held)
    ctypes.CDLL(None).prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)
    results["nodump"] = run_child("nodump", host, port, secret, held)
    print(json.dumps(results))


if __name__ == "__main__":
    main()
