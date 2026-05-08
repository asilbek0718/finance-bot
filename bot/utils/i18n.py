import json
import os
import logging

_locales = {}

def load_locales():
    global _locales
    # We expect this file to be run from the bot directory, so locales is in the project root
    # e.g., f-bot/locales/uz.json
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    locale_path = os.path.join(base_dir, 'locales', 'uz.json')
    
    try:
        with open(locale_path, 'r', encoding='utf-8') as f:
            _locales = json.load(f)
        logging.info(f"Loaded {len(_locales)} localization keys from {locale_path}")
    except Exception as e:
        logging.error(f"Failed to load locales from {locale_path}: {e}")

def t(key: str, **kwargs) -> str:
    """
    Get a translated string by key.
    Replaces {format_vars} with kwargs if provided.
    """
    if not _locales:
        load_locales()
        
    text = _locales.get(key, key)
    
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception as e:
            logging.error(f"Error formatting i18n key '{key}' with {kwargs}: {e}")
            return text
            
    return text
