"""The operator command that creates or restores a service administrator (AC-16, section 2.7).

It is the only way to make an administrator, and the only exception to Viewer-first admission
(AC-01). Sign-in never makes one. Each run that reaches the database writes one audit row, and
the same entry goes to the `pm.audit` logger for the off-host security log (DEC-28.5).
"""

from __future__ import annotations

import json
import logging
import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.identity import Profile, ensure_profile, set_role
from pm.auth.models import Role, admin_audit

audit_logger = logging.getLogger("pm.audit")

BOOTSTRAP_ACTION = "admin_bootstrap"


def api_operator_account(user_id: uuid.UUID) -> str:
    """The `operator_account` of an audit row that an administrator writes through the API
    (packet 018). The operator commands record the host account instead."""
    return f"api:{user_id}"


class BootstrapOutcome(StrEnum):
    CREATED = "created"
    PROMOTED = "promoted"
    UNCHANGED = "unchanged"
    REFUSED_SUSPENDED = "refused_suspended"

    @property
    def changes_access(self) -> bool:
        """True when the run gave the administrator role (AC-25 rule 20, packet 038)."""
        return self in (BootstrapOutcome.CREATED, BootstrapOutcome.PROMOTED)


def _identifiers(details: dict[str, Any]) -> dict[str, Any]:
    """The identifier details of an audit entry: `_id` keys with a text or null value."""
    return {
        key: value
        for key, value in details.items()
        if key.endswith("_id") and (value is None or isinstance(value, str))
    }


async def write_audit(
    connection: AsyncConnection,
    action: str,
    operator_account: str,
    target_user_id: uuid.UUID | None,
    details: dict[str, Any],
    *,
    log_details: bool = True,
) -> None:
    """Append one audit row in the caller's transaction, and log the same entry.

    A team action of packet 018 has no target user, so `target_user_id` is None.

    Packet 086 (spec 065 section d, CF-17, OPS-04): `log_details=False` logs the action and the
    identifiers only, that is the detail keys that end in `_id`. The database row keeps every
    detail. The CF-17 removal and the field definition audit use it, so no removed value, label
    or help text reaches the off-host log.
    """
    await connection.execute(
        admin_audit.insert().values(
            id=uuid.uuid7(),
            action=action,
            operator_account=operator_account,
            target_user_id=target_user_id,
            details=details,
        )
    )
    entry = {
        "action": action,
        "operator_account": operator_account,
        "target_user_id": None if target_user_id is None else str(target_user_id),
        **(details if log_details else _identifiers(details)),
    }
    audit_logger.info("%s", json.dumps(entry, sort_keys=True))


async def bootstrap_administrator(
    connection: AsyncConnection, issuer: str, subject: str, operator_account: str
) -> tuple[BootstrapOutcome, Profile]:
    """Give the profile of (issuer, subject) the administrator role. Create it if necessary.
    Return the outcome and the profile as it was before the role change.

    The caller checks the issuer against the configured issuer first (section 2.7, rule 3).
    The caller holds `disclosure_revision` FOR UPDATE and increments it when
    `outcome.changes_access` (packet 038, `pm.operator.access_change`).
    """
    profile, created = await ensure_profile(connection, issuer, subject)
    outcome = await promote_administrator(
        connection, profile, created, issuer, subject, operator_account
    )
    return outcome, profile


async def promote_administrator(
    connection: AsyncConnection,
    profile: Profile,
    created: bool,
    issuer: str,
    subject: str,
    operator_account: str,
) -> BootstrapOutcome:
    """The bootstrap rules for a profile that the caller already locked FOR UPDATE.

    A suspended profile is refused and stays suspended (rule 7). No other profile changes.
    `dev-seed` calls this after it locked every synthetic profile in ID order (packet 038).
    """
    if profile.suspended:
        outcome = BootstrapOutcome.REFUSED_SUSPENDED
    elif created:
        outcome = BootstrapOutcome.CREATED
    elif profile.role is Role.SERVICE_ADMINISTRATOR:
        outcome = BootstrapOutcome.UNCHANGED
    else:
        outcome = BootstrapOutcome.PROMOTED
    if outcome.changes_access:
        await set_role(connection, profile.id, Role.SERVICE_ADMINISTRATOR)
    details = {"outcome": outcome.value, "issuer": issuer, "subject": subject}
    await write_audit(connection, BOOTSTRAP_ACTION, operator_account, profile.id, details)
    return outcome
