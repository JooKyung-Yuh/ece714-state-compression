"""Paper-style figures for the talk, computed from per-scenario result files.

usage: python talk/paper_figs.py DATA_DIR
DATA_DIR holds copies of the server run dirs: hold/, seed1/, m2_q14/, m2_q25/, m2_granite/, m2_h2m/, probe_full/.
Summary json files come from results/. All intervals are 95% scenario-bootstrap percentile intervals (2,000).
Writes talk/figs/p*.png (data) and talk/figs/k*.png (concept diagrams, no data).
"""
import json
import os
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, OUT = os.path.join(ROOT, "results"), os.path.join(ROOT, "talk", "figs")
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data_cache")
os.makedirs(OUT, exist_ok=True)

for f in ("Times New Roman.ttf", "Times New Roman Bold.ttf", "Times New Roman Italic.ttf"):
    fp = os.path.join("/System/Library/Fonts/Supplemental", f)
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
plt.rcParams.update({
    "font.family": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix", "font.size": 13,
    "axes.titlesize": 14, "axes.labelsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12, "legend.fontsize": 12,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 1.0, "axes.edgecolor": "#222222",
    "xtick.major.width": 0.8, "ytick.major.width": 0.8, "xtick.major.size": 3, "ytick.major.size": 3,
    "axes.grid": True, "grid.color": "#E6E6E6", "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300})
# method colours follow the tab10 family; near = open marker, far = filled marker of the same colour
C_ORIG, C_BI, C_MAP, C_WANDA, C_AWQ, C_NF4 = "#111111", "#1f77b4", "#7b3fa0", "#d62728", "#2ca02c", "#e69f00"
NEAR, FAR = "#111111", "#111111"
C_PRUNE, C_QUANT = C_BI, C_AWQ
CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]
RNG = np.random.default_rng(0)
B = 2000


def color_of(label):
    for key, c in (("orig", C_ORIG), ("BI", C_BI), ("Map", C_MAP), ("block", C_MAP), ("Wanda", C_WANDA),
                   ("AWQ", C_AWQ), ("NF4", C_NF4)):
        if key in label:
            return c
    return C_ORIG


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def load_res(name):
    return json.load(open(os.path.join(RES, name)))


# ---------------------------------------------------------------- per-scenario data
def margins(d, m):
    """{scenario: [m_d0o0, m_d0o1, m_d1o0, m_d1o1]} from DATA/d/margin_m.jsonl."""
    x = defaultdict(dict)
    for r in map(json.loads, open(os.path.join(DATA, d, f"margin_{m}.jsonl"))):
        x[r["scenario_id"]][r["cond"]] = r["margin"]
    return {s: [v[c] for c in CONDS] for s, v in x.items() if all(c in v for c in CONDS)}


def errors(d, m, exclude=()):
    """{scenario: [err rate per cond]} from sampled generation records (greedy records skipped)."""
    x = defaultdict(lambda: defaultdict(list))
    for r in map(json.loads, open(os.path.join(DATA, d, f"{m}.jsonl"))):
        if r["family"] not in exclude and r.get("mode", "sample") == "sample":
            x[r["scenario_id"]][r["cond"]].append(r["category"] != "correct")
    return x


def near_far_change(d, m, base="orig"):
    """% change of mean near / far margin vs base, with bootstrap CIs over scenarios."""
    o, x = margins(d, base), margins(d, m)
    s = sorted(set(o) & set(x))
    O, X = np.array([o[k] for k in s]), np.array([x[k] for k in s])

    def stat(idx):
        on, of = O[idx, :2].mean(), O[idx, 2:].mean()
        return 100 * (X[idx, :2].mean() / on - 1), 100 * (X[idx, 2:].mean() / of - 1)

    est = stat(np.arange(len(s)))
    bs = np.array([stat(RNG.integers(0, len(s), len(s))) for _ in range(B)])
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return {"near": (est[0], lo[0], hi[0]), "far": (est[1], lo[1], hi[1]), "n": len(s)}


def nll_delta_8b():
    """WikiText NLL increase over orig for Qwen3-8B models (HF scale; vLLM runs shifted, as in figures.py)."""
    gen = load_res("general.json")
    for f in ("general_wanda.json", "general_wanda30.json", "general_wanda60.json"):
        gen.update(load_res(f))
    v0 = load_res("general_vllm_orig.json")["orig"]["wiki_nll"]
    for q in ("awq", "nf4"):
        gen[q] = {"wiki_nll": load_res(f"general_vllm_{q}.json")[q]["wiki_nll"] - v0 + gen["orig"]["wiki_nll"]}
    for k in (1, 2):
        gen[f"map{k}"] = load_res(f"general_map{k}.json")[f"map{k}"]
    return {m: v["wiki_nll"] - gen["orig"]["wiki_nll"] for m, v in gen.items()}


# ---------------------------------------------------------------- shared plot pieces
def near_far_rows(ax, rows, xlabel, xlim=None):
    """Horizontal dot-and-interval plot: one row per model; near = open circle, far = filled circle."""
    for i, (lab, r) in enumerate(rows):
        y, col = len(rows) - 1 - i, color_of(lab)
        for key, dy, face in (("near", 0.17, "white"), ("far", -0.17, col)):
            e, lo, hi = r[key]
            ax.plot([lo, hi], [y + dy, y + dy], color=col, lw=2.0, solid_capstyle="butt")
            ax.plot(e, y + dy, "o", mfc=face, mec=col, mew=1.3, ms=6.5, zorder=3)
    ax.set_yticks(range(len(rows)), [lab for lab, _ in rows][::-1])
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color="#222222", lw=0.8)
    ax.set_xlabel(xlabel)
    if xlim:
        ax.set_xlim(*xlim)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.plot([], [], "o", mfc="white", mec="#222222", mew=1.3, color="#222222", label="near (valid value ≈130 tokens back)")
    ax.plot([], [], "o", color="#222222", label="far (valid value ≈2,050 tokens back)")


