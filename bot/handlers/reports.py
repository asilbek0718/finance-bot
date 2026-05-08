import os
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.types.input_file import FSInputFile

from bot.keyboards.reply import get_main_menu
from bot.keyboards.inline import get_report_period_menu
from bot.database.db import get_transactions
from bot.services.excel import generate_excel_report
from bot.utils.i18n import t

router = Router()

@router.message(F.text == t("reports"))
async def show_reports_menu(message: Message):
    """Show options for reports."""
    await message.answer(t("select_report_period"), reply_markup=get_report_period_menu())

@router.callback_query(F.data.startswith("report_"))
async def process_report_selection(callback: CallbackQuery):
    """Generate and send the Excel report."""
    days = int(callback.data.split("_")[1])
    user_id = callback.from_user.id
    
    await callback.message.edit_text(t("generating_report"))
    
    transactions = await get_transactions(user_id, days)
    
    if not transactions:
        await callback.message.edit_text(t("no_transactions_found", days=days))
        await callback.answer()
        return

    # Generate Excel
    try:
        file_path = generate_excel_report(transactions, user_id)
        
        if file_path and os.path.exists(file_path):
            document = FSInputFile(file_path)
            caption_str = t("report_weekly_caption") if days == 7 else t("report_monthly_caption")
            await callback.message.answer_document(
                document,
                caption=caption_str,
                reply_markup=get_main_menu()
            )
            # Optionally remove the file after sending
            os.remove(file_path)
        else:
            await callback.message.answer(t("error_generating_report"), reply_markup=get_main_menu())
    except Exception as e:
        await callback.message.answer(t("error_generating_report_e", e=e), reply_markup=get_main_menu())

    await callback.message.delete()
    await callback.answer()
