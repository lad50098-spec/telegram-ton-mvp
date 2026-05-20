"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-18

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    ledger_type = sa.Enum(
        "deposit_ton",
        "rocket_bet",
        "rocket_win",
        "bonus_request",
        "admin_adjustment",
        name="ledger_type",
    )
    deposit_status = sa.Enum(
        "pending",
        "confirmed",
        "expired",
        "failed",
        name="deposit_status",
    )
    rocket_status = sa.Enum(
        "active",
        "cashed_out",
        "crashed",
        name="rocket_round_status",
    )
    bonus_status = sa.Enum(
        "pending",
        "approved",
        "rejected",
        name="bonus_request_status",
    )

    ledger_type.create(op.get_bind(), checkfirst=True)
    deposit_status.create(op.get_bind(), checkfirst=True)
    rocket_status.create(op.get_bind(), checkfirst=True)
    bonus_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("first_name", sa.String(length=255), nullable=True),
        sa.Column(
            "ton_balance",
            sa.Numeric(20, 8),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("telegram_id"),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"])

    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("type", ledger_type, nullable=False),
        sa.Column("amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("balance_after", sa.Numeric(20, 8), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ledger_entries_user_id", "ledger_entries", ["user_id"])

    op.create_table(
        "deposits",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("payment_id", sa.String(length=64), nullable=False),
        sa.Column("amount_ton", sa.Numeric(20, 8), nullable=False),
        sa.Column("ton_amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("comment", sa.String(length=128), nullable=False),
        sa.Column("tx_hash", sa.String(length=128), nullable=True),
        sa.Column(
            "status",
            deposit_status,
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("comment"),
        sa.UniqueConstraint("payment_id"),
        sa.UniqueConstraint("tx_hash"),
    )
    op.create_index("ix_deposits_user_id", "deposits", ["user_id"])
    op.create_index("ix_deposits_payment_id", "deposits", ["payment_id"])

    op.create_table(
        "rocket_rounds",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("bet_amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("crash_multiplier", sa.Numeric(12, 4), nullable=False),
        sa.Column("cashout_multiplier", sa.Numeric(12, 4), nullable=True),
        sa.Column(
            "payout",
            sa.Numeric(20, 8),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "status",
            rocket_status,
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rocket_rounds_user_id", "rocket_rounds", ["user_id"])

    op.create_table(
        "bonus_requests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("ton_amount", sa.Numeric(20, 8), nullable=False),
        sa.Column("user_comment", sa.Text(), nullable=True),
        sa.Column(
            "status",
            bonus_status,
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bonus_requests_user_id", "bonus_requests", ["user_id"])


def downgrade() -> None:
    op.drop_table("bonus_requests")
    op.drop_table("rocket_rounds")
    op.drop_table("deposits")
    op.drop_table("ledger_entries")
    op.drop_table("users")

    sa.Enum(name="bonus_request_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="rocket_round_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="deposit_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="ledger_type").drop(op.get_bind(), checkfirst=True)
