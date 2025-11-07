# 💧 HydroSathi - AI-driven ChatBot for INGRES

**Your intelligent companion for India's groundwater resources**

HydroSathi is an advanced AI-powered chatbot designed for the INGRES (India Ground Water Resource Estimation System). It provides intelligent access to groundwater data, policies, and guidelines through a hybrid retrieval system combining structured data queries and RAG-based text analysis.

## 🌟 Features

### 🔍 Hybrid Retrieval Strategy
- **Structured Queries**: Direct CSV/SQL lookups for numerical data
- **Unstructured Queries**: RAG system with embeddings for policy/guideline questions
- **Smart Query Classification**: Automatic routing using regex/keywords + LLM fallback

### 🤖 AI-Powered Responses
- **Gemma 3:1B Integration**: Via Ollama for natural language generation
- **Contextual Formatting**: Numbers presented with classifications and comparisons
- **Multilingual Support**: 5 languages (English, Hindi, Bengali, Marathi, Tamil) with automatic translation
- **Entity Preservation**: Numbers, units, and place names remain accurate during translation
- **Dual Translation Engine**: Supports both googletrans and deep-translator with automatic fallback
- **Script-Based Detection**: Automatic language detection using Devanagari, Bengali, Tamil scripts
- **Marathi Keyword Detection**: Intelligent differentiation between Hindi and Marathi

### 📊 Interactive Visualizations
- **Time Series Charts**: Historical trends for states and metrics
- **Comparison Charts**: State-wise rankings and comparisons
- **Classification Pie Charts**: Groundwater status distribution
- **Multi-metric Dashboards**: Comprehensive state overviews

### 🎨 Modern UI/UX
- **Dark Theme**: Professional and easy on the eyes
- **Chat Interface**: Smooth conversational experience
- **Responsive Design**: Works on desktop and mobile
- **Quick Actions**: Sample queries and shortcuts

## 📁 Project Structure

```
HydroSathi2/
├── app.py                              # Main Streamlit application
├── data_handler.py                     # Structured data processing
├── rag_system.py                       # RAG implementation with FAISS
├── llm_interface.py                    # Ollama LLM integration
├── visualizations.py                   # Plotly chart generation
├── translation_handler.py              # Multilingual translation system (deep-translator)
├── tts_handler.py                      # Text-to-Speech handler
├── setup.py                           # Environment setup script
├── requirements.txt                    # Python dependencies
├── README.md                          # This file
├── MULTILINGUAL_SETUP.md              # Multilingual setup guide
├── TROUBLESHOOTING.md                 # Translation troubleshooting guide
├── IMPLEMENTATION_SUMMARY.md          # Complete implementation details
├── VERIFICATION_CHECKLIST.md          # Testing checklist
├── QUICK_START.md                     # 3-minute quick start
├── FIX_NOW.md                         # Translation fix guide
├── test_translation.py                # Translation test script
├── fix_translation.py                 # Automated translation fix tool
├── fix_translation.bat                # Windows fix script
├── install_multilingual.bat           # Windows installer
├── cleaned_groundwater_data_2022-23.csv
├── cleaned_groundwater_data_2023-24.csv
├── cleaned_groundwater_data_2024-25.csv
├── single_comprehensive_water_dataset.txt
└── groundwater_data_metadata.txt
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+ (Python 3.13+ recommended for translation support)
- Ollama installed with Gemma model
- 16GB RAM recommended
- Internet connection (for translation features)

### Installation

1. **Clone/Download the project files**

2. **Run the setup script**:
   ```bash
   python setup.py
   ```

3. **Activate virtual environment**:
   ```bash
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

4. **Ensure Ollama is running**:
   ```bash
   # Install Ollama if not already installed
   # Then pull the Gemma model
   ollama pull gemma3:1b
   
   # Start Ollama service
   ollama serve
   ```

5. **Install translation support**:
   ```bash
   # For Python 3.13+ (recommended)
   pip install deep-translator
   
   # OR for Python 3.12 and below
   pip install googletrans==4.0.0-rc1
   ```

6. **Run the application**:
   ```bash
   streamlit run app.py
   ```

7. **Open your browser** to `http://localhost:8501`

## 💬 Usage Examples

### Structured Data Queries
- "What is the groundwater recharge in Delhi for 2024?"
- "Show me top 5 states with highest rainfall"
- "Compare Maharashtra and Gujarat groundwater extraction"
- "What is the groundwater stage in Punjab?"

### Unstructured Policy Queries
- "Explain groundwater conservation policies"
- "What are the causes of water pollution?"
- "How to manage groundwater sustainably?"
- "What are the water quality guidelines?"

