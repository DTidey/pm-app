"""The board answer time with and without card fields -- packet 102 AC8.

Packet 091 made the board paint fast in the browser. This in-process measurement shows that card
values do not slow the board answer that the paint waits for. A project board of 200 cards, 50
in each column (KX-04 first load), is read with no field on cards and with six fields on cards,
every card holding a value of each. The reads alternate, so host load affects both sides alike.
The test prints both medians. It does not touch AT-130, its thresholds or its sample (packet 033).
"""

from __future__ import annotations

import statistics
import time
from typing import Any

from fastapi import FastAPI

from access_support import World, get, run
from card_value_support import bulk_cards, todo_cards
from detail_support import RESEARCH
from identity_support import Browser
from value_support import field, option

CARDS_PER_COLUMN = 50
COLUMNS = ("todo", "in_progress", "blocked", "done")
READS = 15  # for each side, after one warm-up read of each
# A loose bound for a loaded host: the paint path must not slow by more than this.
RATIO_MAX = 2.0
SLACK_SECONDS = 0.02


async def _seed(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    names = ("text", "single_select", "person", "number", "date", "checkbox")
    found = [await field(admin, name, label=name) for name in names]
    people = [str(world.users["owner"]), str(world.users["contributor"])]
    values = {
        found[0]["key"]: "A card note",
        found[1]["key"]: option(found[1], "High"),
        found[2]["key"]: people,
        found[3]["key"]: 42.5,
        found[4]["key"]: "2026-12-24",
        found[5]["key"]: True,
    }
    for state in COLUMNS:
        await bulk_cards(world, CARDS_PER_COLUMN, values, state)


async def _show(world: World, on: bool) -> None:
    """Set "show on cards" of the six fields, outside the API, between the timed reads."""
    await run(world.engine, "UPDATE field_definition SET show_on_cards = :on", on=on)


async def _timed(browser: Browser, path: str) -> tuple[float, dict[str, Any]]:
    started = time.perf_counter()
    result = await get(browser, path)
    elapsed = time.perf_counter() - started
    assert result.status == 200, result.body
    body: dict[str, Any] = result.json()
    return elapsed, body


# AC8: the median board answer time with six card fields on 200 cards stays within the bound of
# the time without card fields. Both medians are printed for the packet report.
async def test_board_answer_time_with_card_fields(app: FastAPI, world: World) -> None:
    await _seed(app, world)
    owner = await world.browser(app, "owner")
    path = f"/api/v1/projects/{RESEARCH}/board"
    plain: list[float] = []
    shown: list[float] = []
    for index in range(READS + 1):
        await _show(world, False)
        elapsed, body = await _timed(owner, path)
        assert body["card_fields"] == []
        if index:
            plain.append(elapsed)
        await _show(world, True)
        elapsed, body = await _timed(owner, path)
        assert len(body["card_fields"]) == 6
        assert len(todo_cards(body)) == CARDS_PER_COLUMN
        if index:
            shown.append(elapsed)
    without, with_fields = statistics.median(plain), statistics.median(shown)
    print(
        f"\npacket 102 board answer, 200 cards: median {without * 1000:.1f} ms without card"
        f" fields, {with_fields * 1000:.1f} ms with 6 card fields ({READS} reads each)"
    )
    assert with_fields <= without * RATIO_MAX + SLACK_SECONDS, (without, with_fields)
