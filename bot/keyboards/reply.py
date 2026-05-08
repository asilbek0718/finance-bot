from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from bot.utils.i18n import t

def get_main_menu() -> ReplyKeyboardMarkup:
    """Returns the main menu reply keyboard."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=t("add_transaction")),
            ],
            [
                KeyboardButton(text=t("reports")),
                KeyboardButton(text=t("voice_input_btn")),
            ],
            [
                KeyboardButton(text=t("balance_btn")),
            ],
        ],
        resize_keyboard=True,
        persistent=True
    )

def get_cancel_menu() -> ReplyKeyboardMarkup:
    """Returns a simple cancel keyboard."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t("cancel"))]],
        resize_keyboard=True
    )
