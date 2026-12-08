"""E3: single-block removal sensitivity map on the forced-prefix margin (HF, bf16).

For each configuration (full model, or the model with one block skipped) and every
record: margin = log P(valid) - log P(earlier) at the target argument, computed as
in scripts/run_margin.py. Blocks are skipped by dropping them from the ModuleList
(no cache is used, so attention layer indices do not matter).
"""
import argparse
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from sc.formats import FORCED  # noqa: E402
from sc.generator import render_ids  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--configs", required=True)   # e.g. "none,0,1,2" or "18+20+31+32"
ap.add_argument("--out", required=True)
ap.add_argument("--call-format", default="hermes", choices=sorted(FORCED))
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.model)
recs = [json.loads(line) for line in open(a.data)]
model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="cuda:0").eval()
all_layers = model.model.layers
n_full = len(all_layers)


def seq(rec, value):
    """Token ids and scored range, same construction as run_margin.py."""
    base = render_ids(tok, rec["messages"], rec["tools"])
    forced = FORCED[a.call_format] % (rec["expected"]["name"], rec["target_arg"])
    pre = tok.encode(forced, add_special_tokens=False)
    full = tok.encode(forced + value + '"', add_special_tokens=False)
    p = 0
    while p < min(len(pre), len(full)) and pre[p] == full[p]:
        p += 1
    return base + full, len(base) + p


@torch.no_grad()
def logprob(ids, start):
    """Sum of log P(ids[t] | ids[:t]) for t >= start."""
    x = torch.tensor([ids], device="cuda:0")
    h = model.model(input_ids=x, use_cache=False).last_hidden_state[0, start - 1:-1]   # positions predicting t
    logits = model.lm_head(h).float() / getattr(model.config, "logits_scaling", 1.0)   # Granite divides logits
    lp = torch.log_softmax(logits, dim=-1)
    tgt = x[0, start:]
    return lp.gather(1, tgt[:, None]).sum().item()


items = [(r, seq(r, r["new"]), seq(r, r["old"])) for r in recs]
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for cfg in a.configs.split(","):
        drop = set() if cfg == "none" else {int(i) for i in cfg.split("+")}
        model.model.layers = torch.nn.ModuleList([m for i, m in enumerate(all_layers) if i not in drop])
        model.config.num_hidden_layers = n_full - len(drop)
        for r, (ni, ns), (oi, os_) in items:
            m = logprob(ni, ns) - logprob(oi, os_)
            f.write(json.dumps({"config": cfg, "scenario_id": r["scenario_id"], "cond": r["cond"],
                                "d": r["d"], "o": r["o"], "margin": m}) + "\n")
        f.flush()
        print("done", cfg, flush=True)
