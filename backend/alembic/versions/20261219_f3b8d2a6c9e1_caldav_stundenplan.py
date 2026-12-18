"""CalDAV (iCloud) und Stundenplan je Kind

Revision ID: f3b8d2a6c9e1
Revises: e7a1c5d9b2f4
Create Date: 2026-12-19 09:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3b8d2a6c9e1"
down_revision: str | Sequence[str] | None = "e7a1c5d9b2f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("calendar_connections", sa.Column("server_url", sa.Text(), nullable=True))
    op.add_column(
        "calendars",
        sa.Column("timetable", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("calendars", "timetable")
    op.execute("DELETE FROM calendar_connections WHERE provider = 'caldav'")
    op.drop_column("calendar_connections", "server_url")
