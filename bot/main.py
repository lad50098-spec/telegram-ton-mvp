import asyncio
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

_BOT_DIR = Path(__file__).resolve().parent
if str(_BOT_DIR) not in sys.path:
    sys.path.insert(0, str(_BOT_DIR))

load_dotenv(_BOT_DIR / ".env")
load_dotenv(_BOT_DIR.parent / ".env")

from aiohttp import web  # noqa: E402
from aiogram import Bot  # noqa: E402

from app.api.app import create_api_app  # noqa: E402
from app.bot.dispatcher import create_dispatcher  # noqa: E402
from app.config import get_settings  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


async def run() -> None:
    settings = get_settings()
    bot = Bot(token=settings.bot_token)
    dp = create_dispatcher()
    api_app = create_api_app(bot)

    runner = web.AppRunner(api_app)
    await runner.setup()
    site = web.TCPSite(runner, settings.api_host, settings.api_port)
    await site.start()
    logger.info("API server listening on http://%s:%s", settings.api_host, settings.api_port)

    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run())
