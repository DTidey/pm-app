"""The disclosure revision (JOB-04, ARCHITECTURE.md 5.1 and 4.5).

One row. Its row lock orders protected writes (`FOR SHARE`) against access changes (`UPDATE`).
"""

from __future__ import annotations

from sqlalchemy import BigInteger, CheckConstraint, Column, SmallInteger, Table, text

from pm.auth.models import metadata

disclosure_revision = Table(
    "disclosure_revision",
    metadata,
    Column("id", SmallInteger, primary_key=True, server_default=text("1")),
    Column("value", BigInteger, nullable=False, server_default=text("0")),
    CheckConstraint("id = 1", name="ck_disclosure_revision_single_row"),
)
