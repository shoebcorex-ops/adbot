import logging
from aiogram import Bot, Dispatcher
from app.config import settings
from app.bot import commands
from app.bot.handlers import start, menu

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aiogram_bot_loader")

async def main():
    logger.info("Initializing Aiogram 3.x bot client...")
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()
    
    # Register standard command menus
    await commands.set_bot_commands(bot)
    
    # Include handlers
    dp.include_router(start.router)
    dp.include_router(menu.router)
    
    logger.info("Starting long-polling listener for Telegram control panel...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
