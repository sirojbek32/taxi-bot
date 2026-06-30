import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import settings
from database.engine import init_db
from middlewares.user_check import UserCheckMiddleware
from handlers.common import start as common_start
from handlers.passenger import order as passenger_order, history as passenger_history
from handlers.driver import accept_order as driver_accept, stats as driver_stats
from loguru import logger
import sys

# Setup logging
logger.remove()
logger.add(sys.stdout, level="INFO", format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>")

async def main():
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully.")

    # Initialize bot and dispatcher
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    # Register Middlewares
    dp.message.outer_middleware(UserCheckMiddleware())
    dp.callback_query.outer_middleware(UserCheckMiddleware())

    # Register Routers
    dp.include_router(common_start.router)
    dp.include_router(passenger_order.router)
    dp.include_router(passenger_history.router)
    dp.include_router(driver_accept.router)
    dp.include_router(driver_stats.router)

    logger.info("Starting Telegram Bot polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
