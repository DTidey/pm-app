"""Stand-in renderer (JOB-05). It proves the process boundary, not a renderer library.

It reads the dataset on standard input and writes a small document on standard output.
Arguments: <mode> <seconds> <attempt>. Modes: "ok" renders, "crash" aborts (a render crash).
"""

from __future__ import annotations

import ctypes
import os
import signal
import sys
import time

PR_SET_PDEATHSIG = 1


def die_with_parent() -> None:
    """The kernel kills the renderer when the export worker dies, so no orphan keeps rendering."""
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl(PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)
    if os.getppid() == 1:
        os._exit(70)


def main() -> int:
    die_with_parent()
    mode, seconds, attempt = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    data = sys.stdin.buffer.read()
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))
    if mode == "crash":
        os.abort()
    lines = data.count(b"\n")
    sys.stdout.buffer.write(f"%PDF-spike attempt={attempt} rows={lines}\n".encode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
