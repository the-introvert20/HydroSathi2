"""
Translation Handler for HydroSathi
Primary: deep-translator (free Google Translate provider, no API key)
Fallback: Groq LLM translation (reuses the app's existing Groq credentials)
Supports: English, Hindi, Bengali, Marathi, Tamil
"""

import re
import logging
from typing import Optional, Dict, Tuple
import streamlit as st

from groq_client import groq_available, groq_chat

# Translation imports with error handling
DEEPTRANSLATOR_AVAILABLE = False
try:
    from deep_translator import GoogleTranslator as DeepGoogleTranslator
    DEEPTRANSLATOR_AVAILABLE = True
    logging.info("Using deep-translator for translation")
except ImportError:
    logging.warning("deep-translator not available; translation will fall back to Groq")
except Exception as e:
    logging.error(f"Error importing deep-translator: {e}")

GROQ_TRANSLATE_MODEL = "openai/gpt-oss-120b"

TRANSLATE_SYSTEM_PROMPT = (
    "You are a translation engine for HydroSathi, an Indian groundwater-data assistant. "
    "Translate the user's text exactly into the requested target language. "
    "Preserve numbers, units, state names and markdown formatting unchanged. "
    "Output ONLY the translation, with no preamble, explanation, quotes or notes."
)


class TranslationHandler:
    """Handles multilingual translation with language detection"""

    # Supported languages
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

    # Language codes for gTTS compatibility
    LANGUAGE_CODES = {
        'English': 'en',
        'Hindi (हिंदी)': 'hi',
        'Bengali (বাংলা)': 'bn',
        'Marathi (मराठी)': 'mr',
        'Tamil (தமிழ்)': 'ta'
    }

    def __init__(self):
        self.last_backend = None
        self.initialization_error = None
        if not DEEPTRANSLATOR_AVAILABLE and not groq_available():
            self.initialization_error = (
                "Neither deep-translator nor a Groq API key is available. "
                "Install deep-translator or set GROQ_API_KEY."
            )

    def is_available(self) -> bool:
        """Check if any translation backend is available"""
        return DEEPTRANSLATOR_AVAILABLE or groq_available()

    def detect_language(self, text: str) -> str:
        """Detect language of input text from its script and vocabulary"""
        if not text or not text.strip():
            return 'en'
        try:
            if self._contains_devanagari(text):
                if self._contains_marathi_keywords(text):
                    return 'mr'
                return 'hi'
            elif self._contains_bengali(text):
                return 'bn'
            elif self._contains_tamil(text):
                return 'ta'
            return 'en'
        except Exception as e:
            logging.warning(f"Language detection failed: {e}")
            return 'en'

    def _contains_devanagari(self, text: str) -> bool:
        devanagari_pattern = re.compile(r'[\u0900-\u097F]')
        return bool(devanagari_pattern.search(text))

    def _contains_bengali(self, text: str) -> bool:
        bengali_pattern = re.compile(r'[\u0980-\u09FF]')
        return bool(bengali_pattern.search(text))

    def _contains_tamil(self, text: str) -> bool:
        tamil_pattern = re.compile(r'[\u0B80-\u0BFF]')
        return bool(tamil_pattern.search(text))

    def _contains_marathi_keywords(self, text: str) -> bool:
        marathi_keywords = [
            'म्हणजे', 'आहे', 'मध्ये', 'च्या', 'ला', 'ने', 'होते', 'असते',
            'करणे', 'घेणे', 'देणे', 'येणे', 'जाणे', 'बघणे', 'ऐकणे', 'बोलणे'
        ]
        return any(keyword in text for keyword in marathi_keywords)

    def _translate_via_groq(self, text: str, target_lang: str, source_lang: str) -> Optional[str]:
        """Fallback translator: ask the Groq-hosted model to translate"""
        if not groq_available():
            return None
        target_name = self.LANGUAGE_NAMES.get(target_lang, target_lang)
        source_name = self.LANGUAGE_NAMES.get(source_lang, 'the original language')
        prompt = (
            f"Translate the following text from {source_name} into {target_name}.\n\n"
            f"Text:\n{text}"
        )
        return groq_chat(
            prompt,
            system=TRANSLATE_SYSTEM_PROMPT,
            model=GROQ_TRANSLATE_MODEL,
            temperature=0.2,
            max_tokens=1200,
        )

    def translate(self, text: str, target_lang: str, source_lang: str = 'auto') -> str:
        """
        Translate text to target language.

        Args:
            text: Text to translate
            target_lang: Target language code (en, hi, bn, mr, ta)
            source_lang: Source language code (default: auto-detect)

        Returns:
            Translated text, or the original text if every backend fails
        """
        if not self.is_available() or not text.strip():
            return text

        if target_lang == 'en' and source_lang == 'en':
            return text

        # deep-translator needs a concrete source language
        deep_source = source_lang
        if deep_source in ('auto', None):
            deep_source = self.detect_language(text)

        # Preserve numbers, units, and place names
        preserved_text, placeholders = self._preserve_entities(text)

        # Primary: deep-translator
        translated_text = None
        if DEEPTRANSLATOR_AVAILABLE:
            try:
                translator_instance = DeepGoogleTranslator(source=deep_source, target=target_lang)
                translated_text = translator_instance.translate(preserved_text)
                if translated_text:
                    self.last_backend = 'deep-translator'
            except Exception as e:
                logging.warning(f"deep-translator failed: {e}")
                translated_text = None

        # Fallback: Groq-hosted model
        if not translated_text:
            translated_text = self._translate_via_groq(text, target_lang, deep_source)
            if translated_text:
                self.last_backend = 'groq'

        if not translated_text:
            logging.error("All translation backends failed; returning original text")
            return text

        # Placeholders were only applied to the deep-translator path
        if placeholders and self.last_backend == 'deep-translator':
            translated_text = self._restore_entities(translated_text, placeholders)

        return translated_text

    def _preserve_entities(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Preserve numbers, units, and place names during translation
        Returns: (modified_text, placeholders_dict)
        """
        placeholders = {}
        counter = 0

        patterns = [
            # Numbers with units (e.g., "123.45 HAM", "500 mm", "75%")
            (r'\b\d+\.?\d*\s*(?:HAM|ham|MM|mm|MCM|mcm|%|percent)\b', 'UNIT'),
            # Standalone numbers
            (r'\b\d+\.?\d*\b', 'NUM'),
            # Years (e.g., 2024-25, 2023)
            (r'\b20\d{2}(?:-\d{2})?\b', 'YEAR'),
            # Indian state names (preserve in English)
            (r'\b(?:DELHI|Delhi|PUNJAB|Punjab|HARYANA|Haryana|MAHARASHTRA|Maharashtra|GUJARAT|Gujarat|RAJASTHAN|Rajasthan|KARNATAKA|Karnataka|TAMIL NADU|Tamil Nadu|KERALA|Kerala|ANDHRA PRADESH|Andhra Pradesh|TELANGANA|Telangana|WEST BENGAL|West Bengal|BIHAR|Bihar|UTTAR PRADESH|Uttar Pradesh|MADHYA PRADESH|Madhya Pradesh|ANDAMAN|Andaman|NICOBAR|Nicobar|ASSAM|Assam|CHHATTISGARH|Chhattisgarh|GOA|Goa|HIMACHAL|Himachal|JHARKHAND|Jharkhand|MANIPUR|Manipur|MEGHALAYA|Meghalaya|MIZORAM|Mizoram|NAGALAND|Nagaland|ODISHA|Odisha|SIKKIM|Sikkim|TRIPURA|Tripura|UTTARAKHAND|Uttarakhand|ARUNACHAL|Arunachal|CHANDIGARH|Chandigarh|PUDUCHERRY|Puducherry|LAKSHADWEEP|Lakshadweep|DAMAN|Daman|DIU|Diu|DADRA|Dadra|NAGAR HAVELI|Nagar Haveli)\b', 'STATE'),
        ]

        modified_text = text
        for pattern, prefix in patterns:
            matches = list(re.finditer(pattern, modified_text))
            for match in reversed(matches):  # Process in reverse to maintain positions
                placeholder_key = f"{{{{PLACEHOLDER_{prefix}_{counter}}}}}"
                placeholders[placeholder_key] = match.group(0)
                modified_text = modified_text[:match.start()] + placeholder_key + modified_text[match.end():]
                counter += 1

        return modified_text, placeholders

    def _restore_entities(self, text: str, placeholders: Dict[str, str]) -> str:
        """Restore preserved entities after translation"""
        restored_text = text
        for placeholder, original in placeholders.items():
            restored_text = restored_text.replace(placeholder, original)
        return restored_text

    def get_language_name(self, lang_code: str) -> str:
        return self.SUPPORTED_LANGUAGES.get(lang_code, 'English')

    def get_language_code(self, lang_name: str) -> str:
        return self.LANGUAGE_CODES.get(lang_name, 'en')

    def get_error_message(self) -> str:
        """Get a detailed message if translation is unavailable"""
        if self.initialization_error:
            return self.initialization_error
        if not self.is_available():
            return "No translation backend available. Install deep-translator or set GROQ_API_KEY."
        return "Unknown error"

    def get_translator_info(self) -> str:
        """Get information about the translation backend most recently used"""
        if self.last_backend:
            return f"Using {self.last_backend}"
        backends = []
        if DEEPTRANSLATOR_AVAILABLE:
            backends.append('deep-translator')
        if groq_available():
            backends.append('Groq fallback')
        return ' + '.join(backends) if backends else "No translator available"

# Global translation handler instance
@st.cache_resource
def get_translation_handler():
    """Get cached translation handler instance"""
    return TranslationHandler()
