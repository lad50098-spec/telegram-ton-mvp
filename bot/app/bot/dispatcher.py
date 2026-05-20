from aiogram import Dispatcher

from app.bot.handlers import start


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(start.router)
    return dp
