"""Generate the eval / pilot / calibration dialogues as JSONL."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root on path
from transformers import AutoTokenizer  # noqa: E402

from sc.generator import generate  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tokenizer", required=True)          # path to Qwen3-8B (fixed tokenizer)
ap.add_argument("--split", choices=["eval", "pilot", "calib"], required=True)
ap.add_argument("--n-per-family", type=int, required=True)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--start", type=int, default=0)        # shard: first scenario index
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
recs = generate(tok, a.split, a.n_per_family, a.seed, a.start)
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for r in recs:
        f.write(json.dumps(r) + "\n")
lens = [r["n_tokens"] for r in recs]
print(f"{len(recs)} records, tokens min={min(lens)} max={max(lens)}")
for d in (0, 1):
    ds = [r["dist_valid"] for r in recs if r["d"] == d]
    print(f"d={d}: dist_valid min={min(ds)} mean={sum(ds)/len(ds):.0f} max={max(ds)}")
