import streamlit as st
import pandas as pd
import os
import requests
import json
from typing import Optional, Dict, Any
import plotly.express as px
import plotly.graph_objects as go
from visualizations import DataVisualizer
from tts_handler import get_tts_handler
from translation_handler import get_translation_handler
from groq_client import groq_available, groq_chat

GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
OLLAMA_BASE_URL = "http://localhost:11434"

LLM_SYSTEM_PROMPT = (
    "You are HydroSathi, an AI assistant for India's groundwater resources "
    "(INGRES - India Ground Water Resource Estimation System). Answer clearly, "
    "conversationally and accurately about groundwater recharge, extraction, "
    "rainfall and availability across Indian states. When numbers are given in "
    "the prompt, present them with brief context about what they mean. Keep "
    "responses concise and helpful."
)

class LLMInterface:
    """Tiered LLM backend: Groq gpt-oss-120b -> Groq gpt-oss-20b -> local Ollama.

    The Ollama tier works with any model the user has installed locally:
    the model is auto-detected from the Ollama server, and can be pinned by
    setting the OLLAMA_MODEL environment variable.
    """

    def __init__(self):
        self.ollama_base_url = OLLAMA_BASE_URL
        # Optional override, e.g. OLLAMA_MODEL=llama3.2. Empty means auto-detect.
        self.ollama_model_override = os.environ.get("OLLAMA_MODEL", "").strip()
        self._resolved_ollama_model = None
        self.last_backend = None

    def groq_available(self) -> bool:
        return groq_available()

    def ollama_available(self) -> bool:
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except Exception:
            return False

    def _resolve_ollama_model(self) -> Optional[str]:
        """Pick an installed Ollama model: the OLLAMA_MODEL override if it is
        installed, otherwise the first model the local Ollama server reports."""
        if self._resolved_ollama_model:
            return self._resolved_ollama_model
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=2)
            if response.status_code != 200:
                return None
            models = [m.get("name", "") for m in response.json().get("models", []) if m.get("name")]
            if not models:
                return None
            if self.ollama_model_override:
                override_base = self.ollama_model_override.split(":")[0]
                for name in models:
                    if name.split(":")[0] == override_base:
                        self._resolved_ollama_model = name
                        return name
            self._resolved_ollama_model = models[0]
            return models[0]
        except Exception:
            return None

    def _query_ollama(self, prompt: str) -> Optional[str]:
        model = self._resolve_ollama_model()
        if not model:
            return None
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": f"{LLM_SYSTEM_PROMPT}\n\n{prompt}",
                    "stream": False
                },
                timeout=120
            )
            if response.status_code == 200:
                content = response.json().get("response", "").strip()
                return content or None
            return None
        except Exception:
            return None

    def generate_response(self, prompt: str) -> str:
        # Tier 1 and 2: Groq-hosted models, largest first
        if groq_available():
            for model in GROQ_MODELS:
                groq_response = groq_chat(
                    prompt,
                    system=LLM_SYSTEM_PROMPT,
                    model=model,
                )
                if groq_response:
                    self.last_backend = model
                    return groq_response

        # Tier 3: local Ollama with whatever model is installed
        ollama_response = self._query_ollama(prompt)
        if ollama_response:
            self.last_backend = f"ollama:{self._resolved_ollama_model}"
            return ollama_response

        return (
            "Sorry, I couldn't generate a response. The online models (Groq) and the "
            "local fallback (Ollama) are both unreachable. For local use, start "
            "Ollama with 'ollama serve'."
        )

