#!/usr/bin/env python3
"""Test benchmark tracking system."""

import time
import random
from core.benchmarks import PerformanceTracker, BenchmarkAggregator


def simulate_agent_call(tracker: PerformanceTracker, ticket_id: str):
    """Simulate a full agent workflow with realistic timings."""
    
    # Use smaller delays for testing (10x faster)
    scale = 0.01  # 1% of real time
    
    # 1. Audio Buffering
    with tracker.track("audio_buffering"):
        time.sleep(0.2 * scale)
    
    # 2. Speech-to-Text
    with tracker.track("speech_to_text"):
        time.sleep(0.3 * scale)
        tracker.record_stt_usage(audio_seconds=3.5, provider="sarvam")
    
    # 3. Triage
    with tracker.track("triage"):
        time.sleep(0.1 * scale)
        tracker.record_llm_usage(input_tokens=100, output_tokens=50, provider="gemini")
    
    # 4. Gather
    with tracker.track("gather"):
        time.sleep(0.1 * scale)
        tracker.record_llm_usage(input_tokens=200, output_tokens=100, provider="gemini")
    
    # 5. Decide
    with tracker.track("decide"):
        time.sleep(0.15 * scale)
        tracker.record_llm_usage(input_tokens=300, output_tokens=150, provider="gemini")
    
    # 6. Policy Check (fast)
    with tracker.track("policy_check"):
        time.sleep(0.01 * scale)
    
    # 7. Approval (sometimes)
    if random.random() > 0.7:
        with tracker.track("approval"):
            time.sleep(0.08 * scale)
    
    # 8. Act
    with tracker.track("act"):
        time.sleep(0.08 * scale)
    
    # 9. Reply
    with tracker.track("reply"):
        time.sleep(0.1 * scale)
        tracker.record_llm_usage(input_tokens=400, output_tokens=200, provider="gemini")
    
    # 10. Text-to-Speech
    with tracker.track("text_to_speech"):
        time.sleep(0.4 * scale)
        tracker.record_tts_usage(characters=200, provider="sarvam")
    
    # 11. Audio Streaming
    with tracker.track("audio_streaming"):
        time.sleep(0.3 * scale)


def test_single_call():
    """Test single call tracking."""
    print("="*80)
    print("TEST 1: Single Call Tracking")
    print("="*80)
    
    tracker = PerformanceTracker(ticket_id="TEST-001")
    simulate_agent_call(tracker, "TEST-001")
    tracker.print_summary()
    
    # Verify targets
    summary = tracker.summary()
    assert summary['latency']['targets']['under_2s'], "Latency over 2s!"
    assert summary['cost']['under_budget'], "Cost over budget!"
    
    print("✅ Single call test passed!\n")


def test_aggregate_benchmarks():
    """Test aggregate statistics."""
    print("="*80)
    print("TEST 2: Aggregate Benchmark Statistics")
    print("="*80)
    
    aggregator = BenchmarkAggregator()
    
    # Simulate 20 calls (reduced from 100)
    print(f"\n🔄 Simulating 20 calls...")
    for i in range(20):
        tracker = PerformanceTracker(ticket_id=f"TEST-{i:03d}")
        simulate_agent_call(tracker, f"TEST-{i:03d}")
        aggregator.add(tracker)
        
        if (i + 1) % 5 == 0:
            print(f"   Completed {i+1}/20 calls...")
    
    # Print aggregate report
    aggregator.print_report()
    
    # Export to JSON
    aggregator.export_json("benchmark_results.json")
    
    print("✅ Aggregate benchmark test passed!\n")