### Multilingual Support (5 Languages)
- "दिल्ली में भूजल रिचार्ज कितना है?" (Hindi)
- "পশ্চিমবঙ্গে ভূগর্ভস্থ জল কত?" (Bengali)
- "महाराष्ट्रात पाण्याची उपलब्धता किती आहे?" (Marathi)
- "தமிழ்நாட்டில் நிலத்தடி நீர் நிலை என்ன?" (Tamil)

## 🏗️ Architecture

### Data Flow
1. **Query Input** → Language Detection
2. **Query Classification** → Structured vs Unstructured
3. **Data Retrieval**:
   - Structured: CSV lookup + entity extraction
   - Unstructured: RAG search + context retrieval
4. **LLM Processing** → Natural language formatting
5. **Response Generation** → With visualizations if applicable

### Key Components

#### QueryClassifier
- Keyword-based classification
- Entity extraction (state, year, metric)
- Fallback to LLM for ambiguous queries

#### GroundwaterDataHandler
- CSV data loading and caching
- State/metric lookup functions
- Historical comparison capabilities
- Classification logic (Safe/Critical/etc.)

#### RAGSystem
- FAISS vector database
- Sentence transformer embeddings
- Chunk-based text retrieval
- Context optimization

#### OllamaLLM
- Local Gemma model integration
- Structured response formatting
- Error handling and fallbacks

## 📊 Data Sources

### Structured Data (CSV)
- **34 Indian States/Territories**
- **54 Metrics** including:
  - Rainfall (mm)
  - Groundwater recharge (HAM)
  - Extraction rates (HAM)
  - Availability (HAM)
  - Classification stages (%)

### Unstructured Data (TXT)
- Water policies and guidelines
- Conservation strategies
- Quality standards
- Management practices

## 🔧 Configuration

### Model Settings
- Default model: `gemma3:1b`
- Temperature: 0.7
- Max tokens: 500
- Timeout: 30 seconds

### Data Settings
- Chunk size: 512 characters
- Overlap: 50 characters
- Top-K retrieval: 5-10 chunks
- Max context: 2000 characters

### Translation Settings
- **Primary Engine**: deep-translator (Python 3.13+ compatible)
- **Fallback Engine**: googletrans (Python 3.12 and below)
- **Supported Languages**: English, Hindi, Bengali, Marathi, Tamil
- **Entity Preservation**: Numbers, units, state names, years
- **Detection Method**: Script-based + keyword analysis
- **Placeholder Format**: `{{PLACEHOLDER_TYPE_N}}` for translation safety

## 🚨 Troubleshooting

### Common Issues

1. **LLM Offline Error**
   - Ensure Ollama is running: `ollama serve`
   - Check model availability: `ollama list`
   - Pull model if missing: `ollama pull gemma3:1b`

2. **Data Loading Errors**
   - Verify CSV files are in the correct directory
   - Check file permissions
   - Ensure files are not corrupted

3. **Memory Issues**
   - Close other applications
   - Reduce batch size in embeddings
   - Use smaller model if available

4. **Slow Response Times**
   - Check system resources
   - Reduce context length
   - Enable caching

5. **Translation Not Working**
   - For Python 3.13+: Use `pip install deep-translator`
   - For Python 3.12 and below: Use `pip install googletrans==4.0.0-rc1`
   - Run diagnostic: `python fix_translation.py`
   - See TROUBLESHOOTING.md for detailed solutions
   - Check internet connection (required for translation)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is developed for educational and research purposes as part of the INGRES system.

## 🙏 Acknowledgments

- **INGRES Team** for groundwater data
- **IIT Hyderabad** for dataset compilation
- **Ollama** for local LLM infrastructure
- **Streamlit** for the web framework
- **FAISS** for vector search capabilities
- **deep-translator** for multilingual translation support
- **Google Translate API** for translation services

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. **Translation issues**: See `TROUBLESHOOTING.md` or run `python fix_translation.py`
3. **Quick start**: See `QUICK_START.md` for 3-minute setup
4. **Complete guide**: See `MULTILINGUAL_SETUP.md` for detailed documentation
5. Review the logs in the terminal
6. Ensure all dependencies are installed correctly
7. Verify Ollama model is running

### Quick Fixes
- **Translation not working**: `pip install deep-translator`
- **Test translation**: `python test_translation.py`
- **Fix translation**: `python fix_translation.py`
- **Clear cache**: `streamlit cache clear`

---

**Built with ❤️ for India's groundwater sustainability**
