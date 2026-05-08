from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Filter

from bot.database.db import get_balance, delete_all_transactions, get_last_7_days_transactions, delete_transaction
from bot.keyboards.inline import (
    get_balance_menu, 
    get_reset_confirm_keyboard,
    get_delete_transaction_keyboard,
    get_delete_confirm_keyboard
)
from bot.keyboards.reply import get_main_menu
from bot.utils.i18n import t

router = Router()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _fmt(n: int) -> str:
    """Format integer with Uzbek-style space thousands separator: 1500000 → '1 500 000'."""
    return f"{abs(n):,}".replace(",", " ")


def _build_balance_text(data: dict) -> str:
    income  = data["total_income"]
    expense = data["total_expense"]
    balance = data["balance"]

    if balance >= 0:
        result_line = t("balance_profit", amount=_fmt(balance))
    else:
        result_line = t("balance_loss", amount=_fmt(balance))

    return t(
        "balance_message",
        income=_fmt(income),
        expense=_fmt(expense),
        result=result_line,
    )


# ---------------------------------------------------------------------------
# Entry point – "💰 Balansim" reply button
# ---------------------------------------------------------------------------

@router.message(F.text == t("balance_btn"))
async def show_balance(message: Message):
    """Show current balance for the user."""
    data = await get_balance(message.from_user.id)
    text = _build_balance_text(data)
    await message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=get_balance_menu(),
    )


# ---------------------------------------------------------------------------
# Step 1 – user pressed "🔄 Balansni tozalash"
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "balance_reset")
async def ask_reset_confirm(callback: CallbackQuery):
    """Ask for explicit confirmation before deleting all data."""
    await callback.message.edit_text(
        t("balance_reset_confirm_prompt"),
        parse_mode="Markdown",
        reply_markup=get_reset_confirm_keyboard(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 2a – user confirmed deletion
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "balance_reset_confirm")
async def do_reset(callback: CallbackQuery):
    """Delete all transactions for this user and confirm."""
    deleted = await delete_all_transactions(callback.from_user.id)
    await callback.message.edit_text(
        t("balance_reset_done", count=deleted),
        parse_mode="Markdown",
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 2b – user cancelled deletion
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "balance_reset_cancel")
async def cancel_reset(callback: CallbackQuery):
    """Go back to balance view without deleting anything."""
    data = await get_balance(callback.from_user.id)
    text = _build_balance_text(data)
    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=get_balance_menu(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Back to main menu
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "balance_back")
async def balance_back(callback: CallbackQuery):
    """Dismiss balance message and show main menu hint."""
    await callback.message.delete()
    await callback.message.answer(
        t("balance_back_hint"),
        reply_markup=get_main_menu(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Transaction Deletion Feature
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "balance_delete_list")
async def show_delete_list(callback: CallbackQuery):
    """Show list of transactions from the last 7 days."""
    transactions = await get_last_7_days_transactions(callback.from_user.id)
    
    if not transactions:
        await callback.answer("Oxirgi 7 kunda tranzaksiyalar topilmadi.", show_alert=True)
        return

    await callback.message.delete()
    
    for tx in transactions:
        # tx: id, user_id, type, amount, category, description, created_at
        icon = "🟢 Daromad" if tx["type"] == "income" else "🔴 Xarajat"
        amount_str = f"{_fmt(int(tx['amount']))} so‘m"
        
        text = (
            f"{icon} — {amount_str}\n"
            f"📂 {tx['category']}\n"
            f"🕒 {tx['created_at']}"
        )
        
        await callback.message.answer(
            text,
            reply_markup=get_delete_transaction_keyboard(tx["id"])
        )
    
    await callback.answer()


@router.callback_query(F.data.startswith("delete_transaction_"))
async def ask_delete_confirm(callback: CallbackQuery):
    """Ask for confirmation before deleting a specific transaction."""
    tx_id = callback.data.split("_")[-1]
    await callback.message.edit_text(
        "Siz rostdan ham ushbu tranzaksiyani o‘chirmoqchimisiz?",
        reply_markup=get_delete_confirm_keyboard(int(tx_id))
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_delete_"))
async def do_delete_tx(callback: CallbackQuery):
    """Execute deletion of a single transaction."""
    tx_id = int(callback.data.split("_")[-1])
    success = await delete_transaction(tx_id, callback.from_user.id)
    
    if success:
        await callback.message.edit_text("✅ Tranzaksiya muvaffaqiyatli o‘chirildi.")
    else:
        await callback.message.edit_text("❌ Xatolik: Tranzaksiya topilmadi yoki sizga tegishli emas.")
    
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_delete_"))
async def cancel_delete_tx(callback: CallbackQuery):
    """Cancel deletion and show the transaction details again (or just notify)."""
    # For simplicity, we just inform that it was cancelled. 
    # Or we could try to rebuild the transaction text, but we don't have the data here without fetching again.
    # Given the requirements, a simple message or returning to balance is fine.
    await callback.message.edit_text("O‘chirish bekor qilindi.")
    await callback.answer()
