from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from bot.keyboards.reply import get_main_menu
from bot.utils.i18n import t

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handler for the /start command."""
    welcome_text = t("start_welcome", name=message.from_user.first_name)
    await message.answer(welcome_text, reply_markup=get_main_menu())

@router.message(F.text == t("voice_input_btn"))
async def cmd_voice_help(message: Message):
    """Handler for Voice Input Help button."""
    help_text = t("voice_help_text")
    await message.answer(help_text, parse_mode="Markdown")
