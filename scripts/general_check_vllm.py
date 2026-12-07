"""Post hoc: general_check.py's WikiText NLL with vLLM prompt logprobs (for quantized checkpoints
that HF cannot load here). Same text and 1,024-token chunks; run orig too to check agreement."""
import argparse
import json
import os

import pyarrow.parquet as pq
from transformers import AutoTokenizer
from vllm import LLM, SamplingParams
from vllm.inputs import TokensPrompt

ap = argparse.ArgumentParser()
ap.add_argument("--models", required=True)          # comma list name=path
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--wiki", required=True)
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--gpu-util", type=float, default=0.6)    # 14B needs ~0.85 on a 48 GB card
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
ids = tok("".join(r["text"] for r in pq.read_table(a.wiki).to_pylist()), add_special_tokens=False)["input_ids"]
wiki = [ids[i:i + 1024] for i in range(0, len(ids) - 1024, 1024)][:a.n]
spec = a.models.split(",")
if len(spec) != 1:
    raise SystemExit("one model per process (vLLM keeps the GPU)")
name, path = spec[0].split("=")
llm = LLM(model=path, tokenizer=a.tokenizer, seed=0, max_model_len=2048, gpu_memory_utilization=a.gpu_util)
outs = llm.generate([TokensPrompt(prompt_token_ids=s) for s in wiki],
                    SamplingParams(max_tokens=1, prompt_logprobs=0))
tot = sum(-o.prompt_logprobs[p][s[p]].logprob for o, s in zip(outs, wiki) for p in range(1, len(s)))
res = {name: {"wiki_nll": tot / sum(len(s) - 1 for s in wiki)}}
print(json.dumps(res))
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)
