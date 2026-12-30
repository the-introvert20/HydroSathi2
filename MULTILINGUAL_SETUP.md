# 🌐 Multilingual Setup — HydroSathi

HydroSathi supports **5 languages** with automatic translation:

| Code | Language |
|---|---|
| `en` | English |
| `hi` | Hindi (हिंदी) |
| `bn` | Bengali (বাংলা) |
| `mr` | Marathi (मराठी) |
| `ta` | Tamil (தமிழ்) |

---

## 📦 Installation

```bash
pip install -r requirements.txt
```

The key translation dependency is `deep-translator`. It requires an internet connection and no API key.

---

## 🔄 How Translation Works

```
User Input (Any Language)
    ↓
Script-based Language Detection
(Devanagari → Hindi/Marathi, Bengali script → Bengali, Tamil script → Tamil)
    ↓
Translate to English  ← deep-translator (primary)
                      ← Groq LLM (fallback if deep-translator fails)
    ↓
Query Processing + LLM Response (always in English internally)
    ↓
Translate to Target Language (user's dropdown selection)
    ↓
Display to User
```

### Entity Preservation

Numbers, units, state names, and years are protected from translation:

| Type | Example |
|---|---|
| Numbers | `123.45`, `500` |
| Units | `HAM`, `mm`, `%`, `MCM` |
| Years | `2024-25`, `2023-24` |
| States | `Delhi`, `Maharashtra`, `Punjab` |

So a Hindi response always shows `Delhi में भूजल रिचार्ज 123.45 HAM है` — not a translated state name or transliterated number.

---

## 🚀 Usage

1. Start the app: `streamlit run app.py`
2. Open the sidebar → **Language / भाषा** section
3. Select your preferred response language
4. Type queries in any of the 5 languages — detection is automatic

### Example queries

**Hindi**: `दिल्ली में भूजल रिचार्ज कितना है?`  
**Bengali**: `পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?`  
**Marathi**: `महाराष्ट्रात पाण्याची उपलब्धता किती आहे?`  
**Tamil**: `தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?`

---

## 🛠️ Troubleshooting

**"⚠️ Translation Unavailable" in sidebar**
- Check internet connection
- Run: `pip install deep-translator`
- If your Groq key is set, translation will fall back to the LLM automatically even without deep-translator

**Numbers appearing in wrong language**
- Should not happen — entity preservation handles this automatically
- If it does occur, check the `_preserve_entities()` method in `translation_handler.py`

**Marathi misidentified as Hindi**
- Both use Devanagari script; the handler uses a keyword list to tell them apart
- If a Marathi query is misclassified, it still processes correctly — only the auto-detected source language label is wrong, which doesn't affect the output

---

## 🔐 Privacy

- deep-translator uses Google Translate's public endpoint — queries are sent to Google
- No data is stored; all processing is real-time
- No API key is required for deep-translator

---

**Built with ❤️ for multilingual groundwater sustainability in India**
