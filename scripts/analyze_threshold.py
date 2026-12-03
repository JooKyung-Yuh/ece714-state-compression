"""Post hoc: is the compressed model's error pattern a threshold on the original margin?

1. Logit-scale contrasts: Delta_placement / Delta_conflict of logit(error rate) per
   cell (aggregated over scenarios), compressed minus original, scenario bootstrap.
2. Margin shift: compressed margin regressed on original margin + condition dummies.
3. Prediction: logistic model of the compressed model's per-sample error on the
   original model's margin of the same (scenario, condition), with and without
   condition dummies (likelihood-ratio test). If the dummies add little, the
   original margin alone predicts which conditions break first.
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sc.stats import CONDS, strata_of  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--runs", required=True)          # dir with <model>.jsonl and margin_<model>.jsonl
ap.add_argument("--comp", required=True)
ap.add_argument("--base", default="orig")
ap.add_argument("--B", type=int, default=2000)
ap.add_argument("--out", required=True)
a = ap.parse_args()


def load(name):
    return [json.loads(line) for line in open(os.path.join(a.runs, name))]


def err_table(model):
    """{(scenario, cond): mean sampled error}."""
    acc = {}
    for r in load(f"{model}.jsonl"):
        if r["mode"] == "sample":
            acc.setdefault((r["scenario_id"], r["cond"]), []).append(float(r["category"] != "correct"))
    return {k: float(np.mean(v)) for k, v in acc.items()}


def logit_contrasts(eb, ec, sids, idx):
    """Logit-scale Delta for the scenarios in idx (0.5 smoothing per cell)."""
    lg = {}
    for c in CONDS:
        for m, e in (("b", eb), ("c", ec)):
            p = (sum(e[(sids[i], c)] for i in idx) + 0.5) / (len(idx) + 1.0)
            lg[(m, c)] = np.log(p / (1 - p))
    d = {c: lg[("c", c)] - lg[("b", c)] for c in CONDS}
    return (0.5 * ((d["d1o0"] - d["d0o0"]) + (d["d1o1"] - d["d0o1"])),
            0.5 * ((d["d0o1"] - d["d0o0"]) + (d["d1o1"] - d["d1o0"])))


def logistic(X, y, iters=50):
    """Newton-Raphson logistic regression; returns (coef, log-likelihood)."""
    w = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (y - p)
        H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-8 * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-8:
            break
    p = np.clip(1 / (1 + np.exp(-X @ w)), 1e-12, 1 - 1e-12)
    return w, float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


eb, ec = err_table(a.base), err_table(a.comp)
mb = {(r["scenario_id"], r["cond"]): r["margin"] for r in load(f"margin_{a.base}.jsonl")}
mc = {(r["scenario_id"], r["cond"]): r["margin"] for r in load(f"margin_{a.comp}.jsonl")}
sids = sorted({s for s, _ in eb} & {s for s, _ in ec} & {s for s, _ in mb})
res = {"comp": a.comp, "n_scenarios": len(sids)}

# 1. logit-scale contrasts with stratified scenario bootstrap
est = logit_contrasts(eb, ec, sids, range(len(sids)))
rng = np.random.default_rng(0)
groups = [np.where(strata_of(sids) == g)[0] for g in np.unique(strata_of(sids))]
bs = np.array([logit_contrasts(eb, ec, sids, np.concatenate([rng.choice(g, len(g)) for g in groups]))
               for _ in range(a.B)])
res["logit"] = {k: {"est": float(est[i]), "ci": np.percentile(bs[:, i], [2.5, 97.5]).tolist()}
                for i, k in enumerate(("placement", "conflict"))}

# 2. margin shift: m_c = a + b * m_b + condition dummies
keys = [(s, c) for s in sids for c in CONDS if (s, c) in mc]
D = np.array([[c == k for k in CONDS[1:]] for _, c in keys], float)
X = np.column_stack([np.ones(len(keys)), [mb[k] for k in keys], D])
coef, *_ = np.linalg.lstsq(X, np.array([mc[k] for k in keys]), rcond=None)
res["margin_shift"] = dict(zip(["intercept", "slope_on_base"] + [f"dummy_{c}" for c in CONDS[1:]],
                               map(float, coef)))

# 3. per-sample error ~ base margin (+ condition dummies)
ys, xm, xd = [], [], []
for r in load(f"{a.comp}.jsonl"):
    k = (r["scenario_id"], r["cond"])
    if r["mode"] == "sample" and k in mb:
        ys.append(float(r["category"] != "correct"))
        xm.append(mb[k])
        xd.append([r["cond"] == c for c in CONDS[1:]])
y, xm, xd = np.array(ys), np.array(xm), np.array(xd, float)
w0, ll0 = logistic(np.column_stack([np.ones(len(y)), xm]), y)
w1, ll1 = logistic(np.column_stack([np.ones(len(y)), xm, xd]), y)
wc, llc = logistic(np.column_stack([np.ones(len(y)), xd]), y)
lr = 2 * (ll1 - ll0)
res["prediction"] = {"n": int(len(y)), "margin_only": {"coef": w0.tolist(), "ll": ll0},
                     "margin_plus_cond": {"coef": w1.tolist(), "ll": ll1},
                     "cond_only": {"ll": llc}, "lr_cond_given_margin": lr,
                     "p_cond_given_margin": float(stats.chi2.sf(lr, 3)),
                     "lr_margin_given_cond": 2 * (ll1 - llc),
                     "p_margin_given_cond": float(stats.chi2.sf(2 * (ll1 - llc), 1))}
# predicted vs observed cell error from the margin-only model
p0 = 1 / (1 + np.exp(-(w0[0] + w0[1] * xm)))
cells = [r["cond"] for r in load(f"{a.comp}.jsonl") if r["mode"] == "sample"
         and (r["scenario_id"], r["cond"]) in mb]
res["cells_obs_vs_pred"] = {c: [float(y[np.array(cells) == c].mean()), float(p0[np.array(cells) == c].mean())]
                            for c in CONDS}
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)
print(json.dumps(res, indent=1))
