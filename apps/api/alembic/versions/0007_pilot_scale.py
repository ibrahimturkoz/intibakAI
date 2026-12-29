"""Faz 10: usage costs and document status index.

Revision ID: 0007_pilot_scale
Revises: 0006_reporting
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_pilot_scale"
down_revision: str | Sequence[str] | None = "0006_reporting"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "usage_costs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unit_name", sa.String(length=32), nullable=False),
        sa.Column("estimated_usd", sa.Numeric(12, 6), nullable=False, server_default="0"),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("kind IN ('ocr', 'llm')", name="ck_usage_costs_kind"),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_usage_costs_application_id", "usage_costs", ["application_id"])
    op.create_index("ix_usage_costs_created_at", "usage_costs", ["created_at"])
    op.create_index("ix_documents_status", "documents", ["status"])


def downgrade() -> None:
    op.drop_index("ix_documents_status", table_name="documents")
    op.drop_index("ix_usage_costs_created_at", table_name="usage_costs")
    op.drop_index("ix_usage_costs_application_id", table_name="usage_costs")
    op.drop_table("usage_costs")
