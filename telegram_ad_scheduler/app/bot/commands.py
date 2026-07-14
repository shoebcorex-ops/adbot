from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeDefault

async def set_bot_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="Initialize authorization and view welcome message"),
        BotCommand(command="menu", description="Access the interactive scheduler dashboard"),
        BotCommand(command="help", description="Read usage documentation and anti-spam protocols"),
    ]
    await bot.set_my_commands(commands=commands, scope=BotCommandScopeDefault())
