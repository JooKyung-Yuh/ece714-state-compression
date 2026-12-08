"""Audit (2026-12-08): value-only margins (closing quote not scored), against the predictions in docs/LOG.md.
python scripts/audit_vonly.py RUNS_DIR   (RUNS_DIR holds <set>/vmargin_<model>.jsonl)
Prints near/far % change of the mean margin, Δplacement with a family-cluster CI, and for gap96 the
compression x placement and compression x old-new-gap contrasts (drop = orig - compressed, B=2,000)."""
import json
import os
import sys
from collections import defaultdict

import numpy as np

B = 2000
SETS = [("hold", "Qwen3-8B", ["sim1", "sim4", "map1", "map2", "wanda30", "wanda50", "awq", "nf4", "rand4_3"]),
        ("m2_q14", "Qwen3-14B", ["bi2", "map1", "map2", "wanda50"]),
        ("m2_granite", "Granite-3.3-8B", ["sim1", "relmap1", "blk2", "blk4"])]


def load(path, conds):
    x = defaultdict(dict)
    for r in map(json.loads, open(path)):
        x[r["scenario_id"]][r["cond"]] = r["margin"]
    return {s: [v[c] for c in conds] for s, v in x.items() if all(c in v for c in conds)}


def cluster_ci(x, fam, rng):
    groups = [np.where(fam == g)[0] for g in np.unique(fam)]
    v = [x[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])].mean() for _ in range(B)]
    return np.percentile(v, [2.5, 97.5])


def pair(root, d, m, conds):
    o, c = load(f"{root}/{d}/vmargin_orig.jsonl", conds), load(f"{root}/{d}/vmargin_{m}.jsonl", conds)
    s = sorted(set(o) & set(c))
    return np.array([o[k] for k in s]), np.array([c[k] for k in s]), np.array([k.rsplit("-", 1)[0] for k in s])


def hold(root, rng):
    C = ["d0o0", "d0o1", "d1o0", "d1o1"]
    for d, name, models in SETS:
        if not os.path.exists(f"{root}/{d}/vmargin_orig.jsonl"):
            continue
        O = load(f"{root}/{d}/vmargin_orig.jsonl", C)
        O = np.array(list(O.values()))
        print(f"\n## {name} ({d}), value-only; orig mean near {O[:, :2].mean():.2f}, far {O[:, 2:].mean():.2f}, "
              f"share m>0 near {(O[:, :2] > 0).mean():.3f}, far {(O[:, 2:] > 0).mean():.3f}")
        print("| model | near change | far change | Δplacement | family-cluster CI | n |")
        print("|---|---|---|---|---|---|")
        for m in models:
            if not os.path.exists(f"{root}/{d}/vmargin_{m}.jsonl"):
                continue
            o, c, fam = pair(root, d, m, C)
            D = o - c
            P = 0.5 * ((D[:, 2] - D[:, 0]) + (D[:, 3] - D[:, 1]))
            lo, hi = cluster_ci(P, fam, rng)
            near = c[:, :2].mean() / o[:, :2].mean() - 1
            far = c[:, 2:].mean() / o[:, 2:].mean() - 1
            print(f"| {m} | {near:+.0%} | {far:+.0%} | {P.mean():+.2f} | [{lo:+.2f}, {hi:+.2f}] | {len(P)} |")


def gap(root, rng):
    C = ["d0g0", "d0g1", "d1g0", "d1g1"]
    if not os.path.exists(f"{root}/gap/vmargin_orig.jsonl"):
        return
    print("\n## gap96 (Qwen3-8B), value-only; drop = orig - compressed; scenario bootstrap CI")
    print("| model | compression x placement | 95% CI | compression x old-new gap | 95% CI |")
    print("|---|---|---|---|---|")
    for m in ["sim1", "sim4", "map2", "wanda50"]:
        if not os.path.exists(f"{root}/gap/vmargin_{m}.jsonl"):
            continue
        o, c, _ = pair(root, "gap", m, C)
        D = o - c
        pl = 0.5 * ((D[:, 2] - D[:, 0]) + (D[:, 3] - D[:, 1]))
        gp = 0.5 * ((D[:, 1] - D[:, 0]) + (D[:, 3] - D[:, 2]))
        n = len(pl)
        ci = lambda x: np.percentile([x[rng.integers(0, n, n)].mean() for _ in range(B)], [2.5, 97.5])
        (a, b), (e, f) = ci(pl), ci(gp)
        print(f"| {m} | {pl.mean():+.2f} | [{a:+.2f}, {b:+.2f}] | {gp.mean():+.2f} | [{e:+.2f}, {f:+.2f}] |")


if __name__ == "__main__":
    r = np.random.default_rng(0)
    hold(sys.argv[1], r)
    gap(sys.argv[1], r)
