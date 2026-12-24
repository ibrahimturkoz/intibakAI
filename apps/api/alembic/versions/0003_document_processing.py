"""Document upload/scan/processing state and extraction confidence.

Revision ID: 0003_document_processing
Revises: 0002_auth
Create Date: 2026-12-24

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_document_processing"
down_revision: str | Sequence[str] | None = "0002_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("documents") as batch:
        batch.add_column(
            sa.Column(
                "status", sa.String(length=24), nullable=False, server_default="pending_upload"
            )
        )
        batch.add_column(
            sa.Column("scan_status", sa.String(length=16), nullable=False, server_default="pending")
        )
        batch.add_column(sa.Column("progress", sa.Integer(), nullable=False, server_default="0"))
        batch.add_column(sa.Column("content_type", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("size_bytes", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("page_count", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("content_sha256", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("readability_score", sa.Numeric(4, 3), nullable=True))
        batch.add_column(
            sa.Column("needs_review", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.add_column(sa.Column("error_code", sa.String(length=64), nullable=True))
    op.create_index("ix_documents_content_sha256", "documents", ["content_sha256"])
    with op.batch_alter_table("extractions") as batch:
        batch.add_column(sa.Column("confidence", sa.Numeric(4, 3), nullable=True))
        batch.add_column(
            sa.Column("needs_review", sa.Boolean(), nullable=False, server_default=sa.false())
        )


def downgrade() -> None:
    with op.batch_alter_table("extractions") as batch:
        batch.drop_column("needs_review")
        batch.drop_column("confidence")
    op.drop_index("ix_documents_content_sha256", table_name="documents")
    with op.batch_alter_table("documents") as batch:
        for column in (
            "error_code",
            "needs_review",
            "readability_score",
            "content_sha256",
            "page_count",
            "size_bytes",
            "content_type",
            "progress",
            "scan_status",
            "status",
        ):
            batch.drop_column(column)
