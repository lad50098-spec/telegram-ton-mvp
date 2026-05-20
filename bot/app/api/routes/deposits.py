from aiohttp import web

from app.api.middleware.auth import get_db_user
from app.db.session import async_session_factory
from app.services.deposit_service import (
    DepositError,
    DepositNotFoundError,
    check_and_confirm_deposit,
    create_deposit_intent,
    deposit_status_payload,
    expire_if_needed,
    get_user_deposit,
)
from app.utils.decimal_utils import to_decimal
from app.utils.responses import error_response, json_response


async def create_intent(request: web.Request) -> web.Response:
    try:
        body = await request.json()
        amount_ton = to_decimal(body.get("amount_ton"), "amount_ton")
    except (ValueError, TypeError):
        return error_response("Invalid amount_ton")

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                data = await create_deposit_intent(session, user, amount_ton)
        return json_response(data, status=201)
    except ValueError:
        return error_response("User not found", status=404)
    except DepositError as exc:
        return error_response(str(exc))


async def get_status(request: web.Request) -> web.Response:
    payment_id = request.match_info["payment_id"]

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                deposit = await get_user_deposit(session, user.id, payment_id)
                await expire_if_needed(session, deposit)
                payload = deposit_status_payload(deposit)
        return json_response(payload)
    except DepositNotFoundError:
        return error_response("Deposit not found", status=404)


async def check_deposit(request: web.Request) -> web.Response:
    payment_id = request.match_info["payment_id"]

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                result = await check_and_confirm_deposit(session, user, payment_id)
        return json_response(result)
    except DepositNotFoundError:
        return error_response("Deposit not found", status=404)
    except DepositError as exc:
        return error_response(str(exc))
