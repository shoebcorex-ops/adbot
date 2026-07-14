from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

router = Router()

def get_main_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔑 Accounts Quota", callback_data="menu_accounts"),
                InlineKeyboardButton(text="📅 Active Campaigns", callback_data="menu_campaigns"),
            ],
            [
                InlineKeyboardButton(text="⏳ System Metrics", callback_data="menu_metrics"),
                InlineKeyboardButton(text="🛡️ Safety Controls", callback_data="menu_safety"),
            ],
            [
                InlineKeyboardButton(text="🌐 Web Interface", url="https://yourdomain.com/dashboard")
            ]
        ]
    )

@router.message(Command("menu"))
async def show_menu(message: Message):
    await message.answer(
        "⚡ *Telegram Ad Scheduler Control Panel*\n\n"
        "Manage your MTProto campaigns, review group write-permissions, and monitor slow-mode parameters directly from here.",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "menu_accounts")
async def menu_accounts_callback(callback: CallbackQuery):
    await callback.message.edit_text(
        "👥 *Accounts & Rate-Limits*\n\n"
        "🟢 Default Account: +1 (234) 567-890\n"
        "⚡ Daily Posting Count: 14 / 150 messages\n"
        "⏳ Average Post Safe Delay: 12 seconds",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back to Menu", callback_data="menu_back")]
            ]
        ),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "menu_back")
async def menu_back_callback(callback: CallbackQuery):
    await callback.message.edit_text(
        "⚡ *Telegram Ad Scheduler Control Panel*\n\n"
        "Manage your MTProto campaigns, review group write-permissions, and monitor slow-mode parameters directly from here.",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="Markdown"
    )
