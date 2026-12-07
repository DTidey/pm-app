"""Request and response schemas of the users module."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict

from pm.auth.models import Role


class Me(BaseModel):
    """The signed-in user and the CSRF token of the session."""

    id: uuid.UUID
    name: str
    email: str | None
    role: Role
    csrf_token: str


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class UserView(_Strict):
    """A user for administrators (packet 018, AC-16): the profile, the role and the state."""

    id: uuid.UUID
    name: str
    email: str | None
    role: Role
    suspended: bool


class UserPage(_Strict):
    items: list[UserView]
    total: int
    next_cursor: str | None


class RoleChange(_Strict):
    """`PATCH /api/v1/users/{user_id}`: the new application role (AC-01, AC-16)."""

    role: Role
