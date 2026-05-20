from aiohttp import web

from app.config import get_settings
from app.db.models.user import User
from app.db.session import async_session_factory
from app.services.init_data import InitDataValidationError, validate_init_data
from app.services.user_service import get_or_create_user
from app.utils.responses import error_response

INIT_DATA_HEADER = "X-Telegram-Init-Data"
USER_ID_KEY = "user_id"
TG_USER_KEY = "tg_user"


def get_user_id(request: web.Request) -> int:
    user_id = request.get(USER_ID_KEY)
    if user_id is None:
        raise web.HTTPUnauthorized(text="Unauthorized")
    return int(user_id)


async def get_db_user(session, request: web.Request) -> User:
    user = await session.get(User, get_user_id(request))
    if user is None:
        raise ValueError("User not found")
    return user


@web.middleware
async def auth_middleware(request: web.Request, handler):
    if not request.path.startswith("/api/"):
        return await handler(request)

    init_data = request.headers.get(INIT_DATA_HEADER)
    if not init_data:
        return error_response("Unauthorized", status=401)

    settings = get_settings()
    try:
        validated = validate_init_data(init_data, settings.bot_token)
    except InitDataValidationError:
        return error_response("Unauthorized", status=401)

    async with async_session_factory() as session:
        async with session.begin():
            db_user = await get_or_create_user(session, validated.user)

    request[TG_USER_KEY] = validated.user
    request[USER_ID_KEY] = db_user.id

    return await handler(request)
