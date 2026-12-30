# 💧 HydroSathi - AI Chatbot for INGRES

**Your intelligent companion for India's groundwater resources**

HydroSathi is an AI-powered chatbot for the INGRES (India Ground Water Resource Estimation System). It gives users conversational access to groundwater data across Indian states, backed by Groq-hosted LLMs with a local Ollama fallback.

---

## 🌟 Features

### 🔍 Query Handling
- **Structured queries**: Direct CSV lookups for numerical data (recharge, extraction, rainfall, availability)
- **General queries**: Answered by the LLM with groundwater context
- **Smart classification**: Keyword and regex routing — no extra round-trip needed for simple data questions

### 🤖 AI Backend (tiered)
- **Primary**: Groq `openai/gpt-oss-120b`
- **Secondary**: Groq `openai/gpt-oss-20b` (automatic fallback on rate limit or error)
- **Local fallback**: Any Ollama model the user has installed (auto-detected)

### 🌐 Multilingual Support
- 5 languages: English, Hindi, Bengali, Marathi, Tamil
- Automatic script-based language detection (Devanagari, Bengali, Tamil)
- Translation via deep-translator (primary) with Groq LLM as fallback
- Entity preservation: numbers, units, state names and years stay in English

### 📊 Visualizations
- Top-states bar charts
- Classification pie charts
- State metric dashboards
- Year-on-year trend charts

### 🔊 Text-to-Speech
- gTTS (Google) for online use
- pyttsx3 for offline fallback
- Respects the selected response language

### 🎨 UI
- Deep blue-teal water theme
- Animated card-style chat bubbles
- Styled input bar and sidebar

---

## 📁 Project Structure

```
HydroSathi2/
├── app.py                              # Main Streamlit application
├── groq_client.py                      # Shared Groq API client + key loader
├── visualizations.py                   # Plotly chart generation
├── translation_handler.py              # Multilingual translation
├── tts_handler.py                      # Text-to-Speech handler
├── requirements.txt                    # Python dependencies
├── cleaned_groundwater_data_2022-23.csv
├── cleaned_groundwater_data_2023-24.csv
├── cleaned_groundwater_data_2024-25.csv
└── groundwater_data_metadata.txt
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Internet connection (for Groq API and translation)
- A Groq API key (free at [console.groq.com](https://console.groq.com))

### Local setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Add your Groq key** — create a `.env` file:
   ```
   GROQ_API_KEY="your-key-here"
   ```

3. **Run the app**
   ```bash
   streamlit run app.py
   ```

4. Open `http://localhost:8501`

### Optional: local Ollama fallback
If Groq is unavailable the app falls back to any locally running Ollama model automatically. Set `OLLAMA_MODEL=llama3.2` (or any name) to pin a specific model; leave unset to use the first model Ollama reports.

---

## ☁️ Streamlit Cloud Deploy

1. Push the repo to GitHub (`.env` is git-ignored — never commit it)
2. Go to [share.streamlit.io](https://share.streamlit.io), select the repo, branch `main`, file `app.py`
3. Under **Settings → Secrets** add:
   ```toml
   GROQ_API_KEY = "your-key-here"
   ```
4. Deploy — Ollama fallback is dormant on the cloud, which is fine

---

## 💬 Example Queries

**Data queries**
- "What is the groundwater recharge in Delhi?"
- "Show rainfall data for Maharashtra"
- "Compare groundwater availability across states"

**Multilingual**
- "दिल्ली में भूजल रिचार्ज कितना है?" (Hindi)
- "পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?" (Bengali)
- "महाराष्ट्रात पाण्याची उपलब्धता किती आहे?" (Marathi)
- "தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?" (Tamil)

---

## 📊 Data

Three CSV files cover 34 Indian states and union territories across three years (2022-23, 2023-24, 2024-25) with 54 metrics including rainfall (mm), groundwater recharge, extraction, and availability (all in HAM — Hectare-Meters), and classification stages.

---

## 🔧 Configuration

| Setting | Default | Override |
|---|---|---|
| Primary LLM | `openai/gpt-oss-120b` on Groq | — |
| Secondary LLM | `openai/gpt-oss-20b` on Groq | — |
| Local fallback | Auto-detected Ollama model | `OLLAMA_MODEL` env var |
| Translation primary | deep-translator | — |
| Translation fallback | Groq LLM | — |

---

## 🚨 Troubleshooting

**Chat returns "both unreachable"**
- Check your `GROQ_API_KEY` is set correctly
- On Streamlit Cloud, verify the secret is saved and the app is rebooted

**Translation unavailable**
- Ensure `deep-translator` is installed: `pip install deep-translator`
- If deep-translator fails (rate limit), Groq translation kicks in automatically

**Data not loading**
- Verify the three CSV files are in the same directory as `app.py`

---

## 🙏 Acknowledgments

- **INGRES Team** for groundwater data
- **IIT Hyderabad** for dataset compilation
- **Groq** for hosted LLM inference
- **Streamlit** for the web framework
- **deep-translator** for multilingual translation

---

**Built with ❤️ for India's groundwater sustainability**
