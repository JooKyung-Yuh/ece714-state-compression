"""Post hoc: accuracy of two surface heuristics on each 2x2 cell (no model).
last_slot: the last value given for the target slot (o=0: only V fills it; o=1: whichever of D and V comes last).
last_number: the last 4+ digit number anywhere in the dialogue (before the final request is answered)."""
import argparse
import collections
import json
import re

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
a = ap.parse_args()
acc = collections.defaultdict(lambda: collections.Counter())
for line in open(a.data):
    r = json.loads(line)
    text = "\n".join(m["content"] for m in r["messages"] if m["role"] != "system")
    pos_new, pos_old = text.rfind(r["new"]), text.rfind(r["old"])
    last_slot = r["new"] if r["o"] == 0 or pos_new > pos_old else r["old"]
    nums = re.findall(r"\d{4,}", text)
    acc[r["cond"]]["n"] += 1
    acc[r["cond"]]["last_slot"] += last_slot == r["new"]
    acc[r["cond"]]["last_number"] += bool(nums) and nums[-1] == r["new"]
    acc[r["cond"]]["old_after_new"] += pos_old > pos_new
for c in sorted(acc):
    n = acc[c]["n"]
    print(c, n, " ".join(f"{k}={acc[c][k] / n:.3f}" for k in ("last_slot", "last_number", "old_after_new")))
