"""S-only control (pre-registered 2026-12-10): V fixed, S moved. python scripts/analyze_sonly.py RUNS_DIR

RUNS_DIR holds vmargin_<model>.jsonl for data/sonly256.jsonl (cells d{0,1}g{0,1,2}).
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

CELLS = ["d0g0", "d0g1", "d0g2", "d1g0", "d1g1", "d1g2"]
MODELS = ["sim1", "map2", "wanda50", "awq", "nf4"]
B = 2000
rng = np.random.default_rng(0)


def load(path):
    """{scenario_id: [margin per cell in CELLS order]}."""
    x = defaultdict(dict)
    for r in map(json.loads, open(path)):
        x[r["scenario_id"]][r["cond"]] = r["margin"]
    return {s: [v[c] for c in CELLS] for s, v in x.items() if all(c in v for c in CELLS)}


def contrasts(D):
    """placement at S gap 256, S first-exchange vs 256 at far V, and vs 1,024 at far V (drop = orig - comp)."""
    m = D.mean(0)
    return np.array([m[3] - m[0], m[5] - m[3], m[5] - m[4]])


def main(root):
    o = load(os.path.join(root, "vmargin_orig.jsonl"))
    O = None
    names = ["placement(g0)", "S first-vs-g0 (far V)", "S first-vs-g1 (far V)"]
    for m in MODELS:
        p = os.path.join(root, f"vmargin_{m}.jsonl")
        if not os.path.exists(p):
            continue
        x = load(p)
        s = sorted(set(o) & set(x))
        O, X = np.array([o[k] for k in s]), np.array([x[k] for k in s])
        D = O - X
        est = contrasts(D)
        bs = np.array([contrasts(D[rng.integers(0, len(s), len(s))]) for _ in range(B)])
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        cells = " ".join(f"{c} {a:.2f}->{b:.2f}" for c, a, b in zip(CELLS, O.mean(0), X.mean(0)))
        print(f"## {m} (n={len(s)}) {cells}")
        for n, e, a, b in zip(names, est, lo, hi):
            print(f"   {n}: {e:+.2f} [{a:+.2f}, {b:+.2f}]")


if __name__ == "__main__":
    main(sys.argv[1])
