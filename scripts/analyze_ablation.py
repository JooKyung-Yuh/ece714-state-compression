"""Post hoc ablation summaries.
A1: per-block attention / MLP knockout placement contrast on the pilot margins, against the block-removal map.
A2: pair removal vs the sum of the two single removals (non-additivity).
placement = mean over o of [(drop far) - (drop near)], drop = margin(none) - margin(config); same as the map."""
import argparse
import collections
import glob
import json
import os

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--abl", required=True)          # runs/abl
ap.add_argument("--map", required=True)          # results/sweep_qwen3.json (block-removal map on pilot)
ap.add_argument("--out", required=True)
a = ap.parse_args()
C = ["d0o0", "d0o1", "d1o0", "d1o1"]


def cells(files):
    acc = collections.defaultdict(lambda: collections.defaultdict(list))
    for f in files:
        for r in map(json.loads, open(f)):
            acc[r["config"]][r["cond"]].append(r["margin"])
    return {k: {c: float(np.mean(v[c])) for c in C} for k, v in acc.items()}


def contrasts(cell, base):
    d = {c: base[c] - cell[c] for c in C}
    return {"placement": 0.5 * ((d["d1o0"] - d["d0o0"]) + (d["d1o1"] - d["d0o1"])), "mean_drop": float(np.mean(list(d.values()))),
            "rel_far_near": 0.5 * ((d["d1o0"] / base["d1o0"] - d["d0o0"] / base["d0o0"]) + (d["d1o1"] / base["d1o1"] - d["d0o1"] / base["d0o1"]))}


mp = json.load(open(a.map))["blocks"]
sub = cells(sorted(glob.glob(os.path.join(a.abl, "sub8_*.jsonl"))))
base, res = sub["none"], {"a1": {}, "a2": {}}
for k in range(36):
    res["a1"][k] = {"attn": contrasts(sub[f"{k}a"], base), "mlp": contrasts(sub[f"{k}m"], base),
                    "block": mp[str(k)]["placement"]["est"], "block_drop": mp[str(k)]["mean_drop"]}
ks = list(range(1, 35))
rank = lambda x: np.argsort(np.argsort(x))
for part in ("attn", "mlp", "sum"):
    x = [res["a1"][k]["attn"]["placement"] + res["a1"][k]["mlp"]["placement"] if part == "sum" else res["a1"][k][part]["placement"] for k in ks]
    res[f"spearman_{part}_vs_block"] = float(np.corrcoef(rank(x), rank([res["a1"][k]["block"] for k in ks]))[0, 1])
pf = os.path.join(a.abl, "pairs8.jsonl")
if os.path.exists(pf):
    pr = cells([pf])
    for cfg, v in pr.items():
        if cfg == "none":
            continue
        i, j = cfg.split("+")
        c = contrasts(v, pr["none"])
        res["a2"][cfg] = {**c, "sum_singles": mp[i]["placement"]["est"] + mp[j]["placement"]["est"],
                          "sum_single_drops": mp[i]["mean_drop"] + mp[j]["mean_drop"]}
json.dump(res, open(a.out, "w"), indent=1)
print("spearman vs block map (blocks 1-34): attn %.2f  mlp %.2f  sum %.2f" % tuple(res[f"spearman_{p}_vs_block"] for p in ("attn", "mlp", "sum")))
print("blk  block_map  attn_pl  mlp_pl  attn_rel mlp_rel  attn_drop mlp_drop")
for k in range(36):
    r = res["a1"][k]
    print(f"{k:>3} {r['block']:+8.2f} {r['attn']['placement']:+8.2f} {r['mlp']['placement']:+7.2f} {r['attn']['rel_far_near']:+8.2f} {r['mlp']['rel_far_near']:+7.2f} {r['attn']['mean_drop']:+9.2f} {r['mlp']['mean_drop']:+8.2f}")
for cfg, r in res["a2"].items():
    print(f"pair {cfg:>6} placement {r['placement']:+6.2f} sum_singles {r['sum_singles']:+6.2f} drop {r['mean_drop']:+6.2f} sum_drops {r['sum_single_drops']:+6.2f}")
