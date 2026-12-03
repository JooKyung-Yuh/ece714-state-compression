"""Post hoc mechanism: layer-wise forced-prefix margin with a logit lens (HF, bf16).

For each record, the sequence prompt + forced call prefix + value is run once per value
(valid, earlier). At every layer output l the final norm and lm_head are applied to the
positions that predict the value tokens, giving log P_l(value); the lens margin is
m_l = log P_l(valid) - log P_l(earlier). The last layer equals run_margin.py's margin.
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
ap.add_argument("--name", required=True)
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
recs = [json.loads(line) for line in open(a.data)]
model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map="cuda:0").eval()


def seq(rec, value):
    """Token ids of prompt+forced+value and the index where scoring starts (as run_margin.py)."""
    base = render_ids(tok, rec["messages"], rec["tools"])
    forced = FORCED["hermes"] % (rec["expected"]["name"], rec["target_arg"])
    pre = tok.encode(forced, add_special_tokens=False)
    full = tok.encode(forced + value + '"', add_special_tokens=False)
    p = 0
    while p < min(len(pre), len(full)) and pre[p] == full[p]:
        p += 1
    return base + full, len(base) + p


@torch.no_grad()
def lens_logprob(ids, start):
    """log P_l(ids[start:]) for every layer output l (embeddings excluded)."""
    x = torch.tensor([ids], device="cuda:0")
    hs = []                                       # raw output of every decoder block, value positions only
    hooks = [blk.register_forward_hook(lambda _, __, o: hs.append((o[0] if isinstance(o, tuple) else o)[0, start - 1:-1]))
             for blk in model.model.layers]
    model.model(input_ids=x, use_cache=False)
    for hk in hooks:
        hk.remove()
    tgt = x[0, start:, None]
    out = []
    for h in hs:
        lp = torch.log_softmax(model.lm_head(model.model.norm(h)).float(), dim=-1)
        out.append(lp.gather(1, tgt).sum().item())
    return out


os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for r in recs:
        new = lens_logprob(*seq(r, r["new"]))
        old = lens_logprob(*seq(r, r["old"]))
        f.write(json.dumps({"model": a.name, "scenario_id": r["scenario_id"], "family": r["family"],
                            "cond": r["cond"], "d": r["d"], "o": r["o"],
                            "margin_by_layer": [n - o for n, o in zip(new, old)]}) + "\n")
print(json.dumps({"model": a.name, "records": len(recs)}))
