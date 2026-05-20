import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models._enum import pg_enum


class RocketRoundStatus(str, enum.Enum):
    ACTIVE = "active"
    CASHED_OUT = "cashed_out"
    CRASHED = "crashed"


class RocketRound(Base):
    __tablename__ = "rocket_rounds"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    bet_amount: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    crash_multiplier: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    cashout_multiplier: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    payout: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        default=Decimal("0"),
        server_default="0",
    )
    status: Mapped[RocketRoundStatus] = mapped_column(
        pg_enum(RocketRoundStatus, "rocket_round_status"),
        default=RocketRoundStatus.ACTIVE,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="rocket_rounds")
