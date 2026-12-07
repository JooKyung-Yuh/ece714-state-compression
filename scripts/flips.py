"""Post hoc: margin rank flips vs free-generation errors (greedy), per model and cell, joined by record.
flip = orig margin > 0 and compressed margin < 0. Errors split by category; 'unexplained' = greedy error on a
record whose compressed margin is still > 0 (the forced-prefix margin does not account for it)."""
import argparse
import collections
import json
import os

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)
ap.add_argument("--models", required=True)
a = ap.parse_args()


def margins(m):
    return {(r["scenario_id"], r["cond"]): r["margin"] for r in map(json.loads, open(os.path.join(a.runs, f"margin_{m}.jsonl")))}


m0 = margins("orig")
for m in a.models.split(","):
    mm, cnt = margins(m), collections.defaultdict(collections.Counter)
    for r in map(json.loads, open(os.path.join(a.runs, f"{m}.jsonl"))):
        if r["mode"] != "greedy":
            continue
        k, c = (r["scenario_id"], r["cond"]), cnt[r["cond"]]
        c["n"] += 1
        c[r["category"]] += 1
        c["flip"] += m0[k] > 0 and mm[k] < 0
        if r["category"] != "correct":
            c["err"] += 1
            c["err_margin_pos"] += mm[k] > 0
            c["err_flip"] += m0[k] > 0 and mm[k] < 0
    for cond in sorted(cnt):
        c = cnt[cond]
        cats = " ".join(f"{k}={c[k]}" for k in ("stale_value", "wrong_arg", "no_call", "format_error") if c[k])
        print(f"{m:>9} {cond} n={c['n']} flip={c['flip']} err={c['err']} [{cats}] err_with_flip={c['err_flip']} "
              f"err_margin_still_pos={c['err_margin_pos']}")
