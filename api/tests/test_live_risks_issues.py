"""The live project page and risks/issues -- packet 159 AC7.

Spec 147 sections b and h. A create, a managed edit, a correction and a restoration reach the
page of a Portfolio viewer as `project.changed {change: risks_issues}`, and a withdrawal as
`project.changed {change: withdrawn}` (AC-27 rule 11). C (AC-27 rules 6 and 14): no frame holds
text, a reason or the disclosure revision. C (AC-25 rule 20): the bump of a correction keeps the
page open, because the reader still reads the project.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from live_support import live_client
from risk_support import created, patch, register, restore, withdraw
from subscription_support import INTRANET, next_frame, running, subscribed, token_of


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def changed(sub: str, project: uuid.UUID, change: str) -> dict[str, Any]:
    return {"type": "project.changed", "sub": sub, "project_id": str(project), "change": change}


# AC7 (AT-62.40 API part, AT-87.12, AC-27 rules 6, 11 and 14): a viewer watches the page. The
# owner creates, edits, corrects and withdraws, and an administrator restores. The viewer gets one
# frame for each change, with the change type only. The refetch after the withdrawal does not
# hold the record
async def test_watcher_frames(app: FastAPI, world: World, url: str) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    viewer = await world.browser(app, "viewer")
    frames = []
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", f"project:{INTRANET}")
        risk = await created(owner, INTRANET, title="Secret title")
        frames.append(await next_frame(client))
        assert (await patch(owner, risk["id"], {"status": "in_progress"})).status == 200
        frames.append(await next_frame(client))
        body = {"title": "Secret corrected", "reason": "Secret reason"}
        assert (await patch(owner, risk["id"], body, if_match=2)).status == 200
        frames.append(await next_frame(client))
        assert (await withdraw(owner, risk["id"], "Secret withdrawal", if_match=3)).status == 204
        frames.append(await next_frame(client))
        assert (await register(viewer, INTRANET)).json()["total"] == 0
        assert (await restore(admin, risk["id"], "Secret restore")).status == 200
        frames.append(await next_frame(client))
    expected = ["risks_issues", "risks_issues", "risks_issues", "withdrawn", "risks_issues"]
    assert frames == [changed("v", INTRANET, change) for change in expected]
    text = json.dumps(frames)
    assert "Secret" not in text and "revision" not in text
