"""Helpers for the comment tests -- packet 077-comments-api."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import FastAPI

from access_support import get
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers

COMMENT_KEYS = {
    "id",
    "task_id",
    "author",
    "created_at",
    "edited_at",
    "hidden",
    "body",
    "revision",
    "moderation",
}


def enable_comments(app: FastAPI, enabled: bool = True) -> None:
    """Deploy step 2 (`PM_COMMENTS_ENABLED=true`): the comment routes on, the token required."""
    app.state.comments_enabled = enabled


async def add_comment(browser: Browser, task_id: uuid.UUID | str, body: str = "Hello") -> Result:
    path = f"/api/v1/tasks/{task_id}/comments"
    encoded = json.dumps({"body": body}).encode()
    return await browser.send("POST", path, headers=write_headers(browser), body=encoded)


async def new_comment(browser: Browser, task_id: uuid.UUID | str, body: str = "Hello") -> Any:
    result = await add_comment(browser, task_id, body)
    assert result.status == 201, result.body
    return result.json()


async def comments(browser: Browser, task_id: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/tasks/{task_id}/comments", query)


async def edit_comment(
    browser: Browser, comment_id: uuid.UUID | str, body: str, if_match: int | None = 1
) -> Result:
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    encoded = json.dumps({"body": body}).encode()
    return await browser.send(
        "PATCH", f"/api/v1/comments/{comment_id}", headers=headers, body=encoded
    )


async def moderate(browser: Browser, comment_id: uuid.UUID | str, verb: str = "hide") -> Result:
    """`verb` is `hide` or `unhide`."""
    path = f"/api/v1/comments/{comment_id}/{verb}"
    return await browser.send("POST", path, headers=write_headers(browser), body=b"")