class DataHandler:
    def __init__(self):
        self.data_cache = {}
        self.load_data()
    
    def load_data(self):
        csv_files = {
            "2022-23": "cleaned_groundwater_data_2022-23.csv",
            "2023-24": "cleaned_groundwater_data_2023-24.csv", 
            "2024-25": "cleaned_groundwater_data_2024-25.csv"
        }
        
        for year, filename in csv_files.items():
            if os.path.exists(filename):
                try:
                    df = pd.read_csv(filename)
                    # Clean column names
                    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
                    if 'state' in df.columns:
                        df['state'] = df['state'].str.upper().str.strip()
                    self.data_cache[year] = df
                except Exception as e:
                    st.error(f"Error loading {filename}: {e}")

    def get_state_data(self, state: str, year: str = "2024-25") -> Optional[pd.Series]:
        if year not in self.data_cache:
            return None
        df = self.data_cache[year]
        if 'state' not in df.columns:
            return None
        
        state_upper = state.upper().strip()
        match = df[df['state'] == state_upper]
        return match.iloc[0] if not match.empty else None

    def get_available_states(self) -> list:
        states = set()
        for df in self.data_cache.values():
            if 'state' in df.columns:
                states.update(df['state'].unique())
        return sorted(list(states))

    def classify_query(self, query: str) -> Dict[str, Any]:
        query_lower = query.lower()
        
        # Extract state
        states = self.get_available_states()
        found_state = None
        for state in states:
            if state.lower() in query_lower:
                found_state = state
                break
        
        # Extract metric
        metric_keywords = {
            'recharge': ['recharge', 'recharg'],
            'extraction': ['extraction', 'extract', 'withdraw'],
            'rainfall': ['rainfall', 'rain', 'precipitation'],
            'availability': ['availability', 'available']
        }
        
        found_metric = None
        for metric, keywords in metric_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                found_metric = metric
                break
        
        return {
            'state': found_state,
            'metric': found_metric,
            'is_structured': found_state is not None and found_metric is not None
        }

    def get_metric_value(self, state: str, metric: str, year: str = "2024-25") -> Optional[float]:
        data = self.get_state_data(state, year)
        if data is None:
            return None
        
        # Exact column mappings based on actual CSV structure
        metric_mappings = {
            'recharge': 'annual_groundwater_recharge_total_ham',
            'extraction': 'total_groundwater_extraction_ham',
            'rainfall': 'rainfall_total_mm',
            'availability': 'net_groundwater_availability_future_total_ham'
        }
        
        if metric in metric_mappings:
            col_name = metric_mappings[metric]
            if col_name in data.index:
                try:
                    return float(data[col_name]) if pd.notna(data[col_name]) else None
                except (ValueError, TypeError):
                    return None
        
        return None

    def get_top_states(self, metric: str, year: str = "2024-25", top_n: int = 10) -> list:
        """Get top N states for a specific metric"""
        if year not in self.data_cache:
            return []
        
        df = self.data_cache[year]
        metric_mappings = {
            'recharge': 'annual_groundwater_recharge_total_ham',
            'extraction': 'total_groundwater_extraction_ham',
            'rainfall': 'rainfall_total_mm',
            'availability': 'net_groundwater_availability_future_total_ham'
        }
        
        if metric in metric_mappings:
            col_name = metric_mappings[metric]
            if col_name in df.columns:
                top_data = df.nlargest(top_n, col_name)[['state', col_name]]
                return list(zip(top_data['state'], top_data[col_name]))
        
        return []

    def compare_years(self, state: str, metric: str) -> dict:
        """Compare metric values across years for a state"""
        comparison = {}
        for year in self.data_cache.keys():
            value = self.get_metric_value(state, metric, year)
            if value is not None:
                comparison[year] = value
        return comparison

# Page configuration
st.set_page_config(
    page_title="HydroSathi - INGRES AI Assistant",
    page_icon="💧",
    layout="wide"
)

# ── UI styles ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Base ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(160deg, #060d1a 0%, #0a1628 50%, #0d1f38 100%);
    min-height: 100vh;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0a1628; }
