"""Default-flow application type: muafiyet, dgs, yatay_gecis.

Revision ID: 0004_application_type
Revises: 0003_document_processing
Create Date: 2026-12-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_application_type"
down_revision: str | Sequence[str] | None = "0003_document_processing"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("applications") as batch:
        batch.add_column(
            sa.Column(
                "application_type",
                sa.String(length=32),
                nullable=False,
                server_default="muafiyet",
            )
        )
        batch.create_check_constraint(
            "ck_applications_application_type",
            "application_type IN ('muafiyet', 'dgs', 'yatay_gecis')",
        )
    op.create_index("ix_applications_application_type", "applications", ["application_type"])


def downgrade() -> None:
    op.drop_index("ix_applications_application_type", table_name="applications")
    with op.batch_alter_table("applications") as batch:
        batch.drop_constraint("ck_applications_application_type", type_="check")
        batch.drop_column("application_type")
