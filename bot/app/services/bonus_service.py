from decimal import Decimal

from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models.bonus_request import BonusRequest, BonusRequestStatus
from app.db.models.ledger import LedgerType
from app.db.models.user import User
from app.services.ledger_service import apply_balance_change
from app.services.notifications import send_bonus_request_notification
from app.utils.decimal_utils import decimal_to_str

MIN_BONUS_AMOUNT = Decimal("0.01")
MAX_COMMENT_LENGTH = 1000


class BonusRequestError(Exception):
    pass


async def create_bonus_request(
    session: AsyncSession,
    user: User,
    ton_amount: Decimal,
    user_comment: str | None,
    bot: Bot,
) -> dict:
    if ton_amount < MIN_BONUS_AMOUNT:
        raise BonusRequestError(f"Minimum amount is {MIN_BONUS_AMOUNT} TON")

    if user_comment and len(user_comment) > MAX_COMMENT_LENGTH:
        raise BonusRequestError("Comment is too long")

    locked_user = await session.get(User, user.id, with_for_update=True)
    if locked_user is None:
        raise BonusRequestError("User not found")

    if locked_user.ton_balance < ton_amount:
        raise BonusRequestError("Insufficient TON")

    await apply_balance_change(
        session,
        locked_user,
        -ton_amount,
        LedgerType.BONUS_REQUEST,
        "Bonus request hold",
    )

    request = BonusRequest(
        user_id=locked_user.id,
        ton_amount=ton_amount,
        user_comment=user_comment.strip() if user_comment else None,
        status=BonusRequestStatus.PENDING,
    )
    session.add(request)
    await session.flush()

    settings = get_settings()
    await send_bonus_request_notification(
        bot,
        settings.admin_channel_id,
        locked_user,
        ton_amount,
        locked_user.ton_balance,
        request.user_comment,
    )

    return {
        "request": {
            "id": request.id,
            "ton_amount": decimal_to_str(request.ton_amount),
            "user_comment": request.user_comment,
            "status": request.status.value,
            "created_at": request.created_at.isoformat(),
            "reviewed_at": None,
        },
        "ton_balance": decimal_to_str(locked_user.ton_balance),
    }
