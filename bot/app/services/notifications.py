from datetime import datetime, timezone
from decimal import Decimal

from aiogram import Bot

from app.db.models.user import User


async def send_bonus_request_notification(
    bot: Bot,
    channel_id: int,
    user: User,
    ton_amount: Decimal,
    balance_after: Decimal,
    user_comment: str | None,
) -> None:
    username = f"@{user.username}" if user.username else "—"
    comment = user_comment.strip() if user_comment else "—"
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    text = (
        "🎁 Новая заявка на бонус\n\n"
        f"Пользователь: {username}\n"
        f"Telegram ID: {user.telegram_id}\n"
        f"Запросил TON: {ton_amount}\n"
        f"Баланс после заявки: {balance_after} TON\n"
        f"Комментарий: {comment}\n"
        f"Дата: {timestamp}"
    )
    await bot.send_message(chat_id=channel_id, text=text)
