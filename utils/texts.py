import os
import json
from loguru import logger

LOCALES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "locales")

class TranslationManager:
    def __init__(self):
        self.translations = {}
        self.load_translations()

    def load_translations(self):
        for lang in ["uz", "ru", "en"]:
            file_path = os.path.join(LOCALES_DIR, f"{lang}.json")
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    self.translations[lang] = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load translations for {lang}: {e}")
                self.translations[lang] = {}

    def get(self, key: str, lang: str = "uz", **kwargs) -> str:
        lang_dict = self.translations.get(lang, self.translations.get("uz", {}))
        text = lang_dict.get(key, key)
        if kwargs:
            try:
                text = text.format(**kwargs)
            except KeyError as e:
                logger.warning(f"KeyError formatting translation '{key}' in lang '{lang}': {e}")
        return text

# Global instance
texts = TranslationManager()
