"""Post hoc mechanism: knock out the attention or the MLP of chosen blocks (HF, bf16).

Config syntax: "none", or "+"-joined items like "20a" (attention output of block 20 set to zero)
and "18m" (MLP output of block 18 set to zero); "20" drops the whole block as in layer_sweep.py.
Margin as in run_margin.py (forced call prefix, log P(valid) - log P(earlier)).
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
ap.add_argument("--configs", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.model)
recs = [json.loads(line) for line in open(a.data)]
model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="cuda:0").eval()
layers = model.model.layers
all_layers = list(layers)


def seq(rec, value):
    base = render_ids(tok, rec["messages"], rec["tools"])
    forced = FORCED["hermes"] % (rec["expected"]["name"], rec["target_arg"])
    pre = tok.encode(forced, add_special_tokens=False)
    full = tok.encode(forced + value + '"', add_special_tokens=False)
    p = 0
    while p < min(len(pre), len(full)) and pre[p] == full[p]:
        p += 1
    return base + full, len(base) + p


def zero_attn(_, __, out):
    return (torch.zeros_like(out[0]),) + tuple(out[1:])   # attention returns (output, weights)


def zero_mlp(_, __, out):
    return torch.zeros_like(out)


@torch.no_grad()
def logprob(ids, start):
    x = torch.tensor([ids], device="cuda:0")
    h = model.model(input_ids=x, use_cache=False).last_hidden_state[0, start - 1:-1]
    lp = torch.log_softmax(model.lm_head(h).float(), dim=-1)
    return lp.gather(1, x[0, start:, None]).sum().item()


items = [(r, seq(r, r["new"]), seq(r, r["old"])) for r in recs]
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for cfg in a.configs.split(","):
        parts = [] if cfg == "none" else cfg.split("+")
        drop = {int(p) for p in parts if p.isdigit()}
        hooks = []
        for p in parts:
            if p.endswith("a"):
                hooks.append(all_layers[int(p[:-1])].self_attn.register_forward_hook(zero_attn))
            elif p.endswith("m"):
                hooks.append(all_layers[int(p[:-1])].mlp.register_forward_hook(zero_mlp))
        model.model.layers = torch.nn.ModuleList([l for i, l in enumerate(all_layers) if i not in drop])
        for r, (ni, ns), (oi, os_) in items:
            m = logprob(ni, ns) - logprob(oi, os_)
            f.write(json.dumps({"config": cfg, "scenario_id": r["scenario_id"], "cond": r["cond"],
                                "d": r["d"], "o": r["o"], "margin": m}) + "\n")
        f.flush()
        for h in hooks:
            h.remove()
        model.model.layers = layers
print("done")
