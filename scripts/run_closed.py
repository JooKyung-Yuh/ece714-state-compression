"""Batched closed-loop runs: every episode continues from the same final request,
then sees its own actions and tool results. Steps are synchronised across
episodes for throughput; the wall-clock limit is enforced only in serial cost runs.
"""
import argparse
import json
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402
from vllm import LLM, SamplingParams  # noqa: E402
from vllm.inputs import TokensPrompt  # noqa: E402

from sc.generator import render_ids  # noqa: E402
from sc.loop import MAX_TOKENS_CALL, MAX_TOKENS_TOTAL, Episode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--scenarios", required=True)          # JSON list of scenario_ids (fixed subset)
ap.add_argument("--runs", type=int, default=4)
ap.add_argument("--out", required=True)
ap.add_argument("--dtype", default="bfloat16")
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
keep = set(json.load(open(a.scenarios)))
recs = [json.loads(line) for line in open(a.data)]
recs = [r for r in recs if r["scenario_id"] in keep]
eps = [Episode(r, k) for r in recs for k in range(a.runs)]
llm = LLM(model=a.model, tokenizer=a.tokenizer, dtype=a.dtype, seed=0, enable_prefix_caching=True,
          max_model_len=8192, gpu_memory_utilization=0.85)

step = 0
while True:
    active = [e for e in eps if not e.done]
    if not active:
        break
    ids = [render_ids(tok, e.messages, e.rec["tools"]) for e in active]
    params = [SamplingParams(n=1, temperature=0.7, top_p=0.8, top_k=20, min_p=0.0, presence_penalty=0.0,
                             frequency_penalty=0.0, repetition_penalty=1.0,
                             max_tokens=min(MAX_TOKENS_CALL, MAX_TOKENS_TOTAL - e.gen_tokens),
                             seed=zlib.crc32(f"{e.rec['scenario_id']}|{e.rec['cond']}|{e.run}|{step}".encode()) % (2**31))
              for e in active]
    salts = [f"{e.rec['scenario_id']}|{e.rec['cond']}|{e.run}|{step}" for e in active]   # no reuse across calls
    outs = llm.generate([TokensPrompt(prompt_token_ids=i, cache_salt=s) for i, s in zip(ids, salts)], params)
    for e, i, o in zip(active, ids, outs):
        e.apply(o.outputs[0].text, len(o.outputs[0].token_ids), len(i))
    step += 1
    print(f"step {step}: {len(active)} active", flush=True)

os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for e in eps:
        f.write(json.dumps(e.record(a.name)) + "\n")
print(json.dumps({"model": a.name, "episodes": len(eps), "success": sum(e.success for e in eps)}))
