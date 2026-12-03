"""Post hoc: heal a pruned model with LoRA self-distillation from the full model.

General chat text only (UltraChat test_sft, first N conversations), no task data.
Loss = KL(teacher || student) over every token; LoRA on all linear layers, then merged.
"""
import argparse
import glob
import json
import math
import os
import shutil

import pyarrow.parquet as pq
import torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--student", required=True)
ap.add_argument("--teacher", required=True)
ap.add_argument("--data", required=True)             # dir with UltraChat parquet files
ap.add_argument("--out", required=True)
ap.add_argument("--n", type=int, default=2000)       # conversations
ap.add_argument("--max-len", type=int, default=1024)
ap.add_argument("--accum", type=int, default=8)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--rank", type=int, default=16)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.teacher)
rows = pq.read_table(sorted(glob.glob(os.path.join(a.data, "test_sft*.parquet")))[0]).slice(0, a.n).to_pylist()
seqs = [tok.apply_chat_template(r["messages"], tokenize=True, enable_thinking=False)[:a.max_len] for r in rows]

teacher = AutoModelForCausalLM.from_pretrained(a.teacher, dtype=torch.bfloat16, device_map="cuda:0").eval()
student = AutoModelForCausalLM.from_pretrained(a.student, dtype=torch.bfloat16, device_map="cuda:0")
student.gradient_checkpointing_enable()
student.enable_input_require_grads()
student = get_peft_model(student, LoraConfig(
    r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.0, task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([p for p in student.parameters() if p.requires_grad], lr=a.lr)
steps = math.ceil(len(seqs) / a.accum)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 10) * max(0.0, 1 - s / steps))

log = []
for i, ids in enumerate(seqs):
    x = torch.tensor([ids], device="cuda:0")
    with torch.no_grad():
        t_logp = F.log_softmax(teacher(input_ids=x).logits.float(), dim=-1)
    s_logp = F.log_softmax(student(input_ids=x).logits.float(), dim=-1)
    loss = F.kl_div(s_logp, t_logp, log_target=True, reduction="none").sum(-1).mean()   # KL(t || s) per token
    (loss / a.accum).backward()
    log.append(loss.item())
    if (i + 1) % a.accum == 0 or i + 1 == len(seqs):
        opt.step()
        sched.step()
        opt.zero_grad()
    if (i + 1) % 100 == 0:
        print(f"seq {i + 1}/{len(seqs)} kl {sum(log[-100:]) / 100:.4f}", flush=True)

merged = student.merge_and_unload()
merged.save_pretrained(a.out)
for f in os.listdir(a.student):                      # tokenizer files and pruning info
    if f.startswith("tokenizer") or f in ("vocab.json", "merges.txt", "pruning_info.json", "generation_config.json"):
        shutil.copy(os.path.join(a.student, f), a.out)
json.dump({"student": a.student, "teacher": a.teacher, "n": a.n, "max_len": a.max_len, "lr": a.lr,
           "rank": a.rank, "accum": a.accum, "kl_first100": sum(log[:100]) / 100,
           "kl_last100": sum(log[-100:]) / 100}, open(os.path.join(a.out, "healing_info.json"), "w"), indent=1)
print("saved", a.out)
