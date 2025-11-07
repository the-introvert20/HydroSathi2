# 🌐 Multilingual Setup Guide for HydroSathi2

## Overview
Your HydroSathi2 chatbot now supports **5 languages** with automatic translation:
- 🇬🇧 **English (en)**
- 🇮🇳 **Hindi (hi) - हिंदी**
- 🇮🇳 **Bengali (bn) - বাংলা**
- 🇮🇳 **Marathi (mr) - मराठी**
- 🇮🇳 **Tamil (ta) - தமிழ்**

## ✨ Features Implemented

### 1. **Language Selector Dropdown**
- Located in the sidebar under "🌐 Language / भाषा"
- Users can select their preferred response language
- Default: English

### 2. **Automatic Language Detection**
- Detects the language of user input automatically
- Supports script-based detection (Devanagari, Bengali, Tamil)
- Falls back to Google Translate detection for accuracy

### 3. **Translation Layer**
- **Input Translation**: User queries in any language → English (for processing)
- **Output Translation**: English responses → User's selected language
- **Entity Preservation**: Numbers, units, state names remain in English
  - Examples: "123.45 HAM", "Delhi", "2024-25", "75%"

### 4. **TTS Support**
- Text-to-Speech works in all 5 languages
- Automatically uses the selected target language

## 📦 Installation

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install googletrans==4.0.0-rc1
pip install sentence-transformers
pip install faiss-cpu
```

### Step 2: Verify Installation
Run the app to check if translation is available:
```bash
streamlit run app.py
```

Look for "✅ Translation Available" in the sidebar.

## 🚀 Usage

### Basic Workflow

1. **Start the Application**
   ```bash
   streamlit run app.py
   ```

2. **Select Your Language**
   - Open sidebar
   - Find "🌐 Language / भाषा" section
   - Select your preferred language from dropdown

3. **Ask Questions**
   - Type in ANY of the 5 supported languages
   - The system automatically detects and translates
   - Response comes back in your selected language

### Example Queries

#### English
```
What is the groundwater recharge in Delhi?
Show me top 5 states with highest rainfall
```

#### Hindi (हिंदी)
```
दिल्ली में भूजल रिचार्ज कितना है?
पंजाब में extraction rate क्या है?
```

#### Bengali (বাংলা)
```
পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?
বৃষ্টিপাতের তথ্য দেখান
```

#### Marathi (मराठी)
```
महाराष्ट्रात पाण्याची उपलब्धता किती आहे?
भूजल डेटा दाखवा
```

#### Tamil (தமிழ்)
```
தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?
மழைப்பொழிவு தரவு காட்டு
```

## 🔧 Technical Details

### Translation Flow

```
User Input (Any Language)
    ↓
Language Detection
    ↓
Translation to English
    ↓
Query Processing (RAG/CSV)
    ↓
LLM Response Generation (English)
    ↓
Translation to Target Language
    ↓
Display to User
```

### Entity Preservation

The system preserves:
- **Numbers**: `123.45`, `500`, `75`
- **Units**: `HAM`, `mm`, `%`, `MCM`
- **Years**: `2024-25`, `2023-24`
- **State Names**: `Delhi`, `Maharashtra`, `Punjab`

Example:
- Input (Hindi): "दिल्ली में भूजल रिचार्ज कितना है?"
- Processed: "What is groundwater recharge in Delhi?"
- Response (English): "The groundwater recharge in Delhi is 123.45 HAM."
- Output (Hindi): "Delhi में भूजल रिचार्ज 123.45 HAM है।"

## 🛠️ Files Modified

### New Files Created
1. **`translation_handler.py`** - Complete translation module with:
   - `TranslationHandler` class
   - Language detection
   - Entity preservation
   - Translation methods

### Files Updated
1. **`requirements.txt`** - Added translation dependencies
2. **`app.py`** - Integrated translation layer:
   - Language selector in sidebar
   - Translation in `process_query()` function
   - Multilingual TTS support
   - Updated sample queries

## 🐛 Troubleshooting

### Translation Not Available

**Issue**: "⚠️ Translation Unavailable" message in sidebar

**Solutions**:
1. Check internet connection (Google Translate requires internet)
2. Install googletrans:
   ```bash
   pip install googletrans==4.0.0-rc1
   ```
3. Restart the application

### Translation Errors

**Issue**: Responses not translating properly

**Solutions**:
1. Check if target language is selected in dropdown
2. Verify internet connection
3. Try switching to English and back
4. Check terminal for error messages

### Numbers/Units Getting Translated

**Issue**: Numbers or state names appearing in wrong language

**Solution**: This is handled automatically by entity preservation. If it occurs:
1. Check the `_preserve_entities()` method in `translation_handler.py`
2. Ensure patterns match your data format

## 📊 Performance Notes

- **Translation Speed**: ~1-2 seconds per query (depends on internet)
- **Caching**: Translation handler is cached for performance
- **Offline Mode**: Falls back to English if translation unavailable

## 🔐 Privacy & Security

- Uses Google Translate API (free tier)
- No data is stored by the translation service
- All processing happens in real-time
- No API key required for basic usage

## 🎯 Best Practices

1. **Select Language First**: Choose your preferred language before asking questions
2. **Mixed Language Queries**: Avoid mixing multiple scripts in one query
3. **Technical Terms**: Some technical terms may remain in English for accuracy
4. **State Names**: Always use standard state names (preserved in English)

## 🔄 Future Enhancements

Potential improvements:
- Offline translation models
- More Indian languages (Gujarati, Telugu, Kannada)
- Custom translation for domain-specific terms
- Translation quality feedback mechanism

## 📞 Support

If you encounter issues:
1. Check this guide first
2. Verify all dependencies are installed
3. Check terminal logs for detailed error messages
4. Ensure Ollama is running for LLM responses

---

**Built with ❤️ for multilingual groundwater sustainability in India**
