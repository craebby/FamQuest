"""Kalender per Link abonnieren (ICS)

Revision ID: e7a1c5d9b2f4
Revises: d4e9a2b7c1f3
Create Date: 2026-12-18 16:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e7a1c5d9b2f4"
down_revision: str | Sequence[str] | None = "d4e9a2b7c1f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("calendar_connections", sa.Column("feed_url", sa.Text(), nullable=True))
    op.alter_column("calendar_connections", "refresh_token", nullable=True)


def downgrade() -> None:
    op.execute("DELETE FROM calendar_connections WHERE provider = 'ics'")
    op.alter_column("calendar_connections", "refresh_token", nullable=False)
    op.drop_column("calendar_connections", "feed_url")
