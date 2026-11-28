"""Create the distance_km PostgreSQL helper.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION distance_km(
            lat1 float8, lng1 float8, lat2 float8, lng2 float8
        )
        RETURNS float8
        LANGUAGE sql
        IMMUTABLE
        AS $$
            SELECT 6371 * 2 * asin(sqrt(
                power(sin(radians(lat2 - lat1) / 2), 2) +
                cos(radians(lat1)) * cos(radians(lat2)) *
                power(sin(radians(lng2 - lng1) / 2), 2)
            ))
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS distance_km(float8, float8, float8, float8)")
