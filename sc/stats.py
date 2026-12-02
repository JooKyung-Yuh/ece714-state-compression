"""Scenario-level contrasts, stratified scenario bootstrap and Holm correction (proposal App. B)."""
import numpy as np

CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]


def cell_table(rows, value_key, models):
    """{model: {scenario: {cond: mean value over replicates}}} for the given rows."""
    acc = {}
    for r in rows:
        if r["model"] not in models:
            continue
        acc.setdefault(r["model"], {}).setdefault(r["scenario_id"], {}).setdefault(r["cond"], []).append(r[value_key])
    return {m: {s: {c: float(np.mean(v)) for c, v in cs.items()} for s, cs in ss.items()} for m, ss in acc.items()}


def contrasts(tab, comp, base="orig"):
    """Per-scenario Delta_placement and Delta_conflict of `comp` relative to `base` (eqs. 1-2)."""
    sids = sorted(set(tab[comp]) & set(tab[base]))
    out = {"scenario": sids, "placement": [], "conflict": []}
    for s in sids:
        e = {c: tab[comp][s][c] - tab[base][s][c] for c in CONDS}   # compression-induced change per cell
        out["placement"].append(0.5 * ((e["d1o0"] - e["d0o0"]) + (e["d1o1"] - e["d0o1"])))
        out["conflict"].append(0.5 * ((e["d0o1"] - e["d0o0"]) + (e["d1o1"] - e["d1o0"])))
    out["placement"] = np.array(out["placement"])
    out["conflict"] = np.array(out["conflict"])
    return out


def strata_of(sids):
    """Template family of each scenario id ('<family>-<idx>')."""
    return np.array([s.rsplit("-", 1)[0] for s in sids])


def boot(x, strata, B=10000, seed=0):
    """Stratified scenario bootstrap: percentile CI and studentized null-centred two-sided p."""
    rng = np.random.default_rng(seed)
    groups = [np.where(strata == g)[0] for g in np.unique(strata)]
    est = x.mean()

    def se_of(v_idx):
        v = x[v_idx]
        return v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else np.nan

    se = se_of(np.arange(len(x)))
    t_obs = est / se if se > 0 else 0.0
    means, ts = np.empty(B), np.empty(B)
    for b in range(B):
        idx = np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups])  # keep family counts
        means[b] = x[idx].mean()
        s = se_of(idx)
        ts[b] = (means[b] - est) / s if s > 0 else 0.0                  # centred at the null
    lo, hi = np.percentile(means, [2.5, 97.5])
    p = float(np.mean(np.abs(ts) >= abs(t_obs))) if se > 0 else 1.0
    return {"est": float(est), "ci": [float(lo), float(hi)], "se": float(se), "p": p, "n": int(len(x))}


def holm(pvals):
    """Holm-adjusted p-values, same order as input."""
    order = np.argsort(pvals)
    m = len(pvals)
    adj, run = np.empty(m), 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * pvals[i])
        adj[i] = min(1.0, run)
    return adj.tolist()
