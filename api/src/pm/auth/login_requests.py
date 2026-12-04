"""Server-side state of a started sign-in: state, nonce and PKCE verifier (ARCHITECTURE.md 4.1).

The browser cookie holds only a random handle. The table holds the hash of the handle. The
callback deletes the row, so each request works once. A request is valid for 10 minutes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, Interval, delete, func, literal
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import login_request
from pm.auth.tokens import login_handle_hash, new_token

LIFETIME = timedelta(minutes=10)


@dataclass(frozen=True)
class LoginRequest:
    # repr=False: the values never reach a log or a traceback through repr().
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    code_verifier: str = field(repr=False)


def _oldest_valid() -> ColumnElement[datetime]:
    return func.now() - literal(LIFETIME, Interval())


async def start_login(connection: AsyncConnection, request: LoginRequest) -> str:
    """Store the request and return the handle for the cookie. Old requests are deleted."""
    expired = login_request.c.created_at <= _oldest_valid()
    await connection.execute(delete(login_request).where(expired))
    handle = new_token()
    await connection.execute(
        login_request.insert().values(
            handle_hash=login_handle_hash(handle),
            state=request.state,
            nonce=request.nonce,
            code_verifier=request.code_verifier,
        )
    )
    return handle


async def take_login(connection: AsyncConnection, handle: str) -> LoginRequest | None:
    """Delete the request of this handle and return it, if it is younger than 10 minutes."""
    row = (
        await connection.execute(
            delete(login_request)
            .where(login_request.c.handle_hash == login_handle_hash(handle))
            .returning(
                login_request.c.state,
                login_request.c.nonce,
                login_request.c.code_verifier,
                login_request.c.created_at > _oldest_valid(),
            )
        )
    ).one_or_none()
    if row is None or not row[3]:
        return None
    return LoginRequest(state=row[0], nonce=row[1], code_verifier=row[2])
