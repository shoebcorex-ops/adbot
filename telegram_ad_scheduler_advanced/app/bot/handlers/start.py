from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🗺️ Start Onboarding", callback_data="onboarding_start"),
                InlineKeyboardButton(text="📜 Read Safety Policy", callback_data="policy_view")
            ]
        ]
    )
    await message.answer(
        "👋 **Welcome to the Telegram Ad Scheduler SaaS Dashboard!**\n\n"
        "Configure automated campaigns, control MTProto user-level account connections, "
        "and track write permissions securely in full compliance with Telegram safety rules.\n\n"
        "Press below to begin Onboarding.",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
