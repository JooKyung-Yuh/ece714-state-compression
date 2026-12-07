"""Post hoc width-compression control: one-shot Wanda unstructured pruning.

Score |W_ij| * ||X_j||_2 per weight, remove the lowest `sparsity` fraction within each
output row of every linear layer in the decoder blocks. Input norms come from one pass
of the dense model over calibration text (not the sequential variant of the paper).
Weights stay dense with zeros, so memory and speed are unchanged; this is a damage
control, not a cost result.
"""
import argparse
import glob
import json
import os
import shutil

import pyarrow.parquet as pq
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--calib", required=True)            # dir with UltraChat parquet files
ap.add_argument("--out", required=True)
ap.add_argument("--sparsity", type=float, default=0.5)
ap.add_argument("--n", type=int, default=128)
ap.add_argument("--max-len", type=int, default=2048)
ap.add_argument("--layers", default="")              # ablation: "a-b" prunes only blocks a..b (inclusive)
ap.add_argument("--modules", default="all", choices=["all", "attn", "mlp"])   # ablation: one sublayer type
ap.add_argument("--offset", type=int, default=0)          # control: first calibration row to use
ap.add_argument("--criterion", default="wanda", choices=["wanda", "magnitude"])   # control: |W| only
ap.add_argument("--calib-jsonl", default="")              # control: task dialogues (messages+tools) instead of UltraChat
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.src)
model = AutoModelForCausalLM.from_pretrained(a.src, dtype=torch.bfloat16, device_map="cuda:0").eval()
if a.calib_jsonl:
    rows = [r for r in map(json.loads, open(a.calib_jsonl)) if r.get("cond", "d1o1") == "d1o1"]   # one view per scenario
    rows = rows[a.offset:a.offset + a.n]
else:
    rows = pq.read_table(sorted(glob.glob(os.path.join(a.calib, "**", "test_sft*.parquet"), recursive=True))[0]).slice(a.offset, a.n).to_pylist()
seqs = [tok.apply_chat_template(r["messages"], tools=r.get("tools"), tokenize=True, enable_thinking=False)[:a.max_len]
        for r in rows]

lo, hi = map(int, a.layers.split("-")) if a.layers else (0, len(model.model.layers) - 1)
part = {"all": "", "attn": "self_attn.", "mlp": "mlp."}[a.modules]
linears = {n: m for n, m in model.model.layers.named_modules()
           if isinstance(m, torch.nn.Linear) and lo <= int(n.split(".")[0]) <= hi and part in n}
sq = {n: torch.zeros(m.in_features, device="cuda:0") for n, m in linears.items()}


def hook(name):
    def fn(_, inp, __):
        x = inp[0].reshape(-1, inp[0].shape[-1]).float()
        sq[name] += (x * x).sum(0)                    # running sum of squared inputs per column
    return fn


handles = [m.register_forward_hook(hook(n)) for n, m in linears.items()]
with torch.no_grad():
    for s in seqs:
        model(input_ids=torch.tensor([s], device="cuda:0"), use_cache=False)
for h in handles:
    h.remove()

with torch.no_grad():
    for n, m in linears.items():
        score = m.weight.abs().float()
        if a.criterion == "wanda":
            score = score * sq[n].sqrt()[None, :]
        k = int(m.weight.shape[1] * a.sparsity)
        idx = torch.topk(score, k, dim=1, largest=False).indices    # lowest scores per output row
        m.weight.scatter_(1, idx, 0)

model.save_pretrained(a.out)
for f in os.listdir(a.src):
    if f.startswith("tokenizer") or f in ("vocab.json", "merges.txt", "generation_config.json"):
        shutil.copy(os.path.join(a.src, f), a.out)
json.dump({"src": a.src, "method": "wanda_oneshot", "sparsity": a.sparsity, "n_calib": len(seqs),
           "max_len": a.max_len, "layers": [lo, hi], "modules": a.modules, "n_linear": len(linears)}, open(os.path.join(a.out, "pruning_info.json"), "w"), indent=1)
print("saved", a.out)
