import json
import os
from pybot.core.logger import logger

LANG_FOLDER = os.path.join(os.getcwd(), "lang")
DEFAULT_LANG = "en"
LANG_CACHE = {}

def load_language(lang_code):
    if lang_code in LANG_CACHE:
        return LANG_CACHE[lang_code]

    path = os.path.join(LANG_FOLDER, f"{lang_code}.json")
    if not os.path.exists(path):
        logger.warning(f"[Lang] Language '{lang_code}' file not found.")
        if lang_code == DEFAULT_LANG:
            return {}  # Final fallback
        return load_language(DEFAULT_LANG)

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        LANG_CACHE[lang_code] = data
        return data
    except json.JSONDecodeError:
        logger.error(f"[Lang] Invalid JSON format in '{lang_code}' file.")
        return {}

def get_string(lang_code, key):
    lang_data = load_language(lang_code)
    value = lang_data.get(key)
    if value:
        return value

    default_data = load_language(DEFAULT_LANG)
    fallback_value = default_data.get(key)

    if fallback_value:
        logger.warning(f"[Lang] '{key}' missing in '{lang_code}', using fallback.")
        return fallback_value

    logger.error(f"[Lang] '{key}' missing in both '{lang_code}' and default.")
    return key

def get_available_languages():
    return [
        f.split(".")[0]
        for f in os.listdir(LANG_FOLDER)
        if f.endswith(".json")
    ]