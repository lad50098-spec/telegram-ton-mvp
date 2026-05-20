import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models._enum import pg_enum


class DepositStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    FAILED = "failed"


class Deposit(Base):
    __tablename__ = "deposits"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    payment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    amount_ton: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    ton_amount: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    comment: Mapped[str] = mapped_column(String(128), unique=True)
    tx_hash: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    status: Mapped[DepositStatus] = mapped_column(
        pg_enum(DepositStatus, "deposit_status"),
        default=DepositStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="deposits")
