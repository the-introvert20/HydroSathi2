"""
Translation Fix Script
Run this to diagnose and fix translation issues
"""

import sys
import subprocess

def check_python_version():
    print("=" * 60)
    print("1. Checking Python Version...")
    print("=" * 60)
    print(f"Python: {sys.version}")
    if sys.version_info < (3, 7):
        print("❌ Python 3.7+ required")
        return False
    print("✅ Python version OK")
    return True

def check_pip():
    print("\n" + "=" * 60)
    print("2. Checking pip...")
    print("=" * 60)
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "--version"], 
                              capture_output=True, text=True)
        print(result.stdout)
        print("✅ pip is working")
        return True
    except Exception as e:
        print(f"❌ pip error: {e}")
        return False

def uninstall_old_googletrans():
    print("\n" + "=" * 60)
    print("3. Uninstalling old googletrans versions...")
    print("=" * 60)
    try:
        subprocess.run([sys.executable, "-m", "pip", "uninstall", "googletrans", "-y"],
                      capture_output=True)
        print("✅ Old versions uninstalled")
        return True
    except Exception as e:
        print(f"⚠️ Uninstall warning: {e}")
        return True  # Continue anyway

def install_googletrans():
    print("\n" + "=" * 60)
    print("4. Installing googletrans==4.0.0-rc1...")
    print("=" * 60)
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "install", "googletrans==4.0.0-rc1"],
                              capture_output=True, text=True)
        print(result.stdout)
        if result.returncode == 0:
            print("✅ googletrans installed successfully")
            return True
        else:
            print(f"❌ Installation failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Installation error: {e}")
        return False

def test_import():
    print("\n" + "=" * 60)
    print("5. Testing googletrans import...")
    print("=" * 60)
    try:
        from googletrans import Translator, LANGUAGES
        print("✅ googletrans imported successfully")
        print(f"   Available languages: {len(LANGUAGES)}")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Import error: {e}")
        return False

def test_translation():
    print("\n" + "=" * 60)
    print("6. Testing translation functionality...")
    print("=" * 60)
    try:
        from googletrans import Translator
        translator = Translator()
        
        # Test English to Hindi
        test_text = "Hello, how are you?"
        result = translator.translate(test_text, dest='hi')
        
        print(f"   Original: {test_text}")
        print(f"   Translated: {result.text}")
        print(f"   Detected language: {result.src}")
        print("✅ Translation working!")
        return True
    except Exception as e:
        print(f"❌ Translation test failed: {e}")
        print("\n   Possible issues:")
        print("   - No internet connection")
        print("   - Google Translate API blocked")
        print("   - Firewall/proxy issues")
        return False

def check_internet():
    print("\n" + "=" * 60)
    print("7. Checking internet connectivity...")
    print("=" * 60)
    try:
        import urllib.request
        urllib.request.urlopen('http://www.google.com', timeout=5)
        print("✅ Internet connection OK")
        return True
    except Exception as e:
        print(f"❌ Internet connection issue: {e}")
        return False

def suggest_alternatives():
    print("\n" + "=" * 60)
    print("Alternative Solutions")
    print("=" * 60)
    print("""
If googletrans continues to fail, try these alternatives:

1. **deep-translator** (More stable):
   pip install deep-translator
   
2. **Use VPN** if Google Translate is blocked in your region

3. **Check firewall settings** - Allow Python to access internet

4. **Try different network** - Switch to mobile hotspot

5. **Manual installation**:
   - Download: https://pypi.org/project/googletrans/4.0.0rc1/
   - Install: pip install googletrans-4.0.0rc1.tar.gz
    """)

def main():
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "HydroSathi2 Translation Fix Tool" + " " * 15 + "║")
    print("╚" + "=" * 58 + "╝")
    print("\n")
    
    results = []
    
    # Run all checks
    results.append(("Python Version", check_python_version()))
    results.append(("pip", check_pip()))
    results.append(("Uninstall Old", uninstall_old_googletrans()))
    results.append(("Install googletrans", install_googletrans()))
    results.append(("Import Test", test_import()))
    results.append(("Internet Check", check_internet()))
    results.append(("Translation Test", test_translation()))
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:20s}: {status}")
    
    all_passed = all(result for _, result in results)
    
    if all_passed:
        print("\n" + "=" * 60)
        print("🎉 SUCCESS! Translation is ready to use!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Restart your Streamlit app")
        print("2. The translation should now work")
        print("3. Select language from sidebar dropdown")
    else:
        print("\n" + "=" * 60)
        print("⚠️ Some tests failed. See suggestions below.")
        print("=" * 60)
        suggest_alternatives()
    
    print("\n" + "=" * 60)
    print("For more help, see: MULTILINGUAL_SETUP.md")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nScript interrupted by user.")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        print("Please report this issue with the error message above.")
