"""Analyse next-command runs: per-cell error rates, categories, Delta contrasts, bootstrap, Holm.

Primary (pre-registered): sim4 vs orig, Delta_placement and Delta_conflict of the
sampled-mode error rate, Holm over the two. Everything else is secondary.
Margin contrasts use (orig - comp) so that positive = extra damage, like errors.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sc.stats import CONDS, boot, cell_table, contrasts, holm, strata_of  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)            # dir with <model>.jsonl and margin_<model>.jsonl
ap.add_argument("--out", required=True)
ap.add_argument("--B", type=int, default=10000)
ap.add_argument("--primary", default="sim4")
ap.add_argument("--data", default=None)             # scenario file, enables the lenient value metric
a = ap.parse_args()


def lenient(text, ref):
    """Post hoc: value of the target argument read by regex, ignoring JSON validity.

    Returns 'new', 'old' or 'none' for the first value of the target argument that
    follows the expected tool name.
    """
    m = re.search(r'"name"\s*:\s*"%s".*?"%s"\s*:\s*"?([^",}\s]+)' % (re.escape(ref["action"]), re.escape(ref["arg"])),
                  text, flags=re.S)
    if not m:
        return "none"
    v = m.group(1).strip().casefold()
    return "new" if v == ref["new"].casefold() else "old" if v == ref["old"].casefold() else "none"

rows, mrows = [], []
for f in sorted(glob.glob(os.path.join(a.runs, "*.jsonl"))):
    rs = [json.loads(line) for line in open(f)]
    (mrows if os.path.basename(f).startswith("margin_") else rows).extend(rs)
for r in rows:
    r["err"] = float(r["category"] != "correct")
    r["stale"] = float(r["category"] == "stale_value")
if a.data:
    refs = {}
    for line in open(a.data):
        d = json.loads(line)
        refs[d["scenario_id"]] = {"action": d["expected"]["name"], "arg": d["target_arg"], "old": d["old"], "new": d["new"]}
    for r in rows:
        v = lenient(r["text"], refs[r["scenario_id"]])
        r["len_err"] = float(v != "new")
        r["len_stale"] = float(v == "old")
for r in mrows:
    r["neg_margin"] = -r["margin"]                  # higher = worse, so contrasts read like errors

models = sorted({r["model"] for r in rows})
res = {"models": models, "cells": {}, "categories": {}, "contrasts": {}, "greedy_cells": {}}
for m in models:
    for mode, key in (("sample", "cells"), ("greedy", "greedy_cells")):
        sub = [r for r in rows if r["model"] == m and r["mode"] == mode]
        res[key][m] = {c: float(np.mean([r["err"] for r in sub if r["cond"] == c])) for c in CONDS}
    sub = [r for r in rows if r["model"] == m and r["mode"] == "sample"]
    res["categories"][m] = {c: dict(collections.Counter(r["category"] for r in sub if r["cond"] == c))
                            for c in CONDS}
mmodels = sorted({r["model"] for r in mrows})
res["margin_cells"] = {m: {c: float(np.mean([r["margin"] for r in mrows if r["model"] == m and r["cond"] == c]))
                           for c in CONDS} for m in mmodels}

samp = [r for r in rows if r["mode"] == "sample"]
gre = [r for r in rows if r["mode"] == "greedy"]
for metric, data, key in (("err", samp, "err"), ("stale", samp, "stale"), ("err_greedy", gre, "err"),
                          ("neg_margin", mrows, "neg_margin")) + ((("len_err", samp, "len_err"),
                                                                    ("len_stale", samp, "len_stale")) if a.data else ()):
    ms = sorted({r["model"] for r in data})
    if "orig" not in ms:
        continue
    tab = cell_table(data, key, ms)
    for m in ms:
        if m == "orig":
            continue
        con = contrasts(tab, m)
        st = strata_of(con["scenario"])
        res["contrasts"][f"{m}|{metric}"] = {k: boot(con[k], st, B=a.B) for k in ("placement", "conflict")}

pk = f"{a.primary}|err"
if pk in res["contrasts"]:
    adj = holm([res["contrasts"][pk]["placement"]["p"], res["contrasts"][pk]["conflict"]["p"]])
    res["primary_holm"] = {"placement": adj[0], "conflict": adj[1]}

os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)

# Compact human-readable summary
print("error rate (sampled) by condition:")
for m in models:
    print(f"  {m:8s}", "  ".join(f"{c}={res['cells'][m][c]:.3f}" for c in CONDS))
if res["margin_cells"]:
    print("mean margin log P(valid) - log P(earlier):")
    for m in mmodels:
        print(f"  {m:8s}", "  ".join(f"{c}={res['margin_cells'][m][c]:+.2f}" for c in CONDS))
print("contrasts vs orig (est [95% CI] p):")
for k, v in res["contrasts"].items():
    print(f"  {k:18s}", "  ".join(f"{n}={x['est']:+.4f} [{x['ci'][0]:+.4f},{x['ci'][1]:+.4f}] p={x['p']:.4f}"
                                  for n, x in v.items()))
if "primary_holm" in res:
    print("primary Holm-adjusted p:", res["primary_holm"])
