"""E3: per-block sensitivity map from single-block removal margins.

For each removed block: mean margin drop vs the full model per condition, and the
placement / conflict contrasts of that drop (eqs. 1-2 with base = full model),
with a stratified scenario bootstrap. Positive contrast = the block matters more
when the valid value is far / when the earlier value conflicts.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sc.stats import CONDS, boot, cell_table, contrasts, strata_of  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--files", required=True)          # glob of layer_sweep outputs
ap.add_argument("--out", required=True)
ap.add_argument("--B", type=int, default=2000)
a = ap.parse_args()

rows = [json.loads(line) for f in sorted(glob.glob(a.files)) for line in open(f)]
for r in rows:
    r["model"] = "orig" if r["config"] == "none" else r["config"]   # contrasts() compares to "orig"
    r["neg_margin"] = -r["margin"]
configs = sorted({r["model"] for r in rows} - {"orig"}, key=lambda c: [int(x) for x in c.split("+")])
tab = cell_table(rows, "neg_margin", ["orig"] + configs)
full = {c: float(np.mean([-v[c] for v in tab["orig"].values()])) for c in CONDS}

res = {"full_margin": full, "blocks": {}}
for cfg in configs:
    drop = {c: float(np.mean([tab[cfg][s][c] - tab["orig"][s][c] for s in tab[cfg]])) for c in CONDS}
    con = contrasts(tab, cfg)
    st = strata_of(con["scenario"])
    res["blocks"][cfg] = {"drop": drop, "mean_drop": float(np.mean(list(drop.values()))),
                          **{k: boot(con[k], st, B=a.B) for k in ("placement", "conflict")}}
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)

print("full model margin:", "  ".join(f"{c}={v:+.2f}" for c, v in full.items()))
print(f"{'block':>12} {'mean drop':>9} {'d1o1 drop':>9} {'placement':>22} {'conflict':>22}")
for cfg, v in res["blocks"].items():
    p, c = v["placement"], v["conflict"]
    print(f"{cfg:>12} {v['mean_drop']:+9.2f} {v['drop']['d1o1']:+9.2f} "
          f"{p['est']:+7.2f} [{p['ci'][0]:+.2f},{p['ci'][1]:+.2f}] {c['est']:+7.2f} [{c['ci'][0]:+.2f},{c['ci'][1]:+.2f}]")
