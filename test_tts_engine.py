#!/usr/bin/env python3
"""Test script to verify Edge-TTS engine produces real audio."""

import asyncio
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voice.speech import create_tts_engine, TTSVoice


async def test_edge_tts():
    """Test Edge-TTS engine with a sample sentence."""
    print("=" * 60)
    print("TTS Engine Test: Edge-TTS")
    print("=" * 60)
    
    # Create Edge-TTS engine explicitly
    tts_engine = create_tts_engine(provider="edge")
    print(f"✓ TTS Engine created: {tts_engine.__class__.__name__}")
    
    # Test text
    test_text = "Hello, this is a test of the Edge TTS engine. The audio should be real speech, not silence."
    print(f"✓ Test text: {test_text[:50]}...")
    
    # Synthesize speech
    print("⏳ Synthesizing speech...")
    result = await tts_engine.synthesize(
        text=test_text,
        voice=TTSVoice.RACHEL,
        speed=1.0,
        language="en"
    )
    
    # Verify audio
    audio_length = len(result.audio_bytes)
    print(f"✓ Audio synthesized")
    print(f"  - Format: {result.format}")
    print(f"  - Sample rate: {result.sample_rate} Hz")
    print(f"  - Duration: {result.duration_ms} ms")
    print(f"  - Audio bytes: {audio_length} bytes")
    print(f"  - Voice: {result.voice_id}")
    
    # Check if audio is real (not all zeros)
    is_silent = all(byte == 0 for byte in result.audio_bytes[:min(1000, audio_length)])
    is_real_audio = audio_length > 1000 and not is_silent
    
    print("\n" + "=" * 60)
    if is_real_audio:
        print("✅ SUCCESS: TTS produces real audio (not silence)")
        print(f"   Audio size: {audio_length:,} bytes")
        print(f"   First 20 bytes: {result.audio_bytes[:20].hex()}")
    else:
        print("❌ FAIL: TTS produces silent or empty audio")
        print(f"   Audio size: {audio_length:,} bytes")
        print(f"   Is silent: {is_silent}")
    print("=" * 60)
    
    return is_real_audio


async def test_with_env_var():
    """Test TTS using VOICE_TTS_PROVIDER environment variable."""
    print("\n" + "=" * 60)
    print("TTS Engine Test: Using VOICE_TTS_PROVIDER=edge")
    print("=" * 60)
    
    # Set environment variable
    os.environ["VOICE_TTS_PROVIDER"] = "edge"
    
    # Create engine from factory
    tts_engine = create_tts_engine()
    print(f"✓ TTS Engine created: {tts_engine.__class__.__name__}")
    
    # Quick test
    test_text = "Testing environment variable configuration."
    result = await tts_engine.synthesize(text=test_text)
    
    audio_length = len(result.audio_bytes)
    is_silent = all(byte == 0 for byte in result.audio_bytes[:min(1000, audio_length)])
    is_real_audio = audio_length > 1000 and not is_silent
    
    print(f"✓ Audio bytes: {audio_length:,}")
    print(f"✓ Real audio: {is_real_audio}")
    
    return is_real_audio


async def main():
    """Run all TTS tests."""
    try:
        # Test 1: Direct Edge-TTS
        test1_passed = await test_edge_tts()
        
        # Test 2: Environment variable
        test2_passed = await test_with_env_var()
        
        # Summary
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"Direct Edge-TTS call: {'✅ PASS' if test1_passed else '❌ FAIL'}")
        print(f"Environment var config: {'✅ PASS' if test2_passed else '❌ FAIL'}")
        
        if test1_passed and test2_passed:
            print("\n🎉 All tests passed! TTS is working correctly.")
            return 0
        else:
            print("\n⚠️  Some tests failed. Check output above.")
            return 1
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
