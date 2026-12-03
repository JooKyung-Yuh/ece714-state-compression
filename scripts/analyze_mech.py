"""Post hoc summaries: shortcut probes, logit-lens margin by layer, block restoration margins."""
import argparse
import collections
import glob
import json
import os

import numpy as np

CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]
ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)            # runs/ dir with probe/ and mech/
ap.add_argument("--out", required=True)
a = ap.parse_args()
res = {"probe": {}, "lens": {}, "restore": {}}

for f in sorted(glob.glob(os.path.join(a.runs, "probe", "*.jsonl"))):          # category shares per probe
    cnt = collections.defaultdict(collections.Counter)
    for line in open(f):
        r = json.loads(line)
        if r["mode"] == "sample":
            cnt[r["cond"]][r["category"]] += 1
    res["probe"][os.path.basename(f)[:-6]] = {c: {k: v / sum(n.values()) for k, v in n.items()} for c, n in cnt.items()}

for f in sorted(glob.glob(os.path.join(a.runs, "mech", "lens_*.jsonl"))):       # mean lens margin per layer
    acc = collections.defaultdict(list)
    for line in open(f):
        r = json.loads(line)
        acc[r["cond"]].append(r["margin_by_layer"])
    res["lens"][os.path.basename(f)[5:-6]] = {c: np.mean(v, 0).tolist() for c, v in acc.items()}

acc = collections.defaultdict(list)                                             # skipped-block configs
for line in open(os.path.join(a.runs, "mech", "restore.jsonl")):
    r = json.loads(line)
    acc[(r["config"], r["cond"])].append(r["margin"])
for cfg in dict.fromkeys(k[0] for k in acc):
    v = {c: float(np.mean(acc[(cfg, c)])) for c in CONDS}
    res["restore"][cfg] = {**v, "far_minus_near": 0.5 * ((v["d1o0"] - v["d0o0"]) + (v["d1o1"] - v["d0o1"])),
                           "conflict": 0.5 * ((v["d0o1"] - v["d0o0"]) + (v["d1o1"] - v["d1o0"]))}
json.dump(res, open(a.out, "w"), indent=1)
for cfg, v in res["restore"].items():
    print(f"{cfg:>14} " + " ".join(f"{c}={v[c]:+.2f}" for c in CONDS) + f" far-near={v['far_minus_near']:+.2f}")
