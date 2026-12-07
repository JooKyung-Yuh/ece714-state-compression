"""Margin-only placement / conflict contrasts vs orig with a scenario bootstrap (for runs without next-command
outputs). placement = mean over o of [(drop far) - (drop near)], drop = orig margin - model margin."""
import argparse
import collections
import json
import os

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)
ap.add_argument("--models", required=True)
ap.add_argument("--B", type=int, default=2000)
ap.add_argument("--out", required=True)
a = ap.parse_args()
C = ["d0o0", "d0o1", "d1o0", "d1o1"]


def load(m):
    d = collections.defaultdict(dict)
    for r in map(json.loads, open(os.path.join(a.runs, f"margin_{m}.jsonl"))):
        d[r["scenario_id"]][r["cond"]] = r["margin"]
    return d


o, rng, res = load("orig"), np.random.default_rng(0), {}
for m in a.models.split(","):
    x = load(m)
    sids = [s for s in x if all(c in x[s] and c in o[s] for c in C)]
    d = np.array([[o[s][c] - x[s][c] for c in C] for s in sids])
    pl = 0.5 * ((d[:, 2] - d[:, 0]) + (d[:, 3] - d[:, 1]))
    cf = 0.5 * ((d[:, 1] - d[:, 0]) + (d[:, 3] - d[:, 2]))
    ci = lambda v: np.percentile([v[rng.integers(0, len(v), len(v))].mean() for _ in range(a.B)], [2.5, 97.5]).tolist()
    res[m] = {"cells": dict(zip(C, np.array([[x[s][c] for c in C] for s in sids]).mean(0).tolist())),
              "placement": {"est": float(pl.mean()), "ci": ci(pl)}, "conflict": {"est": float(cf.mean()), "ci": ci(cf)}, "n": len(sids)}
    r = res[m]
    print(f"{m:>15} cells " + " ".join(f"{v:+.2f}" for v in r["cells"].values()) +
          f"  placement {r['placement']['est']:+.2f} [{r['placement']['ci'][0]:+.2f}, {r['placement']['ci'][1]:+.2f}]"
          f"  conflict {r['conflict']['est']:+.2f}  n={r['n']}")
json.dump(res, open(a.out, "w"), indent=1)
