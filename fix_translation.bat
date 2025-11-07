@echo off
echo ============================================================
echo  HydroSathi2 - Translation Fix Tool
echo ============================================================
echo.

echo Step 1: Uninstalling old googletrans versions...
pip uninstall googletrans -y
pip uninstall googletrans-py -y
echo.

echo Step 2: Installing correct version...
pip install googletrans==4.0.0-rc1
echo.

echo Step 3: Running diagnostic test...
python fix_translation.py
echo.

echo ============================================================
echo  Fix Complete!
echo ============================================================
echo.
echo If translation still doesn't work:
echo   1. Check internet connection
echo   2. Try: pip install deep-translator
echo   3. Restart Streamlit app
echo.
pause
