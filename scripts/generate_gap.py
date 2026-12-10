"""Generate the A.3 gap-check dialogues (conflict only, placement x old-new gap) as JSONL."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402

from sc import domains as D  # noqa: E402
from sc.generator import build_gap_scenario  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--n-per-family", type=int, default=6)   # 16 eval families x 6 = 96 scenarios
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--start", type=int, default=0)        # first scenario index
ap.add_argument("--s-start", action="store_true")      # add level 2: S in the first exchange (S-only control)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
fams = [f for f in D.FAMILIES if f["split"] == "eval"]
targets = {0: 256, 1: 1024, 2: None} if a.s_start else None
recs = [r for i in range(a.start, a.n_per_family) for f in fams for r in build_gap_scenario(tok, f, i, a.seed, targets)]
os.makedirs(os.path.dirname(a.out), exist_ok=True)
with open(a.out, "w") as f:
    for r in recs:
        f.write(json.dumps(r) + "\n")
print(f"{len(recs)} records")
for c in sorted({r["cond"] for r in recs}):
    sub = [r for r in recs if r["cond"] == c]
    dv = [r["dist_valid"] for r in sub]
    gp = [r["gap_old_new"] for r in sub]
    print(f"{c}: dist {min(dv)}-{max(dv)}  gap {min(gp)}-{max(gp)} mean {sum(gp)/len(gp):.0f}")
