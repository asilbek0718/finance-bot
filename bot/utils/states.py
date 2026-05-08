from aiogram.fsm.state import State, StatesGroup

class TransactionState(StatesGroup):
    waiting_for_type = State()
    waiting_for_amount = State()
    waiting_for_category = State()
    waiting_for_description = State()

class VoiceConfirmState(StatesGroup):
    waiting_for_ming_confirmation = State()