def placement(d, m, base="orig"):
    """Delta-placement: extra margin loss at far vs near, averaged over conflict / no-conflict."""
    sys.path.insert(0, ROOT)
    from sc.stats import boot, strata_of
    o, x = margins(d, base), margins(d, m)
    s = sorted(set(o) & set(x))
    drop = np.array([o[k] for k in s]) - np.array([x[k] for k in s])
    dp = 0.5 * ((drop[:, 2] - drop[:, 0]) + (drop[:, 3] - drop[:, 1]))
    r = boot(dp, strata_of(s), B=B, seed=0)
    return r["est"], r["ci"][0], r["ci"][1]


def finish(ax, loc="lower left", ncol=1):
    ax.legend(frameon=False, loc=loc, ncol=ncol, handletextpad=0.3, borderaxespad=0.2)


def legend_top(ax, ncol=2):
    """Legend centred below the axes, as in the reference paper."""
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=ncol, handletextpad=0.4, columnspacing=1.6)


# ---------------------------------------------------------------- data figures
NAMES_8B = [("BI-1", "sim1"), ("Map-2", "map2"), ("Wanda 50%", "wanda50"), ("AWQ 4-bit", "awq"), ("NF4 4-bit", "nf4")]
XL_CHANGE = "change in mean margin vs. original (%)"


def open_closed(ax, x, r, col, dx=0.14, label=True):
    """near (open) and far (filled) points with 95% CI at x - dx and x + dx."""
    for key, d, face in (("near", -dx, "white"), ("far", dx, col)):
        e, lo, hi = r[key]
        ax.errorbar(x + d, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=6, mfc=face, mec=col, mew=1.3, color=col,
                    elinewidth=1.9, capsize=0)


def near_far_legend(target, **kw):
    h = [plt.Line2D([], [], ls="", marker="o", mfc="white", mec="#222222", mew=1.3, ms=6.5),
         plt.Line2D([], [], ls="", marker="o", color="#222222", ms=6.5)]
    target.legend(h, ["near (valid value ≈130 tokens back)", "far (valid value ≈2,050 tokens back)"], ncol=2,
                  handletextpad=0.3, columnspacing=1.6, **kw)


def fig_teaser():
    nll = nll_delta_8b()
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for j, (lab, m) in enumerate(NAMES_8B):
        open_closed(ax, j, near_far_change("hold", m), color_of(lab))
    ax.axhline(0, color="#222222", lw=0.8)
    ax.set_xticks(range(len(NAMES_8B)), [f"{lab}\nΔNLL {nll[m]:+.2f}" for lab, m in NAMES_8B])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel(XL_CHANGE)
    near_far_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.24))
    save(fig, "p01_teaser.png")


def fig_error_cells():
    cells = ["near", "near + stale", "far", "far + stale"]
    models = [("original", "orig", "-"), ("BI-1", "sim1", "--"), ("Map-2", "map2", "-."), ("Wanda 50%", "wanda50", "--"),
              ("AWQ 4-bit", "awq", ":")]
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    for j, (lab, m, ls) in enumerate(models):
        e = errors("hold", m)
        mat = np.array([[np.mean(e[s][c]) for c in CONDS] for s in e if all(c in e[s] for c in CONDS)])
        est = mat.mean(0)
        bs = np.array([mat[RNG.integers(0, len(mat), len(mat))].mean(0) for _ in range(B)])
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        col, x = color_of(lab), np.arange(4) + (j - 2) * 0.12
        ax.errorbar(x, 100 * est, yerr=[100 * (est - lo), 100 * (hi - est)], fmt="o", ms=5, color=col, mfc=col,
                    elinewidth=1.8, capsize=0, label=lab)
    ax.set_xticks(range(4), cells)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("wrong tool-call argument (%)")
    ax.set_ylim(0, None)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=5, handletextpad=0.2, columnspacing=1.2)
    save(fig, "p02_error_cells.png")


