from aiohttp import web
from sqlalchemy import select

from app.api.middleware.auth import get_user_id
from app.db.models.bonus_request import BonusRequest
from app.db.models.deposit import Deposit
from app.db.models.ledger import LedgerEntry
from app.db.models.rocket_round import RocketRound
from app.db.session import async_session_factory
from app.utils.decimal_utils import decimal_to_str
from app.utils.responses import json_response


async def get_history(request: web.Request) -> web.Response:
    user_id = get_user_id(request)

    async with async_session_factory() as session:
        ledger = (
            await session.execute(
                select(LedgerEntry)
                .where(LedgerEntry.user_id == user_id)
                .order_by(LedgerEntry.created_at.desc())
                .limit(100)
            )
        ).scalars().all()

        deposits = (
            await session.execute(
                select(Deposit)
                .where(Deposit.user_id == user_id)
                .order_by(Deposit.created_at.desc())
                .limit(50)
            )
        ).scalars().all()

        rocket_rounds = (
            await session.execute(
                select(RocketRound)
                .where(RocketRound.user_id == user_id)
                .order_by(RocketRound.created_at.desc())
                .limit(50)
            )
        ).scalars().all()

        bonus_requests = (
            await session.execute(
                select(BonusRequest)
                .where(BonusRequest.user_id == user_id)
                .order_by(BonusRequest.created_at.desc())
                .limit(50)
            )
        ).scalars().all()

    return json_response(
        {
            "ledger": [
                {
                    "id": e.id,
                    "type": e.type.value,
                    "amount": decimal_to_str(e.amount),
                    "balance_after": decimal_to_str(e.balance_after),
                    "description": e.description,
                    "created_at": e.created_at.isoformat(),
                }
                for e in ledger
            ],
            "deposits": [
                {
                    "id": d.id,
                    "payment_id": d.payment_id,
                    "amount_ton": decimal_to_str(d.amount_ton),
                    "ton_amount": decimal_to_str(d.ton_amount),
                    "comment": d.comment,
                    "tx_hash": d.tx_hash,
                    "status": d.status.value,
                    "created_at": d.created_at.isoformat(),
                    "confirmed_at": d.confirmed_at.isoformat() if d.confirmed_at else None,
                }
                for d in deposits
            ],
            "rocket_rounds": [
                {
                    "id": r.id,
                    "bet_amount": decimal_to_str(r.bet_amount),
                    "crash_multiplier": decimal_to_str(r.crash_multiplier),
                    "cashout_multiplier": decimal_to_str(r.cashout_multiplier)
                    if r.cashout_multiplier
                    else None,
                    "payout": decimal_to_str(r.payout),
                    "status": r.status.value,
                    "created_at": r.created_at.isoformat(),
                    "ended_at": r.ended_at.isoformat() if r.ended_at else None,
                }
                for r in rocket_rounds
            ],
            "bonus_requests": [
                {
                    "id": b.id,
                    "ton_amount": decimal_to_str(b.ton_amount),
                    "user_comment": b.user_comment,
                    "status": b.status.value,
                    "created_at": b.created_at.isoformat(),
                    "reviewed_at": b.reviewed_at.isoformat() if b.reviewed_at else None,
                }
                for b in bonus_requests
            ],
        }
    )
