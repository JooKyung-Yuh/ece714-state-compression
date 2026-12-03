"""Re-apply the judge to stored next-command rows (after a format-adapter change)."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sc.formats import to_hermes  # noqa: E402
from sc.judge import classify  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rows", required=True)
ap.add_argument("--data", required=True)
ap.add_argument("--call-format", required=True)
a = ap.parse_args()
recs = {(r["scenario_id"], r["cond"]): r for r in map(json.loads, open(a.data))}
rows = [json.loads(line) for line in open(a.rows)]
with open(a.rows, "w") as f:
    for r in rows:
        r.update(classify(to_hermes(r["text"], a.call_format), recs[(r["scenario_id"], r["cond"])]))
        f.write(json.dumps(r) + "\n")
print(a.rows, len(rows))
