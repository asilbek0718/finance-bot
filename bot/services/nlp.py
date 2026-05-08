import re
import os
import json
import logging
import urllib.request
from bot.utils.i18n import t

try:
    from pydub import AudioSegment
    import speech_recognition as sr
    VOICE_ENABLED = True
except ImportError as e:
    logging.warning(f"Voice dependencies missing: {e}")
    VOICE_ENABLED = False

# --- Caching ---
# Simple dict cache: text -> parsed_data
NLP_CACHE = {}

# --- Dictionaries ---
UZBEK_NUMBERS = {
    "nol": 0, "bir": 1, "ikki": 2, "uch": 3, "to'rt": 4, "tort": 4, 
    "besh": 5, "olti": 6, "yetti": 7, "sakkiz": 8, "to'qqiz": 9, "toqqiz": 9,
    "o'n": 10, "on": 10, "yigirma": 20, "o'ttiz": 30, "ottiz": 30,
    "qirq": 40, "ellik": 50, "oltmish": 60, "yetmish": 70, "sakson": 80, "toqson": 90,
    "yuz": 100, "ming": 1000, "million": 1000000, "milliard": 1000000000
}

INCOME_KEYWORDS = ['ishlab topdim', 'daromad', 'oldim', 'tushdi', 'oylik']
EXPENSE_KEYWORDS = ['ishlatdim', 'sarfladim', 'berdim', 'ketdi', "to'ladim", "toladim", 'xarajat']

# Filler words are automatically ignored by our token matching logic
CATEGORIES = {
    'ovqat': ['ovqat', 'tushlik', 'nonushta', 'kechki', 'kafe', 'restoran', 'kofe', 'choy'],
    'taksi': ['taksi', 'taxi', 'yandex'],
    'transport': ['transport', 'avtobus', 'metro', "yo'lkira", 'yolkira'],
    'kiyim': ['kiyim', 'koylak', 'shim', 'poyabzal', 'kurtka'],
    "o'yin": ["o'yin", 'oyin', 'ps', 'klub'],
    'ijara': ['ijara', 'kvartira', 'arenda'],
    'internet': ['internet', 'wifi', 'megabayt'],
    'telefon': ['telefon', 'paynet', 'balans']
}

def convert_ogg_to_wav(ogg_path: str, wav_path: str):
    """Convert OGG voice message to WAV format using pydub (requires ffmpeg)."""
    if not VOICE_ENABLED:
        raise RuntimeError("pydub module is not installed.")
    audio = AudioSegment.from_ogg(ogg_path)
    audio.export(wav_path, format="wav")

def process_voice_to_text(wav_path: str, language: str = "uz-UZ") -> str:
    """Use SpeechRecognition with Google Web Speech API to transcribe."""
    if not VOICE_ENABLED:
        raise RuntimeError("speech_recognition module is not installed.")
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        audio_data = recognizer.record(source)
        try:
            return recognizer.recognize_google(audio_data, language=language)
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            return ""

# Unit words that explicitly indicate a multiplier was spoken
EXPLICIT_UNITS = {'ming', 'million', 'mln', 'milliard', 'mlrd'}

def parse_uzbek_amount(text: str) -> tuple:
    """
    Robust Uzbek number parser.
    Returns (amount: int, unit_found: bool).
    Examples:
    - "150 ming" -> (150000, True)
    - "123"      -> (123,    False)   # no unit spoken
    - "1 million" -> (1000000, True)
    - "1.5 million" -> (1500000, True)
    - "50 ming so'm" -> (50000, True)
    """
    text = text.lower().replace(",", ".")
    tokens = re.findall(r'\d+(?:\.\d+)?|[a-z\'`oʻ]+', text)

    amount = 0.0
    current = 0.0
    unit_found = False

    multiplier_map = {
        'ming': 1_000,
        'million': 1_000_000,
        'mln': 1_000_000,
        'milliard': 1_000_000_000,
        'mlrd': 1_000_000_000
    }

    found = False
    for token in tokens:
        token = token.replace('`', "'").replace('ʻ', "'")

        is_digit = re.match(r'^\d+(?:\.\d+)?$', token)

        if is_digit:
            if current != 0:
                amount += current
            current = float(token)
            found = True
        elif token in multiplier_map:
            if current == 0:
                current = 1.0
            amount += current * multiplier_map[token]
            current = 0.0
            found = True
            unit_found = True
        elif token in UZBEK_NUMBERS:
            val = UZBEK_NUMBERS[token]
            if val == 100:
                if current == 0: current = 1
                current *= val
            elif val >= 1000:
                if current == 0: current = 1
                amount += current * val
                current = 0
                unit_found = True
            else:
                current += val
            found = True

    amount += current

    if not found:
        return 0, False

    final_amount = int(amount)

    # Validation: Max 100 billion, strictly positive
    if final_amount > 100_000_000_000 or final_amount <= 0:
        return 0, False

    return final_amount, unit_found


