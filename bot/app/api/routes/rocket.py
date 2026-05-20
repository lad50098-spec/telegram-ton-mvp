from aiohttp import web

from app.api.middleware.auth import get_db_user, get_user_id
from app.db.session import async_session_factory
from app.services.ledger_service import InsufficientBalanceError
from app.services.rocket_service import (
    RocketError,
    RocketRoundNotFoundError,
    cashout_round,
    get_round_current,
    start_round,
)
from app.utils.decimal_utils import to_decimal
from app.utils.responses import error_response, json_response


async def start(request: web.Request) -> web.Response:
    try:
        body = await request.json()
        bet_amount = to_decimal(body.get("bet_amount"), "bet_amount")
    except (ValueError, TypeError):
        return error_response("Invalid bet_amount")

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                data = await start_round(session, user, bet_amount)
        return json_response(data, status=201)
    except InsufficientBalanceError:
        return error_response("Insufficient TON", status=400)
    except RocketError as exc:
        return error_response(str(exc))


async def current(request: web.Request) -> web.Response:
    try:
        round_id = int(request.match_info["round_id"])
    except ValueError:
        return error_response("Invalid round_id")

    try:
        async with async_session_factory() as session:
            async with session.begin():
                data = await get_round_current(session, get_user_id(request), round_id)
        return json_response(data)
    except RocketRoundNotFoundError:
        return error_response("Round not found", status=404)


async def cashout(request: web.Request) -> web.Response:
    try:
        body = await request.json()
        round_id = int(body.get("round_id"))
    except (TypeError, ValueError):
        return error_response("Invalid round_id")

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                data = await cashout_round(session, user, round_id)
        return json_response(data)
    except RocketRoundNotFoundError:
        return error_response("Round not found", status=404)
    except RocketError as exc:
        return error_response(str(exc))
