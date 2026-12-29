"""Shared usage counters and optional invitation passcodes.

Revision ID: 0002_hardening
Revises: 0001_collaboration
Create Date: 2026-12-29

Additive only: existing rows keep working (no passcode, zero failures).
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_hardening"
down_revision = "0001_collaboration"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("invitations", sa.Column("passcode_hash", sa.String(160), nullable=True))
    op.add_column(
        "invitations",
        sa.Column("passcode_failures", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "usage_counters",
        sa.Column("key", sa.String(96), primary_key=True),
        sa.Column("window_start", sa.DateTime(), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
    )
    op.create_index("ix_usage_counters_window_start", "usage_counters", ["window_start"])


def downgrade() -> None:
    op.drop_index("ix_usage_counters_window_start", "usage_counters")
    op.drop_table("usage_counters")
    op.drop_column("invitations", "passcode_failures")
    op.drop_column("invitations", "passcode_hash")
