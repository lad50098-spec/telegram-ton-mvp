import secrets
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.ledger import LedgerType
from app.db.models.rocket_round import RocketRound, RocketRoundStatus
from app.db.models.user import User
from app.services.ledger_service import InsufficientBalanceError, apply_balance_change
from app.utils.decimal_utils import decimal_to_str

GROWTH_PER_SECOND = Decimal("0.15")
MIN_BET = Decimal("0.01")


class RocketError(Exception):
    pass


class RocketRoundNotFoundError(RocketError):
    pass


def generate_crash_multiplier() -> Decimal:
    bucket = secrets.randbelow(10_000)
    if bucket < 3500:
        value = Decimal("1.10") + Decimal(secrets.randbelow(41)) / Decimal("100")
    elif bucket < 7000:
        value = Decimal("1.50") + Decimal(secrets.randbelow(51)) / Decimal("100")
    elif bucket < 9000:
        value = Decimal("2.00") + Decimal(secrets.randbelow(201)) / Decimal("100")
    elif bucket < 9700:
        value = Decimal("4.00") + Decimal(secrets.randbelow(401)) / Decimal("100")
    else:
        value = Decimal("8.00") + Decimal(secrets.randbelow(701)) / Decimal("100")
    return value.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def _elapsed_seconds(started_at: datetime) -> Decimal:
    now = datetime.now(timezone.utc)
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    delta = now - started_at
    return Decimal(str(max(delta.total_seconds(), 0)))


def calculate_current_multiplier(started_at: datetime) -> Decimal:
    elapsed = _elapsed_seconds(started_at)
    current = Decimal("1") + elapsed * GROWTH_PER_SECOND
    return current.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


async def get_active_round(session: AsyncSession, user_id: int) -> RocketRound | None:
    result = await session.execute(
        select(RocketRound).where(
            RocketRound.user_id == user_id,
            RocketRound.status == RocketRoundStatus.ACTIVE,
        )
    )
    return result.scalar_one_or_none()


async def get_user_round(
    session: AsyncSession,
    user_id: int,
    round_id: int,
) -> RocketRound:
    result = await session.execute(
        select(RocketRound).where(
            RocketRound.id == round_id,
            RocketRound.user_id == user_id,
        )
    )
    round_ = result.scalar_one_or_none()
    if round_ is None:
        raise RocketRoundNotFoundError("Round not found")
    return round_


async def start_round(session: AsyncSession, user: User, bet_amount: Decimal) -> dict:
    if bet_amount < MIN_BET:
        raise RocketError(f"Minimum bet is {MIN_BET} TON")

    locked_user = await session.get(User, user.id, with_for_update=True)
    if locked_user is None:
        raise RocketError("User not found")

    active = await get_active_round(session, locked_user.id)
    if active is not None:
        raise RocketError("Active round already exists")

    if locked_user.ton_balance < bet_amount:
        raise InsufficientBalanceError("Insufficient TON")

    await apply_balance_change(
        session,
        locked_user,
        -bet_amount,
        LedgerType.ROCKET_BET,
        "Rocket bet",
    )

    crash_multiplier = generate_crash_multiplier()
    round_ = RocketRound(
        user_id=locked_user.id,
        bet_amount=bet_amount,
        crash_multiplier=crash_multiplier,
        status=RocketRoundStatus.ACTIVE,
        payout=Decimal("0"),
    )
    session.add(round_)
    await session.flush()

    return {
        "round_id": round_.id,
        "bet_amount": decimal_to_str(round_.bet_amount),
        "status": round_.status.value,
        "created_at": round_.created_at.isoformat(),
    }


async def _finalize_crash(session: AsyncSession, round_: RocketRound) -> RocketRound:
    round_.status = RocketRoundStatus.CRASHED
    round_.payout = Decimal("0")
    round_.ended_at = datetime.now(timezone.utc)
    return round_


async def get_round_current(session: AsyncSession, user_id: int, round_id: int) -> dict:
    round_ = await get_user_round(session, user_id, round_id)

    if round_.status != RocketRoundStatus.ACTIVE:
        payload = {
            "round_id": round_.id,
            "current_multiplier": decimal_to_str(
                round_.cashout_multiplier or round_.crash_multiplier
            ),
            "status": round_.status.value,
        }
        if round_.status == RocketRoundStatus.CRASHED:
            payload["crash_multiplier"] = decimal_to_str(round_.crash_multiplier)
        return payload

    current = calculate_current_multiplier(round_.created_at)
    if current >= round_.crash_multiplier:
        await _finalize_crash(session, round_)
        return {
            "round_id": round_.id,
            "current_multiplier": decimal_to_str(round_.crash_multiplier),
            "status": RocketRoundStatus.CRASHED.value,
            "crash_multiplier": decimal_to_str(round_.crash_multiplier),
        }

    return {
        "round_id": round_.id,
        "current_multiplier": decimal_to_str(current),
        "status": round_.status.value,
    }


async def cashout_round(session: AsyncSession, user: User, round_id: int) -> dict:
    round_ = await get_user_round(session, user.id, round_id)

    if round_.status == RocketRoundStatus.CASHED_OUT:
        raise RocketError("Round already cashed out")
    if round_.status == RocketRoundStatus.CRASHED:
        raise RocketError("Round already crashed")

    current = calculate_current_multiplier(round_.created_at)
    locked_user = await session.get(User, user.id, with_for_update=True)
    if locked_user is None:
        raise RocketError("User not found")

    if current >= round_.crash_multiplier:
        await _finalize_crash(session, round_)
        await session.flush()
        return {
            "round_id": round_.id,
            "status": RocketRoundStatus.CRASHED.value,
            "cashout_multiplier": None,
            "payout": "0",
            "crash_multiplier": decimal_to_str(round_.crash_multiplier),
            "ton_balance": decimal_to_str(locked_user.ton_balance),
        }

    payout = (round_.bet_amount * current).quantize(Decimal("0.00000001"), rounding=ROUND_DOWN)
    round_.status = RocketRoundStatus.CASHED_OUT
    round_.cashout_multiplier = current
    round_.payout = payout
    round_.ended_at = datetime.now(timezone.utc)

    await apply_balance_change(
        session,
        locked_user,
        payout,
        LedgerType.ROCKET_WIN,
        f"Rocket win x{current}",
    )
    await session.flush()

    return {
        "round_id": round_.id,
        "status": round_.status.value,
        "cashout_multiplier": decimal_to_str(current),
        "payout": decimal_to_str(payout),
        "ton_balance": decimal_to_str(locked_user.ton_balance),
    }
