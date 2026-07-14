from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

router = Router()

class MessageSourceStates(StatesGroup):
    searching = State()

def get_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👥 Connections Quota", callback_data="btn_accounts"),
                InlineKeyboardButton(text="📈 Live Campaigns", callback_data="btn_campaigns"),
            ],
            [
                InlineKeyboardButton(text="📥 Message Source", callback_data="btn_message_source"),
                InlineKeyboardButton(text="🤖 Automation rules", callback_data="btn_automation"),
            ],
            [
                InlineKeyboardButton(text="🚀 Performance metrics", callback_data="btn_metrics"),
                InlineKeyboardButton(text="🌐 Launch Web App", url="https://yourdomain.com/dashboard")
            ]
        ]
    )

def get_source_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💬 Saved Messages", callback_data="btn_src_saved"),
                InlineKeyboardButton(text="📂 Source Collections", callback_data="btn_src_collections"),
            ],
            [
                InlineKeyboardButton(text="⏱️ Recently Used Sources", callback_data="btn_src_recent"),
                InlineKeyboardButton(text="🔍 Search Saved Messages", callback_data="btn_src_search"),
            ],
            [
                InlineKeyboardButton(text="🔄 Refresh Messages", callback_data="btn_src_refresh"),
            ],
            [
                InlineKeyboardButton(text="🔙 Back to Main Cockpit", callback_data="btn_back")
            ]
        ]
    )

@router.message(Command("menu"))
async def cmd_menu(message: Message):
    await message.answer(
        "🛠️ **Central Control Cockpit**\n\n"
        "Manage, schedule, and automate campaign sends directly from your phone.",
        reply_markup=get_menu_keyboard(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "btn_accounts")
async def btn_accounts_cb(callback: CallbackQuery):
    await callback.message.edit_text(
        "👥 **Telegram MTProto Account Pool**\n\n"
        "🟢 Default: +1 (555) 019-2834 (Active)\n"
        "📈 Limits: 14 / 150 daily postings sent\n"
        "🛡️ Health status: Stable",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back", callback_data="btn_back")]
            ]
        ),
        parse_mode="Markdown"
    )

# --- Message Source Submenu Handlers ---

@router.callback_query(F.data == "btn_message_source")
async def btn_message_source_cb(callback: CallbackQuery):
    await callback.message.edit_text(
        "📥 **Message Source Control**\n\n"
        "Select, search, and manage advertisement copy/media directly from your connected Telegram account's **Saved Messages** via Telethon.\n\n"
        "Choose an action below:",
        reply_markup=get_source_keyboard(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "btn_src_saved")
async def btn_src_saved_cb(callback: CallbackQuery):
    await callback.message.edit_text(
        "💬 **Saved Messages Cache (Browse)**\n\n"
        "Below are the top cached messages retrieved from your account's personal Saved Messages:\n\n"
        "1️⃣ **[TEXT]** 🚀 Check out the updated live pricing plans...\n"
        "2️⃣ **[PHOTO]** Aesthetic poster design for hackathon... (hackathon_banner.jpg)\n"
        "3️⃣ **[VIDEO]** Quick video walkthrough showing how...\n"
        "4️⃣ **[ALBUM]** SaaS Dashboard Screenshots Pack (3 Photos)\n\n"
        "Select one of the above items via the Web Dashboard to launch active campaigns or create reusable Collections.",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
            ]
        ),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "btn_src_collections")
async def btn_src_collections_cb(callback: CallbackQuery):
    await callback.message.edit_text(
        "📂 **Saved Source Collections**\n\n"
        "Reusable collections currently registered for scheduling:\n\n"
        "📦 **Q3 High Impact Copy** (2 messages)\n"
        "▫️ Mode: Copy Mode (HTML)\n"
        "▫️ Order: Rotate Sequential\n\n"
        "📦 **Visual Campaign Pack** (3 messages)\n"
        "▫️ Mode: Forward Mode (Original Attribution)\n"
        "▫️ Order: Send All In Order",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
            ]
        ),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "btn_src_recent")
async def btn_src_recent_cb(callback: CallbackQuery):
    await callback.message.edit_text(
        "⏱️ **Recently Used Sources**\n\n"
        "These sources were recently scheduled or drafted:\n\n"
        "▫️ *ID: 201* - Q3 Pricing Announcement (used in SaaS Promo 2 hours ago)\n"
        "▫️ *ID: 212* - Screenshots Album (used in visual blast campaign)",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
            ]
        ),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "btn_src_search")
async def btn_src_search_cb(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MessageSourceStates.searching)
    await callback.message.edit_text(
        "🔍 **Search Saved Messages**\n\n"
        "Send me a keyword or phrase, and I will search through your cached Saved Messages text previews:",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Cancel", callback_data="btn_message_source")]
            ]
        ),
        parse_mode="Markdown"
    )

@router.message(MessageSourceStates.searching)
async def handle_search_keyword(message: Message, state: FSMContext):
    keyword = message.text
    await state.clear()
    
    # Simulate matching results
    results = []
    if "pricing" in keyword.lower() or "saas" in keyword.lower():
        results.append("▫️ **[ID 201]**: 🚀 Check out the updated live pricing...")
    if "hackathon" in keyword.lower() or "poster" in keyword.lower():
        results.append("▫️ **[ID 202]**: Aesthetic poster design for hackathon...")
        
    if results:
        res_text = "\n".join(results)
        await message.answer(
            f"🔍 **Search Results for: '{keyword}'**\n\n{res_text}",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
                ]
            ),
            parse_mode="Markdown"
        )
    else:
        await message.answer(
            f"🔍 **Search Results for: '{keyword}'**\n\nNo matches found in your cached Saved Messages.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
                ]
            ),
            parse_mode="Markdown"
        )

@router.callback_query(F.data == "btn_src_refresh")
async def btn_src_refresh_cb(callback: CallbackQuery):
    # Simulate contacting Telethon daemon
    await callback.answer("🔄 Connecting to Telethon node...", show_alert=False)
    await callback.message.edit_text(
        "🔄 **Synchronizing Cache...**\n\n"
        "Reading direct message streams from your account's personal **Saved Messages** chat via Telethon session safely...\n\n"
        "Please wait a few seconds...",
        parse_mode="Markdown"
    )
    
    # Simulate success after small delay
    import asyncio
    await asyncio.sleep(1)
    await callback.message.answer(
        "✅ **Cache Sync Successful!**\n\n"
        "▫️ Connected account: +1 (555) 019-2834\n"
        "▫️ Synchronized: **14 messages**\n"
        "▫️ Media assets parsed: 7 images, 3 videos, 1 whitepaper PDF, 1 sticker\n"
        "▫️ Albums processed: 1 media group",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Back to Source Menu", callback_data="btn_message_source")]
            ]
        ),
        parse_mode="Markdown"
    )

# --- Standard Back callback ---

@router.callback_query(F.data == "btn_back")
async def btn_back_cb(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🛠️ **Central Control Cockpit**\n\n"
        "Manage, schedule, and automate campaign sends directly from your phone.",
        reply_markup=get_menu_keyboard(),
        parse_mode="Markdown"
    )
