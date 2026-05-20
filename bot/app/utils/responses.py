import json
from typing import Any

from aiohttp import web


def json_response(data: Any, status: int = 200) -> web.Response:
    return web.Response(
        text=json.dumps(data, ensure_ascii=False, default=str),
        content_type="application/json",
        status=status,
    )


def error_response(message: str, status: int = 400, detail: str | None = None) -> web.Response:
    body: dict[str, str] = {"error": message}
    if detail:
        body["detail"] = detail
    return json_response(body, status=status)
