"""The responsible person candidates -- packet 159 AC5.

I4-07 of spec 147, section b, Decision 10. DEC-10 (C): "A selected responsible person must be
active and able to view the project." `responsible_candidates()` gives the unsuspended users who
can read the project, Portfolio viewers included. Only a manager of the project calls the route,
other callers get the answer of a missing record. Each candidate holds the user ID and the name
only, 20 for each page.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI

from access_support import World, make_user
from detail_support import INTRANET, OLD_PILOT, PRIVATE, RESEARCH
from pm.auth.models import Role
from pm.operator.access_fixture import project_id
from risk_support import candidates
from task_support import NOT_FOUND


async def names(
    world: World, app: FastAPI, name: str, project: uuid.UUID, query: str = ""
) -> list[str]:
    result = await candidates(await world.browser(app, name), project, query)
    assert result.status == 200, result.body
    for item in result.json()["items"]:
        assert set(item) == {"id", "name"}
    return [item["name"] for item in result.json()["items"]]


# AC5 (Decision 10): an organisation project: every unsuspended user, viewers included, in name
# order. A restricted project: the administrator, the owner and the users of its grants. No
# suspended user
async def test_candidate_sets(app: FastAPI, world: World) -> None:
    everyone = ["Admin", "Contributor", "Outsider", "Owner", "Stranger", "Viewer"]
    assert await names(world, app, "owner", INTRANET) == everyone
    # Research pipeline: restricted, team grant to Platform (owner, contributor, suspended)
    assert await names(world, app, "owner", RESEARCH) == ["Admin", "Contributor", "Owner"]
    assert await names(world, app, "admin", PRIVATE) == ["Admin", "Owner"]
    # Finance review: restricted, owned by the administrator, with a user grant to the viewer and a
    # team grant to the retired Legacy team (contributor). The grant-holding viewer is a candidate.
    # The contributor, whose only route is a retired team, is not
    finance = project_id("Finance review")
    assert await names(world, app, "admin", finance) == ["Admin", "Viewer"]
    assert await names(world, app, "owner", INTRANET, "q=wn") == ["Owner"]


# AC5 (spec 147 section b): only a manager calls the route. A Contributor who is not the owner, a
# viewer and a user who cannot read the project get the missing-record answer. The owner of an
# archived project still reads the candidates
@pytest.mark.parametrize(
    ("name", "project"),
    [
        ("contributor", INTRANET),
        ("viewer", INTRANET),
        ("outsider", INTRANET),
        ("stranger", PRIVATE),
    ],
)
async def test_candidate_denials(app: FastAPI, world: World, name: str, project: uuid.UUID) -> None:
    result = await candidates(await world.browser(app, name), project)
    assert (result.status, result.json()) == (404, NOT_FOUND)


async def test_archived_owner_reads(app: FastAPI, world: World) -> None:
    assert "Viewer" in await names(world, app, "contributor", OLD_PILOT)


# AC5 (AT-37.32) and adversarial: more than 20 users read the project, and a page holds 20. The
# cursor of one search does not open another. A `%` in the search text is ordinary text
async def test_candidate_pages(app: FastAPI, world: World) -> None:
    for number in range(20):
        await make_user(world.engine, f"zed{number:02d}", Role.PORTFOLIO_VIEWER)
    owner = await world.browser(app, "owner")
    first = (await candidates(owner, INTRANET)).json()
    assert len(first["items"]) == 20 and first["next_cursor"] is not None
    second = (await candidates(owner, INTRANET, f"cursor={first['next_cursor']}")).json()
    assert [item["name"] for item in second["items"]] == [
        "Zed14",
        "Zed15",
        "Zed16",
        "Zed17",
        "Zed18",
        "Zed19",
    ]
    assert second["next_cursor"] is None
    other = await candidates(owner, INTRANET, f"q=Ad&cursor={first['next_cursor']}")
    assert other.status == 400
    assert await names(world, app, "owner", INTRANET, "q=%25") == []
    assert (await candidates(owner, INTRANET, "q=" + "x" * 201)).status == 422
