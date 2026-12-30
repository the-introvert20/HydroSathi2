"""
Text-to-Speech Handler for HydroSathi
Implements gTTS with pyttsx3 fallback for robust multilingual TTS
"""

import os
import tempfile
import re
import logging
from typing import Optional, Tuple
import streamlit as st

# TTS imports with error handling
try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False
    logging.warning("gTTS not available")

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False
    logging.warning("pyttsx3 not available")

class TTSHandler:
    """Handles text-to-speech with gTTS primary and pyttsx3 fallback"""
    
    def __init__(self):
        self.temp_files = []  # Track temp files for cleanup
        self.pyttsx3_engine = None
        
        # Initialize pyttsx3 engine if available
        if PYTTSX3_AVAILABLE:
            try:
                self.pyttsx3_engine = pyttsx3.init()
                # Set properties for better quality
                self.pyttsx3_engine.setProperty('rate', 150)  # Speed
                self.pyttsx3_engine.setProperty('volume', 0.9)  # Volume
            except Exception as e:
                logging.warning(f"Failed to initialize pyttsx3: {e}")
                self.pyttsx3_engine = None
    
    def detect_language(self, text: str) -> str:
        """Detect if text is Hindi or English"""
        # Check for Devanagari script (Hindi)
        hindi_pattern = re.compile(r'[\u0900-\u097F]')
        if hindi_pattern.search(text):
            return 'hi'
        return 'en'
    
    def clean_text_for_tts(self, text: str) -> str:
        """Clean text for better TTS pronunciation"""
        # Remove markdown formatting
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # Bold
        text = re.sub(r'\*(.*?)\*', r'\1', text)      # Italic
        text = re.sub(r'`(.*?)`', r'\1', text)        # Code
        text = re.sub(r'#{1,6}\s', '', text)          # Headers
        text = re.sub(r'\[.*?\]\(.*?\)', '', text)    # Links
        
        # Strip all emoji and pictographic characters
        text = re.sub(
            r'[\U0001F000-\U0001FFFF'   # Misc symbols, emoticons, transport, etc.
            r'\U00002600-\U000027BF'    # Misc symbols, dingbats
            r'\U0001F900-\U0001F9FF'    # Supplemental symbols
            r'\U00002B00-\U00002BFF'    # Misc symbols and arrows
            r'\U0001FA00-\U0001FA6F'    # Chess, medical symbols
            r'\U0001FA70-\U0001FAFF'    # Symbols and pictographs extended-A
            r']', '', text
        )
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def generate_gtts_audio(self, text: str, lang: str) -> Optional[str]:
        """Generate audio using gTTS (Google Text-to-Speech)"""
        if not GTTS_AVAILABLE:
            return None

        try:
            clean_text = self.clean_text_for_tts(text)
            if not clean_text.strip():
                return None

            tts = gTTS(text=clean_text, lang=lang, slow=False)

            temp_file = tempfile.NamedTemporaryFile(
                delete=False,
                suffix='.mp3',
                prefix='hydrosathi_tts_'
            )

            tts.save(temp_file.name)
            self.temp_files.append(temp_file.name)

            return temp_file.name

        except Exception as e:
            logging.error(f"gTTS failed: {e}")
            return None
    
    def generate_pyttsx3_audio(self, text: str, lang: str) -> Optional[str]:
        """Generate audio using pyttsx3 fallback"""
        if not self.pyttsx3_engine:
            return None
            
        try:
            # Clean text
            clean_text = self.clean_text_for_tts(text)
            if not clean_text.strip():
                return None
            
            # Create temporary file
            temp_file = tempfile.NamedTemporaryFile(
                delete=False, 
                suffix='.wav',
                prefix='hydrosathi_pyttsx3_'
            )
            
            # Configure voice for language
            voices = self.pyttsx3_engine.getProperty('voices')
            if voices:
                # Try to find appropriate voice
                for voice in voices:
                    if lang == 'hi' and ('hindi' in voice.name.lower() or 'india' in voice.name.lower()):
                        self.pyttsx3_engine.setProperty('voice', voice.id)
                        break
                    elif lang == 'en' and ('english' in voice.name.lower() or 'india' in voice.name.lower()):
                        self.pyttsx3_engine.setProperty('voice', voice.id)
                        break
            
            # Save to file
            self.pyttsx3_engine.save_to_file(clean_text, temp_file.name)
            self.pyttsx3_engine.runAndWait()
            
            self.temp_files.append(temp_file.name)
            return temp_file.name
            
        except Exception as e:
            logging.error(f"pyttsx3 failed: {e}")
            return None
    
    def generate_audio(self, text: str, lang: Optional[str] = None) -> Optional[str]:
        """Generate audio with gTTS primary, pyttsx3 fallback"""
        if not text or not text.strip():
            return None
        
        # Auto-detect language if not provided
        if not lang:
            lang = self.detect_language(text)
        
        # Try gTTS first
        audio_file = self.generate_gtts_audio(text, lang)
        if audio_file and os.path.exists(audio_file):
            return audio_file
        
        # Fallback to pyttsx3
        audio_file = self.generate_pyttsx3_audio(text, lang)
        if audio_file and os.path.exists(audio_file):
            return audio_file
        
        return None
    
    def cleanup_temp_files(self):
        """Clean up temporary audio files"""
        for file_path in self.temp_files:
            try:
                if os.path.exists(file_path):
                    os.unlink(file_path)
            except Exception as e:
                logging.warning(f"Failed to delete temp file {file_path}: {e}")
        self.temp_files.clear()
    
    def get_available_engines(self) -> dict:
        """Get status of available TTS engines"""
        return {
            'gtts': GTTS_AVAILABLE,
            'pyttsx3': PYTTSX3_AVAILABLE and self.pyttsx3_engine is not None
        }

# Global TTS handler instance
@st.cache_resource
def get_tts_handler():
    """Get cached TTS handler instance"""
    return TTSHandler()
