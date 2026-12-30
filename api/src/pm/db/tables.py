"""The table registry of the migration environment (packet 008 review round 2).

The tables register on the shared `metadata` only when their module is imported. This module
imports every table module, so `alembic/env.py` sees all tables in a fresh process, and
autogenerate does not propose to drop any of them.

Only the migration environment and its tests import this module. It is not a route and builds no
query, so the import-linter contract lists it as a reviewed exception (POL-01, ARCHITECTURE.md
4.5: "Document and review narrow migration and operator exceptions").
"""

from __future__ import annotations

import pm.live.models
import pm.modules.activity.models
import pm.modules.comments.models
import pm.modules.fields.models
import pm.modules.notifications.models
import pm.modules.progress_updates.models
import pm.modules.projects.models
import pm.modules.risks_issues.models
import pm.modules.tasks.models
import pm.modules.teams.models
import pm.policy.models
import pm.worker.models
from pm.auth.models import metadata

# Every table module. A test compares this tuple with every `pm.**.models` module.
TABLE_MODULES = (
    "pm.auth.models",
    pm.live.models.__name__,
    pm.modules.activity.models.__name__,
    pm.modules.comments.models.__name__,
    pm.modules.fields.models.__name__,
    pm.modules.notifications.models.__name__,
    pm.modules.progress_updates.models.__name__,
    pm.modules.projects.models.__name__,
    pm.modules.risks_issues.models.__name__,
    pm.modules.tasks.models.__name__,
    pm.modules.teams.models.__name__,
    pm.policy.models.__name__,
    pm.worker.models.__name__,
)

# Packet 104: Procrastinate owns its tables (migration 0014). Autogenerate leaves them out.
PROCRASTINATE_PREFIX = "procrastinate_"


def include_name(name: str | None, type_: str, parent_names: object) -> bool:
    """The `include_name` hook of the migration environment: skip the Procrastinate tables."""
    return not (type_ == "table" and name is not None and name.startswith(PROCRASTINATE_PREFIX))


__all__ = ["TABLE_MODULES", "include_name", "metadata"]
