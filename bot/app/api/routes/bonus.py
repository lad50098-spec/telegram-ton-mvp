from aiohttp import web
from aiogram import Bot

from app.api.middleware.auth import get_db_user
from app.db.session import async_session_factory
from app.services.bonus_service import BonusRequestError, create_bonus_request
from app.utils.decimal_utils import to_decimal
from app.utils.responses import error_response, json_response


async def create_request(request: web.Request) -> web.Response:
    bot: Bot = request.app["bot"]

    try:
        body = await request.json()
        ton_amount = to_decimal(body.get("ton_amount"), "ton_amount")
        user_comment = body.get("user_comment")
        if user_comment is not None and not isinstance(user_comment, str):
            raise ValueError("Invalid user_comment")
    except (ValueError, TypeError) as exc:
        return error_response(str(exc) if str(exc) else "Invalid request body")

    try:
        async with async_session_factory() as session:
            async with session.begin():
                user = await get_db_user(session, request)
                data = await create_bonus_request(
                    session,
                    user,
                    ton_amount,
                    user_comment,
                    bot,
                )
        return json_response(data, status=201)
    except BonusRequestError as exc:
        return error_response(str(exc), status=400)
