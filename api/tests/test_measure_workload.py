"""The workload driver and the target checks of packet 033 (AC1, AC12-AC14). No Docker.

A fake transport answers each request, so the test reads the request mix and the headers.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import pytest

from measure import database, masking, target
from measure.workload import CSRF_HEADER, Account, Driver, Response
from pm.operator.scale.load import Refused

ORIGIN = "https://pm.test.invalid"
PROJECT = "11111111-1111-4111-8111-111111111111"
TASK = "22222222-2222-4222-8222-222222222222"
CARD = {"id": TASK, "status": "todo"}
DETAIL = {"status": "todo", "workflow_revision": 3, "scope_revision": 2, "detail_revision": 5}


class FakeTransport:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str, dict[str, str], Any]] = []

    async def send(
        self,
        method: str,
        path: str,
        token: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> Response:
        payload = json.loads(body) if body else None
        self.sent.append((method, path, token, headers, payload))
        if path == "/api/v1/me":
            return _json({"csrf_token": f"csrf-{token}"})
        if path.startswith("/api/v1/projects?"):
            return _json({"items": [{"id": PROJECT}]})
        if path.startswith(f"/api/v1/projects/{PROJECT}/board") and "columns" not in path:
            return _json({"columns": [{"items": [dict(CARD)]}]})
        if path == f"/api/v1/tasks/{TASK}" and method == "GET":
            return _json(DETAIL)
        return _json({})


def _json(value: Any) -> Response:
    return Response(200, {}, json.dumps(value).encode())


async def _run(accounts: list[Account], seconds: float = 0.4) -> FakeTransport:
    transport = FakeTransport()
    driver = Driver(transport, ORIGIN, seed=1, think=(0.001, 0.002))
    task = asyncio.create_task(driver.run(accounts))
    await asyncio.sleep(seconds)
    driver.stop.set()
    await asyncio.wait_for(task, 5)
    return transport


# AC1 (assumption of spec 033): Contributors read and write, with the session headers
async def test_contributor_reads_and_writes() -> None:
    transport = await _run([Account("fix02-user-0006", True, "tok", home=PROJECT)])
    writes = [s for s in transport.sent if s[0] != "GET"]
    assert writes, "a Contributor writes"
    for method, path, token, headers, payload in writes:
        assert token == "tok"
        assert headers["origin"] == ORIGIN and headers[CSRF_HEADER] == "csrf-tok"
        assert headers["x-pm-interaction"] == "user"
        if path.endswith("/move"):
            assert payload["expected_workflow_revision"] == 3
            assert payload["expected_scope_revision"] == 2
        if method == "PATCH":
            assert headers["if-match"] == '"5"'
    reads = [s for s in transport.sent if s[0] == "GET" and s[1] != "/api/v1/me"]
    assert all(s[3][CSRF_HEADER] == "csrf-tok" for s in reads), "DEC-48: every read has the token"


# Adversarial: a Portfolio viewer never writes, whatever the random stream gives
async def test_viewer_never_writes() -> None:
    transport = await _run([Account("fix02-user-0056", False, "view")])
    assert {s[0] for s in transport.sent} == {"GET"}


# Adversarial: a refused session (no csrf_token) stops the account, with no further request
async def test_refused_session_stops_the_account() -> None:
    class Refusing(FakeTransport):
        async def send(self, method: str, path: str, token: str, **kwargs: Any) -> Response:
            self.sent.append((method, path, token, kwargs["headers"], None))
            return Response(401, {}, b"{}")

    transport = Refusing()
    driver = Driver(transport, ORIGIN, seed=1, think=(0.001, 0.002))
    await asyncio.wait_for(driver.run([Account("fix02-user-0006", True, "tok")]), 5)
    assert [s[1] for s in transport.sent] == ["/api/v1/me"]


# AC14: the tool refuses the shared development database by name, before any connection
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db.example.invalid:5432/pm_app_dev",
        "postgresql+psycopg://u:p@db.example.invalid:5432/PM_APP_DEV",
        "postgresql+psycopg://u:p@db.example.invalid:5432/other?dbname=pm_app_dev",
    ],
)
def test_refuses_dev_database(url: str) -> None:
    with pytest.raises(Refused):
        database.check_target(url)


def test_accepts_a_throwaway_database() -> None:
    database.check_target("postgresql+psycopg://u:p@127.0.0.1:5432/pm_measure")


# AC1: the workload is the stable list of packet 046
def test_workload_accounts() -> None:
    subjects = database.workload_subjects()
    assert len(subjects) == 30
    assert subjects[0] == "fix02-user-0006" and subjects[19] == "fix02-user-0025"
    assert subjects[20] == "fix02-user-0056" and subjects[-1] == "fix02-user-0065"
    assert not set(subjects) & set(database.spare_subjects())


# Round 2, finding 1 adversarial: the workload never writes a reserved card and never reorders
# the measured board, so no workload change can satisfy a paint check of browser A
async def test_workload_keeps_away_from_the_measured_cards() -> None:
    other = "33333333-3333-4333-8333-333333333333"

    class TwoCards(FakeTransport):
        async def send(self, method: str, path: str, token: str, **kwargs: Any) -> Response:
            if path.startswith(f"/api/v1/projects/{PROJECT}/board") and "columns" not in path:
                self.sent.append((method, path, token, kwargs["headers"], None))
                items = [dict(CARD), {"id": other, "status": "todo"}]
                return _json({"columns": [{"items": items}]})
            if path == f"/api/v1/tasks/{other}" and method == "GET":
                self.sent.append((method, path, token, kwargs["headers"], None))
                return _json(DETAIL)
            return await super().send(method, path, token, **kwargs)

    transport = TwoCards()
    driver = Driver(
        transport,
        ORIGIN,
        seed=3,
        think=(0.001, 0.002),
        reserved=frozenset({TASK}),
        no_reorder=frozenset({PROJECT}),
    )
    task = asyncio.create_task(driver.run([Account("fix02-user-0006", True, "tok", home=PROJECT)]))
    await asyncio.sleep(0.5)
    driver.stop.set()
    await asyncio.wait_for(task, 5)
    writes = [s for s in transport.sent if s[0] != "GET"]
    assert writes, "the workload still writes the other card"
    assert all(TASK not in path for _, path, *_ in writes)
    assert not any(path.endswith("/reorder") for _, path, *_ in writes)


# Round 3, finding 8 adversarial: a URL with no database name, or with a name that is not a
# throwaway measurement database, is refused before any connection
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db.example.invalid:5432/",
        "postgresql+psycopg://u:p@db.example.invalid:5432",
        "postgresql+psycopg://u:p@db.example.invalid:5432/postgres",
        "postgresql+psycopg://u:p@db.example.invalid:5432/pm_app",
        "postgresql+psycopg://u:p@db.example.invalid:5432/pm_measure?dbname=pm_app",
        "postgresql+psycopg://u:p@db.example.invalid:5432/pm_measurement",
    ],
)
def test_refuses_a_database_that_is_not_a_throwaway(url: str) -> None:
    with pytest.raises(Refused):
        database.check_target(url)


def test_accepts_a_suffixed_throwaway_database() -> None:
    database.check_target("postgresql+psycopg://u:p@127.0.0.1:5432/pm_measure_central_1")


# Round 3, finding 8: the fixture check needs the full FIX-02 size
def test_full_fix02_size() -> None:
    assert database.FIX02_SIZE == {
        "fix02 accounts": 350,
        "teams": 20,
        "projects": 500,
        "tasks": 50_000,
        "largest board tasks": 5_000,
    }


# Round 3, finding 9: no output shows the password of a URL
def test_mask_hides_the_password() -> None:
    url = "postgresql+psycopg://pm_runtime:s3cr%40t@db.example.invalid:5432/pm_measure?x=1"
    assert masking.mask(f"refused {url}") == (
        "refused postgresql+psycopg://pm_runtime:***@db.example.invalid:5432/pm_measure?x=1"
    )
    assert masking.mask("no url here") == "no url here"


def test_log_records_are_masked(caplog: pytest.LogCaptureFixture) -> None:
    masking.install()
    logging.getLogger("pm.measure.test").warning("dial %s", "postgresql://u:hunter2@h/pm_measure")
    assert "hunter2" not in caplog.text and "postgresql://u:***@h/pm_measure" in caplog.text


# Round 4, finding 4: an account whose /me fails is counted and reported, and an account with no
# request after /me did not take part either
async def test_absent_accounts_are_reported() -> None:
    class RefuseOne(FakeTransport):
        async def send(self, method: str, path: str, token: str, **kwargs: Any) -> Response:
            if token == "bad":
                self.sent.append((method, path, token, kwargs["headers"], None))
                return Response(401, {}, b"{}")
            return await super().send(method, path, token, **kwargs)

    accounts = [Account("fix02-user-0006", True, "tok"), Account("fix02-user-0007", True, "bad")]
    transport = RefuseOne()
    driver = Driver(transport, ORIGIN, seed=1, think=(0.001, 0.002))
    task = asyncio.create_task(driver.run(accounts))
    await asyncio.sleep(0.3)
    driver.stop.set()
    await asyncio.wait_for(task, 5)
    assert driver.refused == {"fix02-user-0007": 401}
    assert driver.absent(accounts) == ["fix02-user-0007"]
    idle = Driver(transport, ORIGIN, seed=1)
    assert idle.absent(accounts[:1]) == ["fix02-user-0006"]  # no request at all


# Round 4, finding 7: the shared guard and the API tool refuse the same URLs
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@h:5432/pm_measure",
        "postgresql+psycopg://u:p@h:5432/pm_measure_central_1?sslmode=verify-full",
        "postgresql+psycopg://u:p@h:5432/",
        "postgresql+psycopg://u:p@h:5432/postgres",
        "postgresql+psycopg://u:p@h:5432/pm_measure?dbname=pm_app_dev",
        "postgresql+psycopg://u:p@h:5432/pm_app_dev",
    ],
)
def test_shared_guard_matches_the_api_tool(url: str) -> None:
    try:
        database.check_target(url)
        api_refused = False
    except Refused:
        api_refused = True
    assert (target.refusal(url) is not None) == api_refused
    assert target.FIX02_SIZE == database.FIX02_SIZE


# Round 5, finding 3: the shared guard refuses a URL with a control character, and never strips it
@pytest.mark.parametrize("bad", ["\n", "\r", "\t", "\x00", "\x1b", "\x7f", "\x85"])
def test_shared_guard_refuses_control_characters(bad: str) -> None:
    url = f"postgresql+psycopg://u:p@h:5432/pm_measure{bad}"
    assert target.refusal(url) == "the URL holds a line break or another control character"
    with pytest.raises(Refused):
        database.check_target(url)
