"""Faz 07: taslak, oneri, KVKK, riza, bildirim ve geri bildirim.

Revision ID: 0005_frontend_ux
Revises: 0004_application_type
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_frontend_ux"
down_revision: str | Sequence[str] | None = "0004_application_type"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JsonType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _timestamps() -> list[sa.Column]:
    return [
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
    ]


def upgrade() -> None:
    with op.batch_alter_table("applications") as batch:
        batch.add_column(
            sa.Column("draft_payload", JsonType, nullable=False, server_default=sa.text("'{}'"))
        )
        batch.add_column(sa.Column("recommendation_payload", JsonType, nullable=True))
        batch.add_column(sa.Column("submit_key", sa.String(length=64), nullable=True))
        batch.add_column(
            sa.Column("missing_docs", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch.add_column(
            sa.Column("review_flags", JsonType, nullable=False, server_default=sa.text("'[]'"))
        )
    with op.batch_alter_table("decisions") as batch:
        batch.add_column(sa.Column("exception_kind", sa.String(length=32), nullable=True))
        batch.add_column(sa.Column("undone_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "kvkk_acknowledgements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("notice_version", sa.String(length=32), nullable=False),
        sa.Column("legal_basis", sa.String(length=64), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "notice_version", name="uq_kvkk_ack_user_version"),
    )
    op.create_index("ix_kvkk_ack_user_id", "kvkk_acknowledgements", ["user_id"])

    op.create_table(
        "optional_consents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "purpose IN ('pilot_metrics', 'notifications')",
            name="ck_optional_consents_purpose",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "purpose", name="uq_optional_consent_user_purpose"),
    )
    op.create_index("ix_optional_consents_user_id", "optional_consents", ["user_id"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("application_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("body", sa.String(length=500), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "read_at"])

    op.create_table(
        "feedback",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("page", sa.String(length=160), nullable=False),
        sa.Column("message", sa.String(length=2000), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feedback_user_id", "feedback", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_feedback_user_id", table_name="feedback")
    op.drop_table("feedback")
    op.drop_index("ix_notifications_user_read", table_name="notifications")
    op.drop_index("ix_notifications_user_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_optional_consents_user_id", table_name="optional_consents")
    op.drop_table("optional_consents")
    op.drop_index("ix_kvkk_ack_user_id", table_name="kvkk_acknowledgements")
    op.drop_table("kvkk_acknowledgements")
    with op.batch_alter_table("decisions") as batch:
        batch.drop_column("undone_at")
        batch.drop_column("exception_kind")
    with op.batch_alter_table("applications") as batch:
        batch.drop_column("review_flags")
        batch.drop_column("missing_docs")
        batch.drop_column("submit_key")
        batch.drop_column("recommendation_payload")
        batch.drop_column("draft_payload")
