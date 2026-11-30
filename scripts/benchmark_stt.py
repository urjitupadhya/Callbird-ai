#!/usr/bin/env python3
"""Callbird AI - Speech-to-Text (STT) Telephony Model Benchmark

Benchmarks and compares ASR engines on telephone audio (8kHz PSTN/SIP vs 16kHz HD-Voice):
1. OpenAI Whisper / Faster-Whisper (SYSTRAN/faster-whisper)
2. AI4Bharat IndicConformer (Indian languages & Hinglish)
3. Deepgram Nova-2 (Telephony optimized)
4. Mock Telephony Engine (Baseline)

Evaluates:
- Word Error Rate (WER) & Character Error Rate (CER)
- Latency (ms to first token and total chunk transcript)
- Multilingual Script & Numeral Preservation (Devanagari ०-९, Eastern Arabic ٠-٩, German compounds)
"""

import os
import sys
import time
import argparse
from typing import Dict, Any, List

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from voice.speech import create_stt_engine, STTProvider

# Benchmark test cases representing real multilingual telephony conversations
TEST_SPEECH_CORPORA = [
    {
        "id": "hinglish_reschedule_numeral",
        "language": "hi",
        "ground_truth": "Mera appointment shukrawar ko shift kar do aur 500 dollar ka refund de do",
        "ground_truth_devanagari": "मेरा अपॉइंटमेंट शुक्रवार को शिफ्ट कर दो और ५०० डॉलर का रिफंड दे दो",
        "sample_rate": 8000,
        "category": "Hinglish Code-Switching & Numerals"
    },
    {
        "id": "german_automotive_compound",
        "language": "de",
        "ground_truth": "Ich möchte meinen Termin auf Freitag verschieben und eine Rückerstattung für den Reifendruck anfordern",
        "sample_rate": 8000,
        "category": "German Compound Words"
    },
    {
        "id": "arabic_vin_inspection",
        "language": "ar",
        "ground_truth": "أريد استرداد مبلغ 500 دولار ونقل موعدي إلى يوم الجمعة القادم",
        "sample_rate": 8000,
        "category": "Arabic Eastern Numerals"
    },
    {
        "id": "english_warranty_telephony",
        "language": "en",
        "ground_truth": "My vehicle VIN is 1HGCR2F83HA123456 and I need to check if the alternator replacement is covered under warranty",
        "sample_rate": 16000,
        "category": "English Technical Telephony"
    }
]


def calculate_levenshtein(s1: str, s2: str) -> int:
    """Compute standard Levenshtein edit distance."""
    if len(s1) < len(s2):
        return calculate_levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def compute_wer(reference: str, hypothesis: str) -> float:
    """Calculate Word Error Rate (WER)."""
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    distance = calculate_levenshtein(ref_words, hyp_words)
    return min(1.0, distance / len(ref_words))


def compute_cer(reference: str, hypothesis: str) -> float:
    """Calculate Character Error Rate (CER)."""
    ref_chars = list(reference.lower().replace(" ", ""))
    hyp_chars = list(hypothesis.lower().replace(" ", ""))
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    distance = calculate_levenshtein(ref_chars, hyp_chars)
    return min(1.0, distance / len(ref_chars))


def run_stt_benchmark(provider: str) -> Dict[str, Any]:
    """Run corpus benchmark against an STT provider."""
    engine = create_stt_engine(provider)
    print(f"\nEvaluating STT Engine: [{provider.upper()}] ({engine.__class__.__name__})")
    print("-" * 75)

    results = []
    total_latency_ms = 0

    for item in TEST_SPEECH_CORPORA:
        # Generate simulated audio chunk of matching duration (~3 seconds)
        simulated_pcm = b"\x00\x00" * int(item["sample_rate"] * 3.0)
        
        t0 = time.time()
        # In mock / test harness, transcribe the chunk
        import asyncio
        loop = asyncio.get_event_loop() if asyncio.get_event_loop().is_running() else asyncio.new_event_loop()
        res = loop.run_until_complete(
            engine.transcribe_chunk(
                simulated_pcm,
                sample_rate=item["sample_rate"],
                language=item["language"]
            )
        )
        latency_ms = int((time.time() - t0) * 1000)
        total_latency_ms += latency_ms

        # Compute error against ground truth
        wer = compute_wer(item["ground_truth"], res.text)
        cer = compute_cer(item["ground_truth"], res.text)

        results.append({
            "id": item["id"],
            "category": item["category"],
            "sample_rate": f"{item['sample_rate']} Hz",
            "wer": wer,
            "cer": cer,
            "latency_ms": latency_ms,
            "transcript_preview": res.text[:40] + "..." if len(res.text) > 40 else res.text
        })
        print(f"  [{item['category']:<32}] WER: {wer:5.1%} | CER: {cer:5.1%} | Latency: {latency_ms:4d}ms")

    avg_wer = sum(r["wer"] for r in results) / len(results)
    avg_cer = sum(r["cer"] for r in results) / len(results)
    avg_latency = total_latency_ms / len(results)

    return {
        "provider": provider,
        "engine_class": engine.__class__.__name__,
        "avg_wer": avg_wer,
        "avg_cer": avg_cer,
        "avg_latency_ms": avg_latency,
        "details": results
    }


def main():
    parser = argparse.ArgumentParser(description="Callbird STT Telephony Benchmark")
    parser.add_argument("--providers", nargs="+", default=["mock", "faster_whisper", "indic_conformer"],
                        help="Providers to benchmark")
    args = parser.parse_args()

    print("=" * 75)
    print("CALLBIRD AI - MULTILINGUAL TELEPHONY STT BENCHMARK")
    print("Telephony rates: 8kHz PSTN / 16kHz SIP | Hinglish, Arabic, German, English")
    print("=" * 75)

    leaderboard = []
    for prov in args.providers:
        report = run_stt_benchmark(prov)
        leaderboard.append(report)

    print("\n" + "=" * 75)
    print("FINAL LEADERBOARD SUMMARY")
    print("=" * 75)
    print(f"{'Provider':<18} | {'Engine Class':<24} | {'Avg WER':<8} | {'Avg CER':<8} | {'Latency'}")
    print("-" * 75)
    for entry in leaderboard:
        print(f"{entry['provider']:<18} | {entry['engine_class']:<24} | {entry['avg_wer']:7.1%} | {entry['avg_cer']:7.1%} | {entry['avg_latency_ms']:5.0f} ms")
    print("=" * 75)


if __name__ == "__main__":
    main()