def apply_ming_default(raw_amount: int, unit_found: bool) -> tuple:
    """
    Smart default: if number is 100-9999 and no unit was explicitly spoken,
    assume 'ming' was dropped by STT and propose x1000.
    Returns (proposed_amount: int, needs_confirmation: bool).
    """
    if not unit_found and 100 <= raw_amount <= 9999:
        return raw_amount * 1000, True
    return raw_amount, False

def detect_type(text: str) -> str:
    text_lower = text.lower()
    for word in INCOME_KEYWORDS:
        if word in text_lower:
            return "income"
    for word in EXPENSE_KEYWORDS:
        if word in text_lower:
            return "expense"
    return None

def detect_category(text: str) -> str:
    text_lower = text.lower()
    for cat, keywords in CATEGORIES.items():
        for kw in keywords:
            if kw in text_lower:
                return cat
    return t("other")

def ai_parse_text_sync(text: str) -> dict:
    """Synchronous AI fallback using OpenAI API via urllib"""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
        
    url = "https://api.openai.com/v1/chat/completions"
    prompt = f"""
You are an expert Uzbek language assistant. Extract transaction details from the following text.
Return ONLY a JSON object with this exact structure:
{{
  "type": "income" or "expense",
  "amount": number,
  "category": string
}}
Text: "{text}"
    """
    
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    })
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.status == 200:
                body = response.read()
                data = json.loads(body)
                content = data['choices'][0]['message']['content']
                content = content.replace('```json', '').replace('```', '').strip()
                parsed = json.loads(content)
                return {
                    "amount": int(float(parsed.get("amount", 0))),
                    "type": parsed.get("type", "expense"),
                    "category": parsed.get("category", t("other"))
                }
    except Exception as e:
        logging.warning(f"AI Sync fallback failed: {e}")
        return None

def parse_transaction_text(text: str) -> dict:
    """
    Hybrid NLP System: Local parsing + AI Fallback.
    Parse text to extract amount, type, and category.

    Special behaviour:
    - If a bare number 100-9999 is detected with no explicit unit (ming/mln/…),
      the result carries needs_ming_confirmation=True so the caller can ask
      the user "Siz X 000 so'm demoqchimisiz?" before saving.
    - Both the original text and the parsed number are logged.
    """
    text_clean = text.lower().strip()

    # 1. Check cache for performance
    if text_clean in NLP_CACHE:
        return NLP_CACHE[text_clean]

    try:
        # Layer 1: Fast local parser
        raw_amount, unit_found = parse_uzbek_amount(text_clean)
        t_type = detect_type(text_clean)
        category = detect_category(text_clean)

        # --- Smart ming-default ---
        proposed_amount, needs_ming_confirmation = apply_ming_default(raw_amount, unit_found)
        amount = proposed_amount if needs_ming_confirmation else raw_amount

        logging.info(
            f"[NLP] original_text='{text}' | "
            f"raw_amount={raw_amount} | unit_found={unit_found} | "
            f"parsed_amount={amount} | needs_ming_confirmation={needs_ming_confirmation}"
        )

        # Calculate confidence
        confidence = 0
        if amount > 0: confidence += 40
        if t_type is not None: confidence += 30
        if category != "Boshqa": confidence += 30

        # Ensure default type
        if t_type is None:
            t_type = "expense"

        result = {
            "amount": amount,
            "raw_amount": raw_amount,
            "type": t_type,
            "category": category,
            "description": t("nlp_voice_extracted", text=text),
            "confidence": confidence,
            "needs_confirmation": (50 <= confidence < 80),
            "needs_ming_confirmation": needs_ming_confirmation,
        }

        # Layer 2: AI Fallback (only when not waiting for ming confirmation)
        if confidence < 80 and not needs_ming_confirmation:
            logging.info(f"Confidence {confidence}% is low, triggering AI fallback for: {text}")
            ai_result = ai_parse_text_sync(text)
            if ai_result:
                result["amount"] = ai_result["amount"]
                result["type"] = ai_result["type"]
                result["category"] = ai_result["category"]
                result["confidence"] = 99
                result["needs_confirmation"] = False

        # Handle the generic confirmation logic
        if result["needs_confirmation"] and not needs_ming_confirmation:
            action_word = t("nlp_action_expense") if result["type"] == "expense" else t("nlp_action_income")
            confirmation_msg = t("nlp_confirmation", amount=result['amount'], category=result['category'], action_word=action_word)
            result["description"] = confirmation_msg

        # Cache only fully-resolved results (not pending ming confirmation)
        if result["amount"] > 0 and not needs_ming_confirmation:
            NLP_CACHE[text_clean] = result

        return result

    except Exception as e:
        logging.error(f"NLP parsing error: {e}")
        # Safe fallback: NEVER crash
        return {
            "amount": 0,
            "raw_amount": 0,
            "type": "expense",
            "category": t("other"),
            "description": t("nlp_error_parsing", text=text),
            "confidence": 0,
            "needs_confirmation": True,
            "needs_ming_confirmation": False,
        }
