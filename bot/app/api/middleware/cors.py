from aiohttp import web

from app.config import get_settings


def _apply_cors_headers(response: web.StreamResponse, origin: str) -> None:
    response.headers["Access-Control-Allow-Origin"] = origin
    response.headers["Vary"] = "Origin"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Headers"] = (
        "Content-Type, X-Telegram-Init-Data"
    )
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"


@web.middleware
async def cors_middleware(request: web.Request, handler):
    settings = get_settings()
    origin = request.headers.get("Origin", "").rstrip("/")
    allowed = settings.allowed_cors_origins()

    if request.method == "OPTIONS":
        response = web.Response(status=204)
        if origin and origin in allowed:
            _apply_cors_headers(response, origin)
        return response

    response = await handler(request)

    if origin and origin in allowed:
        _apply_cors_headers(response, origin)

    return response
