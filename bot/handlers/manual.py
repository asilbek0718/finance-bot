from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.utils.states import TransactionState
from bot.keyboards.reply import get_main_menu, get_cancel_menu
from bot.keyboards.inline import get_transaction_type_menu
from bot.database.db import add_transaction
from bot.utils.i18n import t

router = Router()

@router.message(F.text == t("add_transaction"))
async def start_manual_entry(message: Message, state: FSMContext):
    """Start the FSM for adding a new transaction."""
    await state.set_state(TransactionState.waiting_for_type)
    await message.answer(t("select_type"), reply_markup=get_transaction_type_menu())
    # Send a cancel button in the regular keyboard
    await message.answer(t("can_cancel"), reply_markup=get_cancel_menu())

@router.callback_query(TransactionState.waiting_for_type, F.data.startswith("type_"))
async def process_type(callback: CallbackQuery, state: FSMContext):
    """Process the selected transaction type."""
    t_type = callback.data.split("_")[1] # 'income' or 'expense'
    await state.update_data(type=t_type)
    await state.set_state(TransactionState.waiting_for_amount)
    display_type = t("income") if t_type == "income" else t("expense")
    await callback.message.edit_text(t("selected_type", type=display_type))
    await callback.answer()

@router.message(TransactionState.waiting_for_amount, F.text)
async def process_amount(message: Message, state: FSMContext):
    """Process the entered amount."""
    if message.text == t("cancel"):
        await state.clear()
        return await message.answer(t("cancelled"), reply_markup=get_main_menu())

    try:
        amount = float(message.text.replace(' ', '').replace(',', '.'))
        if amount <= 0:
            raise ValueError
    except ValueError:
        return await message.answer(t("invalid_amount"))

    await state.update_data(amount=amount)
    await state.set_state(TransactionState.waiting_for_category)
    await message.answer(t("enter_category"))

@router.message(TransactionState.waiting_for_category, F.text)
async def process_category(message: Message, state: FSMContext):
    """Process the entered category."""
    if message.text == t("cancel"):
        await state.clear()
        return await message.answer(t("cancelled"), reply_markup=get_main_menu())

    await state.update_data(category=message.text)
    await state.set_state(TransactionState.waiting_for_description)
    await message.answer(t("enter_description"))

@router.message(TransactionState.waiting_for_description, F.text)
async def process_description(message: Message, state: FSMContext):
    """Process the entered description and save to database."""
    if message.text == t("cancel"):
        await state.clear()
        return await message.answer(t("cancelled"), reply_markup=get_main_menu())

    desc = "" if message.text == "/skip" else message.text
    
    data = await state.get_data()
    t_type = data['type']
    amount = data['amount']
    category = data['category']

    # Save to database
    await add_transaction(
        user_id=message.from_user.id,
        type=t_type,
        amount=amount,
        category=category,
        description=desc
    )

    await state.clear()
    
    emoji = "🟢" if t_type == "income" else "🔴"
    display_type = t("income") if t_type == "income" else t("expense")
    
    summary = t("transaction_saved", emoji=emoji, type=display_type, amount=amount, category=category, description=desc)
    await message.answer(summary, parse_mode="Markdown", reply_markup=get_main_menu())

@router.message(F.text == t("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    """Cancel FSM anytime."""
    current_state = await state.get_state()
    if current_state is not None:
        await state.clear()
    await message.answer(t("action_cancelled"), reply_markup=get_main_menu())
