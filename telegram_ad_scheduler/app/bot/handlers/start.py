import logging
from aiogram import Router, types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

logger = logging.getLogger(__name__)
router = Router()


class OnboardingStates(StatesGroup):
    WAITING_FOR_AGREEMENT = State()


@router.message(CommandStart())
async def start_command_handler(message: types.Message, state: FSMContext):
    """
    Onboards new users into the Bot client dashboard.
    Enforces reading and accepting terms & anti-spam guidelines.
    """
    await state.clear()
    
    terms_text = (
        "<b>Welcome to Telegram Ad Scheduler</b>\n\n"
        "To get started, please review and accept our Terms of Service and Anti-Spam Policy:\n"
        "• You must own or have explicit permission to post in any groups you select.\n"
        "• You shall not execute deceptive, bulk, or automated private messaging spam.\n"
        "• All campaigns must respect group-specific rules and slow mode constraints.\n"
        "• We encrypt and decrypt your session strings strictly in-memory.\n\n"
        "Click the button below to accept the terms and connect your Telegram user account."
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ I Accept & Confirm", callback_data="accept_terms")
    builder.button(text="❌ Decline", callback_data="decline_terms")
    builder.adjust(1)

    await message.answer(terms_text, parse_mode="HTML", reply_markup=builder.as_markup())
    await state.set_state(OnboardingStates.WAITING_FOR_AGREEMENT)


@router.callback_query(OnboardingStates.WAITING_FOR_AGREEMENT, lambda c: c.data == "accept_terms")
async def accept_terms_callback(callback: types.CallbackQuery, state: FSMContext):
    """Saves user onboarding validation state and displays the core Main Menu."""
    await state.clear()
    
    # Normally, we would update the User's is_terms_accepted state in Postgres here
    
    menu_text = (
        "<b>🎉 Terms Accepted Successfully!</b>\n\n"
        "You are now ready to set up your scheduler campaigns:\n"
        "1. Click 'Connect Account' to authenticate via our secure HTTPS dashboard.\n"
        "2. Discovered groups will be evaluated by our Permission Engine.\n"
        "3. Compose your campaign and schedule delivery intervals safely."
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="🔗 Connect Telegram Account", url="https://yourdomain.com/auth/telegram")
    builder.button(text="📝 Create Advertisement", callback_data="menu_create_ad")
    builder.button(text="📊 View Campaigns", callback_data="menu_campaigns")
    builder.button(text="⚙️ Settings", callback_data="menu_settings")
    builder.adjust(1)

    await callback.message.edit_text(menu_text, parse_mode="HTML", reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(OnboardingStates.WAITING_FOR_AGREEMENT, lambda c: c.data == "decline_terms")
async def decline_terms_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handles terms refusal gracefully."""
    await callback.message.edit_text(
        "❌ <b>Access Denied</b>\n\nYou must agree to our Terms of Service and Anti-Spam Policy to utilize this scheduling service.",
        parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()
