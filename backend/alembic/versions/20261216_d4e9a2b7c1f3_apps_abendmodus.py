"""Druck-Apps werden allgemeine Apps; Abendmodus

Revision ID: d4e9a2b7c1f3
Revises: b3d8f1a6c4e7
Create Date: 2026-12-16 10:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d4e9a2b7c1f3"
down_revision: str | Sequence[str] | None = "b3d8f1a6c4e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("families", "print_apps", new_column_name="apps")
    op.add_column(
        "families",
        sa.Column("evening_mode", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("families", "evening_mode")
    op.alter_column("families", "apps", new_column_name="print_apps")