def fig_nll():
    nll = nll_delta_8b()
    pts = [("BI-1", "sim1"), ("BI-2", "sim2"), ("BI-3", "sim3"), ("BI-4", "sim4"), ("Map-1", "map1"),
           ("Map-2", "map2"), ("Wanda 30%", "wanda30"), ("Wanda 50%", "wanda50"), ("Wanda 60%", "wanda60"),
           ("AWQ", "awq"), ("NF4", "nf4")]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for lab, m in pts:
        r, col = near_far_change("hold", m), color_of(lab)
        ax.plot([nll[m]] * 2, [r["near"][0], r["far"][0]], color=col, lw=0.7, alpha=0.6)
        for key, face in (("near", "white"), ("far", col)):
            e, lo, hi = r[key]
            ax.errorbar(nll[m], e, yerr=[[e - lo], [hi - e]], fmt="o", ms=5.5, mfc=face, mec=col, mew=1.2,
                        color=col, elinewidth=1.6, capsize=0)
        off = {"Map-1": (5, 4), "AWQ": (5, -9), "NF4": (5, 2)}.get(lab, (5, -4))
        ax.annotate(lab, (nll[m], r["far"][0]), xytext=off, textcoords="offset points", fontsize=11, color=col)
    ax.axhline(0, color="#222222", lw=0.8)
    ax.set_xlabel("WikiText NLL increase over original (nats / token)")
    ax.set_ylabel(XL_CHANGE)
    near_far_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    save(fig, "p03_nll.png")


def fig_resid():
    lm = load_res("linear_map.json")
    keys = [("BI-1", "sim1"), ("BI-2", "sim2"), ("BI-4", "sim4"), ("BI-4 + healing", "sim4_heal"),
            ("Map-1", "map1"), ("Map-2", "map2"), ("random 4 blocks", "rand4_3"), ("Wanda 30%", "wanda30"),
            ("Wanda 50%", "wanda50"), ("AWQ 4-bit", "awq")]
    keys = [(a, b) for a, b in keys if b in lm]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for i, (lab, m) in enumerate(keys):
        y, col = len(keys) - 1 - i, color_of(lab)
        e, (lo, hi) = lm[m]["far_minus_near_resid"], lm[m]["ci"]
        ax.plot([lo, hi], [y, y], color=col, lw=2.0)
        ax.plot(e, y, "o", color=col, ms=6)
    ax.set_yticks(range(len(keys)), [k[0] for k in keys][::-1])
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color="#222222", lw=0.8)
    ax.set_xlabel("far − near residual $\\bar r(\\mathrm{far}) - \\bar r(\\mathrm{near})$ (nats)")
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    save(fig, "p04_resid.png")


def fig_models():
    groups = [("Qwen3-8B", "hold", [("BI-1", "sim1"), ("Map-2", "map2"), ("Wanda 50%", "wanda50"),
                                     ("AWQ", "awq"), ("NF4", "nf4")]),
              ("Qwen3-8B, seed 2", "seed1", [("BI-1", "sim1"), ("Map-1", "map1"), ("Wanda 50%", "wanda50"),
                                             ("AWQ", "awq"), ("NF4", "nf4")]),
              ("Qwen3-14B", "m2_q14", [("BI-1", "bi1"), ("Map-2", "map2"), ("Wanda 50%", "wanda50")]),
              ("Qwen2.5-7B", "m2_q25", [("BI-1", "sim1"), ("Map-1", "hist1"), ("Wanda 50%", "wanda50"),
                                        ("AWQ", "awq")]),
              ("Granite-3.3-8B", "m2_granite", [("BI-1", "sim1"), ("Map-1", "relmap1"), ("Wanda 50%", "wanda50")]),
              ("Hermes-2-Pro-7B", "m2_h2m", [("BI-1", "sim1"), ("Wanda 50%", "wanda50")])]
    fig, axes = plt.subplots(2, 3, figsize=(7.6, 5.0))
    for ax, (g, d, items) in zip(axes.flat, groups):
        for j, (lab, m) in enumerate(items):
            e, lo, hi = placement(d, m)
            col = color_of(lab)
            ax.errorbar(j, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=6, color=col, elinewidth=2.0, capsize=0)
        ax.axhline(0, color="#222222", lw=0.8)
        ax.set_xticks(range(len(items)), [a for a, _ in items], rotation=45, ha="right", rotation_mode="anchor")
        ax.grid(axis="x", visible=False)
        ax.set_xlim(-0.6, len(items) - 0.4)
        ax.set_title(g, fontsize=14)
    for ax in axes[:, 0]:
        ax.set_ylabel("Δplacement (nats)")
    fig.tight_layout(w_pad=1.0, h_pad=1.2)
    save(fig, "p05_models.png")


