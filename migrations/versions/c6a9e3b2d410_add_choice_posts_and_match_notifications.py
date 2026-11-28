"""add choice posts and match notifications

Revision ID: c6a9e3b2d410
Revises: b7e2c4f1a9d0, f3b8c91a62d4
Create Date: 2026-11-24
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c6a9e3b2d410"
down_revision: Union[str, Sequence[str], None] = (
    "b7e2c4f1a9d0",
    "f3b8c91a62d4",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "POST_CHOICE_METADATA",
        sa.Column(
            "POST_ID",
            sa.Integer(),
            sa.ForeignKey("POSTS_TABLE.ID", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("RESPONSE_KEY", sa.String(length=50), nullable=True),
        sa.Column("OPTION_ID", sa.String(length=100), nullable=True),
        sa.Column("LINK_URL", sa.String(length=2048), nullable=True),
    )
    op.create_index(
        "POST_CHOICE_LOOKUP_IX",
        "POST_CHOICE_METADATA",
        ["RESPONSE_KEY", "OPTION_ID"],
    )

    op.create_table(
        "USER_MATCH_NOTIFICATIONS",
        sa.Column(
            "ID",
            sa.Integer(),
            sa.Identity(start=1),
            primary_key=True,
        ),
        sa.Column(
            "RECIPIENT_ID",
            sa.Integer(),
            sa.ForeignKey("USER_TABLE.ID", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "ACTOR_ID",
            sa.Integer(),
            sa.ForeignKey("USER_TABLE.ID", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("RESPONSE_KEY", sa.String(length=50), nullable=False),
        sa.Column("OPTION_ID", sa.String(length=100), nullable=False),
        sa.Column(
            "IS_READ",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "CREATED_AT",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "RECIPIENT_ID",
            "ACTOR_ID",
            "RESPONSE_KEY",
            "OPTION_ID",
            name="USER_MATCH_NOTIFICATION_UQ",
        ),
    )
    op.create_index(
        "USER_MATCH_RECIPIENT_IX",
        "USER_MATCH_NOTIFICATIONS",
        ["RECIPIENT_ID", "CREATED_AT"],
    )


def downgrade() -> None:
    op.drop_index(
        "USER_MATCH_RECIPIENT_IX",
        table_name="USER_MATCH_NOTIFICATIONS",
    )
    op.drop_table("USER_MATCH_NOTIFICATIONS")
    op.drop_index(
        "POST_CHOICE_LOOKUP_IX",
        table_name="POST_CHOICE_METADATA",
    )
    op.drop_table("POST_CHOICE_METADATA")
