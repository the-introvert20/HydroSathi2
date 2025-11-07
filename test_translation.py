"""
Test script for translation functionality
Run this to verify translation setup is working correctly
"""

from translation_handler import get_translation_handler

def test_translation():
    print("=" * 60)
    print("🌐 HydroSathi2 Translation System Test")
    print("=" * 60)
    
    # Initialize translator
    translator = get_translation_handler()
    
    # Test 1: Check availability
    print("\n1. Testing Translation Availability...")
    if translator.is_available():
        print("   ✅ Translation service is available")
    else:
        print("   ❌ Translation service is NOT available")
        print("   💡 Install: pip install googletrans==4.0.0-rc1")
        return
    
    # Test 2: Language detection
    print("\n2. Testing Language Detection...")
    test_texts = {
        "What is groundwater?": "en",
        "भूजल क्या है?": "hi",
        "ভূগর্ভস্থ জল কী?": "bn",
        "भूजल म्हणजे काय?": "mr",
        "நிலத்தடி நீர் என்றால் என்ன?": "ta"
    }
    
    for text, expected_lang in test_texts.items():
        detected = translator.detect_language(text)
        status = "✅" if detected == expected_lang else "⚠️"
        print(f"   {status} '{text[:30]}...' → Detected: {detected} (Expected: {expected_lang})")
    
    # Test 3: Translation
    print("\n3. Testing Translation...")
    english_text = "The groundwater recharge in Delhi is 123.45 HAM."
    
    for lang_code, lang_name in translator.SUPPORTED_LANGUAGES.items():
        if lang_code != 'en':
            translated = translator.translate(english_text, lang_code, 'en')
            print(f"   {lang_name}: {translated}")
    
    # Test 4: Entity preservation
    print("\n4. Testing Entity Preservation...")
    test_sentence = "Delhi has 123.45 HAM recharge in 2024-25 with 75% efficiency."
    print(f"   Original: {test_sentence}")
    
    # Translate to Hindi and back
    hindi = translator.translate(test_sentence, 'hi', 'en')
    print(f"   Hindi: {hindi}")
    
    back_to_english = translator.translate(hindi, 'en', 'hi')
    print(f"   Back to English: {back_to_english}")
    
    # Check if entities are preserved
    entities_preserved = all([
        "123.45" in hindi,
        "HAM" in hindi,
        "2024-25" in hindi or "2024" in hindi,
        "75" in hindi,
        "Delhi" in hindi
    ])
    
    if entities_preserved:
        print("   ✅ Entities preserved correctly")
    else:
        print("   ⚠️ Some entities may not be preserved")
    
    # Test 5: Supported languages
    print("\n5. Supported Languages:")
    for code, name in translator.SUPPORTED_LANGUAGES.items():
        print(f"   • {code}: {name}")
    
    print("\n" + "=" * 60)
    print("✅ Translation system test completed!")
    print("=" * 60)
    print("\n💡 Next steps:")
    print("   1. Run: streamlit run app.py")
    print("   2. Select language from sidebar dropdown")
    print("   3. Ask questions in any supported language")
    print("=" * 60)

if __name__ == "__main__":
    try:
        test_translation()
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        print("\n💡 Make sure to install dependencies:")
        print("   pip install googletrans==4.0.0-rc1")