def fig_probe():
    names = [("original", "orig"), ("AWQ 4-bit", "awq"), ("Wanda 50%", "wanda50"), ("BI-4", "sim4"),
             ("RR-4", "rr4")]
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    for j, (lab, m) in enumerate(names):
        x = defaultdict(lambda: defaultdict(list))
        for r in map(json.loads, open(os.path.join(DATA, "probe_full", f"{m}.jsonl"))):
            if r["family"] != "trv_checkin" and r["cond"] in ("late0", "late1"):
                x[r["scenario_id"]][r["cond"]].append(r["category"] == "correct")
        mat = np.array([[np.mean(v["late0"]), np.mean(v["late1"])] for v in x.values() if len(v) == 2])
        est = mat.mean(0)
        bs = np.array([mat[RNG.integers(0, len(mat), len(mat))].mean(0) for _ in range(B)])
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        r = {"near": (est[0], lo[0], hi[0]), "far": (est[1], lo[1], hi[1])}
        open_closed(ax, j, r, color_of(lab) if lab != "RR-4" else "#7f7f7f")
    ax.set_xticks(range(len(names)), [a for a, _ in names])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("probe accuracy")
    ax.set_ylim(0, 1)
    near_far_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    save(fig, "p06_probe.png")


def fig_distance():
    """Means only: the margin files carry no per-record distance; bins as in scripts/figures.py."""
    d = load_res("dist.json")
    x = np.array(d["bins"]) + 250
    lines = [("original", "orig", "-"), ("BI-1", "sim1", "--"), ("BI-4", "sim4", "-."), ("Wanda 50%", "wanda50", "--"),
             ("AWQ 4-bit", "awq", ":")]
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 2.8), sharey=True)
    for ax, o, title in ((axes[0], "0", "without stale value"), (axes[1], "1", "with stale value")):
        for lab, m, ls in lines:
            y, col = d["margin"][m][o], color_of(lab)
            if lab == "BI-1":
                col = "#6baed6"
            ax.plot(x[:6], y[:6], ls=ls, color=col, lw=2.4 if lab == "original" else 2.0, label=lab)
            ax.plot(x[5:], y[5:], ":", color=col, lw=1.0, alpha=0.6)
        ax.axhline(0, color="#222222", lw=0.6)
        ax.set_title(title)
        ax.set_xlabel("tokens from valid value to the call")
        ax.set_xticks([0, 1000, 2000, 3000], ["0", "1k", "2k", "3k"])
    axes[0].set_ylabel("mean margin (nats)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=5, handlelength=2.6)
    save(fig, "p07_distance.png")


def fig_sublayer():
    a = load_res("a1_hold.json")
    fig, ax = plt.subplots(figsize=(4.4, 3.6))
    for k, v in a.items():
        attn = k.endswith("a")
        col = C_WANDA if attn else C_BI
        ax.plot(v["pilot_rel"], v["hold_rel"], "o" if attn else "s", ms=6, color=col)
        if abs(v["hold_rel"]) > 0.1:
            ax.annotate(f"{k[:-1]} {'attn' if attn else 'MLP'}", (v["pilot_rel"], v["hold_rel"]),
                        xytext=(-46, 4) if k == "20m" else (5, 2), textcoords="offset points", fontsize=11)
    lim = [-0.1, 0.5]
    ax.plot(lim, lim, color="#999999", lw=0.8, ls="--")
    ax.set_xlim(*lim); ax.set_ylim(*lim)
    ax.set_xlabel("pilot: relative far − near loss")
    ax.set_ylabel("held-out: relative far − near loss")
    ax.plot([], [], "o", ls="", color=C_WANDA, label="attention sublayer")
    ax.plot([], [], "s", ls="", color=C_BI, label="MLP sublayer")
    ax.legend(loc="upper left")
    save(fig, "p08_sublayer.png")


def fig_map_vs_bi():
    groups = [("Qwen3-8B\n1 block", "hold", "sim1", "map1"), ("Qwen3-8B\n2 blocks", "hold", "sim2", "map2"),
              ("Qwen3-14B\n2 blocks", "m2_q14", "bi2", "map2"), ("Qwen2.5-7B\n1 block", "m2_q25", "sim1", "hist1"),
              ("Qwen2.5-7B\n2 blocks", "m2_q25", "sim2", "hist2")]
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    for j, (g, d, bi, mp) in enumerate(groups):
        open_closed(ax, j - 0.2, near_far_change(d, bi), C_BI, dx=0.08)
        open_closed(ax, j + 0.2, near_far_change(d, mp), C_MAP, dx=0.08)
    ax.axhline(0, color="#222222", lw=0.8)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel(XL_CHANGE)
    h = [plt.Line2D([], [], ls="", marker="o", color=C_BI, ms=6), plt.Line2D([], [], ls="", marker="o", color=C_MAP, ms=6),
         plt.Line2D([], [], ls="", marker="o", mfc="white", mec="#222222", mew=1.3, ms=6),
         plt.Line2D([], [], ls="", marker="o", color="#222222", ms=6)]
    ax.legend(h, ["BI", "Map", "near", "far"], loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4)
    save(fig, "p09_map_vs_bi.png")


GRANITE_NLL = {"orig": 1.957, "blk0": 8.605, "relmap1": 2.380, "blk2": 2.409, "blk3": 2.010, "blk4": 2.143,
               "sim1": 1.990, "wanda50": 2.540}  # WikiText NLL, docs/LOG.md 2026-12-08 entries


def fig_granite():
    items = [("block 0", "blk0"), ("block 1\n(Map)", "relmap1"), ("block 2", "blk2"), ("block 3", "blk3"),
             ("block 4", "blk4"), ("BI\n(block 26)", "sim1"), ("Wanda\n50%", "wanda50")]
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    for j, (lab, m) in enumerate(items):
        col = C_BI if "BI" in lab else C_WANDA if "Wanda" in lab else C_MAP
        open_closed(ax, j, near_far_change("m2_granite", m), col)
    ax.axhline(0, color="#222222", lw=0.8)
    ax.set_xticks(range(len(items)), [f"{lab}\nNLL {GRANITE_NLL[m]:.2f}" for lab, m in items])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel(XL_CHANGE)
    near_far_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.33))
    save(fig, "p10_granite.png")