::-webkit-scrollbar-thumb { background: #1e4d7b; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #2a6aaa; }

/* ── Header banner ── */
.hydro-header {
    background: linear-gradient(135deg, #0d2137 0%, #0f3460 50%, #0d2137 100%);
    border: 1px solid rgba(30, 120, 180, 0.3);
    border-radius: 16px;
    padding: 20px 28px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 4px 32px rgba(0, 120, 212, 0.15), inset 0 1px 0 rgba(255,255,255,0.05);
}
.hydro-header-text h1 {
    margin: 0 0 4px 0;
    font-size: 1.75rem;
    font-weight: 700;
    background: linear-gradient(90deg, #38bdf8, #7dd3fc, #bae6fd);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
}
.hydro-header-text p {
    margin: 0;
    color: #94a3b8;
    font-size: 0.875rem;
    font-weight: 400;
}
.hydro-logo-wrap {
    flex-shrink: 0;
    width: 72px;
    height: 72px;
    border-radius: 50%;
    background: linear-gradient(135deg, #0ea5e9, #0369a1);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 2rem;
    box-shadow: 0 0 20px rgba(14, 165, 233, 0.4);
}

/* ── Chat messages ── */
.chat-message {
    padding: 14px 18px;
    border-radius: 16px;
    margin-bottom: 14px;
    display: flex;
    align-items: flex-start;
    gap: 12px;
    max-width: 80%;
    animation: fadeSlideIn 0.25s ease;
}
@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}

.user-message {
    background: linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 100%);
    border: 1px solid rgba(99, 162, 255, 0.25);
    margin-left: auto;
    flex-direction: row-reverse;
    box-shadow: 0 2px 12px rgba(29, 78, 216, 0.3);
}
.assistant-message {
    background: linear-gradient(135deg, #0f2137 0%, #172d47 100%);
    border: 1px solid rgba(30, 120, 180, 0.2);
    margin-right: auto;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.3);
}

.message-avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
}
.user-message .message-avatar {
    background: rgba(255,255,255,0.15);
}
.assistant-message .message-avatar {
    background: linear-gradient(135deg, #0ea5e9, #0369a1);
    box-shadow: 0 0 10px rgba(14, 165, 233, 0.4);
}

.message-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 4px;
    opacity: 0.6;
}
.user-message .message-label { text-align: right; }
.message-body {
    font-size: 0.925rem;
    line-height: 1.6;
    color: #e2e8f0;
}

/* ── Input bar ── */
.stForm {
    background: linear-gradient(135deg, #0d2137, #112944);
    border: 1px solid rgba(30, 120, 180, 0.3);
    border-radius: 14px;
    padding: 14px 18px !important;
    box-shadow: 0 -2px 20px rgba(0,0,0,0.3);
}
.stTextInput > div > div > input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(56, 189, 248, 0.25) !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    font-size: 0.925rem !important;
    padding: 10px 14px !important;
    transition: border-color 0.2s;
}
.stTextInput > div > div > input:focus {
    border-color: rgba(56, 189, 248, 0.6) !important;
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.1) !important;
}
.stTextInput > div > div > input::placeholder { color: #64748b !important; }
.stFormSubmitButton > button {
    background: linear-gradient(135deg, #0ea5e9, #0369a1) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.02em !important;
    transition: opacity 0.2s, transform 0.1s !important;
    box-shadow: 0 2px 10px rgba(14, 165, 233, 0.35) !important;
}
.stFormSubmitButton > button:hover {
    opacity: 0.9 !important;
    transform: translateY(-1px) !important;
}

/* ── Divider ── */
hr {
    border: none !important;
    border-top: 1px solid rgba(30, 120, 180, 0.2) !important;
    margin: 20px 0 !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #060d1a 0%, #0a1628 100%) !important;
    border-right: 1px solid rgba(30, 120, 180, 0.15) !important;
}
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3,
[data-testid="stSidebar"] .stMarkdown h4 {
    color: #7dd3fc !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    margin-bottom: 8px !important;
}
[data-testid="stSidebar"] .stButton > button {
    background: rgba(14, 165, 233, 0.08) !important;
    border: 1px solid rgba(56, 189, 248, 0.2) !important;
    color: #94a3b8 !important;
    border-radius: 8px !important;
    font-size: 0.8rem !important;
    transition: background 0.2s, color 0.2s, border-color 0.2s !important;
    width: 100% !important;
    text-align: left !important;
    padding: 6px 10px !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(14, 165, 233, 0.18) !important;
    border-color: rgba(56, 189, 248, 0.5) !important;
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stCheckbox label,
[data-testid="stSidebar"] .stSlider label {
    color: #94a3b8 !important;
    font-size: 0.82rem !important;
}
[data-testid="stSidebar"] .stSelectbox > div > div {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(56, 189, 248, 0.2) !important;
    border-radius: 8px !important;
}

/* Status badges */
[data-testid="stSidebar"] .stSuccess,
[data-testid="stSidebar"] .stInfo,
[data-testid="stSidebar"] .stWarning,
[data-testid="stSidebar"] .stError {
    font-size: 0.78rem !important;
    padding: 6px 10px !important;
    border-radius: 8px !important;
}

/* ── Chart sections ── */
.chart-section {
    background: linear-gradient(135deg, #0d2137, #112944);
    border: 1px solid rgba(30, 120, 180, 0.2);
    border-radius: 14px;
    padding: 20px;
    margin: 16px 0;
}

/* ── Streamlit default overrides ── */
.stApp > header { background: transparent !important; }
.block-container { padding-top: 1.5rem !important; padding-bottom: 2rem !important; }
[data-testid="stSidebarContent"] { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)

def main():
    # ── Header ──────────────────────────────────────────────────────────────
    logo_html = ""
    logo_files = ["hydrosathilogo.jpg", "hydrosathi_logo.jpg", "hydrosathi_logo.jpeg", "hydrosathi_logo.png"]
    logo_found = False
    for logo_file in logo_files:
        if os.path.exists(logo_file) and os.path.getsize(logo_file) > 0:
            logo_found = True
            break

    if logo_found:
        col_logo, col_title = st.columns([1, 6])
        with col_logo:
            st.image(logo_file, width=80)
        with col_title:
            st.markdown("""
            <div class="hydro-header-text" style="padding-top:8px;">
                <h1>HydroSathi</h1>
                <p>INGRES AI Assistant &nbsp;·&nbsp; India's Groundwater Resource Explorer</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="hydro-header">
            <div class="hydro-logo-wrap">💧</div>
            <div class="hydro-header-text">
                <h1>HydroSathi</h1>
                <p>INGRES AI Assistant &nbsp;·&nbsp; India's Groundwater Resource Explorer</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Initialize components
    if 'data_handler' not in st.session_state:
        st.session_state.data_handler = DataHandler()
    
    if 'llm' not in st.session_state:
        st.session_state.llm = LLMInterface()
    
    if 'visualizer' not in st.session_state:
        st.session_state.visualizer = DataVisualizer(st.session_state.data_handler)
    
    # Initialize translation handler
    if 'translator' not in st.session_state:
        st.session_state.translator = get_translation_handler()
    
    # Initialize target language
    if 'target_lang' not in st.session_state:
        st.session_state.target_lang = 'en'
    
    # Initialize chat history
    if 'messages' not in st.session_state:
        st.session_state.messages = []
        welcome_msg = """नमस्ते! 🙏 Hello! 👋 

I'm HydroSathi, your INGRES (India Ground Water Resource Estimation System) Virtual Assistant.

मैं आपकी सहायता कर सकता हूं:
🔹 भूजल डेटा और आंकड़े
🔹 राज्यवार भूजल स्थिति  
🔹 ऐतिहासिक रुझान और तुलना

I can help you with:
🔹 Groundwater data and statistics
🔹 State-wise groundwater status
🔹 Historical trends and comparisons

आप भारत के भूजल संसाधनों के बारे में प्रश्न पूछ सकते हैं। आप क्या जानना चाहेंगे?
You can ask me questions about India's groundwater resources. What would you like to know?"""
        
        st.session_state.messages.append({
            'role': 'assistant',
            'content': welcome_msg
        })
    
    # Sidebar
    with st.sidebar:
        st.header("🎛️ Controls")
        
        # Language Selection
        st.markdown("#### 🌐 Language / भाषा")
        translator = st.session_state.translator
        
        if translator.is_available():
            language_options = list(translator.SUPPORTED_LANGUAGES.values())
            selected_language = st.selectbox(
                "Select Response Language:",
                language_options,
                index=0,  # Default to English
                key="selected_language"
            )
            st.session_state.target_lang = translator.get_language_code(selected_language)
            translator_info = translator.get_translator_info()
            st.success(f"✅ Translation Available ({translator_info})")
        else:
            st.warning("⚠️ Translation Unavailable")
            error_msg = translator.get_error_message()
            st.error(f"Error: {error_msg}")
            
            with st.expander("🔧 Fix Translation Issue"):
                st.markdown("""
                **Try these steps:**

                1. **Install the translation package:**
                ```bash
                pip install deep-translator
                ```

                2. **Or set a Groq API key** (translation falls back to Groq):
                - Add `GROQ_API_KEY="..."` to your `.env` file

                3. **Restart Streamlit:**
                - Stop the app (Ctrl+C)
                - Run: `streamlit run app.py`

                4. **Check internet connection**
                - Both translation backends require internet
                """)
            
            st.session_state.target_lang = 'en'
        
        st.markdown("---")
        
        # TTS Settings
        st.markdown("#### 🔊 Voice Settings")
        tts_handler = get_tts_handler()
        tts_engines = tts_handler.get_available_engines()
        
        # TTS toggle
        tts_enabled = st.checkbox("🎤 Enable Text-to-Speech", value=True, key="tts_enabled")
        
        if tts_enabled:
            # Show available engines
            if tts_engines['gtts']:
                st.success("✅ gTTS (Google) Available")
            else:
                st.warning("⚠️ gTTS Unavailable (Internet required)")
                
            if tts_engines['pyttsx3']:
                st.success("✅ pyttsx3 (Offline) Available")
            else:
                st.warning("⚠️ pyttsx3 Unavailable")
            
            # Voice speed control
            voice_speed = st.slider("🎛️ Speech Speed", 0.5, 2.0, 1.0, 0.1, key="voice_speed")
        
        st.markdown("---")
        
        if st.button("🏠 Home"):
            st.session_state.messages = [st.session_state.messages[0]]  # Keep welcome message
            if 'show_chart' in st.session_state:
                del st.session_state.show_chart
            # Cleanup TTS temp files
            tts_handler.cleanup_temp_files()
            st.rerun()
        
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = [st.session_state.messages[0]]  # Keep welcome message
            if 'show_chart' in st.session_state:
                del st.session_state.show_chart
            # Cleanup TTS temp files
            tts_handler.cleanup_temp_files()
            st.rerun()
        
        st.header("💡 Sample Queries")
        sample_queries = [
            "What is the groundwater recharge in Delhi?",
            "दिल्ली में भूजल रिचार्ज कितना है?",
            "পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?",
            "महाराष्ट्रात पाण्याची उपलब्धता किती आहे?",
            "தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?",
            "Show rainfall data for Maharashtra",
            "Compare groundwater availability across states"
        ]
        
        for i, query in enumerate(sample_queries):
            if st.button(f"📝 {query[:30]}...", key=f"sample_{i}"):
                process_query(query)
                st.rerun()
        
        st.header("📊 Visualizations")
        
        # Chart generation buttons
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📈 Top States Chart", key="top_states"):
                st.session_state.show_chart = "top_states"
                st.rerun()
            
            if st.button("🥧 Classification Pie", key="pie_chart"):
                st.session_state.show_chart = "pie_chart"
                st.rerun()
        
        with col2:
            if st.button("🗺️ State Dashboard", key="state_dash"):
                st.session_state.show_chart = "state_dash"
                st.rerun()
            
            if st.button("📊 Metric Comparison", key="metric_comp"):
                st.session_state.show_chart = "metric_comp"
                st.rerun()
        
        # System status
        st.header("🔧 System Status")
        data_count = sum(len(df) for df in st.session_state.data_handler.data_cache.values())
        st.write(f"📊 Data Records: {data_count}")
        
        available_states = st.session_state.data_handler.get_available_states()
        st.write(f"🗺️ States Available: {len(available_states)}")
        
        # LLM backend status: Groq primary chain, Ollama local fallback
        llm = st.session_state.llm
        if llm.groq_available():
            st.success(f"🤖 Groq Connected — {' → '.join(GROQ_MODELS)}")
        else:
            st.warning("⚠️ Groq API key not found (set GROQ_API_KEY in .env)")
        if llm.ollama_available():
            model_name = llm._resolve_ollama_model()
            st.info(f"🏠 Local fallback: Ollama ({model_name or 'no model pulled'})")
        else:
            st.caption("Local fallback: Ollama not running (online mode works without it)")
    
    # ── Chat messages ────────────────────────────────────────────────────────
    for message in st.session_state.messages:
        if message['role'] == 'user':
            st.markdown(f"""
            <div class="chat-message user-message">
                <div class="message-avatar">👤</div>
                <div class="message-content">
                    <div class="message-label">You</div>
                    <div class="message-body">{message['content']}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="chat-message assistant-message">
                <div class="message-avatar">💧</div>
                <div class="message-content">
                    <div class="message-label">HydroSathi</div>
                    <div class="message-body">{message['content']}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # TTS button for assistant messages
            if st.session_state.get("tts_enabled", True):
                tts_col, _ = st.columns([1, 14])
                with tts_col:
                    if st.button("🔊", key=f"tts_{hash(message['content'])}", help="Listen to response"):
                        tts_handler = get_tts_handler()
                        target_lang = st.session_state.get('target_lang', 'en')
                        audio_file = tts_handler.generate_audio(message["content"], lang=target_lang)
                        if audio_file:
                            st.audio(audio_file, format="audio/mp3")
                        else:
                            st.error("🔇 TTS unavailable")
    
    # Show charts if requested
    if 'show_chart' in st.session_state:
        if st.session_state.show_chart == "top_states":
            show_top_states_chart()
        elif st.session_state.show_chart == "pie_chart":
            show_classification_pie()
        elif st.session_state.show_chart == "state_dash":
            show_state_selector()
        elif st.session_state.show_chart == "metric_comp":
            show_metric_comparison()
    
    # ── Query input ──────────────────────────────────────────────────────────
    st.markdown("---")
    with st.form(key="query_form", clear_on_submit=True):
        query_col1, query_col2 = st.columns([6, 1])
        with query_col1:
            query = st.text_input(
                "💬 Ask about India's groundwater...",
                placeholder="e.g., What is the groundwater recharge in Punjab?",
                key="query_input_form",
                label_visibility="collapsed"
            )
        with query_col2:
            submit_button = st.form_submit_button("Send ➤", type="primary", use_container_width=True)

        if submit_button and query.strip():
            process_query(query)
            st.rerun()

def process_query(query: str):
    """Process user query with translation support"""
    try:
        # Get translator and target language
        translator = st.session_state.translator
        target_lang = st.session_state.get('target_lang', 'en')
        
        # Detect input language
        detected_lang = translator.detect_language(query)
        
        # Translate query to English for processing
        query_english = translator.translate(query, 'en', detected_lang) if detected_lang != 'en' else query
        
        # Clear any existing charts when processing new query
        if 'show_chart' in st.session_state:
            del st.session_state.show_chart
            
        # Add user message (original language)
        st.session_state.messages.append({
            'role': 'user',
            'content': query
        })
        
        # Classify query (using English version)
        classification = st.session_state.data_handler.classify_query(query_english)
        
        if classification['is_structured']:
            # Handle structured query with direct data lookup
            state = classification['state']
            metric = classification['metric']
            
            value = st.session_state.data_handler.get_metric_value(state, metric)
            
            if value is not None:
                unit_map = {
                    'recharge': 'HAM (Hectare-Meters)',
                    'extraction': 'HAM (Hectare-Meters)', 
                    'rainfall': 'mm',
                    'availability': 'HAM (Hectare-Meters)'
                }
                
                unit = unit_map.get(metric, 'units')
                response = f"The groundwater {metric} in {state} is {value:.2f} {unit}."
                
                # Add context with the LLM
                context_prompt = f"""You are HydroSathi, an AI assistant for India's groundwater data. 
                A user asked about {metric} in {state}. The data shows {value:.2f} {unit}.
                
                Provide additional context about this value - is it good/concerning? What does it mean for the state? 
                Keep response conversational and informative.
                
                User query: {query_english}"""
                
                ai_context = st.session_state.llm.generate_response(context_prompt)
                response += f"\n\n{ai_context}"
            else:
                response = f"I couldn't find {metric} data for {state}. Please check the state name or try a different metric."
        
        else:
            # Handle unstructured query with the LLM
            available_states = st.session_state.data_handler.get_available_states()
            
            context_prompt = f"""You are HydroSathi, an AI assistant for India's groundwater resources (INGRES system).
            
            Available states in database: {', '.join(available_states[:10])}...
            
            User query: {query_english}
            
            Provide a helpful response about groundwater in India. If they ask about specific data, guide them to ask about:
            - Groundwater recharge
            - Groundwater extraction  
            - Rainfall data
            - Groundwater availability
            
            Be conversational and helpful."""
            
            response = st.session_state.llm.generate_response(context_prompt)
        
        # Translate response to target language if needed
        if target_lang != 'en':
            response = translator.translate(response, target_lang, 'en')
        
        # Add assistant response
        st.session_state.messages.append({
            'role': 'assistant',
            'content': response
        })
        
    except Exception as e:
        error_response = f"I encountered an error while processing your query: {str(e)}. Please try rephrasing your question."
        
        # Translate error message if needed
        target_lang = st.session_state.get('target_lang', 'en')
        if target_lang != 'en':
            translator = st.session_state.translator
            error_response = translator.translate(error_response, target_lang, 'en')
        
        st.session_state.messages.append({
            'role': 'assistant',
            'content': error_response
        })

def show_top_states_chart():
    """Show top states chart in main area"""
    st.header("📈 Top States by Metric")
    
    col1, col2 = st.columns(2)
    with col1:
        metric = st.selectbox("Select Metric:", ['recharge', 'extraction', 'rainfall', 'availability'])
    with col2:
        top_n = st.slider("Number of States:", 5, 20, 10)
    
    if st.button("Generate Chart"):
        fig = st.session_state.visualizer.create_state_comparison_chart(metric, top_n=top_n)
        st.plotly_chart(fig, use_container_width=True)

def show_classification_pie():
    """Show classification pie chart"""
    st.header("🥧 Groundwater Classification Distribution")
    
    year = st.selectbox("Select Year:", ['2024-25', '2023-24', '2022-23'])
    
    if st.button("Generate Pie Chart"):
        fig = st.session_state.visualizer.create_classification_pie_chart(year)
        st.plotly_chart(fig, use_container_width=True)

def show_state_selector():
    """Show state dashboard selector"""
    st.header("🗺️ State Dashboard")
    
    available_states = st.session_state.data_handler.get_available_states()
    
    col1, col2 = st.columns(2)
    with col1:
        selected_state = st.selectbox("Select State:", available_states)
    with col2:
        year = st.selectbox("Select Year:", ['2024-25', '2023-24', '2022-23'], key="state_year")
    
    if st.button("Show Dashboard"):
        fig = st.session_state.visualizer.create_state_metrics_dashboard(selected_state, year)
        st.plotly_chart(fig, use_container_width=True)
        
        # Also show time series
        st.subheader(f"Historical Trends for {selected_state}")
        for metric in ['recharge', 'extraction', 'rainfall']:
            fig_ts = st.session_state.visualizer.create_time_series_chart(selected_state, metric)
            st.plotly_chart(fig_ts, use_container_width=True)

def show_metric_comparison():
    """Show metric comparison visualization"""
    st.header("📊 Metric Comparison Across States")
    
    col1, col2 = st.columns(2)
    with col1:
        metric = st.selectbox("Select Metric:", ['recharge', 'extraction', 'rainfall', 'availability'], key="comp_metric")
    with col2:
        year = st.selectbox("Select Year:", ['2024-25', '2023-24', '2022-23'], key="comp_year")
    
    if st.button("Generate Comparison"):
        fig = st.session_state.visualizer.create_india_map_visualization(metric, year)
        st.plotly_chart(fig, use_container_width=True)

if __name__ == "__main__":
    main()
