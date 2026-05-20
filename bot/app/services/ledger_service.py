from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.ledger import LedgerEntry, LedgerType
from app.db.models.user import User


class InsufficientBalanceError(Exception):
    pass


async def apply_balance_change(
    session: AsyncSession,
    user: User,
    amount: Decimal,
    entry_type: LedgerType,
    description: str,
) -> LedgerEntry:
    new_balance = user.ton_balance + amount
    if new_balance < 0:
        raise InsufficientBalanceError("Insufficient TON")

    user.ton_balance = new_balance
    entry = LedgerEntry(
        user_id=user.id,
        type=entry_type,
        amount=amount,
        balance_after=new_balance,
        description=description,
    )
    session.add(entry)
    return entry
