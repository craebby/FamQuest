"""Mehrere Druck-Apps (Name, Adresse, Symbol) statt einer Adresse

Revision ID: b3d8f1a6c4e7
Revises: f6a1c4e8b2d9
Create Date: 2026-12-04 15:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b3d8f1a6c4e7"
down_revision: str | Sequence[str] | None = "f6a1c4e8b2d9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("families", sa.Column("print_apps", postgresql.JSONB(), nullable=True))
    # Die bisherige Druck-App wird die erste Druck-App, benannt in der Sprache der Familie.
    op.execute(
        """
        UPDATE families SET print_apps = jsonb_build_array(jsonb_build_object(
            'name', CASE WHEN default_language = 'en' THEN 'Print station' ELSE 'Druckstation' END,
            'url', print_app_url,
            'icon', 'printer'))
        WHERE print_app_url IS NOT NULL
        """
    )
    op.drop_column("families", "print_app_url")


def downgrade() -> None:
    op.add_column("families", sa.Column("print_app_url", sa.String(length=300), nullable=True))
    op.execute("UPDATE families SET print_app_url = print_apps -> 0 ->> 'url'")
    op.drop_column("families", "print_apps")
