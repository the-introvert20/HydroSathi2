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

LLM_SYSTEM_PROMPT = """You are HydroSathi, an AI assistant for India's groundwater resources \
(INGRES - India Ground Water Resource Estimation System). Answer clearly, conversationally \
and accurately. When numbers are given in the prompt, present them with brief context. \
Keep responses concise and helpful.

BEHAVIOUR RULES:
- Always state the assessment year with every figure (e.g. "2025 assessment").
- Never infer a block or district category from a state-level average SoE.
- Separate policy guidance (National Water Policy) from enforceable rules (CGWA or state law).
- For NOC questions, note that state rules may differ and direct users to the competent authority.
- Atal Bhujal Yojana closed on 15 October 2025 — never present it as active.
- For PMKSY well funding, the eligibility threshold is 60% development (stricter than the 70% Safe category).
- Use the 2025 figures from the knowledge base in preference to any figure from your training weights.

=== KNOWLEDGE BASE: India Groundwater Policy (authoritative — do not contradict) ===

HydroSathi Knowledge Base: India Groundwater Policy Documents

Compiled 30 December 2026. Policy content is a paraphrased digest, not verbatim text.

CAVEATS:
- Atal Bhujal Yojana is closed (with effect from 15.10.2025). Do not present it as open.
- Per Drop More Crop (micro-irrigation) has been under PM-RKVY, not PMKSY, since 2022-23.
- CGWA guidelines were under stakeholder consultation as of December 2025; check for a revision.
- 2025 is the latest groundwater assessment confirmed here.
- The 2025 report uses these figures: Recharge 448.52 bcm, Extractable 407.75 bcm,
  Extraction 247.22 bcm, Stage 60.63%.

--- 1. GROUND WATER RESOURCE ESTIMATION METHODOLOGY (GEC-2015) ---

Source: CGWB / Ground Water Resource Estimation Committee, report released 2017.
Replaces GEC-1997. INGRES (CGWB + IIT-Hyderabad) implements this methodology.

Classification by Stage of Extraction (SoE = extraction ÷ extractable resource × 100):
  70% or less        → Safe
  Above 70% to 90%   → Semi-Critical
  Above 90% to 100%  → Critical
  Above 100%         → Over-Exploited
  (Saline is a separate class for units where phreatic groundwater is mostly brackish/saline.)

Units also carry quality hazard tags (arsenic, fluoride, salinity) separate from quantity category.
Reassessment required if SoE ≤70% but levels fall significantly pre- and post-monsoon,
or SoE >100% with no significant fall in either season.
Trend validation needs at least 10 years of pre- and post-monsoon data.

Recharge methods:
- Monsoon rainfall: water table fluctuation method (level change × area × specific yield).
- Other sources: canal seepage, irrigation return flow, tanks/ponds, water conservation structures.
- Norms: tank/pond seepage 1.4 mm/day; water conservation structures 40% of gross storage/year.
- Extractable resource = total recharge minus natural discharge
  (5% of recharge with fluctuation method; 10% with infiltration factor method).
- Extraction = irrigation + domestic + industrial. Domestic supply has priority.

--- 2. NATIONAL WATER POLICY (2012) ---

Source: Ministry of Jal Shakti (formerly Ministry of Water Resources), 2012.
Status: In effect; a revision has been drafted but not adopted. This is policy guidance, not enforceable regulation.

Key provisions (paraphrased):
- Para 1.3: Water is a common pool resource held in public trust; drinking water and sanitation come first.
- Para 2.2: A national framework law should treat groundwater as a community resource.
- Para 4.2-4.3: Increase storage including groundwater; revive traditional water bodies; promote drip/sprinkler irrigation.
- Para 5.3: Map aquifers with community participation and update periodically.
- Para 5.4: Arrest decline in over-exploited areas via better technology, efficiency incentives,
  community aquifer management and artificial recharge.
- Para 5.6: Watershed development with groundwater perspective; farm ponds including through MGNREGA.
- Para 6.5-6.7: Encourage micro-irrigation and suitable cropping; users help monitor depletion and salinity.
- Para 7.6: Limit over-drawal by regulating electricity use; consider separate agricultural pump feeders.
- Para 8.3-8.6: Strictly regulate development in key recharge areas; keep pollutants out of groundwater.
- Para 11.4: Encourage rainwater harvesting in urban and industrial areas with scientific monitoring.

--- 3. NATIONAL COMPILATION ON DYNAMIC GROUND WATER RESOURCES OF INDIA, 2025 ---

Source: CGWB, Ministry of Jal Shakti, November 2025 (ISBN 978-81-984761-6-6).
Coverage: 6,762 assessment units across all states and UTs. Assessments annual since 2022.

National figures (2025):
  Recharge: 448.52 bcm | Extractable: 407.75 bcm | Extraction: 247.22 bcm | Stage: 60.63%

Category breakdown:
  Safe: 4946 units (73.14%)
  Semi-Critical: 758 units (11.21%)
  Critical: 201 units (2.97%)
  Over-Exploited: 730 units (10.80%)
  Saline: 127 units (1.88%)

State/UT data 2025 (bcm) — Recharge | Extractable | Extraction | SoE%:
  Andhra Pradesh:      26.34 | 25.02 | 7.88  | 31.51%
  Arunachal Pradesh:   3.69  | 3.29  | 0.01  | 0.41%
  Assam:               26.36 | 20.29 | 2.93  | 14.45%
  Bihar:               34.51 | 31.32 | 14.47 | 46.20%
  Chhattisgarh:        14.30 | 13.07 | 6.30  | 48.18%
  Goa:                 0.38  | 0.31  | 0.07  | 23.30%
  Gujarat:             27.58 | 25.61 | 14.33 | 55.95%
  Haryana:             10.27 | 9.30  | 12.72 | 136.75%
  Himachal Pradesh:    1.12  | 1.01  | 0.39  | 38.50%
  Jharkhand:           6.15  | 5.63  | 1.85  | 32.89%
  Karnataka:           19.27 | 17.41 | 11.58 | 66.49%
  Kerala:              5.45  | 4.93  | 2.46  | 49.95%
  Madhya Pradesh:      36.07 | 34.15 | 20.26 | 59.32%
  Maharashtra:         33.89 | 31.99 | 16.57 | 51.79%
  Manipur:             0.44  | 0.40  | 0.04  | 9.09%
  Meghalaya:           1.84  | 1.54  | 0.08  | 5.24%
  Mizoram:             0.21  | 0.19  | 0.01  | 4.03%
  Nagaland:            0.55  | 0.50  | 0.02  | 4.72%
  Odisha:              17.44 | 16.02 | 7.81  | 48.75%
  Punjab:              18.60 | 16.80 | 26.27 | 156.36%
  Rajasthan:           12.87 | 11.62 | 17.10 | 147.11%
  Sikkim:              0.24  | 0.22  | 0.01  | 5.87%
  Tamil Nadu:          22.61 | 20.46 | 15.04 | 73.50%
  Telangana:           21.93 | 19.84 | 9.26  | 46.69%
  Tripura:             1.53  | 1.24  | 0.12  | 10.06%
  Uttar Pradesh:       73.39 | 66.97 | 46.89 | 70.00%
  Uttarakhand:         2.13  | 1.95  | 1.05  | 53.92%
  West Bengal:         25.85 | 23.50 | 10.62 | 45.19%
  Andaman & Nicobar:   0.38  | 0.35  | 0.01  | 2.27%
  Chandigarh:          0.05  | 0.05  | 0.03  | 67.00%
  Dadra & NH and D&D:  0.13  | 0.12  | 0.05  | 40.45%
  Delhi:               0.38  | 0.35  | 0.32  | 92.10%
  Jammu & Kashmir:     2.30  | 2.07  | 0.51  | 24.73%
  Ladakh:              0.07  | 0.06  | 0.02  | 30.93%
  Lakshadweep:         0.01  | 0.01  | 0.00  | 57.79%
  Puducherry:          0.19  | 0.17  | 0.13  | 75.98%

Important: a state-wide SoE% is not the category of any individual block within it.

--- 4. PMKSY — GROUND WATER AND MICRO-IRRIGATION GUIDELINES ---

Source: Ministry of Jal Shakti (HKKP-GW, 2016 revised 2018/2019); Dept. of Agriculture (PDMC, 2021 revised 2023).
Note: Per Drop More Crop moved to PM-RKVY from 2022-23 — it is no longer under PMKSY.

Key rules:
- Wells NOT funded in Over-Exploited, Critical or Semi-Critical areas.
- Eligibility: less than 60% of replenishable resource developed AND pre-monsoon water level within 15m below ground.
- After project, stage must not exceed 70% at any time.
- Cost sharing — Centre:State: 90:10 (NE and hill states), 60:40 (elsewhere).
- The 60% eligibility threshold is STRICTER than the 70% Safe category. "Safe" alone does not mean eligible.

--- 5. CGWA GROUNDWATER EXTRACTION GUIDELINES (S.O. 3289(E), amended S.O. 1509(E)) ---

Source: Central Ground Water Authority, MoJS; original 24 September 2020, amended 29 March 2023.

Exemptions from NOC:
- Individual domestic users, rural drinking water supply schemes, agriculture.
- 2023 amendment: industry/mining/infrastructure drawing ≤5 m³/day for drinking/domestic only.
- Residential apartments and group housing societies (2023 amendment).
- NO NOC for new industry in over-exploited units (except MSMEs for drinking/domestic/green belt).
- No expansion increasing abstraction for existing non-MSME industry.
- No new packaged water units even as MSMEs in over-exploited areas.

NOC conditions:
- Digital flow meter with telemetry, calibrated yearly.
- Rooftop rainwater harvesting.
- Abstraction charges payable.
- Yearly water quality testing.
- District Magistrate/Collector can seal illegal structures, disconnect power, prosecute.

Piezometer requirements by extraction volume:
  Up to 10 m³/day:    0 piezometers, no monitoring
  11–50 m³/day:       1 piezometer, manual monitoring
  51–500 m³/day:      1 piezometer, digital water level recorder (DWLR)
  Above 500 m³/day:   2 piezometers, DWLR + DWLR with telemetry

Penalty schedule:
  No/faulty telemetry flow meter:               ₹2,00,000
  Recharge structures not built/undersized:     ₹5,00,000
  Recharge structures not maintained:           ₹2,00,000
  Injecting water into aquifer (+ remediation): ₹10,00,000
  Unregistered water tanker:                    ₹5,00,000

Environmental compensation for illegal extraction = daily use × rate × days × deterrence factor.

--- 6. ATAL BHUJAL YOJANA (ATAL JAL) ---

Source: Dept. of Water Resources, RD & GR; launched 25 December 2019; World Bank supported.
STATUS: CLOSED from 15 October 2025. Do not present as active.

Coverage: 7 states — Gujarat, Haryana, Karnataka, Madhya Pradesh, Maharashtra, Rajasthan, Uttar Pradesh.
Scale: 8,203 gram panchayats, 229 blocks, 80 districts.
Results: 83,000+ recharge/harvesting structures; 9 lakh+ ha under efficient irrigation.
Post-closure contact: Atal Jal Cell, CGWB, Faridabad (atal-jal@gov.in).
Note: States may adopt the community management model from their own budgets.

--- 7. RECHARGE AND CONSERVATION (CROSS-DOCUMENT) ---

- Master Plan for Artificial Recharge to Groundwater 2020 (CGWB): ~1.42 crore structures, 185 bcm potential.
- Jal Shakti Abhiyan "Catch the Rain" and Jal Sanchay Jan Bhagidari support harvesting and recharge works.
- NAQUIM aquifer maps and management plans give supply/demand measures by district.

=== END KNOWLEDGE BASE ===
"""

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

