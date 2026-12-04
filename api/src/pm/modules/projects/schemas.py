"""Response schemas of the projects module, chosen per audience (ARCHITECTURE.md 4.5).

`ProjectView` is the schema for every audience, including the Portfolio viewer schema of
AC-02: it has no task field. `ProjectManagerView` adds the revision and the grant list, which
only the owner and administrators read (AC-12).
"""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict

from pm.modules.projects.enums import LifecycleStatus, Visibility


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NamedRef(_Strict):
    id: uuid.UUID
    name: str


class ProjectView(_Strict):
    id: uuid.UUID
    display_id: str
    name: str
    owner: NamedRef
    visibility: Visibility
    lifecycle_status: LifecycleStatus
    archived: bool


class GrantView(_Strict):
    id: uuid.UUID
    grantee_type: Literal["user", "team"]
    grantee: NamedRef


class ProjectManagerView(ProjectView):
    revision: int
    grants: list[GrantView]


class ProjectPage(_Strict):
    items: list[ProjectView]
    total: int
    next_cursor: str | None
