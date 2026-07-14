from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeDefault

async def set_bot_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="Engage platform onboarding and guidelines"),
        BotCommand(command="menu", description="Launch the central scheduling control cockpit"),
        BotCommand(command="help", description="Review anti-spam guidelines and rate limits"),
    ]
    await bot.set_my_commands(commands=commands, scope=BotCommandScopeDefault())