def fig_wanda_split():
    models = [("Qwen3-8B", "hold"), ("Qwen3-14B", "m2_q14"), ("Qwen2.5-7B", "m2_q25")]
    parts = [("all", "wanda50"), ("attention\nonly", "wanda50_attn"), ("MLP\nonly", "wanda50_mlp")]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.8), sharey=True)
    for ax, (name, d) in zip(axes, models):
        for j, (lab, m) in enumerate(parts):
            open_closed(ax, j, near_far_change(d, m), C_WANDA)
        ax.axhline(0, color="#222222", lw=0.6)
        ax.set_xticks(range(3), [p[0] for p in parts])
        ax.grid(axis="x", visible=False)
        ax.set_xlim(-0.5, 2.5)
        ax.set_title(name)
    axes[0].set_ylabel(XL_CHANGE)
    near_far_legend(fig, loc="upper center", bbox_to_anchor=(0.5, -0.06))
    save(fig, "p11_wanda_split.png")


def fig_lens():
    lens = load_res("lens_models.json")
    fig, ax = plt.subplots(figsize=(5.8, 2.9))
    for (name, v), col, ls in zip(lens.items(), ("#111111", C_BI, C_WANDA), ("-", "--", "-.")):
        y = np.array(v["d0o0"])
        ax.plot(np.arange(len(y)) / (len(y) - 1), y, color=col, ls=ls, lw=2.0, label=name)
    ax.axhline(0, color="#222222", lw=0.6)
    ax.set_xlabel("relative depth (block / number of blocks)")
    ax.set_ylabel("logit-lens margin, near (nats)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, handlelength=2.6)
    save(fig, "p12_lens.png")


def shade_worse(ax, label="worse", xpos=0.01):
    lo = ax.get_ylim()[0]
    ax.axhspan(lo, 0, color="#d62728", alpha=0.06, zorder=0)
    ax.set_ylim(lo, ax.get_ylim()[1])
    ax.text(xpos, -2.5, f"↓ {label}", transform=ax.get_yaxis_transform(), ha="left", va="top", color="#a02020",
            fontsize=15)


def fig_teaser_wide():
    """Dumbbell: near (open) -> far (filled) per method, far value labelled in the figure."""
    nll = nll_delta_8b()
    fig, ax = plt.subplots(figsize=(12.0, 6.0))
    for j, (lab, m) in enumerate(NAMES_8B):
        r, col = near_far_change("hold", m), color_of(lab)
        n, f = r["near"][0], r["far"][0]
        ax.plot([j - 0.17, j + 0.17], [n, f], color=col, lw=3.0, alpha=0.55, zorder=2)
        for key, d, face in (("near", -0.17, "white"), ("far", 0.17, col)):
            e, lo, hi = r[key]
            ax.errorbar(j + d, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=11, mfc=face, mec=col, mew=2.4, color=col,
                        elinewidth=2.6, capsize=0, zorder=3)
        ax.annotate(f"far {f:+.0f}%".replace("-", "−"), (j + 0.17, f), xytext=(12, -4), textcoords="offset points", fontsize=15,
                    color=col, fontweight="bold", va="center")
    ax.axhline(0, color="#222222", lw=1.2)
    ax.set_xticks(range(len(NAMES_8B)), [f"{lab}\nΔNLL {nll[m]:+.2f}" for lab, m in NAMES_8B], fontsize=15)
    ax.set_xlim(-0.6, len(NAMES_8B) - 0.2)
    ax.tick_params(axis="y", labelsize=14)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("margin change vs. original (%)", fontsize=15)
    shade_worse(ax, "worse: model loses confidence in the valid value")
    near_far_legend(ax, loc="upper left", fontsize=14)
    save(fig, "p01w_teaser.png")


def fig_error_wide():
    """Connected dot plot over the four cells; original and BI-1 emphasised, others grey."""
    cells = ["near", "near + stale", "far", "far + stale"]
    models = [("AWQ 4-bit", "awq"), ("Map-2", "map2"), ("Wanda 50%", "wanda50"), ("original", "orig"), ("BI-1", "sim1")]
    fig, ax = plt.subplots(figsize=(12.0, 6.0))
    for lab, m in models:
        e = errors("hold", m)
        mat = np.array([[np.mean(e[s][c]) for c in CONDS] for s in e if all(c in e[s] for c in CONDS)])
        est = mat.mean(0)
        bs = np.array([mat[RNG.integers(0, len(mat), len(mat))].mean(0) for _ in range(B)])
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        key = lab in ("original", "BI-1")
        col = color_of(lab) if key or lab != "AWQ 4-bit" else C_AWQ
        col = col if key else "#9a9a9a"
        lw, ms = (3.2, 11) if key else (1.8, 7)
        ax.errorbar(range(4), 100 * est, yerr=[100 * (est - lo), 100 * (hi - est)], fmt="-o", ms=ms, lw=lw,
                    color=col, elinewidth=lw * 0.8, capsize=0, zorder=3 if key else 2)
        ax.annotate(lab, (3, 100 * est[3]), xytext=(14, 0), textcoords="offset points", va="center",
                    fontsize=15 if key else 13, color=col, fontweight="bold" if key else "normal")
        if key:
            ax.annotate(f"{100 * est[3]:.1f}%", (3, 100 * est[3]), xytext=(-14, 12 if lab == "BI-1" else -18),
                        textcoords="offset points", ha="right", fontsize=15, color=col, fontweight="bold")
    ax.axvspan(1.5, 3.5, color="#d62728", alpha=0.05, zorder=0)
    ax.text(2.5, 0.02, "valid value ≈2,050 tokens back", transform=ax.get_xaxis_transform(), ha="center",
            va="bottom", fontsize=14, color="#a02020")
    ax.set_xticks(range(4), cells, fontsize=15)
    ax.set_xlim(-0.3, 3.9)
    ax.tick_params(axis="y", labelsize=14)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("wrong tool-call argument (%)", fontsize=15)
    ax.set_ylim(0, 45)
    save(fig, "p02w_error_cells.png")


def fig_nll_wide():
    """NLL vs margin change; only BI-1 and Wanda 30% (same NLL, different far loss) in colour."""
    nll = nll_delta_8b()
    pts = [("BI-2", "sim2"), ("BI-3", "sim3"), ("BI-4", "sim4"), ("Map-1", "map1"), ("Map-2", "map2"),
           ("Wanda 50%", "wanda50"), ("Wanda 60%", "wanda60"), ("AWQ", "awq"), ("NF4", "nf4"),
           ("BI-1", "sim1"), ("Wanda 30%", "wanda30")]
    fig, ax = plt.subplots(figsize=(12.0, 6.0))
    for lab, m in pts:
        r = near_far_change("hold", m)
        key = lab in ("BI-1", "Wanda 30%")
        col = color_of(lab) if key else "#b0b0b0"
        ms, mew, lw = (12, 2.4, 2.6) if key else (7, 1.4, 1.4)
        ax.plot([nll[m]] * 2, [r["near"][0], r["far"][0]], color=col, lw=lw, alpha=0.7, zorder=3 if key else 1)
        for k2, face in (("near", "white"), ("far", col)):
            e, lo, hi = r[k2]
            ax.errorbar(nll[m], e, yerr=[[e - lo], [hi - e]], fmt="o", ms=ms, mfc=face, mec=col, mew=mew,
                        color=col, elinewidth=lw, capsize=0, zorder=4 if key else 2)
        if key:
            f = r["far"][0]
            ax.annotate(f"{lab}: far " + f"{f:+.0f}%".replace("-", "−") + f"  (ΔNLL {nll[m]:+.2f})", (nll[m], f), xytext=(16, 0),
                        textcoords="offset points", va="center", fontsize=16, color=col, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=6)
    ax.axhline(0, color="#222222", lw=1.2)
    ax.set_xlabel("WikiText NLL increase over original (nats / token)", fontsize=15)
    ax.set_ylabel("margin change vs. original (%)", fontsize=15)
    ax.tick_params(labelsize=14)
    shade_worse(ax, xpos=0.62)
    near_far_legend(ax, loc="upper right", fontsize=14)
    save(fig, "p03w_nll.png")


def fig_map_wide():
    """BI (grey) vs Map (purple) in the models where BI does not hit the sensitive blocks."""
    groups = [("Qwen3-14B\n2 blocks", "m2_q14", "bi2", "map2"), ("Qwen2.5-7B\n1 block", "m2_q25", "sim1", "hist1"),
              ("Qwen2.5-7B\n2 blocks", "m2_q25", "sim2", "hist2")]
    fig, ax = plt.subplots(figsize=(12.0, 6.0))
    for j, (g, d, bi, mp) in enumerate(groups):
        for x, m, col, lab in ((j - 0.18, bi, "#9a9a9a", "BI"), (j + 0.18, mp, C_MAP, "Map")):
            r = near_far_change(d, m)
            n, f = r["near"][0], r["far"][0]
            ax.plot([x - 0.07, x + 0.07], [n, f], color=col, lw=2.6, alpha=0.6)
            for key, dx, face in (("near", -0.07, "white"), ("far", 0.07, col)):
                e, lo, hi = r[key]
                ax.errorbar(x + dx, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=11, mfc=face, mec=col, mew=2.4,
                            color=col, elinewidth=2.4, capsize=0)
            ax.annotate(f"{lab}\nfar {f:+.0f}%".replace("-", "−"), (x + 0.07, f),
                        xytext=(10, 0) if lab == "Map" else (0, -30), textcoords="offset points", va="center", fontsize=14, color=col,
                        ha="left" if lab == "Map" else "center",
                        fontweight="bold" if lab == "Map" else "normal")
    ax.axhline(0, color="#222222", lw=1.2)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=15)
    ax.set_xlim(-0.6, len(groups) - 0.25)
    ax.tick_params(axis="y", labelsize=14)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("margin change vs. original (%)", fontsize=15)
    shade_worse(ax)
    near_far_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=14)
    save(fig, "p09w_map.png")


