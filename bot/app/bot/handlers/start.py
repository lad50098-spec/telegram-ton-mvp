from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import get_settings

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    settings = get_settings()
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🚀 Открыть приложение",
        web_app=WebAppInfo(url=settings.webapp_url),
    )

    await message.answer(
        "Привет! Открой Mini App, чтобы пополнить баланс, "
        "играть в Rocket и получать бонусы.",
        reply_markup=builder.as_markup(),
    )
