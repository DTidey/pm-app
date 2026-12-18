"""Burst clients in a separate process (packet 053): `python -m measure.burst_child`.

In packet 033 the burst clients shared the event loop of the server, so the tool alone could not
rule out a part of the delay. This child runs the same clients in its own process. It reads one
JSON job on standard input and writes one JSON result on standard output. The tokens come on
standard input, never as arguments, and the result holds no token.

Job: {"url": ws URL, "origin": str, "clients": [{"token": str, "topics": [str]}],
      "delays": [seconds] or null, "hold_seconds": float}
Result: {"times": [seconds or null], "open_at_end": [bool], "reloads": int,
         "reload_failures": int, "reload_failures_by_kind": {kind: int}, "errors": int}
Packet 055: `reload_failures` also counts the reloads that raised (`exception`) or did not end
after the close (`unfinished`).
Packet 059: a failed GET has the label of its HTTP status, for example `500`, as in the process
of the tool. A refused or reset GET (`OSError`) has the label `oserror`. The label `status` is gone.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from collections import Counter
from typing import Any
from urllib.parse import urlsplit

from measure import clients
from measure.workload import CSRF_HEADER
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token


class HttpReloads:
    """The web client's reload through HTTP/1.1 on the Uvicorn server of the tool."""

    def __init__(self, url: str) -> None:
        parts = urlsplit(url)
        self.host, self.port = parts.hostname or "127.0.0.1", parts.port or 80
        self.count = 0
        self.failures: Counter[str] = Counter()  # packet 059: the label of each failed GET

    async def get(self, path: str, token: str) -> int:
        reader, writer = await asyncio.open_connection(self.host, self.port)
        try:
            request = (
                f"GET {path} HTTP/1.1\r\nHost: {self.host}:{self.port}\r\n"
                f"Cookie: {SESSION_COOKIE}={token}\r\n{CSRF_HEADER}: {csrf_token(token)}\r\n"
                "Connection: close\r\n\r\n"
            )
            writer.write(request.encode())
            await writer.drain()
            status = (await reader.readline()).split()
            await reader.read()  # the body, until the server closes
            return int(status[1]) if len(status) > 1 and status[1].isdigit() else 0
        finally:
            writer.close()
            await writer.wait_closed()

    async def refetch(self, token: str, topic: str, column: str | None) -> bool:
        """True when a GET failed. Each failed GET is counted here, with its label."""
        failed = False
        for path in clients.reload_paths(topic, column):
            try:
                status = await self.get(path, token)
            except OSError:  # round 3: a refused or reset reload counts as a failure
                if clients.cancelling():  # packet 059: the cleanup counted it as `unfinished`
                    raise asyncio.CancelledError from None
                status = None  # packet 059: no HTTP status, the label `oserror`
            self.count += 1
            if status != 200:
                self.failures["oserror" if status is None else str(status)] += 1
                failed = True
        return failed


async def run(job: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    reloads = HttpReloads(job["url"])
    frames = clients.Frames()
    live = [
        clients.LiveClient(job["url"], job["origin"], c["token"], c["topics"], frames)
        for c in job["clients"]
    ]
    delays = job.get("delays") or [0.0] * len(live)

    async def opened(client: clients.LiveClient, delay: float) -> float | None:
        await asyncio.sleep(delay)
        return await client.open(reloads.refetch)

    times = await asyncio.gather(*(opened(c, d) for c, d in zip(live, delays, strict=True)))
    await asyncio.sleep(max(0.0, job["hold_seconds"] - (time.monotonic() - started)))
    still_open = [client.is_open() for client in live]  # round 3: every client, not only topics
    await asyncio.gather(*(client.close() for client in live))
    failed = Counter(kind for client in live for _, kind in client.failed_loads)
    failed.update(reloads.failures)
    return {
        "times": list(times),
        "open_at_end": still_open,
        "reloads": reloads.count,
        "reload_failures": sum(failed.values()),
        "reload_failures_by_kind": dict(failed),
        "errors": sum(client.errors for client in live),
    }


def main() -> int:
    job = json.loads(sys.stdin.read())
    print(json.dumps(asyncio.run(run(job))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
