"""Post hoc quantization control: bitsandbytes NF4 (4-bit, double quant, bf16 compute), saved pre-quantized
so vLLM loads it with the same evaluation scripts as the other checkpoints."""
import argparse
import os
import shutil

import torch
from transformers import AutoModelForCausalLM, BitsAndBytesConfig

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

cfg = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                         bnb_4bit_compute_dtype=torch.bfloat16)
model = AutoModelForCausalLM.from_pretrained(a.src, quantization_config=cfg, device_map="cuda:0")
model.save_pretrained(a.out)
for f in os.listdir(a.src):
    if f.startswith("tokenizer") or f in ("vocab.json", "merges.txt", "generation_config.json"):
        shutil.copy(os.path.join(a.src, f), a.out)
print("saved", a.out)
