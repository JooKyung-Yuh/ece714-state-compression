"""Post hoc probes for shortcut checks, built from existing no-conflict (o=0) records.

late{d}:  the distractor statement (other field, earlier value) is moved to just
          before the final request, so the valid value is NOT the most recent
          number. A "copy the latest number" shortcut picks the distractor.
missing:  the valid statement is removed; the only number left is the distractor
          (other field). The right next step is to ask, not to call.
Lengths are not matched (these are probes, not the 2x2 design).
"""
import argparse
import json

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--min-idx", type=int, default=64)
ap.add_argument("--n-per-family", type=int, default=6)
ap.add_argument("--out", required=True)
a = ap.parse_args()

out = []
for line in open(a.data):
    r = json.loads(line)
    idx = int(r["scenario_id"].rsplit("-", 1)[1])
    if r["o"] != 0 or not a.min_idx <= idx < a.min_idx + a.n_per_family:
        continue
    msgs = r["messages"]
    d_pos = next(i for i, m in enumerate(msgs) if m["role"] == "user" and r["old"] in m["content"])
    v_pos = next(i for i, m in enumerate(msgs) if m["role"] == "user" and r["new"] in m["content"])
    d_ex, rest = msgs[d_pos:d_pos + 2], msgs[:d_pos] + msgs[d_pos + 2:]
    late = rest[:-1] + d_ex + rest[-1:]                     # distractor right before the request
    out.append({**r, "messages": late, "cond": f"late{r['d']}", "probe": "late"})
    if r["d"] == 0:
        miss = msgs[:v_pos] + msgs[v_pos + 2:]               # valid statement removed
        out.append({**r, "messages": miss, "cond": "missing", "probe": "missing"})
with open(a.out, "w") as f:
    for r in out:
        f.write(json.dumps(r) + "\n")
print(len(out), "records")
