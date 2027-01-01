"""The risks and issues reads after a visibility change -- packet 162 with packet 158.

AC-02, AC-04 (C): a user who cannot read the project gets 404 on every risk/issue read. Packet 158
(DEC-62.4) adds the visibility route. A project made restricted through that route hides the
register, the counts, the record, its revisions and its history from an organisation member
without a grant. A named grant gives back the reads of every reader. The revisions stay for
administrators only and the history for the owner and administrators (AC-20), so the grantee
still gets 403 there.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from access_support import World, get
from detail_support import INTRANET
from grant_support import add_grant, put_visibility
from identity_support import Browser
from risk_support import created, history, read, register, revisions
from task_support import FORBIDDEN, NOT_FOUND


async def _reads(browser: Browser, risk: dict[str, Any]) -> list[tuple[int, Any]]:
    results = [
        await get(browser, f"/api/v1/projects/{INTRANET}"),
        await register(browser, INTRANET),
        await read(browser, risk["id"]),
        await revisions(browser, risk["id"]),
    ]
    return [(result.status, result.json()) for result in results]


# AC6, AC8 (AC-02, AC-04, DEC-62.4): the outsider reads the register and the record of an
# organisation project, and gets 403 on the revisions. After the owner makes it restricted, each
# read gets the same 404, so the 403 no longer tells the record exists. A named grant gives back
# the reads of every reader, and the 403 on the revisions and the history
async def test_restricted_visibility_hides_the_risks_and_issues(app: FastAPI, world: World) -> None:
    owner, outsider = await world.browser(app, "owner"), await world.browser(app, "outsider")
    risk = await created(owner, INTRANET, title="Hidden after restriction")
    # The revisions are for administrators only (AC-20): another reader gets 403, not 404.
    assert [status for status, _body in await _reads(outsider, risk)] == [200, 200, 200, 403]
    view = (await get(owner, f"/api/v1/projects/{INTRANET}")).json()
    changed = await put_visibility(owner, INTRANET, "restricted", view["revision"])
    assert changed.status == 200, changed.body
    assert await _reads(outsider, risk) == [(404, NOT_FOUND)] * 4
    hidden = await history(outsider, risk["id"])
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    assert (await history(owner, risk["id"])).status == 200
    granted = await add_grant(owner, INTRANET, user=world.users["outsider"])
    assert granted.status in (200, 201), granted.body
    assert [status for status, _body in await _reads(outsider, risk)] == [200, 200, 200, 403]
    # The history is for the owner and administrators: the grantee is a reader, so 403.
    after = await history(outsider, risk["id"])
    assert (after.status, after.json()) == (403, FORBIDDEN)
