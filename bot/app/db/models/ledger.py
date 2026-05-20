import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models._enum import pg_enum


class LedgerType(str, enum.Enum):
    DEPOSIT_TON = "deposit_ton"
    ROCKET_BET = "rocket_bet"
    ROCKET_WIN = "rocket_win"
    BONUS_REQUEST = "bonus_request"
    ADMIN_ADJUSTMENT = "admin_adjustment"


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[LedgerType] = mapped_column(pg_enum(LedgerType, "ledger_type"))
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    balance_after: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(back_populates="ledger_entries")
