#!/usr/bin/env bash
# =============================================================================
# Callbird AI - Master End-to-End Training & Adaptation Pipeline
# =============================================================================
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo "======================================================================"
echo "          CALLBIRD AI - MODEL TRAINING & FINE-TUNING SUITE            "
echo "======================================================================"
echo "Target Models:"
echo "  1. LLM Brain:   Qwen 2.5 (3B / 7B) & Gemma 2 via LoRA (QLoRA)"
echo "  2. Speech ASR:  Whisper / IndicConformer on Hinglish Telephony Audio"
echo "======================================================================"

# Step 1: Ensure Virtual Environment
if [ -d ".venv" ]; then
    echo "[1/4] Activating virtual environment..."
    source .venv/bin/activate
else
    echo "[!] No .venv detected. Creating .venv..."
    python3 -m venv .venv
    source .venv/bin/activate
fi

# Step 2: Check / Install Training Dependencies
echo "[2/4] Verifying fine-tuning dependencies..."
python -c "import torch, transformers, peft, datasets" 2>/dev/null || {
    echo "Installing requirements-train.txt..."
    pip install -r requirements-train.txt
}

# Step 3: Generate Dataset with Benchmark Isolation
echo "[3/4] Generating training data with zero benchmark leakage..."
python scripts/generate_finetune_dataset.py

# Step 4: Run Telephony STT Benchmark
echo "[4/4] Running baseline speech-to-text benchmark..."
python scripts/benchmark_stt.py --providers mock faster_whisper indic_conformer

echo "======================================================================"
echo "                   READY FOR LOCAL / CLOUD TRAINING                   "
echo "======================================================================"
echo "To start fine-tuning the LLM brain on Qwen 2.5 (3B):"
echo "  python scripts/train_agent_lora.py --model Qwen/Qwen2.5-3B-Instruct"
echo ""
echo "To adapt Whisper on Hinglish telephone audio:"
echo "  python scripts/train_whisper_hinglish.py --model openai/whisper-tiny"
echo "======================================================================"
