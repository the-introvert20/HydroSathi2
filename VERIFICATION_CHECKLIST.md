# ✅ HydroSathi — Verification Checklist

Use this to verify the app is working correctly after setup or deployment.

---

## 📦 Installation

```bash
pip install -r requirements.txt
```

- [ ] `streamlit` installed
- [ ] `pandas`, `numpy`, `plotly` installed
- [ ] `requests` installed
- [ ] `gtts` installed
- [ ] `deep-translator` installed
- [ ] `pyttsx3` installed (optional — offline TTS fallback)
- [ ] No critical errors during install

---

## 🔑 Configuration

- [ ] `GROQ_API_KEY` is set (`.env` file locally, Streamlit Secrets on cloud)
- [ ] Three CSV files present in the app directory:
  - [ ] `cleaned_groundwater_data_2022-23.csv`
  - [ ] `cleaned_groundwater_data_2023-24.csv`
  - [ ] `cleaned_groundwater_data_2024-25.csv`

---

## 🚀 Startup

```bash
streamlit run app.py
```

- [ ] App starts without errors in terminal
- [ ] No import errors
- [ ] Browser opens to `http://localhost:8501`
- [ ] Sidebar shows **"🤖 Groq Connected"**
- [ ] Sidebar shows **"✅ Translation Available"**
- [ ] Data record count > 0 in System Status

---

## 💬 Chat Functionality

#### English query
1. Leave language as English
2. Ask: `What is the groundwater recharge in Delhi?`
- [ ] Response appears in chat
- [ ] Response contains a number and unit (e.g., `HAM`)
- [ ] Response includes context from the LLM

#### Multilingual — Hindi
1. Select `Hindi (हिंदी)` in sidebar
2. Ask: `दिल्ली में भूजल रिचार्ज कितना है?`
- [ ] Response is in Hindi
- [ ] Numbers remain as digits (e.g., `123.45`, not transliterated)
- [ ] State name `Delhi` stays in English
- [ ] Units `HAM` stay in English

#### Multilingual — Bengali
1. Select `Bengali (বাংলা)`
2. Ask: `পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?`
- [ ] Response is in Bengali
- [ ] Entities preserved

#### Multilingual — Marathi
1. Select `Marathi (मराठी)`
2. Ask: `महाराष्ट्रात पाण्याची उपलब्धता किती आहे?`
- [ ] Response is in Marathi
- [ ] Entities preserved

#### Multilingual — Tamil
1. Select `Tamil (தமிழ்)`
2. Ask: `தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?`
- [ ] Response is in Tamil
- [ ] Entities preserved

---

## 📊 Visualisations

- [ ] **Top States Chart** generates without error
- [ ] **Classification Pie** generates without error
- [ ] **State Dashboard** generates without error
- [ ] **Metric Comparison** generates without error

---

## 🔊 TTS

1. Enable TTS in sidebar
2. Submit any query
3. Click 🔊 on the response
- [ ] Audio plays
- [ ] Audio matches the selected language

---

## ⚠️ Error Handling

- [ ] Submitting an empty query does nothing (no error)
- [ ] Asking about a non-existent state returns a helpful message
- [ ] Disabling Groq key shows a clear warning but app does not crash

---

## ☁️ Streamlit Cloud (additional)

- [ ] `GROQ_API_KEY` added in Streamlit Secrets
- [ ] App rebooted after adding secret
- [ ] Sidebar shows Groq connected (not Ollama — that's expected dormant on cloud)
- [ ] All 5 languages work
- [ ] CSVs load correctly (data record count > 0)

---

**Date tested**: _______________  
**Tested by**: _______________  
**Result**: ⬜ PASS &nbsp; ⬜ FAIL
