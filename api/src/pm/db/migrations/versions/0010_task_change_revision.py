"""The task change counter `task.change_revision` (packet 030, DEC-45.9).

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-15

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# RT-03: every change of what the task page shows raises the counter in the update that holds the
# task row lock. The runtime role already has SELECT and UPDATE on `task` (revision 0004), so the
# revision grants nothing. PostgreSQL 11 and later store a constant default in the catalogue, so
# the existing rows get 1 without a table rewrite. ADD COLUMN still takes a short ACCESS EXCLUSIVE
# lock on `task`, so it waits for open transactions on `task`.


def upgrade() -> None:
    op.add_column(
        "task",
        sa.Column("change_revision", sa.BigInteger(), nullable=False, server_default=sa.text("1")),
    )


def downgrade() -> None:
    op.drop_column("task", "change_revision")
