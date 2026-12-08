"""Continuous margin: force the call up to the target value, then compare values.

prompt + '<tool_call>\\n{"name": "<action>", "arguments": {"<arg>": "' + value + '"'
margin = log P(valid value) - log P(earlier value), summed over the value tokens
(+ closing quote) after the longest common token prefix with the forced text.
Positive = model prefers the valid value. Defined for every condition: the
earlier value is the invalidated target value (o=1) or the unrelated one (o=0).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402
from vllm import LLM, SamplingParams  # noqa: E402
from vllm.inputs import TokensPrompt  # noqa: E402

from sc.formats import FORCED  # noqa: E402
from sc.generator import render_ids  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--dtype", default="bfloat16")
ap.add_argument("--gpu-mem", type=float, default=0.6)          # 14B needs ~0.85 on 48 GB
ap.add_argument("--no-quote", action="store_true")      # score the value tokens only (audit 2026-12-08)
ap.add_argument("--call-format", default="hermes", choices=["hermes", "hermes_first", "llama", "granite"])
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
recs = [json.loads(line) for line in open(a.data)]


def scored(rec, value):
    """Token ids of prompt+forced+value and the index where scoring starts."""
    base = render_ids(tok, rec["messages"], rec["tools"])
    forced = FORCED[a.call_format] % (rec["expected"]["name"], rec["target_arg"])
    pre = tok.encode(forced, add_special_tokens=False)
    # The bare closing quote is not what the model emits (it merges into '"}}\n'), so it costs ~25-32 nats
    # on both values; --no-quote drops it.
    full = tok.encode(forced + value + ("" if a.no_quote else '"'), add_special_tokens=False)
    p = 0
    while p < min(len(pre), len(full)) and pre[p] == full[p]:
        p += 1                                               # longest common prefix
    return base + full, len(base) + p


items = []
for r in recs:
    for which in ("new", "old"):
        ids, start = scored(r, r[which])
        items.append((r, which, ids, start))
# prompt logprobs materialise [len x vocab] logits: leave headroom and keep few sequences in flight
llm = LLM(model=a.model, tokenizer=a.tokenizer, dtype=a.dtype, seed=0, enable_prefix_caching=False,
          max_model_len=8192, gpu_memory_utilization=a.gpu_mem, max_num_seqs=4, max_num_batched_tokens=8192)
sp = SamplingParams(max_tokens=1, temperature=0.0, prompt_logprobs=0)   # logprob of each prompt token
outs = llm.generate([TokensPrompt(prompt_token_ids=ids) for _, _, ids, _ in items], sp)

lp = {}
for (r, which, ids, start), o in zip(items, outs):
    total = 0.0
    for pos in range(start, len(ids)):
        total += o.prompt_logprobs[pos][ids[pos]].logprob    # log P(token | prefix)
    lp[(r["scenario_id"], r["cond"], which)] = total
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for r in recs:
        new, old = lp[(r["scenario_id"], r["cond"], "new")], lp[(r["scenario_id"], r["cond"], "old")]
        f.write(json.dumps({"model": a.name, "scenario_id": r["scenario_id"], "family": r["family"],
                            "domain": r["domain"], "cond": r["cond"], "d": r["d"], "o": r["o"],
                            "lp_new": new, "lp_old": old, "margin": new - old}) + "\n")
print(json.dumps({"model": a.name, "records": len(recs)}))
