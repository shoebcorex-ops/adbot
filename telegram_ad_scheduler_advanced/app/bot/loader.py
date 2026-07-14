import logging
from aiogram import Bot, Dispatcher
from app.config import settings
from app.bot import commands
from app.bot.handlers import start, menu

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("telegram_bot_service")

async def main():
    logger.info("Initializing Aiogram 3.x Telegram Control Bot Core...")
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()
    
    # Standard command menus setup
    await commands.set_bot_commands(bot)
    
    # Router inclusion
    dp.include_router(start.router)
    dp.include_router(menu.router)
    
    try:
        logger.info("Bot long-polling loop engaged.")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
