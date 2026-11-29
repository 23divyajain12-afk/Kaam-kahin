"""Cache translated job descriptions by source hash and target language."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "translation_cache",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_hash", sa.String(length=64), nullable=False),
        sa.Column("target_language", sa.String(length=2), nullable=False),
        sa.Column("translated_text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "target_language IN ('hi','mr','en')",
            name="ck_translation_cache_target_language",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_hash",
            "target_language",
            name="uq_translation_cache_source_target",
        ),
    )
    op.create_index(
        "ix_translation_cache_created",
        "translation_cache",
        [sa.text("created_at DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_translation_cache_created", table_name="translation_cache")
    op.drop_table("translation_cache")
