"""add friend activity events

Revision ID: e9174b6c2a30
Revises: c6a9e3b2d410
Create Date: 2026-11-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e9174b6c2a30"
down_revision: Union[str, None] = "c6a9e3b2d410"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "FRIEND_ACTIVITY",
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
        sa.Column(
            "FRIEND_REQUEST_ID",
            sa.Integer(),
            sa.ForeignKey("FRIEND_REQUESTS.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("EVENT_TYPE", sa.String(length=30), nullable=False),
        sa.Column(
            "CREATED_AT",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "FRIEND_ACTIVITY_RECIPIENT_IX",
        "FRIEND_ACTIVITY",
        ["RECIPIENT_ID", "CREATED_AT"],
    )


def downgrade() -> None:
    op.drop_index(
        "FRIEND_ACTIVITY_RECIPIENT_IX",
        table_name="FRIEND_ACTIVITY",
    )
    op.drop_table("FRIEND_ACTIVITY")
