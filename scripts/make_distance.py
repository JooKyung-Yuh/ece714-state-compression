"""Post hoc distance sweep: move the valid-value exchange to evenly spaced positions.

Starts from held-out near records (d=0) for both o. The earlier-value exchange D stays where it is
(early in the dialogue); the valid exchange V is moved to `--points` positions between D and the final
request, so total length and content are unchanged and only V's distance to the end varies.
dist_valid = tokens from V's start to the end of the prompt.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from transformers import AutoTokenizer  # noqa: E402

from sc.generator import prefix_len, render_ids  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--tokenizer", required=True)
ap.add_argument("--min-idx", type=int, default=64)
ap.add_argument("--n-per-family", type=int, default=6)
ap.add_argument("--points", type=int, default=8)
ap.add_argument("--out", required=True)
a = ap.parse_args()

tok = AutoTokenizer.from_pretrained(a.tokenizer)
out = []
for line in open(a.data):
    r = json.loads(line)
    idx = int(r["scenario_id"].rsplit("-", 1)[1])
    if r["d"] != 0 or not a.min_idx <= idx < a.min_idx + a.n_per_family:
        continue
    msgs = r["messages"]
    d_pos = next(i for i, m in enumerate(msgs) if m["role"] == "user" and r["old"] in m["content"])
    v_pos = next(i for i, m in enumerate(msgs) if m["role"] == "user" and r["new"] in m["content"])
    v_ex, rest = msgs[v_pos:v_pos + 2], msgs[:v_pos] + msgs[v_pos + 2:]
    slots = list(range(d_pos + 2, len(rest) - 1, 2))         # user-turn starts after D, before the request
    picks = sorted({slots[round(k * (len(slots) - 1) / (a.points - 1))] for k in range(a.points)})
    for p in picks:
        m2 = rest[:p] + v_ex + rest[p:]
        n = len(render_ids(tok, m2, r["tools"]))
        dist = n - prefix_len(tok, m2[:p], r["tools"])
        out.append({**r, "messages": m2, "cond": f"o{r['o']}p{p}", "dist_valid": dist, "n_tokens": n})
with open(a.out, "w") as f:
    for r in out:
        f.write(json.dumps(r) + "\n")
print(len(out), "records")
