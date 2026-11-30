# Callbird AI: Fine-Tuning & Model Training Playbook

This document defines the exact architecture, models, datasets, and step-by-step procedures for fine-tuning models on previous calls, transcripts, and audio data.

---

## 1. Core Architectural Principle: Why Code Handles Policy

In Callbird, **policy is strictly outside the prompt**. The LLM only proposes actions; deterministic Python code (`core/policy_engine.py`) approves or denies them.

* **A better-trained model NEVER makes the system safer**: Safety is enforced deterministically by code and signed audit hashes.
* **Where fine-tuning delivers high ROI**:
  1. **Speech-to-Text (Hearing)**: Transcribing telephone-quality 8 kHz audio with Hinglish code-switching, Devanagari numerals, and regional accents.
  2. **Triage & Injection Classifier (Mouth & Ears)**: A compact 1B–4B parameter model that quickly routes calls and intercepts prompt injection attacks before they touch heavy tools.
  3. **Intent & Structured Action Extraction**: Ensuring the model outputs syntactically valid `ProposedAction` JSON every single time without drifting.
  4. **Text-to-Speech (Speaking)**: Cloning agent voices using open-source models (F5-TTS, Kokoro) without vendor lock-in.

---

## 2. Model Selection Matrix

| Layer | Recommended Open Models | License | Why Selected |
|---|---|---|---|
| **STT (ASR)** | **SYSTRAN/faster-whisper** (`whisper-large-v3-turbo`) | MIT | Covers 99 languages. High accuracy on telephone audio when conditioned on domain vocabulary. |
| **STT (Indic)** | **AI4Bharat/IndicConformer** | MIT | Native acoustic models tuned for 22 Indian languages and conversational Hinglish. |
| **STT (Telephony)** | **NVIDIA Parakeet (NeMo)** | Apache 2.0 | High-throughput CTC/RNNT architecture for streaming telephone audio. |
| **TTS (Open Voice)** | **hexgrad/Kokoro-82M** | Apache 2.0 | Ultra-lightweight (82M), supports Hindi & English without cloud APIs. |
| **TTS (Cloning)** | **SWivid/F5-TTS** | MIT | High-fidelity zero-shot voice cloning from a 10–15s clean audio sample. |
| **LLM (Triage 1–4B)** | **Qwen/Qwen2.5-3B-Instruct** or **google/gemma-2-2b-it** | Apache 2.0 | Sub-100ms latency for injection screening and language detection. |
| **LLM (Action 7–9B)** | **Qwen/Qwen2.5-7B-Instruct** or **mistralai/Mistral-7B-Instruct-v0.3** | Apache 2.0 | Flawless JSON output and zero hallucination of schema arguments. |

---

## 3. Strict Rules for Training & Data Hygiene

> [!CAUTION]
> **Zero Benchmark Contamination (Strictly Enforced)**
> The 37 frozen evaluation benchmark scenarios (`eval/scenarios/*.yaml`) MUST NEVER be included in any training or fine-tuning dataset. If a fine-tuned model sees the benchmark, evaluation numbers become invalid.

1. **Automatic Benchmark Screening**: `scripts/generate_finetune_dataset.py` computes SHA-256 fingerprints of all 37 frozen benchmark scenarios and automatically filters them out before writing `train.jsonl`.
2. **PII Sanitization**: All credit cards (Luhn-verified), VIN numbers, emails, and phone numbers are scrubbed using `TokenVault` and regex patterns before serialization.
3. **Continuous Regression Testing**: After every fine-tune, run:
   ```bash
   python run_eval.py
   pytest tests/ -v
   ```
   A regression will manifest as a sub-optimal proposal, never as a policy breach.

---

## 4. Fine-Tuning Step-by-Step

### A. Fine-Tuning the LLM Brain (Unsloth / Axolotl / TRL)

1. **Generate the Cleaned Dataset**:
   ```bash
   source .venv/bin/activate
   python scripts/generate_finetune_dataset.py
   ```
   * Outputs: `knowledge/training_data/train.jsonl` (90%) and `val.jsonl` (10%).

2. **Run QLoRA on Qwen 2.5 (3B or 7B) using Unsloth**:
   ```python
   from unsloth import FastLanguageModel
   import torch

   model, tokenizer = FastLanguageModel.from_pretrained(
       model_name="Qwen/Qwen2.5-7B-Instruct",
       max_seq_length=2048,
       load_in_4bit=True,
   )

   model = FastLanguageModel.get_peft_model(
       model,
       r=16,
       target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
       lora_alpha=16,
       lora_dropout=0,
       bias="none",
   )
   ```

3. **Serve with vLLM**:
   ```bash
   vllm serve Qwen/Qwen2.5-7B-Instruct --enable-lora --lora-modules callbird_brain=./lora_weights
   ```

---

### B. Fine-Tuning Speech-to-Text (Whisper on Hinglish Telephony)

1. **Benchmark Baseline Performance**:
   ```bash
   source .venv/bin/activate
   python scripts/benchmark_stt.py --providers faster_whisper indic_conformer
   ```

2. **Fine-Tuning Whisper with LoRA on Telephony 8 kHz Data**:
   - Resample call audio to 8 kHz / 16 kHz WAV.
   - Condition the initial prompt with domain vocabulary:
     `"Callbird Auto Support: appointment, reschedule, refund, warranty, VIN, Devanagari ०१२३४५६७८९, Hinglish"`
   - Use PEFT LoRA on Whisper encoder/decoder projection layers for 3 epochs with learning rate `1e-4`.

---

### C. Open-Source Text-to-Speech (Kokoro & F5-TTS)

To switch from ElevenLabs to local open-source voice synthesis:
```bash
# In .env:
VOICE_TTS_PROVIDER=kokoro  # or f5_tts
```
* **Kokoro**: Run locally on CPU/Metal with sub-150ms synthesis latency.
* **F5-TTS**: Pass a 10–15s reference WAV file (`F5_REF_AUDIO=path/to/voice_sample.wav`) for zero-shot speaker cloning.
