"""Response schemas of the administrator audit read route (packet 084, spec 065 section d)."""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AuditEntry(_Strict):
    """One administrator audit row (ACT-01: full audit for administrators only)."""

    id: uuid.UUID
    occurred_at: datetime.datetime
    action: str
    operator_account: str
    target_user_id: uuid.UUID | None
    details: dict[str, Any]


class AuditPage(_Strict):
    """Newest first. `next_cursor` reads the next page."""

    items: list[AuditEntry]
    next_cursor: str | None
