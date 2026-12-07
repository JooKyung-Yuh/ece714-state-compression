"""Post hoc: does a single linear map m' = c*m + b (Wu et al. 2608.06564, quantization) explain the
compressed margins, or is there a placement residual? Paired by record against orig margins.
Reports c, b, R^2, mean residual per cell, and the far-minus-near residual with a scenario bootstrap."""
import argparse
import collections
import json
import os

import numpy as np

CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]
ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)            # dir with margin_<model>.jsonl
ap.add_argument("--models", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--B", type=int, default=2000)
a = ap.parse_args()


def load(m):
    return {(r["scenario_id"], r["cond"]): r["margin"] for r in map(json.loads, open(os.path.join(a.runs, f"margin_{m}.jsonl")))}


orig, rng, res = load("orig"), np.random.default_rng(0), {}
for m in a.models.split(","):
    comp = load(m)
    keys = sorted(k for k in comp if k in orig)
    x, y = np.array([orig[k] for k in keys]), np.array([comp[k] for k in keys])
    c, b = np.polyfit(x, y, 1)
    resid = y - (c * x + b)
    r2 = 1 - resid.var() / y.var()
    by = collections.defaultdict(dict)
    for k, e in zip(keys, resid):
        by[k[0]][k[1]] = e
    sids = [s for s in by if all(c_ in by[s] for c_ in CONDS)]
    per = np.array([[by[s][c_] for c_ in CONDS] for s in sids])
    fmn = 0.5 * ((per[:, 2] - per[:, 0]) + (per[:, 3] - per[:, 1]))      # far-minus-near residual
    boot = [fmn[rng.integers(0, len(fmn), len(fmn))].mean() for _ in range(a.B)]
    res[m] = {"c": c, "b": b, "r2": r2, "cell_resid": dict(zip(CONDS, per.mean(0).tolist())),
              "far_minus_near_resid": float(fmn.mean()), "ci": np.percentile(boot, [2.5, 97.5]).tolist(), "n": len(sids)}
    print(f"{m:>10} c={c:.2f} b={b:+.2f} R2={r2:.2f} far-near resid={fmn.mean():+.2f} "
          f"[{res[m]['ci'][0]:+.2f}, {res[m]['ci'][1]:+.2f}] cells " + " ".join(f"{v:+.2f}" for v in per.mean(0)))
json.dump(res, open(a.out, "w"), indent=1)
