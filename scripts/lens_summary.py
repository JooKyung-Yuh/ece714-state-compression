"""Mean logit-lens margin per block for several models (orig only), for the cross-model lens figure.

usage: lens_summary.py --out results/lens_models.json NAME=runs/mech/lens_X_orig.jsonl ...
"""
import argparse
import json
from collections import defaultdict

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("inputs", nargs="+")
a = ap.parse_args()

res = {}
for spec in a.inputs:
    name, path = spec.split("=", 1)
    by = defaultdict(list)
    for r in map(json.loads, open(path)):
        by[r["cond"]].append(r["margin_by_layer"])
    res[name] = {c: np.mean(np.array(v), 0).round(3).tolist() for c, v in sorted(by.items())}
    res[name]["n_scenarios"] = len(by["d0o0"])
json.dump(res, open(a.out, "w"), indent=1)
for name, v in res.items():
    y = np.array(v["d0o0"]); L = len(y) - 1
    neg = [i for i in range(1, L) if y[i] < 0]
    print(f"{name}: blocks {L}, d0o0 min {y.min():+.1f} at {int(y.argmin())} ({y.argmin() / L:.2f}), "
          f"negative middle blocks {len(neg)}, last negative {max(neg) if neg else '-'}")