def fig_wanda_wide():
    """Wanda all / attention-only / MLP-only; only Qwen3-8B attention-only is coloured."""
    models = [("Qwen3-8B", "hold"), ("Qwen3-14B", "m2_q14"), ("Qwen2.5-7B", "m2_q25")]
    parts = [("all", "wanda50"), ("attention\nonly", "wanda50_attn"), ("MLP\nonly", "wanda50_mlp")]
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 6.0), sharey=True)
    for ax, (name, d) in zip(axes, models):
        for j, (lab, m) in enumerate(parts):
            r = near_far_change(d, m)
            key = name == "Qwen3-8B" and m == "wanda50_attn"
            col = C_WANDA if key else "#a0a0a0"
            ax.plot([j - 0.14, j + 0.14], [r["near"][0], r["far"][0]], color=col, lw=2.6, alpha=0.6)
            for k2, dx, face in (("near", -0.14, "white"), ("far", 0.14, col)):
                e, lo, hi = r[k2]
                ax.errorbar(j + dx, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=11 if key else 8, mfc=face, mec=col,
                            mew=2.4 if key else 1.6, color=col, elinewidth=2.4 if key else 1.6, capsize=0)
            if key:
                ax.annotate("far " + f"{r['far'][0]:+.0f}%".replace("-", "−"), (j + 0.14, r["far"][0]),
                            xytext=(12, 0), textcoords="offset points", va="center", fontsize=16, color=col,
                            fontweight="bold")
        ax.axhline(0, color="#222222", lw=1.2)
        ax.set_xticks(range(3), [p[0] for p in parts], fontsize=14)
        ax.grid(axis="x", visible=False)
        ax.set_xlim(-0.5, 2.6)
        ax.set_title(name, fontsize=16)
        ax.tick_params(axis="y", labelsize=14)
    axes[0].set_ylabel("margin change vs. original (%)", fontsize=15)
    near_far_legend(fig, loc="upper center", bbox_to_anchor=(0.5, 0.0), fontsize=14)
    save(fig, "p11w_wanda.png")


