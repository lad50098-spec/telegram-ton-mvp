from aiohttp import web

from app.api.middleware.auth import get_db_user
from app.db.session import async_session_factory
from app.utils.decimal_utils import decimal_to_str
from app.utils.responses import error_response, json_response


async def get_me(request: web.Request) -> web.Response:
    try:
        async with async_session_factory() as session:
            user = await get_db_user(session, request)
    except ValueError:
        return error_response("User not found", status=404)

    return json_response(
        {
            "id": user.id,
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "ton_balance": decimal_to_str(user.ton_balance),
            "created_at": user.created_at.isoformat(),
        }
    )
