import time
from collections import defaultdict, deque

from aiohttp import web

from app.utils.responses import error_response

_WINDOW_SECONDS = 60
_MAX_REQUESTS = 60
_buckets: dict[str, deque[float]] = defaultdict(deque)


@web.middleware
async def rate_limit_middleware(request: web.Request, handler):
    if not request.path.startswith("/api/"):
        return await handler(request)

    key = request.headers.get("X-Telegram-Init-Data", "")[:64] or request.remote or "unknown"
    now = time.monotonic()
    bucket = _buckets[key]

    while bucket and now - bucket[0] > _WINDOW_SECONDS:
        bucket.popleft()

    if len(bucket) >= _MAX_REQUESTS:
        return error_response("Too many requests", status=429)

    bucket.append(now)
    return await handler(request)
