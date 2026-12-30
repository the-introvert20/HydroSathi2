"""
Translation Handler for HydroSathi
Uses Groq LLM for translation (reuses the app's existing Groq credentials).
Supports: English, Hindi, Bengali, Marathi, Tamil
"""

import re
import logging
from typing import Optional
import streamlit as st

from groq_client import groq_available, groq_chat

GROQ_TRANSLATE_MODEL = "openai/gpt-oss-120b"

TRANSLATE_SYSTEM_PROMPT = (
    "You are a translation engine for HydroSathi, an Indian groundwater-data assistant. "
    "Translate the user's text exactly into the requested target language. "
    "Preserve numbers, units, state names and markdown formatting unchanged. "
    "Output ONLY the translation, with no preamble, explanation, quotes or notes."
)


class TranslationHandler:

    SUPPORTED_LANGUAGES = {
        'en': 'English',
        'hi': 'Hindi (हिंदी)',
        'bn': 'Bengali (বাংলা)',
        'mr': 'Marathi (मराठी)',
        'ta': 'Tamil (தமிழ்)'
    }

    LANGUAGE_NAMES = {
        'en': 'English',
        'hi': 'Hindi',
        'bn': 'Bengali',
        'mr': 'Marathi',
        'ta': 'Tamil'
    }

    LANGUAGE_CODES = {
        'English': 'en',
        'Hindi (हिंदी)': 'hi',
        'Bengali (বাংলা)': 'bn',
        'Marathi (मराठी)': 'mr',
        'Tamil (தமிழ்)': 'ta'
    }

    def __init__(self):
        self.last_backend = None

    def is_available(self) -> bool:
        return groq_available()

    def detect_language(self, text: str) -> str:
        if not text or not text.strip():
            return 'en'
        if re.search(r'[\u0900-\u097F]', text):
            marathi_keywords = [
                'म्हणजे', 'आहे', 'मध्ये', 'च्या', 'ला', 'ने', 'होते',
                'करणे', 'घेणे', 'देणे', 'येणे', 'जाणे',
            ]
            if any(kw in text for kw in marathi_keywords):
                return 'mr'
            return 'hi'
        if re.search(r'[\u0980-\u09FF]', text):
            return 'bn'
        if re.search(r'[\u0B80-\u0BFF]', text):
            return 'ta'
        return 'en'

    def translate(self, text: str, target_lang: str, source_lang: str = 'auto') -> str:
        if not text.strip():
            return text
        if target_lang == source_lang or (target_lang == 'en' and source_lang == 'en'):
            return text
        if not groq_available():
            return text

        source_name = self.LANGUAGE_NAMES.get(source_lang, 'the source language')
        target_name = self.LANGUAGE_NAMES.get(target_lang, target_lang)
        prompt = (
            f"Translate the following text from {source_name} into {target_name}.\n\n"
            f"Text:\n{text}"
        )
        result = groq_chat(
            prompt,
            system=TRANSLATE_SYSTEM_PROMPT,
            model=GROQ_TRANSLATE_MODEL,
            temperature=0.2,
            max_tokens=1200,
        )
        if result:
            self.last_backend = 'groq'
            return result
        return text

    def get_language_name(self, lang_code: str) -> str:
        return self.SUPPORTED_LANGUAGES.get(lang_code, 'English')

    def get_language_code(self, lang_name: str) -> str:
        return self.LANGUAGE_CODES.get(lang_name, 'en')

    def get_error_message(self) -> str:
        if not groq_available():
            return "Set GROQ_API_KEY to enable translation."
        return "Unknown error"

    def get_translator_info(self) -> str:
        return "Groq"


@st.cache_resource
def get_translation_handler():
    return TranslationHandler()
