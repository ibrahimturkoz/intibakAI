"""Faz 08: report integrity, system-copy scope and measurement artifacts.

Revision ID: 0006_reporting
Revises: 0005_frontend_ux
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_reporting"
down_revision: str | Sequence[str] | None = "0005_frontend_ux"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JsonType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table("reports") as batch:
        batch.add_column(sa.Column("excel_storage_key", sa.String(length=255), nullable=True))
        batch.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(
            sa.Column("status", sa.String(length=32), nullable=False, server_default="pending")
        )
        batch.add_column(sa.Column("content_sha256", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("server_signature", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("snapshot_payload", JsonType, nullable=True))
        batch.add_column(
            sa.Column(
                "copy_scope", sa.String(length=32), nullable=False, server_default="system_copy"
            )
        )
        batch.add_column(
            sa.Column(
                "official_archive",
                sa.String(length=32),
                nullable=False,
                server_default="YOD-0006",
            )
        )
        batch.add_column(sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_check_constraint(
            "ck_reports_status",
            "status IN ('pending', 'ready', 'superseded', 'failed')",
        )
        batch.create_check_constraint("ck_reports_copy_scope", "copy_scope = 'system_copy'")


def downgrade() -> None:
    with op.batch_alter_table("reports") as batch:
        batch.drop_constraint("ck_reports_copy_scope", type_="check")
        batch.drop_constraint("ck_reports_status", type_="check")
        batch.drop_column("anonymized_at")
        batch.drop_column("retention_expires_at")
        batch.drop_column("superseded_at")
        batch.drop_column("official_archive")
        batch.drop_column("copy_scope")
        batch.drop_column("snapshot_payload")
        batch.drop_column("server_signature")
        batch.drop_column("content_sha256")
        batch.drop_column("status")
        batch.drop_column("version")
        batch.drop_column("excel_storage_key")
