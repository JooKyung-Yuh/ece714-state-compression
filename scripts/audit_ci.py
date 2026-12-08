"""Audit (2026-12-08): Δplacement under three CIs (scenario, family-stratified, family-cluster),
split into the log P(V) and log P(S) parts, and a sign-based version (P(m>0)).
python scripts/audit_ci.py DATA_DIR  (DATA_DIR holds <set>/margin_<model>.jsonl)"""
import json
import sys
from collections import defaultdict

import numpy as np

C = ["d0o0", "d0o1", "d1o0", "d1o1"]
B = 2000
SETS = [("hold", "Qwen3-8B", ["sim1", "sim4", "map1", "map2", "wanda30", "wanda50", "awq", "nf4", "rand4_3"]),
        ("m2_q14", "Qwen3-14B", ["bi2", "map1", "map2", "wanda50"]),
        ("m2_q25", "Qwen2.5-7B", ["sim1", "hist1", "hist2", "wanda50"]),
        ("m2_granite", "Granite-3.3-8B", ["sim1", "relmap1", "blk2", "blk4", "wanda50"])]


def load(path, key):
    x = defaultdict(dict)
    for r in map(json.loads, open(path)):
        x[r["scenario_id"]][r["cond"]] = key(r)
    return {s: [v[c] for c in C] for s, v in x.items() if all(c in v for c in C)}


def place(D):  # D: drop per cell (orig - comp), rows = scenarios
    return 0.5 * ((D[:, 2] - D[:, 0]) + (D[:, 3] - D[:, 1]))


def cis(x, fam, rng):
    n = len(x)
    plain = [x[rng.integers(0, n, n)].mean() for _ in range(B)]
    groups = [np.where(fam == g)[0] for g in np.unique(fam)]
    strat = [x[np.concatenate([rng.choice(g, len(g)) for g in groups])].mean() for _ in range(B)]
    clus = [x[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])].mean() for _ in range(B)]
    return [np.percentile(v, [2.5, 97.5]) for v in (plain, strat, clus)]


def main(root):
    rng = np.random.default_rng(0)
    for d, name, models in SETS:
        keys = {"margin": lambda r: r["margin"], "lp_new": lambda r: r["lp_new"], "lp_old": lambda r: -r["lp_old"],
                "sign": lambda r: float(r["margin"] > 0)}
        base = {k: load(f"{root}/{d}/margin_orig.jsonl", f) for k, f in keys.items()}
        print(f"\n## {name} ({d})")
        print("| model | Δplacement | 95% CI scenario | family-stratified | family-cluster | from log P(V) | from −log P(S) | Δplacement on P(m>0) [cluster CI] |")
        print("|---|---|---|---|---|---|---|---|")
        for m in models:
            try:
                comp = {k: load(f"{root}/{d}/margin_{m}.jsonl", f) for k, f in keys.items()}
            except FileNotFoundError:
                continue
            s = sorted(set(base["margin"]) & set(comp["margin"]))
            fam = np.array([k.rsplit("-", 1)[0] for k in s])
            P = {k: place(np.array([base[k][i] for i in s]) - np.array([comp[k][i] for i in s])) for k in keys}
            (a, b), (c, e), (f, g) = cis(P["margin"], fam, rng)
            sc = cis(P["sign"], fam, rng)[2]
            print(f"| {m} | {P['margin'].mean():+.2f} | [{a:+.2f}, {b:+.2f}] | [{c:+.2f}, {e:+.2f}] | [{f:+.2f}, {g:+.2f}] "
                  f"| {P['lp_new'].mean():+.2f} | {P['lp_old'].mean():+.2f} | {P['sign'].mean():+.3f} [{sc[0]:+.3f}, {sc[1]:+.3f}] |")


if __name__ == "__main__":
    main(sys.argv[1])
