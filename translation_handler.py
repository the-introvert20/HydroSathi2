"""
Translation Handler for HydroSathi
Implements multilingual support using Google Translate API (googletrans)
Supports: English, Hindi, Bengali, Marathi, Tamil
"""

import re
import logging
from typing import Optional, Dict, Tuple
import streamlit as st

# Translation imports with error handling
GOOGLETRANS_AVAILABLE = False
DEEPTRANSLATOR_AVAILABLE = False

# Try googletrans first
try:
    from googletrans import Translator as GoogleTranslator, LANGUAGES
    GOOGLETRANS_AVAILABLE = True
    logging.info("Using googletrans for translation")
except ImportError as e:
    logging.warning(f"googletrans not available: {e}")
except Exception as e:
    logging.error(f"Error importing googletrans: {e}")

# Try deep-translator as fallback
if not GOOGLETRANS_AVAILABLE:
    try:
        from deep_translator import GoogleTranslator as DeepGoogleTranslator
        DEEPTRANSLATOR_AVAILABLE = True
        logging.info("Using deep-translator as fallback")
    except ImportError:
        logging.warning("deep-translator not available either")
    except Exception as e:
        logging.error(f"Error importing deep-translator: {e}")

if not GOOGLETRANS_AVAILABLE and not DEEPTRANSLATOR_AVAILABLE:
    logging.error("No translation service available!")
    logging.error("Install one of: pip install googletrans==4.0.0-rc1 OR pip install deep-translator")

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
    
    # Language codes for gTTS compatibility
    LANGUAGE_CODES = {
        'English': 'en',
        'Hindi (हिंदी)': 'hi',
        'Bengali (বাংলা)': 'bn',
        'Marathi (मराठी)': 'mr',
        'Tamil (தமிழ்)': 'ta'
    }
    
    def __init__(self):
        self.translator = None
        self.translator_type = None
        self.initialization_error = None
        
        # Try googletrans first
        if GOOGLETRANS_AVAILABLE:
            try:
                self.translator = GoogleTranslator()
                self.translator_type = 'googletrans'
                # Test the translator
                test = self.translator.translate("test", dest='hi')
                if test:
                    logging.info("googletrans initialized successfully")
            except Exception as e:
                logging.error(f"Failed to initialize googletrans: {e}")
                self.initialization_error = str(e)
                self.translator = None
                self.translator_type = None
        
        # Fallback to deep-translator
        if not self.translator and DEEPTRANSLATOR_AVAILABLE:
            try:
                self.translator_type = 'deep-translator'
                logging.info("Using deep-translator as fallback")
                # deep-translator doesn't need initialization
            except Exception as e:
                logging.error(f"Failed to initialize deep-translator: {e}")
                self.initialization_error = str(e)
    
    def is_available(self) -> bool:
        """Check if translation service is available"""
        return self.translator_type is not None
    
    def detect_language(self, text: str) -> str:
        """Detect language of input text"""
        if not self.is_available() or not text.strip():
            return 'en'
        
        try:
            # Check for specific script patterns first
            if self._contains_devanagari(text):
                # Try to distinguish between Hindi and Marathi
                if self._contains_marathi_keywords(text):
                    return 'mr'
                return 'hi'
            elif self._contains_bengali(text):
                return 'bn'
            elif self._contains_tamil(text):
                return 'ta'
            
            # For deep-translator, we can't use automatic detection
            # Default to English for unknown text
            return 'en'
            
        except Exception as e:
            logging.warning(f"Language detection failed: {e}")
            return 'en'
    
    def _contains_devanagari(self, text: str) -> bool:
        """Check if text contains Devanagari script (Hindi/Marathi)"""
        devanagari_pattern = re.compile(r'[\u0900-\u097F]')
        return bool(devanagari_pattern.search(text))
    
    def _contains_bengali(self, text: str) -> bool:
        """Check if text contains Bengali script"""
        bengali_pattern = re.compile(r'[\u0980-\u09FF]')
        return bool(bengali_pattern.search(text))
    
    def _contains_tamil(self, text: str) -> bool:
        """Check if text contains Tamil script"""
        tamil_pattern = re.compile(r'[\u0B80-\u0BFF]')
        return bool(tamil_pattern.search(text))
    
    def _contains_marathi_keywords(self, text: str) -> bool:
        """Check if text contains Marathi-specific keywords"""
        marathi_keywords = [
            'म्हणजे', 'आहे', 'मध्ये', 'च्या', 'ला', 'ने', 'होते', 'असते',
            'करणे', 'घेणे', 'देणे', 'येणे', 'जाणे', 'बघणे', 'ऐकणे', 'बोलणे'
        ]
        return any(keyword in text for keyword in marathi_keywords)
    
    def translate(self, text: str, target_lang: str, source_lang: str = 'auto') -> str:
        """
        Translate text to target language
        
        Args:
            text: Text to translate
            target_lang: Target language code (en, hi, bn, mr, ta)
            source_lang: Source language code (default: auto-detect)
        
        Returns:
            Translated text or original if translation fails
        """
        if not self.is_available():
            return text
        
        if not text.strip():
            return text
        
        # If target language is English and text is already English, skip translation
        if target_lang == 'en' and source_lang == 'en':
            return text
        
        try:
            # Preserve numbers, units, and place names
            preserved_text, placeholders = self._preserve_entities(text)
            
            # Translate based on translator type
            if self.translator_type == 'googletrans':
                translation = self.translator.translate(
                    preserved_text,
                    src=source_lang,
                    dest=target_lang
                )
                translated_text = translation.text
            
            elif self.translator_type == 'deep-translator':
                # deep-translator uses different API
                translator_instance = DeepGoogleTranslator(source=source_lang, target=target_lang)
                translated_text = translator_instance.translate(preserved_text)
            
            else:
                return text  # No translator available
            
            # Restore preserved entities
            translated_text = self._restore_entities(translated_text, placeholders)
            
            return translated_text
            
        except Exception as e:
            logging.error(f"Translation failed: {e}")
            return text  # Return original text if translation fails
    
    def _preserve_entities(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Preserve numbers, units, and place names during translation
        Returns: (modified_text, placeholders_dict)
        """
        placeholders = {}
        counter = 0
        
        # Patterns to preserve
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
                # Use less common placeholder format that won't be translated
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
        """Get language display name from code"""
        return self.SUPPORTED_LANGUAGES.get(lang_code, 'English')
    
    def get_language_code(self, lang_name: str) -> str:
        """Get language code from display name"""
        return self.LANGUAGE_CODES.get(lang_name, 'en')
    
    def get_error_message(self) -> str:
        """Get detailed error message if translation is unavailable"""
        if not GOOGLETRANS_AVAILABLE and not DEEPTRANSLATOR_AVAILABLE:
            return "No translation package installed. Install: pip install googletrans==4.0.0-rc1"
        elif self.initialization_error:
            return f"Initialization failed: {self.initialization_error}"
        else:
            return "Unknown error"
    
    def get_translator_info(self) -> str:
        """Get information about active translator"""
        if self.translator_type:
            return f"Using {self.translator_type}"
        return "No translator available"

# Global translation handler instance
@st.cache_resource
def get_translation_handler():
    """Get cached translation handler instance"""
    return TranslationHandler()
