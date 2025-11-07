# 🔧 Troubleshooting Guide - Translation Issues

## Issue: "Translation Unavailable (Internet required)"

### Quick Fix (Try This First)

**Option 1: Use the Fix Script**
```bash
# Run the automated fix
python fix_translation.py

# Or use the batch file (Windows)
fix_translation.bat
```

**Option 2: Manual Fix**
```bash
# 1. Uninstall any existing googletrans
pip uninstall googletrans -y
pip uninstall googletrans-py -y

# 2. Install correct version
pip install googletrans==4.0.0-rc1

# 3. Restart Streamlit
# Press Ctrl+C to stop
streamlit run app.py
```

---

## Common Causes & Solutions

### 1. Wrong Package Version

**Problem**: Installed `googletrans-4.0.0rc1` instead of `googletrans==4.0.0-rc1`

**Solution**:
```bash
pip uninstall googletrans
pip install googletrans==4.0.0-rc1
```

**Verify**:
```bash
pip show googletrans
# Should show: Version: 4.0.0rc1
```

---

### 2. Import Error

**Problem**: Package installed but import fails

**Symptoms**:
- "googletrans not available" in logs
- Import error in terminal

**Solution**:
```bash
# Test import
python -c "from googletrans import Translator; print('OK')"

# If fails, reinstall
pip uninstall googletrans -y
pip install --no-cache-dir googletrans==4.0.0-rc1
```

---

### 3. No Internet Connection

**Problem**: Google Translate requires internet

**Symptoms**:
- Translation works sometimes, fails other times
- "Connection error" in logs

**Solution**:
1. Check internet connection
2. Try different network (mobile hotspot)
3. Check firewall settings
4. Disable VPN temporarily

**Test**:
```bash
python -c "import urllib.request; urllib.request.urlopen('http://www.google.com', timeout=5); print('Internet OK')"
```

---

### 4. Google Translate API Blocked

**Problem**: Google Translate blocked in your region/network

**Symptoms**:
- Internet works but translation fails
- Timeout errors

**Solutions**:

**A. Use VPN**
- Connect to VPN
- Restart Streamlit

**B. Use Alternative Package (deep-translator)**
```bash
pip install deep-translator
```

Then modify `translation_handler.py`:
```python
# Replace googletrans import with:
from deep_translator import GoogleTranslator
```

---

### 5. Firewall/Proxy Issues

**Problem**: Corporate firewall blocking Google Translate

**Solution**:
```bash
# Set proxy (if applicable)
set HTTP_PROXY=http://proxy.company.com:8080
set HTTPS_PROXY=http://proxy.company.com:8080

# Then install
pip install googletrans==4.0.0-rc1
```

---

### 6. Cache Issues

**Problem**: Streamlit caching old translator instance

**Solution**:
```bash
# Clear Streamlit cache
streamlit cache clear

# Or manually clear
rm -rf ~/.streamlit/cache  # Linux/Mac
del /s /q %USERPROFILE%\.streamlit\cache  # Windows

# Restart app
streamlit run app.py
```

---

### 7. Python Environment Issues

**Problem**: Multiple Python environments, wrong one active

**Solution**:
```bash
# Check which Python
python --version
which python  # Linux/Mac
where python  # Windows

# Activate correct environment
# For venv:
source myenv/bin/activate  # Linux/Mac
myenv\Scripts\activate  # Windows

# For conda:
conda activate myenv

# Install in active environment
pip install googletrans==4.0.0-rc1
```

---

## Diagnostic Commands

### Check Installation
```bash
# Check if installed
pip list | grep googletrans

# Show details
pip show googletrans

# Check version
python -c "import googletrans; print(googletrans.__version__)"
```

### Test Translation
```bash
# Quick test
python -c "from googletrans import Translator; t = Translator(); print(t.translate('Hello', dest='hi').text)"

# Or run test script
python test_translation.py
```

### Check Logs
```bash
# Run Streamlit with verbose logging
streamlit run app.py --logger.level=debug
```

---

## Alternative Solutions

### Option 1: Use deep-translator (Recommended if googletrans fails)

**Install**:
```bash
pip install deep-translator
```

**Modify `translation_handler.py`**:
```python
# At top of file, replace:
from googletrans import Translator, LANGUAGES

# With:
from deep_translator import GoogleTranslator

# Update translate method:
def translate(self, text, target_lang, source_lang='auto'):
    try:
        translator = GoogleTranslator(source=source_lang, target=target_lang)
        return translator.translate(text)
    except Exception as e:
        return text
```

### Option 2: Use Google Cloud Translation API (Most Reliable)

**Install**:
```bash
pip install google-cloud-translate
```

**Setup**:
1. Create Google Cloud account
2. Enable Translation API
3. Download credentials JSON
4. Set environment variable:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"
   ```

### Option 3: Offline Translation (No Internet Required)

**Install**:
```bash
pip install transformers torch
```

**Use MarianMT models** for offline translation (slower but works offline)

---

## Step-by-Step Debugging

### 1. Verify Package Installation
```bash
pip show googletrans
```
Expected output:
```
Name: googletrans
Version: 4.0.0rc1
```

### 2. Test Import
```bash
python -c "from googletrans import Translator; print('Import OK')"
```

### 3. Test Initialization
```bash
python -c "from googletrans import Translator; t = Translator(); print('Init OK')"
```

### 4. Test Translation
```bash
python -c "from googletrans import Translator; t = Translator(); print(t.translate('test', dest='hi').text)"
```

### 5. Check Internet
```bash
ping google.com
```

### 6. Run Full Diagnostic
```bash
python fix_translation.py
```

---

## Error Messages & Solutions

### "No module named 'googletrans'"
**Solution**: `pip install googletrans==4.0.0-rc1`

### "AttributeError: 'NoneType' object has no attribute 'group'"
**Solution**: Update to latest version, check internet

### "JSONDecodeError"
**Solution**: Google Translate API issue, try VPN or alternative package

### "Timeout error"
**Solution**: Check internet, increase timeout, try different network

### "Connection refused"
**Solution**: Firewall blocking, check proxy settings

---

## Still Not Working?

### Last Resort Options:

1. **Use English Only**
   - Set `target_lang = 'en'` in app.py
   - Disable translation feature temporarily

2. **Contact Support**
   - Check GitHub issues: https://github.com/ssut/py-googletrans
   - Report bug with error logs

3. **Use Different Translation Service**
   - Microsoft Translator
   - DeepL API
   - LibreTranslate (self-hosted)

---

## Prevention Tips

1. **Always use virtual environment**
2. **Pin package versions** in requirements.txt
3. **Test after installation**
4. **Keep backup of working environment**
5. **Document your setup**

---

## Quick Reference

| Issue | Command |
|-------|---------|
| Install | `pip install googletrans==4.0.0-rc1` |
| Uninstall | `pip uninstall googletrans -y` |
| Test | `python test_translation.py` |
| Fix | `python fix_translation.py` |
| Check | `pip show googletrans` |
| Clear Cache | `streamlit cache clear` |

---

## Contact & Support

If none of these solutions work:
1. Run `python fix_translation.py` and save output
2. Check terminal logs when running Streamlit
3. Note your Python version, OS, and network setup
4. Check if Google Translate works in browser

---

**Last Updated**: 2025-11-07  
**Version**: 1.0
