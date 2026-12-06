"""Request schemas of the memberships module. The answers use `UserView` of the users module."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class MembershipCreate(BaseModel):
    """`POST /api/v1/teams/{team_id}/memberships`: the user to add. Extra fields are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    user_id: uuid.UUID