def test_cost_tracking():
    """Test cost tracking across providers."""
    print("="*80)
    print("TEST 3: Cost Tracking")
    print("="*80)
    
    # Gemini (cheap)
    tracker_gemini = PerformanceTracker(ticket_id="GEMINI-TEST")
    tracker_gemini.record_llm_usage(input_tokens=1000, output_tokens=500, provider="gemini")
    tracker_gemini.record_stt_usage(audio_seconds=3.0, provider="sarvam")
    tracker_gemini.record_tts_usage(characters=200, provider="sarvam")
    
    print(f"\n💎 Gemini Stack:")
    print(f"   LLM:  ${tracker_gemini.cost.llm_cost:.6f}")
    print(f"   STT:  ${tracker_gemini.cost.stt_cost:.6f}")
    print(f"   TTS:  ${tracker_gemini.cost.tts_cost:.6f}")
    print(f"   Total: ${tracker_gemini.cost.total():.6f}")
    
    # OpenAI (expensive)
    tracker_openai = PerformanceTracker(ticket_id="OPENAI-TEST")
    tracker_openai.record_llm_usage(input_tokens=1000, output_tokens=500, provider="openai")
    tracker_openai.record_stt_usage(audio_seconds=3.0, provider="deepgram")
    tracker_openai.record_tts_usage(characters=200, provider="elevenlabs")
    
    print(f"\n🤖 OpenAI Stack:")
    print(f"   LLM:  ${tracker_openai.cost.llm_cost:.6f}")
    print(f"   STT:  ${tracker_openai.cost.stt_cost:.6f}")
    print(f"   TTS:  ${tracker_openai.cost.tts_cost:.6f}")
    print(f"   Total: ${tracker_openai.cost.total():.6f}")
    
    savings = tracker_openai.cost.total() - tracker_gemini.cost.total()
    multiplier = tracker_openai.cost.total() / tracker_gemini.cost.total()
    
    print(f"\n💰 Savings with Gemini stack:")
    print(f"   ${savings:.6f} per call ({multiplier:.0f}x cheaper!)")
    
    assert tracker_gemini.cost.total() < 0.001, "Gemini cost too high"
    assert tracker_openai.cost.total() > 0.01, "OpenAI should be expensive"
    
    print("\n✅ Cost tracking test passed!\n")


def test_latency_targets():
    """Test latency target validation."""
    print("="*80)
    print("TEST 4: Latency Target Validation")
    print("="*80)
    
    # Good latency
    tracker_good = PerformanceTracker(ticket_id="GOOD-LATENCY")
    tracker_good.latency.audio_buffering = 200
    tracker_good.latency.speech_to_text = 300
    tracker_good.latency.triage = 100
    tracker_good.latency.gather = 100
    tracker_good.latency.decide = 100
    tracker_good.latency.policy_check = 10
    tracker_good.latency.reply = 100
    tracker_good.latency.text_to_speech = 400
    tracker_good.latency.audio_streaming = 300
    
    total_good = tracker_good.latency.total()
    checks_good = tracker_good.latency.check_targets()
    
    print(f"\n✅ Good Latency: {total_good:.0f}ms")
    print(f"   Under 2s: {checks_good['under_2s']}")
    print(f"   Under 1.5s: {checks_good['under_1_5s']}")
    
    assert checks_good['under_2s'], "Should be under 2s"
    
    # Bad latency
    tracker_bad = PerformanceTracker(ticket_id="BAD-LATENCY")
    tracker_bad.latency.speech_to_text = 800  # Way too slow
    tracker_bad.latency.decide = 1500  # LLM timeout
    tracker_bad.latency.text_to_speech = 1000  # TTS slow
    
    total_bad = tracker_bad.latency.total()
    checks_bad = tracker_bad.latency.check_targets()
    
    print(f"\n❌ Bad Latency: {total_bad:.0f}ms")
    print(f"   Under 2s: {checks_bad['under_2s']}")
    print(f"   STT under 300ms: {checks_bad['stt_under_300ms']}")
    
    assert not checks_bad['under_2s'], "Should fail 2s target"
    
    print("\n✅ Latency target test passed!\n")


if __name__ == "__main__":
    print("\n" + "🎯"*40)
    print("VOIVE AGENT - BENCHMARK SYSTEM TEST SUITE")
    print("🎯"*40 + "\n")
    
    # Run all tests
    test_single_call()
    test_cost_tracking()
    test_latency_targets()
    test_aggregate_benchmarks()
    
    print("\n" + "="*80)
    print("🎉 ALL BENCHMARK TESTS PASSED!")
    print("="*80)
    print("\nNext steps:")
    print("  1. Integrate with eval/runner.py")
    print("  2. Add to agent/graph.py")
    print("  3. Monitor production metrics")
    print("  4. Set up alerting for SLA violations")
    print("\n")
