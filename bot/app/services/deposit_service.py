import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models.deposit import Deposit, DepositStatus
from app.db.models.ledger import LedgerType
from app.db.models.user import User
from app.services.ledger_service import apply_balance_change
from app.services.ton_comment import encode_text_comment_payload
from app.services.toncenter import ToncenterClient
from app.utils.decimal_utils import decimal_to_str

MIN_DEPOSIT_TON = Decimal("0.1")
DEPOSIT_EXPIRY_MINUTES = 30
NANO_PER_TON = Decimal("1000000000")


class DepositError(Exception):
    pass


class DepositNotFoundError(DepositError):
    pass


def _generate_payment_id() -> str:
    return uuid.uuid4().hex


async def create_deposit_intent(
    session: AsyncSession,
    user: User,
    amount_ton: Decimal,
) -> dict:
    settings = get_settings()
    if not settings.ton_deposit_address:
        raise DepositError("Deposit address is not configured")

    if amount_ton < MIN_DEPOSIT_TON:
        raise DepositError(f"Minimum deposit is {MIN_DEPOSIT_TON} TON")

    payment_id = _generate_payment_id()
    comment = f"deposit_{payment_id}"
    ton_amount = amount_ton
    amount_nano = int(amount_ton * NANO_PER_TON)

    deposit = Deposit(
        user_id=user.id,
        payment_id=payment_id,
        amount_ton=amount_ton,
        ton_amount=ton_amount,
        comment=comment,
        status=DepositStatus.PENDING,
    )
    session.add(deposit)
    await session.flush()

    payload_b64 = encode_text_comment_payload(comment)

    return {
        "payment_id": payment_id,
        "deposit_address": settings.ton_deposit_address,
        "amount_nano_ton": str(amount_nano),
        "comment": comment,
        "payload": {
            "comment": comment,
            "payload_b64": payload_b64,
        },
    }


async def get_user_deposit(
    session: AsyncSession,
    user_id: int,
    payment_id: str,
) -> Deposit:
    result = await session.execute(
        select(Deposit).where(
            Deposit.payment_id == payment_id,
            Deposit.user_id == user_id,
        )
    )
    deposit = result.scalar_one_or_none()
    if deposit is None:
        raise DepositNotFoundError("Deposit not found")
    return deposit


def _is_expired(deposit: Deposit) -> bool:
    created = deposit.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) > created + timedelta(minutes=DEPOSIT_EXPIRY_MINUTES)


async def expire_if_needed(session: AsyncSession, deposit: Deposit) -> None:
    if deposit.status == DepositStatus.PENDING and _is_expired(deposit):
        deposit.status = DepositStatus.EXPIRED


def deposit_status_payload(deposit: Deposit) -> dict:
    return {
        "payment_id": deposit.payment_id,
        "status": deposit.status.value,
        "ton_amount": decimal_to_str(deposit.ton_amount),
        "amount_ton": decimal_to_str(deposit.amount_ton),
        "tx_hash": deposit.tx_hash,
        "confirmed_at": deposit.confirmed_at.isoformat() if deposit.confirmed_at else None,
    }


async def check_and_confirm_deposit(
    session: AsyncSession,
    user: User,
    payment_id: str,
    toncenter: ToncenterClient | None = None,
) -> dict:
    deposit = await get_user_deposit(session, user.id, payment_id)
    await expire_if_needed(session, deposit)

    if deposit.status == DepositStatus.CONFIRMED:
        return {
            "status": deposit.status.value,
            "ton_balance": decimal_to_str(user.ton_balance),
            "payment_id": deposit.payment_id,
        }

    if deposit.status in (DepositStatus.EXPIRED, DepositStatus.FAILED):
        raise DepositError(f"Deposit is {deposit.status.value}")

    client = toncenter or ToncenterClient()
    transfers = await client.fetch_incoming_transfers()

    for transfer in transfers:
        if transfer.comment != deposit.comment:
            continue
        if transfer.amount_ton < deposit.amount_ton:
            continue

        existing = await session.execute(
            select(Deposit).where(Deposit.tx_hash == transfer.tx_hash)
        )
        if existing.scalar_one_or_none():
            continue

        locked_user = await session.get(User, user.id, with_for_update=True)
        if locked_user is None:
            raise DepositError("User not found")

        deposit.tx_hash = transfer.tx_hash
        deposit.status = DepositStatus.CONFIRMED
        deposit.confirmed_at = datetime.now(timezone.utc)

        await apply_balance_change(
            session,
            locked_user,
            deposit.ton_amount,
            LedgerType.DEPOSIT_TON,
            f"TON deposit {deposit.payment_id}",
        )
        await session.flush()

        return {
            "status": deposit.status.value,
            "ton_balance": decimal_to_str(locked_user.ton_balance),
            "payment_id": deposit.payment_id,
        }

    return {
        "status": deposit.status.value,
        "ton_balance": decimal_to_str(user.ton_balance),
        "payment_id": deposit.payment_id,
    }
