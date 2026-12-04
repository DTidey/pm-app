"""Response schemas of the users module."""

from __future__ import annotations

import uuid

from pydantic import BaseModel

from pm.auth.models import Role


class Me(BaseModel):
    """The signed-in user and the CSRF token of the session."""

    id: uuid.UUID
    name: str
    email: str | None
    role: Role
    csrf_token: str
