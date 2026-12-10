"""Live log lines reach the output of the deployed command -- packet 027 AC11, round 3 finding 3.

`deploy/app/entrypoint.sh` starts `uvicorn --factory pm.main:create_app` with Uvicorn's default
logging configuration. That configuration sets INFO only for the `uvicorn` loggers, and the root
logger has no handler. The test starts the real Uvicorn command line in a child process, with the
deployed arguments, and reads its stderr. pytest's log capture plays no part. Only the summary
interval is shorter, so that the test does not wait 60 seconds.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import socket
import sys
from collections.abc import AsyncIterator

from fastapi import FastAPI

import fake_issuer
from access_support import World
from live_support import live_client
from pm.auth.tokens import csrf_token

LAUNCHER = """
import sys
import pm.live.runtime
pm.live.runtime.SUMMARY_SECONDS = 0.5  # the only change from the deployed command
from uvicorn.main import main
sys.argv = ["uvicorn", "--factory", "pm.main:create_app", "--host", "127.0.0.1",
            "--port", sys.argv[1], "--proxy-headers", "--forwarded-allow-ips", "127.0.0.1",
            "--no-access-log", "--ws-max-size", "16384"]
main()
"""


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


def _environment(database_url: str) -> dict[str, str]:
    environment = {name: value for name, value in os.environ.items() if not name.startswith("PM_")}
    environment.update(
        {
            "PM_DATABASE_URL": database_url,
            "PM_ENVIRONMENT": "test",
            "PM_OIDC_ISSUER": fake_issuer.ISSUER,
            "PM_OIDC_CLIENT_ID": fake_issuer.CLIENT_ID,
            "PM_OIDC_CLIENT_SECRET": fake_issuer.CLIENT_SECRET,
            "PM_OIDC_REDIRECT_URI": fake_issuer.REDIRECT_URI,
        }
    )
    return environment


@contextlib.asynccontextmanager
async def deployed_server(database_url: str) -> AsyncIterator[tuple[str, list[str]]]:
    """The child process and its stderr lines, collected as they come."""
    port = _free_port()
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-c",
        LAUNCHER,
        str(port),
        env=_environment(database_url),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    lines: list[str] = []

    async def collect() -> None:
        assert process.stderr is not None
        async for line in process.stderr:
            lines.append(line.decode(errors="replace"))

    reader = asyncio.create_task(collect())
    try:
        async with asyncio.timeout(30):
            while not any("Application startup complete" in line for line in lines):
                assert process.returncode is None, "".join(lines)
                await asyncio.sleep(0.05)
        yield f"ws://127.0.0.1:{port}/api/v1/live", lines
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), 15)
            except TimeoutError:
                process.kill()
                await process.wait()
        await asyncio.wait_for(reader, 5)


# Finding 3 (AC11): with the deployed command, the summary line and the connection records appear
# on stderr. No line holds the token, the CSRF token, the cookie name or the query string marker.
async def test_live_records_reach_deployed_output(
    app: FastAPI, world: World, identity_urls: tuple[str, str]
) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    marker = "q-marker-4d1c"
    async with deployed_server(identity_urls[1]) as (url, lines):
        async with live_client(f"{url}?token={marker}", token):
            async with asyncio.timeout(15):
                while not any("Live summary: connections=1" in line for line in lines):
                    await asyncio.sleep(0.1)
        async with asyncio.timeout(10):
            while not any("closed (disconnected)" in line for line in lines):
                await asyncio.sleep(0.1)
    output = "".join(lines)
    assert "Live connection" in output and "opened for user" in output, output
    assert '"WebSocket /api/v1/live" [accepted]' in output, output
    for secret in (token, csrf_token(token), "__Host-session", marker):
        assert secret not in output
