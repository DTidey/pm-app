"""The AT-32 workload driver of packet 033. Standard library only.

Each workload account runs one loop: a random think time, then one request. The transport sends
the request: in process to the ASGI application (the API tool) or over HTTPS to the e2e stack
(e2e/run_measure.py). The workload is the assumption of spec 033, "Assumptions": one request every
5 seconds on average for each account. Contributors read 70% and write 30%. Portfolio viewers read.
"""

from __future__ import annotations

import asyncio
import json
import random
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

CSRF_HEADER = "x-pm-csrf-token"
MARKER = {"x-pm-interaction": "user"}  # an interactive request of the user (SES-01 item 4)
THINK_SECONDS = (2.5, 7.5)  # mean 5 seconds (spec 033, "Assumptions")
WRITE_SHARE = 0.3
HOME_SHARE = 0.6  # an active user works mostly on the board that it views
STATES = ("todo", "in_progress", "blocked", "done")
SEARCH_TERMS = ("Scale", "task", "project", "T-1", "P-1")


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body) if self.body else None


class Transport(Protocol):
    async def send(
        self,
        method: str,
        path: str,
        token: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> Response: ...


@dataclass(frozen=True)
class Account:
    subject: str
    contributor: bool
    token: str
    home: str | None = None  # the project whose board the account views, when it has one


@dataclass(frozen=True)
class Request:
    """One request of the workload: what, when (monotonic seconds), how long and the answer."""

    account: str
    kind: str
    write: bool
    started: float
    milliseconds: float
    status: int


@dataclass
class Log:
    """Every request of the workload, in arrival order. A task test reads it too."""

    requests: list[Request] = field(default_factory=list)

    def statuses(self) -> Counter[int]:
        return Counter(request.status for request in self.requests)

    def write_times(self, start: float = 0.0, end: float = float("inf")) -> list[float]:
        return [
            r.milliseconds
            for r in self.requests
            if r.write and r.status < 300 and start <= r.started < end
        ]


@dataclass
class _State:
    csrf: str = ""
    projects: list[str] = field(default_factory=list)
    cards: list[dict[str, Any]] = field(default_factory=list)


class Driver:
    """One loop for each account until `stop` is set."""

    def __init__(
        self,
        transport: Transport,
        origin: str,
        seed: int,
        *,
        think: tuple[float, float] = THINK_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        reserved: frozenset[str] = frozenset(),
        no_reorder: frozenset[str] = frozenset(),
    ) -> None:
        self.transport = transport
        self.origin = origin
        self.random = random.Random(seed)  # nosec B311 - a workload mix, not a secret
        self.think = think
        self.clock = clock
        self.log = Log()
        self.refused: dict[str, int] = {}  # subject: the status of its failed `/me` (0: no answer)
        self.stop = asyncio.Event()
        self._edits = 0
        # Packet 033 round 2 (finding 1): the cards that browser A measures. The workload reads
        # them but never writes them, and it never reorders a board in `no_reorder`.
        self.reserved = reserved
        self.no_reorder = no_reorder

    def absent(self, accounts: list[Account]) -> list[str]:
        """Round 4 (finding 4): the accounts that did not take part: a failed `/me`, or no
        request after it. Empty when every account took part."""
        acted = Counter(r.account for r in self.log.requests if r.kind != "me")
        return sorted(
            a.subject for a in accounts if a.subject in self.refused or not acted[a.subject]
        )

    async def run(self, accounts: list[Account]) -> None:
        await asyncio.gather(*(self._loop(account) for account in accounts))

    async def _loop(self, account: Account) -> None:
        state = _State()
        me = await self._call(account, state, "me", "GET", "/api/v1/me", write=False)
        if me is None or me.status != 200:
            # Round 4 (finding 4): the account takes no part. The run reports it and is invalid.
            self.refused[account.subject] = 0 if me is None else me.status
            return
        state.csrf = str(me.json()["csrf_token"])
        while not self.stop.is_set():
            pause = self.random.uniform(*self.think)
            try:
                await asyncio.wait_for(self.stop.wait(), pause)
                return
            except TimeoutError:
                pass
            await self.action(account, state)

    async def action(self, account: Account, state: _State) -> None:
        """One request of the mix. A write needs a card from an earlier board read."""
        if not state.projects:
            await self._projects(account, state)
            return
        if account.contributor and state.cards and self.random.random() < WRITE_SHARE:
            await self._write(account, state)
            return
        await self._read(account, state)

    async def _projects(self, account: Account, state: _State) -> None:
        answer = await self._call(account, state, "projects", "GET", "/api/v1/projects?limit=50")
        if answer is not None and answer.status == 200:
            state.projects = [str(item["id"]) for item in answer.json()["items"]]

    async def _read(self, account: Account, state: _State) -> None:
        project = self.random.choice(state.projects)
        if account.home and self.random.random() < HOME_SHARE:
            project = account.home
        if not account.contributor:
            kind = self.random.choice(("projects", "project", "search"))
        else:
            kind = self.random.choice(("projects", "board", "column", "task", "my_tasks", "search"))
            if kind == "task" and not state.cards:
                kind = "board"
        if kind == "projects":
            await self._projects(account, state)
        elif kind == "project":
            await self._call(account, state, kind, "GET", f"/api/v1/projects/{project}")
        elif kind == "board":
            answer = await self._call(
                account, state, kind, "GET", f"/api/v1/projects/{project}/board"
            )
            if answer is not None and answer.status == 200:
                columns = answer.json()["columns"]
                state.cards = [
                    {**card, "project": project} for column in columns for card in column["items"]
                ]
        elif kind == "column":
            status = self.random.choice(STATES)
            path = f"/api/v1/projects/{project}/board/columns/{status}?limit=50"
            await self._call(account, state, kind, "GET", path)
        elif kind == "task":
            card = self.random.choice(state.cards)
            await self._call(account, state, kind, "GET", f"/api/v1/tasks/{card['id']}")
        elif kind == "my_tasks":
            await self._call(account, state, kind, "GET", "/api/v1/my-tasks")
        else:
            term = self.random.choice(SEARCH_TERMS)
            await self._call(account, state, kind, "GET", f"/api/v1/search?q={term}")

    async def _write(self, account: Account, state: _State) -> None:
        writable = [card for card in state.cards if str(card["id"]) not in self.reserved]
        if not writable:
            await self._read(account, state)
            return
        card = self.random.choice(writable)
        task = f"/api/v1/tasks/{card['id']}"
        kind = self.random.choice(("move", "reorder", "edit"))
        if kind == "reorder" and card.get("project") in self.no_reorder:
            kind = "move"
        if kind == "reorder":
            body = {"board": "project", "column": card["status"], "to": "top"}
            await self._call(account, state, kind, "POST", f"{task}/reorder", body, write=True)
            return
        found = await self._call(account, state, "task", "GET", task)
        if found is None or found.status != 200:
            state.cards.remove(card)
            return
        detail = found.json()
        if kind == "move":
            target = self.random.choice([s for s in STATES if s != detail["status"]])
            body = {
                "status": target,
                "expected_workflow_revision": detail["workflow_revision"],
                "expected_scope_revision": detail["scope_revision"],
            }
            await self._call(account, state, kind, "POST", f"{task}/move", body, write=True)
            card["status"] = target
            return
        self._edits += 1
        body = {"title": f"Workload edit {self._edits}"}
        extra = {"if-match": f'"{detail["detail_revision"]}"'}
        await self._call(account, state, kind, "PATCH", task, body, write=True, extra=extra)

    async def _call(
        self,
        account: Account,
        state: _State,
        kind: str,
        method: str,
        path: str,
        payload: Any = None,
        *,
        write: bool = False,
        extra: dict[str, str] | None = None,
    ) -> Response | None:
        headers = {**MARKER, **(extra or {})}
        if state.csrf:
            headers[CSRF_HEADER] = state.csrf
        body = None
        if payload is not None:
            body = json.dumps(payload).encode()
            headers["content-type"] = "application/json"
        if method != "GET":
            headers["origin"] = self.origin
        started = self.clock()
        try:
            answer = await self.transport.send(
                method, path, account.token, headers=headers, body=body
            )
        except OSError:
            answer = None
        elapsed = (self.clock() - started) * 1000
        status = 0 if answer is None else answer.status
        self.log.requests.append(Request(account.subject, kind, write, started, elapsed, status))
        return answer
