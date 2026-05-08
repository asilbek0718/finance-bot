import os
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.services.nlp import convert_ogg_to_wav, process_voice_to_text, parse_transaction_text
from bot.database.db import add_transaction
from bot.keyboards.inline import get_ming_confirmation_keyboard
from bot.utils.states import VoiceConfirmState
from bot.utils.i18n import t

router = Router()

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _fmt_amount(amount: int) -> str:
    """Format an integer with thousands separator, e.g. 123000 -> '123 000'."""
    return f"{amount:,}".replace(",", " ")


# ---------------------------------------------------------------------------
# Step 1 – receive voice message
# ---------------------------------------------------------------------------

@router.message(F.voice)
async def handle_voice_message(message: Message, state: FSMContext):
    """Handle incoming voice messages for automated parsing."""
    processing_msg = await message.answer(t("processing_voice"))

    try:
        # Download OGG file
        file_id = message.voice.file_id
        file = await message.bot.get_file(file_id)

        os.makedirs("downloads", exist_ok=True)
        ogg_path = f"downloads/{file_id}.ogg"
        wav_path = f"downloads/{file_id}.wav"

        await message.bot.download_file(file.file_path, ogg_path)

        # Convert to WAV
        try:
            convert_ogg_to_wav(ogg_path, wav_path)
        except Exception as e:
            await processing_msg.edit_text(t("error_audio_convert", e=e))
            return

        # Transcribe
        text = process_voice_to_text(wav_path, language="uz-UZ")
        if not text:
            # Fallback to English if nothing detected
            text = process_voice_to_text(wav_path, language="en-US")

        if not text:
            await processing_msg.edit_text(t("could_not_understand_audio"))
            return

        # Parse text
        data = parse_transaction_text(text)
        if not data or data.get("amount", 0) == 0:
            await processing_msg.edit_text(
                t("could_not_extract", text=text),
                parse_mode="Markdown"
            )
            return

        # ------------------------------------------------------------------
        # MANDATORY CONFIRMATION when 'ming' was silently dropped by STT
        # ------------------------------------------------------------------
        if data.get("needs_ming_confirmation"):
            raw_amount = data["raw_amount"]
            proposed_amount = data["amount"]  # already x1000

            logging.info(
                f"[VOICE] Ming-confirmation required | "
                f"original_text='{text}' | raw={raw_amount} | proposed={proposed_amount}"
            )

            # Persist parsed data in FSM so the callback can finalise saving
            await state.set_state(VoiceConfirmState.waiting_for_ming_confirmation)
            await state.update_data(
                voice_data=data,
                original_text=text,
                processing_msg_id=processing_msg.message_id,
            )

            confirm_text = t(
                "ming_confirm_prompt",
                amount=_fmt_amount(proposed_amount),
            )
            await processing_msg.edit_text(
                confirm_text,
                parse_mode="Markdown",
                reply_markup=get_ming_confirmation_keyboard(),
            )
            return

        # ------------------------------------------------------------------
        # No confirmation needed – save directly
        # ------------------------------------------------------------------
        await _save_and_reply(message, processing_msg, data, text)

    except Exception as e:
        await processing_msg.edit_text(t("an_error_occurred", e=e))
    finally:
        if 'ogg_path' in locals() and os.path.exists(ogg_path):
            os.remove(ogg_path)
        if 'wav_path' in locals() and os.path.exists(wav_path):
            os.remove(wav_path)


# ---------------------------------------------------------------------------
# Step 2a – user confirms "Ha" (Yes, multiply by 1000)
# ---------------------------------------------------------------------------

@router.callback_query(
    VoiceConfirmState.waiting_for_ming_confirmation,
    F.data == "ming_confirm_yes"
)
async def handle_ming_confirm_yes(callback: CallbackQuery, state: FSMContext):
    fsm_data = await state.get_data()
    data = fsm_data["voice_data"]
    original_text = fsm_data["original_text"]

    await state.clear()
    await callback.answer()

    logging.info(
        f"[VOICE] User confirmed ming assumption | "
        f"amount={data['amount']} | original_text='{original_text}'"
    )

    await _save_and_reply(callback.message, callback.message, data, original_text, edit=True)


# ---------------------------------------------------------------------------
# Step 2b – user rejects "Yo'q" (No, keep raw number)
# ---------------------------------------------------------------------------

@router.callback_query(
    VoiceConfirmState.waiting_for_ming_confirmation,
    F.data == "ming_confirm_no"
)
async def handle_ming_confirm_no(callback: CallbackQuery, state: FSMContext):
    fsm_data = await state.get_data()
    data = fsm_data["voice_data"]
    original_text = fsm_data["original_text"]

    # Revert to raw amount (no x1000)
    data["amount"] = data["raw_amount"]
    data["needs_ming_confirmation"] = False

    await state.clear()
    await callback.answer()

    logging.info(
        f"[VOICE] User rejected ming assumption | "
        f"raw_amount={data['amount']} | original_text='{original_text}'"
    )

    await _save_and_reply(callback.message, callback.message, data, original_text, edit=True)


# ---------------------------------------------------------------------------
# Shared helper – save to DB and send success reply
# ---------------------------------------------------------------------------

async def _save_and_reply(message, reply_target, data: dict, text: str, edit: bool = False):
    """Persist transaction and display success message."""
    await add_transaction(
        user_id=message.chat.id,
        type=data['type'],
        amount=data['amount'],
        category=data['category'],
        description=data['description']
    )

    emoji = "🟢" if data['type'] == "income" else "🔴"
    display_type = t("income") if data['type'] == "income" else t("expense")
    success_msg = t(
        "voice_saved",
        text=text,
        emoji=emoji,
        type=display_type,
        amount=data['amount'],
        category=data['category'],
    )

    if edit:
        await reply_target.edit_text(success_msg, parse_mode="Markdown")
    else:
        await reply_target.edit_text(success_msg, parse_mode="Markdown")
