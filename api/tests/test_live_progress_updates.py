"""The live project page and progress updates -- packet 155 AC6.

Spec 147 sections c and h. C (AC-27 rule 11, AT-87): a withdrawal reaches a project page watcher
as `project.changed {change: withdrawn}` with no text, and the refetch does not hold the update.
C (AT-62 project page, RT-01, RT-02): a publication and a correction reach the page of a Portfolio
viewer as `project.changed {change: updates}`. C (AC-27 rules 6 and 14): no frame holds a body, a
reason or the disclosure revision. C (AC-25 rule 20): the disclosure bump of a correction keeps
the page open, because the reader still reads the project.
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
from subscription_support import INTRANET, next_frame, running, subscribed, token_of
from update_support import correct, published, restore, updates, withdraw


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def changed(sub: str, project: uuid.UUID, change: str) -> dict[str, Any]:
    return {"type": "project.changed", "sub": sub, "project_id": str(project), "change": change}


# AC6 (AT-62.39 API part, AT-87.6, AT-87.7, AT-87.8, AT-87.11): a viewer watches the page. The
# owner publishes, corrects and withdraws, and an administrator restores. The viewer gets one
# frame for each change, with the change type only. No frame holds a body or a reason. The
# refetch after the withdrawal does not hold the update
async def test_at87_watcher_frames(app: FastAPI, world: World, url: str) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    viewer = await world.browser(app, "viewer")
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", f"project:{INTRANET}")
        update = await published(owner, INTRANET, "Published secret")
        assert await next_frame(client) == changed("v", INTRANET, "updates")
        assert (await correct(owner, update, "Corrected secret", "Reason secret")).status == 200
        after_correction = await next_frame(client)
        assert (await withdraw(owner, update, "Withdrawal secret", if_match=2)).status == 204
        after_withdrawal = await next_frame(client)
        page = (await updates(viewer, INTRANET)).json()
        assert (page["items"], page["total"]) == ([], 0)
        assert (await restore(admin, update, "Restore secret")).status == 200
        after_restore = await next_frame(client)
    assert after_correction == changed("v", INTRANET, "updates")
    assert after_withdrawal == changed("v", INTRANET, "withdrawn")
    assert after_restore == changed("v", INTRANET, "updates")
    text = json.dumps([after_correction, after_withdrawal, after_restore])
    assert "secret" not in text and "revision" not in text