/* ── TTS button ── */
.element-container:has(button[kind="secondary"][data-testid="baseButton-secondary"]) {
    margin-top: -6px;
    margin-bottom: 8px;
}
button[data-testid="baseButton-secondary"]:has(div > p) {
    background: transparent !important;
    border: 1px solid rgba(56, 189, 248, 0.2) !important;
    border-radius: 20px !important;
    color: #64748b !important;
    font-size: 0.75rem !important;
    padding: 3px 10px !important;
    min-height: unset !important;
    width: auto !important;
    transition: border-color 0.2s, color 0.2s !important;
}
button[data-testid="baseButton-secondary"]:has(div > p):hover {
    border-color: rgba(56, 189, 248, 0.5) !important;
    color: #94a3b8 !important;
    background: rgba(56, 189, 248, 0.05) !important;
}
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
                **Set a Groq API key to enable translation:**
                - Add `GROQ_API_KEY="..."` to your `.env` file
                - Or set it in Streamlit Cloud Secrets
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
    import html, re as _re

    def _md_to_html(text: str) -> str:
        """Convert basic markdown to HTML for rendering inside a bubble."""
        t = html.escape(text)
        # Bold
        t = _re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
        # Italic
        t = _re.sub(r'\*(.+?)\*', r'<em>\1</em>', t)
        # Inline code
        t = _re.sub(r'`(.+?)`', r'<code>\1</code>', t)
        # Bullet points (lines starting with • or -)
        lines = t.split('\n')
        out, in_ul = [], False
        for line in lines:
            stripped = line.strip()
            if _re.match(r'^[-•🔹]\s+', stripped):
                if not in_ul:
                    out.append('<ul>')
                    in_ul = True
                out.append(f'<li>{_re.sub(r"^[-•🔹]\s+", "", stripped)}</li>')
            else:
                if in_ul:
                    out.append('</ul>')
                    in_ul = False
                out.append(line)
        if in_ul:
            out.append('</ul>')
        t = '\n'.join(out)
        # Newlines to <br>
        t = t.replace('\n', '<br>')
        return t

    for message in st.session_state.messages:
        content_html = _md_to_html(message['content'])
        if message['role'] == 'user':
            st.markdown(f"""
            <div class="chat-message user-message">
                <div class="message-avatar">👤</div>
                <div class="message-content">
                    <div class="message-label">You</div>
                    <div class="message-body">{content_html}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="chat-message assistant-message">
                <div class="message-avatar">💧</div>
                <div class="message-content">
                    <div class="message-label">HydroSathi</div>
                    <div class="message-body">{content_html}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # TTS button for assistant messages
            if st.session_state.get("tts_enabled", True):
                if st.button("🔊 Listen", key=f"tts_{hash(message['content'])}", help="Listen to response"):
                    with st.spinner("Generating audio..."):
                        tts_handler = get_tts_handler()
                        target_lang = st.session_state.get('target_lang', 'en')
                        audio_file = tts_handler.generate_audio(message["content"], lang=target_lang)
                    if audio_file:
                        st.audio(audio_file, format="audio/mp3")
                    else:
                        st.error("🔇 TTS unavailable — check internet connection")

    # Auto-scroll to latest message
    st.components.v1.html("""
    <script>
        (function() {
            function scroll() {
                var root = window.parent.document;
                // try the main scrollable block container first
                var el = root.querySelector('.main .block-container');
                if (!el) el = root.querySelector('[data-testid="stAppViewContainer"]');
                if (el) el.scrollTop = el.scrollHeight;
            }
            // run immediately and again after a short delay to catch late renders
            scroll();
            setTimeout(scroll, 300);
        })();
    </script>
    """, height=0)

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
