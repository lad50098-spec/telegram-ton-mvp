from aiohttp import web
from aiogram import Bot

from app.api.middleware.auth import auth_middleware
from app.api.middleware.cors import cors_middleware
from app.api.middleware.rate_limit import rate_limit_middleware
from app.api.routes import bonus, deposits, history, me, rocket


def create_api_app(bot: Bot) -> web.Application:
    app = web.Application(
        middlewares=[cors_middleware, rate_limit_middleware, auth_middleware],
    )
    app["bot"] = bot

    app.router.add_get("/api/me", me.get_me)
    app.router.add_get("/api/history", history.get_history)

    app.router.add_post("/api/deposits/create-intent", deposits.create_intent)
    app.router.add_get("/api/deposits/status/{payment_id}", deposits.get_status)
    app.router.add_post("/api/deposits/check/{payment_id}", deposits.check_deposit)

    app.router.add_post("/api/rocket/start", rocket.start)
    app.router.add_get("/api/rocket/current/{round_id}", rocket.current)
    app.router.add_post("/api/rocket/cashout", rocket.cashout)

    app.router.add_post("/api/bonus-requests", bonus.create_request)

    app.router.add_get("/health", _health)

    return app


async def _health(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})
