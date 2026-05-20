"""rename credits columns to ton (idempotent)

Revision ID: 002
Revises: 001
Create Date: 2026-05-18

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return column in {col["name"] for col in inspector.get_columns(table)}


def _enum_has_value(enum_name: str, value: str) -> bool:
    bind = op.get_bind()
    result = bind.execute(
        sa.text(
            """
            SELECT 1 FROM pg_enum e
            JOIN pg_type t ON e.enumtypid = t.oid
            WHERE t.typname = :enum_name AND e.enumlabel = :value
            """
        ),
        {"enum_name": enum_name, "value": value},
    )
    return result.scalar() is not None


def upgrade() -> None:
    if _column_exists("users", "credit_balance"):
        op.alter_column("users", "credit_balance", new_column_name="ton_balance")
    if _column_exists("deposits", "credit_amount"):
        op.alter_column("deposits", "credit_amount", new_column_name="ton_amount")
    if _column_exists("bonus_requests", "credit_amount"):
        op.alter_column("bonus_requests", "credit_amount", new_column_name="ton_amount")

    if _enum_has_value("ledger_type", "deposit_credit") and not _enum_has_value(
        "ledger_type", "deposit_ton"
    ):
        op.execute("ALTER TYPE ledger_type RENAME VALUE 'deposit_credit' TO 'deposit_ton'")


def downgrade() -> None:
    if _enum_has_value("ledger_type", "deposit_ton") and not _enum_has_value(
        "ledger_type", "deposit_credit"
    ):
        op.execute("ALTER TYPE ledger_type RENAME VALUE 'deposit_ton' TO 'deposit_credit'")
    if _column_exists("bonus_requests", "ton_amount"):
        op.alter_column("bonus_requests", "ton_amount", new_column_name="credit_amount")
    if _column_exists("deposits", "ton_amount"):
        op.alter_column("deposits", "ton_amount", new_column_name="credit_amount")
    if _column_exists("users", "ton_balance"):
        op.alter_column("users", "ton_balance", new_column_name="credit_balance")
