@echo off
echo ============================================================
echo  HydroSathi2 - Multilingual Setup Installer
echo ============================================================
echo.

echo [1/4] Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)
echo.

echo [2/4] Installing translation dependencies...
pip install googletrans==4.0.0-rc1
if errorlevel 1 (
    echo WARNING: Failed to install googletrans
    echo Translation features may not work
)
echo.

echo [3/4] Installing additional dependencies...
pip install sentence-transformers faiss-cpu
echo.

echo [4/4] Testing translation setup...
python test_translation.py
echo.

echo ============================================================
echo  Installation Complete!
echo ============================================================
echo.
echo Next steps:
echo   1. Run: streamlit run app.py
echo   2. Open browser to http://localhost:8501
echo   3. Select language from sidebar dropdown
echo   4. Start asking questions in any language!
echo.
echo For detailed guide, see: MULTILINGUAL_SETUP.md
echo ============================================================
pause
