from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from bot.utils.i18n import t

def get_transaction_type_menu() -> InlineKeyboardMarkup:
    """Inline keyboard for selecting transaction type."""
    builder = InlineKeyboardBuilder()
    builder.button(text=t("income_btn"), callback_data="type_income")
    builder.button(text=t("expense_btn"), callback_data="type_expense")
    builder.adjust(2)
    return builder.as_markup()

def get_report_period_menu() -> InlineKeyboardMarkup:
    """Inline keyboard for selecting report period."""
    builder = InlineKeyboardBuilder()
    builder.button(text=t("report_weekly"), callback_data="report_7")
    builder.button(text=t("report_monthly"), callback_data="report_30")
    builder.adjust(1)
    return builder.as_markup()

def get_ming_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Inline keyboard for confirming auto-applied 'ming' (x1000) assumption."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha", callback_data="ming_confirm_yes")
    builder.button(text="❌ Yo'q", callback_data="ming_confirm_no")
    builder.adjust(2)
    return builder.as_markup()

def get_balance_menu() -> InlineKeyboardMarkup:
    """Inline keyboard shown below the balance message."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🗑 Tranzaksiyani o‘chirish", callback_data="balance_delete_list")
    builder.button(text=t("balance_reset_btn"),  callback_data="balance_reset")
    builder.button(text=t("balance_back_btn"),   callback_data="balance_back")
    builder.adjust(1)
    return builder.as_markup()

def get_reset_confirm_keyboard() -> InlineKeyboardMarkup:
    """Two-step safety confirmation before wiping all transactions."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha, o'chirish", callback_data="balance_reset_confirm")
    builder.button(text="❌ Yo'q",          callback_data="balance_reset_cancel")
    builder.adjust(2)
    return builder.as_markup()

def get_delete_transaction_keyboard(transaction_id: int) -> InlineKeyboardMarkup:
    """Button for a single transaction in the list."""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ O‘chirish", callback_data=f"delete_transaction_{transaction_id}")
    return builder.as_markup()

def get_delete_confirm_keyboard(transaction_id: int) -> InlineKeyboardMarkup:
    """Confirmation buttons for deleting a specific transaction."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha", callback_data=f"confirm_delete_{transaction_id}")
    builder.button(text="❌ Yo‘q", callback_data=f"cancel_delete_{transaction_id}")
    builder.adjust(2)
    return builder.as_markup()
