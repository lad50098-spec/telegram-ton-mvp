import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models._enum import pg_enum


class BonusRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class BonusRequest(Base):
    __tablename__ = "bonus_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    ton_amount: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    user_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[BonusRequestStatus] = mapped_column(
        pg_enum(BonusRequestStatus, "bonus_request_status"),
        default=BonusRequestStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="bonus_requests")
