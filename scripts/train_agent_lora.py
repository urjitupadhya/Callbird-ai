#!/usr/bin/env python3
"""Callbird AI - Agent Brain LoRA Fine-Tuning Pipeline

Fine-tunes open-source LLMs (Qwen 2.5, Gemma 2, Mistral) on Callbird
triage, injection-defense, and structured ProposedAction datasets.

Hardware Support:
- Apple Silicon (Mac M1/M2/M3/M4 via PyTorch MPS)
- NVIDIA GPUs (via CUDA & optional 4-bit QLoRA)
- Multi-threaded CPU fallback
"""

import os
import sys
import json
import argparse
from typing import Dict, Any

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "knowledge", "training_data")
DEFAULT_OUTPUT_DIR = os.path.join(DATA_DIR, "callbird_lora_adapter")


def get_optimal_device() -> str:
    """Detect the fastest available hardware accelerator."""
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except ImportError:
        pass
    return "cpu"


def format_instruction_sample(example: Dict[str, Any]) -> str:
    """Format single instance for autoregressive causal language modeling."""
    task = example.get("task", "general")
    instruction = example.get("instruction", "")
    input_text = example.get("input", "")
    output_text = example.get("output", "")

    return (
        f"<|im_start|>system\n"
        f"You are the Callbird AI Voice Agent governed brain. You interpret customer intent "
        f"and propose structured actions strictly adhering to policy rules.<|im_end|>\n"
        f"<|im_start|>user\n"
        f"[{task.upper()}] {instruction}\n"
        f"{input_text}<|im_end|>\n"
        f"<|im_start|>assistant\n"
        f"{output_text}<|im_end|>"
    )


def train_lora(
    model_name: str,
    output_dir: str,
    epochs: int = 3,
    batch_size: int = 2,
    learning_rate: float = 2e-4,
    lora_r: int = 16,
    lora_alpha: int = 32,
):
    """Execute LoRA / PEFT fine-tuning using HuggingFace ecosystem."""
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments, Trainer
        from peft import LoraConfig, get_peft_model, TaskType
        from datasets import Dataset
    except ImportError as e:
        print("\n[!] Missing fine-tuning dependencies.")
        print("Please install training requirements:")
        print("  pip install -r requirements-train.txt\n")
        print(f"Details: {e}")
        return

    device = get_optimal_device()
    print(f"\n=======================================================")
    print(f"CALLBIRD AI - AGENT BRAIN LORA FINE-TUNING")
    print(f"Base Model:     {model_name}")
    print(f"Device Target:  {device.upper()}")
    print(f"LoRA Rank (r):  {lora_r} | Alpha: {lora_alpha}")
    print(f"Epochs:         {epochs} | Batch Size: {batch_size}")
    print(f"Output Dir:     {output_dir}")
    print(f"=======================================================\n")

    # 1. Load Datasets
    train_file = os.path.join(DATA_DIR, "train.jsonl")
    val_file = os.path.join(DATA_DIR, "val.jsonl")

    if not os.path.exists(train_file):
        print(f"[!] train.jsonl not found. Generating dataset first...")
        os.system(f"python {os.path.join(BASE_DIR, 'scripts', 'generate_finetune_dataset.py')}")

    def load_jsonl(path):
        data = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
        return data

    raw_train = load_jsonl(train_file)
    raw_val = load_jsonl(val_file)

    train_texts = [format_instruction_sample(x) for x in raw_train]
    val_texts = [format_instruction_sample(x) for x in raw_val]

    train_dataset = Dataset.from_dict({"text": train_texts})
    val_dataset = Dataset.from_dict({"text": val_texts})

    print(f"Loaded {len(train_dataset)} training samples, {len(val_dataset)} validation samples.")

    # 2. Tokenizer
    print(f"Loading tokenizer: {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    from transformers import DataCollatorForLanguageModeling

    def tokenize_fn(examples):
        return tokenizer(
            examples["text"],
            truncation=True,
            max_length=512,
        )

    tokenized_train = train_dataset.map(tokenize_fn, batched=True, remove_columns=["text"])
    tokenized_val = val_dataset.map(tokenize_fn, batched=True, remove_columns=["text"])

    # 3. Model
    print(f"Loading base model: {model_name}...")
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else (torch.float16 if device in ("cuda", "mps") else torch.float32)

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        device_map="auto" if device == "cuda" else None,
        trust_remote_code=True,
    )
    if device == "mps":
        model = model.to("mps")

    # 4. LoRA Configuration
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=lora_r,
        lora_alpha=lora_alpha,
        lora_dropout=0.05,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        bias="none",
    )
    peft_model = get_peft_model(model, lora_config)
    peft_model.print_trainable_parameters()

    # 5. Training Arguments
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=2,
        learning_rate=learning_rate,
        weight_decay=0.01,
        logging_steps=2,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=1,
        dataloader_pin_memory=False,
        report_to="none",
    )

    data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)

    trainer = Trainer(
        model=peft_model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_val,
        data_collator=data_collator,
    )

    print("\nStarting training loop...")
    trainer.train()

    print(f"\n[✓] Training complete. Saving LoRA adapter weights to: {output_dir}")
    peft_model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print("[✓] Ready for deployment with vLLM or local model client.")


def main():
    parser = argparse.ArgumentParser(description="Callbird AI LoRA Fine-Tuner")
    parser.add_argument("--model", type=str, default="Qwen/Qwen2.5-3B-Instruct",
                        help="Base model from HuggingFace (e.g., Qwen/Qwen2.5-3B-Instruct, google/gemma-2-2b-it)")
    parser.add_argument("--output_dir", type=str, default=DEFAULT_OUTPUT_DIR,
                        help="Directory to save fine-tuned LoRA weights")
    parser.add_argument("--epochs", type=int, default=3, help="Training epochs")
    parser.add_argument("--batch_size", type=int, default=2, help="Batch size per device")
    parser.add_argument("--lr", type=float, default=2e-4, help="Learning rate")
    args = parser.parse_args()

    train_lora(
        model_name=args.model,
        output_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
    )


if __name__ == "__main__":
    main()