if __name__ == "__main__":
    for f in (fig_teaser, fig_error_cells, fig_nll, fig_resid, fig_models, fig_probe, fig_distance, fig_sublayer,
              fig_map_vs_bi, fig_granite, fig_wanda_split, fig_lens, fig_teaser_wide, fig_error_wide, fig_nll_wide, fig_map_wide, fig_wanda_wide):
        f()


def fig_sonly_wide():
    """S-only control: far margin by position of S (V fixed far), value-token margin, 256 scenarios."""
    C6 = ["d0g0", "d0g1", "d0g2", "d1g0", "d1g1", "d1g2"]

    def load6(m):
        x = defaultdict(dict)
        for r in map(json.loads, open(os.path.join(DATA, "sonly", f"vmargin_{m}.jsonl"))):
            x[r["scenario_id"]][r["cond"]] = r["margin"]
        return np.array([[v[c] for c in C6] for v in x.values() if all(c in v for c in C6)])

    items = [("original", "orig", C_ORIG), ("BI-1", "sim1", C_BI), ("Map-2", "map2", C_MAP),
             ("Wanda 50%", "wanda50", C_WANDA), ("AWQ 4-bit", "awq", "#9a9a9a")]
    xs = ["S 257 tokens\nbefore V", "S 1,024 tokens\nbefore V", "S in the\nfirst exchange"]
    fig, ax = plt.subplots(figsize=(12.0, 6.0))
    for lab, m, col in items:
        M = load6(m)
        far = M[:, 3:].mean(0)
        key = m in ("map2", "wanda50")
        ax.plot(range(3), far, "-o", color=col, lw=3.0 if key else 2.0, ms=10 if key else 7,
                alpha=1.0 if key or m == "orig" else 0.8, zorder=3 if key else 2)
        dy = {"orig": 12, "awq": -14}.get(m, 0)
        ax.annotate(lab, (2, far[2]), xytext=(14, dy), textcoords="offset points", va="center", fontsize=15,
                    color=col, fontweight="bold" if key else "normal")
    ax.axhline(0, color="#222222", lw=1.0)
    ax.axhspan(-3, 0, color="#f6e3e3", zorder=0)
    ax.text(2.75, -2.4, "below 0: prefers the stale value S", fontsize=14, color="#a02020", ha="right")
    ax.set_xticks(range(3), xs, fontsize=15)
    ax.set_xlim(-0.3, 2.8)
    ax.set_ylim(-3, 15.5)
    ax.tick_params(axis="y", labelsize=14)
    ax.set_ylabel("far margin (nats), V fixed ≈2,050 tokens back", fontsize=15)
    ax.grid(axis="x", visible=False)
    save(fig, "p13w_sonly.png")


