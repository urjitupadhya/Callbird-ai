#!/usr/bin/env python3
"""Test environment configuration and API keys."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_gemini_key():
    """Test Gemini API key format."""
    key = os.getenv("GEMINI_API_KEY", "")
    
    print("🔍 Checking Gemini API Key...")
    
    if not key:
        print("   ❌ No Gemini API key found")
        print("   👉 Get it from: https://aistudio.google.com/app/apikey")
        return False
    
    if key.startswith("AIzaSy") and len(key) == 39:
        print("   ✅ Gemini API key format is VALID")
        print(f"   🔑 Key starts with: {key[:10]}...")
        return True
    else:
        print(f"   ❌ Invalid format: Key starts with '{key[:5]}...'")
        print(f"   📏 Length: {len(key)} characters (should be 39)")
        print("   👉 Get a valid key from: https://aistudio.google.com/app/apikey")
        print("   💡 Valid keys start with 'AIzaSy' and are exactly 39 characters")
        return False


def test_agora_keys():
    """Test Agora credentials."""
    app_id = os.getenv("AGORA_APP_ID", "")
    certificate = os.getenv("AGORA_APP_CERTIFICATE", "")
    enabled = os.getenv("AGORA_ENABLED", "false").lower() == "true"
    
    print("\n🎙️ Checking Agora Voice SDK...")
    
    if not app_id:
        print("   ❌ No Agora App ID found")
        print("   👉 Get it from: https://console.agora.io/")
        print("   💡 10,000 FREE minutes per month!")
        return False
    
    if not certificate:
        print("   ⚠️  Agora App ID found but no Certificate")
        print("   👉 Add AGORA_APP_CERTIFICATE to .env")
        return False
    
    print("   ✅ Agora credentials found")
    print(f"   🔑 App ID: {app_id[:10]}...")
    print(f"   🔑 Certificate: {certificate[:10]}...")
    print(f"   🎚️  Enabled: {enabled}")
    
    if not enabled:
        print("   💡 Set AGORA_ENABLED=true to activate")
    
    return True


def test_optional_keys():
    """Test optional API keys."""
    print("\n📱 Checking Optional APIs...")
    
    sarvam = os.getenv("SARVAM_API_KEY", "")
    deepgram = os.getenv("DEEPGRAM_API_KEY", "")
    elevenlabs = os.getenv("ELEVENLABS_API_KEY", "")
    stripe = os.getenv("STRIPE_SECRET_KEY", "")
    
    if sarvam:
        print("   ✅ Sarvam AI configured (Hindi voice)")
    else:
        print("   ⚪ Sarvam AI not configured (optional)")
        print("      Get it from: https://www.sarvam.ai/")
    
    if deepgram:
        print("   ✅ Deepgram configured (fallback STT)")
    else:
        print("   ⚪ Deepgram not configured (optional)")
    
    if elevenlabs:
        print("   ✅ ElevenLabs configured (fallback TTS)")
    else:
        print("   ⚪ ElevenLabs not configured (optional)")
    
    if stripe:
        print("   ✅ Stripe configured (payments)")
    else:
        print("   ⚪ Stripe not configured (needed for billing)")


def main():
    """Run all tests."""
    print("=" * 60)
    print("🧪 VOIVE AGENT - API KEY VALIDATION")
    print("=" * 60)
    print()
    
    # Test required keys
    gemini_ok = test_gemini_key()
    agora_ok = test_agora_keys()
    
    # Test optional keys
    test_optional_keys()
    
    print()
    print("=" * 60)
    
    # Summary
    if gemini_ok and agora_ok:
        print("✅ ALL REQUIRED APIS CONFIGURED!")
        print("=" * 60)
        print()
        print("🎉 You're ready to launch Voive Agent!")
        print()
        print("Next steps:")
        print("  1. Test voices: python3 test_voices.py")
        print("  2. Start server: ./start_with_voices.sh")
        print("  3. Open: http://localhost:8000/voice-selector.html")
        print()
        return True
    else:
        print("⚠️  MISSING REQUIRED APIS")
        print("=" * 60)
        print()
        print("To launch Voive Agent, you need:")
        print()
        
        if not gemini_ok:
            print("1. ✅ Gemini API Key")
            print("   Get it: https://aistudio.google.com/app/apikey")
            print("   Time: 5 minutes")
            print("   Cost: FREE")
            print()
        
        if not agora_ok:
            print("2. ✅ Agora Voice SDK")
            print("   Get it: https://console.agora.io/")
            print("   Time: 5 minutes")
            print("   Cost: FREE (10,000 minutes/month)")
            print()
        
        print("📖 Full guide: cat API_KEYS_GUIDE.md")
        print()
        return False


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
