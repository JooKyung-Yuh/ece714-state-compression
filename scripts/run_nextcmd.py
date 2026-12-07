"""Same-history next-command evaluation with vLLM (offline, one GPU).

For every record: 4 sampled outputs (one request, n=4) + 1 greedy output.
Prompts are rendered once with the base tokenizer, so every model gets
identical token ids. Prefix caching is on but every request gets its own
cache_salt, so nothing is reused across requests; the 4 samples of one
request share its prompt computation (vLLM v1 fans n>1 out as child requests).
"""
import argparse
import json
import os
import sys
import time
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402
from vllm import LLM, SamplingParams  # noqa: E402
from vllm.inputs import TokensPrompt  # noqa: E402

from sc.generator import render_ids  # noqa: E402
from sc.formats import to_hermes  # noqa: E402
from sc.judge import classify  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)              # checkpoint dir
ap.add_argument("--name", required=True)               # short label stored in results
ap.add_argument("--tokenizer", required=True)          # base Qwen3-8B dir (shared tokenizer)
ap.add_argument("--data", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--dtype", default="bfloat16")
ap.add_argument("--limit", type=int, default=0)        # debug: first K records
ap.add_argument("--call-format", default="hermes", choices=["hermes", "hermes_first", "llama", "granite"])
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
recs = [json.loads(line) for line in open(a.data)]
if a.limit:
    recs = recs[:a.limit]
ids = [render_ids(tok, r["messages"], r["tools"]) for r in recs]


def prompts(tag):
    """One salt per (record, request kind): no cross-request prefix reuse."""
    return [TokensPrompt(prompt_token_ids=i, cache_salt=f"{r['scenario_id']}|{r['cond']}|{tag}")
            for i, r in zip(ids, recs)]


llm = LLM(model=a.model, tokenizer=a.tokenizer, dtype=a.dtype, seed=0,
          enable_prefix_caching=True,                  # isolated per request by cache_salt
          max_model_len=8192, gpu_memory_utilization=0.85, kv_cache_dtype="auto")

# Non-thinking-mode card settings; neutral penalties for every model (proposal App. C)
common = dict(max_tokens=256, presence_penalty=0.0, frequency_penalty=0.0, repetition_penalty=1.0)
samp = [SamplingParams(n=4, temperature=0.7, top_p=0.8, top_k=20, min_p=0.0, seed=zlib.crc32(f"{r['scenario_id']}|{r['cond']}".encode()) % (2**31), **common)
        for r in recs]
greedy = SamplingParams(n=1, temperature=0.0, **common)

t0 = time.time()
res_s = llm.generate(prompts("sample"), samp)                    # stochastic, n=4 per prompt
res_g = llm.generate(prompts("greedy"), greedy)                  # greedy sensitivity run
elapsed = time.time() - t0

os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for r, rs, rg in zip(recs, res_s, res_g):
        outs = [("sample", k, o) for k, o in enumerate(rs.outputs)] + [("greedy", 0, rg.outputs[0])]
        for mode, k, o in outs:
            row = {"model": a.name, "scenario_id": r["scenario_id"], "family": r["family"],
                   "domain": r["domain"], "cond": r["cond"], "d": r["d"], "o": r["o"],
                   "mode": mode, "k": k, "text": o.text, "n_gen": len(o.token_ids),
                   "finish": o.finish_reason, **classify(to_hermes(o.text, a.call_format), r)}
            f.write(json.dumps(row) + "\n")
print(json.dumps({"model": a.name, "records": len(recs), "seconds": round(elapsed, 1)}))