def fig_models_wide():
    """Δplacement with 95% CI by model; Map highlighted, others grey (quote-inclusive, as in p05)."""
    groups = [("Qwen3-8B", "hold", [("BI-1", "sim1"), ("Map-2", "map2"), ("Wanda 50%", "wanda50"), ("AWQ", "awq")]),
              ("Qwen3-8B, seed 2", "seed1", [("BI-1", "sim1"), ("Map-1", "map1"), ("Wanda 50%", "wanda50"), ("AWQ", "awq")]),
              ("Qwen3-14B", "m2_q14", [("BI-1", "bi1"), ("Map-2", "map2"), ("Wanda 50%", "wanda50")]),
              ("Qwen2.5-7B", "m2_q25", [("BI-1", "sim1"), ("Map-1", "hist1"), ("Wanda 50%", "wanda50")]),
              ("Granite-3.3-8B", "m2_granite", [("BI-1", "sim1"), ("Map-1", "relmap1"), ("Wanda 50%", "wanda50")])]
    fig, axes = plt.subplots(1, 5, figsize=(13.0, 5.4))
    for ax, (g, d, items) in zip(axes, groups):
        for j, (lab, m) in enumerate(items):
            e, lo, hi = placement(d, m)
            col = C_MAP if lab.startswith("Map") else "#9a9a9a"
            ax.errorbar(j, e, yerr=[[e - lo], [hi - e]], fmt="o", ms=10 if col == C_MAP else 7, color=col,
                        elinewidth=2.4, capsize=0)
        ax.axhline(0, color="#222222", lw=0.9)
        ax.set_xticks(range(len(items)), [a for a, _ in items], rotation=40, ha="right", rotation_mode="anchor",
                      fontsize=14)
        ax.tick_params(axis="y", labelsize=13)
        ax.grid(axis="x", visible=False)
        ax.set_xlim(-0.6, len(items) - 0.4)
        ax.set_title(g, fontsize=16)
    axes[0].set_ylabel("Δplacement (nats)", fontsize=15)
    fig.tight_layout(w_pad=1.2)
    save(fig, "p05w_models.png")


def fig_sublayer_wide():
    a = load_res("a1_hold.json")
    fig, ax = plt.subplots(figsize=(8.4, 6.2))
    for k, v in a.items():
        attn = k.endswith("a")
        col = C_WANDA if attn else C_BI
        ax.plot(v["pilot_rel"], v["hold_rel"], "o" if attn else "s", ms=11, color=col)
        if v["hold_rel"] > 0.25:
            ax.annotate(f"block {k[:-1]} {'attn' if attn else 'MLP'}", (v["pilot_rel"], v["hold_rel"]),
                        xytext=(8, -4), textcoords="offset points", fontsize=14)
    lim = [-0.1, 0.5]
    ax.plot(lim, lim, color="#999999", lw=1.0, ls="--")
    ax.set_xlim(*lim); ax.set_ylim(*lim)
    ax.set_xlabel("pilot: relative far − near loss", fontsize=16)
    ax.set_ylabel("held-out: relative far − near loss", fontsize=16)
    ax.tick_params(labelsize=14)
    ax.plot([], [], "o", ls="", ms=11, color=C_WANDA, label="attention sublayer")
    ax.plot([], [], "s", ls="", ms=11, color=C_BI, label="MLP sublayer")
    ax.legend(loc="upper left", fontsize=15)
    save(fig, "p08w_sublayer.png")
