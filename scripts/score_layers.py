"""One pass over a calibration set: block-influence scores and the LoRP similarity matrix.

BI (proposal App. A.1): B_l = mean_t [1 - h_l.h_{l+1} / (max(|h_l|,eps) max(|h_{l+1}|,eps))],
h_l = input of block l, h_{l+1} = its output, all non-pad positions, fp32, eps=1e-8.
LoRP S (pinned to daniel-eai/LoRP 234b525, lib/layer_select.py eqs. 3-4): per input,
S_ij = mean_t cos(x_i, x_j) over block *inputs*, x/(|x|+1e-8); then averaged over inputs.
"""
import argparse
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from sc.generator import render_ids  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--data", required=True)          # calibration JSONL
ap.add_argument("--cond", required=True)          # which variant forms the set, e.g. d0o0 or d1o1
ap.add_argument("--n", type=int, default=128)     # number of inputs
ap.add_argument("--seed", type=int, default=0)    # selection seed for the inputs
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.model)
recs = [json.loads(line) for line in open(a.data) if json.loads(line)["cond"] == a.cond]
g = torch.Generator().manual_seed(a.seed)
order = torch.randperm(len(recs), generator=g).tolist()[:a.n]      # seeded subset
recs = [recs[i] for i in sorted(order)]
model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16, device_map="cuda:0")
model.eval()
layers = model.model.layers
L = len(layers)
ins, outs = [None] * L, [None] * L


def mk_hook(i):
    def hook(mod, args, kwargs, output):
        h_in = args[0] if args else kwargs["hidden_states"]              # block input
        h_out = output[0] if isinstance(output, tuple) else output       # block output
        ins[i], outs[i] = h_in.detach(), h_out.detach()
    return hook


handles = [layer.register_forward_hook(mk_hook(i), with_kwargs=True) for i, layer in enumerate(layers)]
eps = 1e-8
bi_sum = torch.zeros(L, dtype=torch.float64, device="cuda:0")
S_sum = torch.zeros(L, L, dtype=torch.float32, device="cuda:0")
n_tok = 0
with torch.no_grad():
    for r in recs:
        ids = torch.tensor([render_ids(tok, r["messages"], r["tools"])], device="cuda:0")
        model.model(input_ids=ids)                                   # hidden states only, no LM head
        for i in range(L):
            x, y = ins[i][0].float(), outs[i][0].float()             # [T, H] fp32
            cos = (x * y).sum(-1) / (x.norm(dim=-1).clamp_min(eps) * y.norm(dim=-1).clamp_min(eps))
            bi_sum[i] += (1 - cos).double().sum()
        F = torch.stack([ins[i][0].float() / (ins[i][0].float().norm(dim=-1, keepdim=True) + 1e-8)
                         for i in range(L)])                         # [L, T, H]
        S_sum += torch.einsum("itd,jtd->ij", F, F) / F.shape[1]
        n_tok += ids.shape[1]
for h in handles:
    h.remove()

res = {"model": a.model, "data": a.data, "cond": a.cond, "n_inputs": len(recs), "n_tokens": n_tok,
       "seed": a.seed, "scenario_ids": [r["scenario_id"] for r in recs],
       "bi": (bi_sum / n_tok).tolist(), "lorp_S": (S_sum / len(recs)).tolist()}
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)
print("BI:", [round(b, 4) for b in res["bi"]])
print("tokens:", n_tok)
