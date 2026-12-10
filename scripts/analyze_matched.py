"""P(m>0) placement and baseline-matched near/far drops (pre-registered 2026-12-10 in docs/LOG.md).

python scripts/analyze_matched.py DATA_DIR   (DATA_DIR/hold/margin_<model>.jsonl, closing quote scored)
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]
MODELS = ["sim1", "map2", "wanda50", "wanda30", "awq", "nf4"]
BINS = np.arange(0, 29, 4)
B = 2000
rng = np.random.default_rng(0)


def load(path):
    """Read a margin file into {scenario_id: [margin per cell in CONDS order]}."""
    x = defaultdict(dict)
    for r in map(json.loads, open(path)):
        x[r["scenario_id"]][r["cond"]] = r["margin"]
    return {s: [v[c] for c in CONDS] for s, v in x.items() if all(c in v for c in CONDS)}


def p_place(O, X):
    """Placement contrast on P(margin > 0); returns (delta, P_orig per cell, P_comp per cell)."""
    po, px = (O > 0).mean(0), (X > 0).mean(0)
    near = po[:2].mean() - px[:2].mean()
    far = po[2:].mean() - px[2:].mean()
    return far - near, po, px


def matched(O, X):
    """Far-minus-near drop inside bins of equal original margin, weighted by the smaller bin count."""
    drop = O - X
    near_o, far_o = O[:, :2].ravel(), O[:, 2:].ravel()
    near_d, far_d = drop[:, :2].ravel(), drop[:, 2:].ravel()
    num = den = 0.0
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        a, b = (near_o >= lo) & (near_o < hi), (far_o >= lo) & (far_o < hi)
        w = min(a.sum(), b.sum())
        if w == 0:
            continue
        num += w * (far_d[b].mean() - near_d[a].mean())
        den += w
    return num / den


def ci(f, O, X):
    """Scenario bootstrap 95% interval of statistic f."""
    n = len(O)
    bs = [f(O[i], X[i]) for i in (rng.integers(0, n, n) for _ in range(B))]
    return np.percentile(bs, [2.5, 97.5])


def main(root):
    """Print the pre-registered table for every model in MODELS."""
    o = load(os.path.join(root, "hold", "margin_orig.jsonl"))
    print("model | P(m>0) orig->comp near / far | dplace_P [95% CI] | unmatched dplace | matched dplace [95% CI]")
    for m in MODELS:
        x = load(os.path.join(root, "hold", f"margin_{m}.jsonl"))
        s = sorted(set(o) & set(x))
        O, X = np.array([o[k] for k in s]), np.array([x[k] for k in s])
        dp, po, px = p_place(O, X)
        lo, hi = ci(lambda a, b: p_place(a, b)[0], O, X)
        drop = O - X
        un = drop[:, 2:].mean() - drop[:, :2].mean()
        mt = matched(O, X)
        mlo, mhi = ci(matched, O, X)
        print(f"{m} | near {po[:2].mean():.3f}->{px[:2].mean():.3f}, far {po[2:].mean():.3f}->{px[2:].mean():.3f} | "
              f"{dp:+.3f} [{lo:+.3f}, {hi:+.3f}] | {un:+.2f} | {mt:+.2f} [{mlo:+.2f}, {mhi:+.2f}]")


if __name__ == "__main__":
    main(sys.argv[1])
