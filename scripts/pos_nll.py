"""Audit (2026-12-08): WikiText NLL by token position within 4,096-token chunks.
Asks whether a compressed model's general loss grows with distance into the context
(a plain long-range explanation of the far-value damage). Bins of 1,024 positions."""
import argparse
import json
import os

import pyarrow.parquet as pq
import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ap = argparse.ArgumentParser()
ap.add_argument("--models", required=True)          # comma list name=path
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--wiki", required=True)
ap.add_argument("--n", type=int, default=40)        # chunks
ap.add_argument("--len", type=int, default=4096)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
ids = tok("".join(r["text"] for r in pq.read_table(a.wiki).to_pylist()), add_special_tokens=False)["input_ids"]
chunks = [ids[i:i + a.len] for i in range(0, len(ids) - a.len, a.len)][:a.n]
res = {}
for spec in a.models.split(","):
    name, path = spec.split("=")
    m = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map="cuda:0").eval()
    per = []                                         # per chunk: mean NLL in each 1,024-position bin
    with torch.no_grad():
        for c in chunks:
            x = torch.tensor([c], device="cuda:0")
            nll = -F.log_softmax(m(input_ids=x).logits[0, :-1].float(), -1).gather(1, x[0, 1:, None])[:, 0]
            per.append([nll[i:i + 1024].mean().item() for i in range(0, len(nll), 1024)])
    res[name] = per
    print(name, [round(sum(p[b] for p in per) / len(per), 3) for b in range(len(per[0]))], flush=True)
    del m
    torch.cuda.empty_cache()
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"))
