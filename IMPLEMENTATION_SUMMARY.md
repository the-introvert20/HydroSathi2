# 🛠️ HydroSathi — Implementation Summary

## Architecture Overview

HydroSathi is a Streamlit chat application backed by a tiered LLM system and three years of groundwater CSV data.

---

## Components

### `app.py`
Single-file application containing:
- **`LLMInterface`** — Groq `openai/gpt-oss-120b` → `openai/gpt-oss-20b` → local Ollama (auto-detected model)
- **`DataHandler`** — loads and queries the three groundwater CSVs
- **`main()`** — Streamlit UI: header, sidebar, chat loop, chart views
- **`process_query()`** — classify query → CSV lookup or LLM → translate response

### `groq_client.py`
Shared module used by both the LLM interface and the translation handler:
- `load_groq_api_key()` — reads from env var, `.env` file, or `st.secrets`
- `groq_chat()` — single chat-completion call with configurable model, temperature, tokens

### `translation_handler.py`
- **Primary**: deep-translator (Google Translate, free, no key)
- **Fallback**: Groq LLM translation via `groq_client`
- Script-based language detection (Devanagari, Bengali, Tamil scripts)
- Marathi/Hindi differentiation via keyword list
- Entity preservation: numbers, units, state names, years protected via placeholders

### `visualizations.py`
Plotly charts: state comparison bar, classification pie, state metrics dashboard, time-series trends.

### `tts_handler.py`
gTTS (online) with pyttsx3 fallback. Respects the selected target language.

---

## Query Processing Flow

```
User Input (Any Language)
    ↓
Language Detection (script analysis)
    ↓
Translate to English  ← deep-translator → Groq fallback
    ↓
Classify: Structured (state + metric found) or General
    ↓
  Structured → CSV lookup → LLM adds context
  General    → LLM responds directly
    ↓
LLM: gpt-oss-120b → gpt-oss-20b → local Ollama
    ↓
Translate to Target Language
    ↓
Display + optional TTS
```

---

## Data

| File | Records | Period |
|---|---|---|
| `cleaned_groundwater_data_2022-23.csv` | 34 states | 2022-23 |
| `cleaned_groundwater_data_2023-24.csv` | 34 states | 2023-24 |
| `cleaned_groundwater_data_2024-25.csv` | 34 states | 2024-25 |

Key metrics: rainfall (mm), annual recharge, total extraction, net availability (all HAM), classification stage.

---

## Dependencies

```
streamlit
pandas
numpy
plotly
requests
gtts==2.4.0
deep-translator
pyttsx3==2.90
```

---

## Deployment

**Local**: set `GROQ_API_KEY` in `.env`, run `streamlit run app.py`  
**Streamlit Cloud**: add `GROQ_API_KEY` to Streamlit Secrets, deploy from `main` branch

---

**Built with ❤️ for India's groundwater sustainability**
