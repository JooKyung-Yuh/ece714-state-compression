"""Figures for the report and slides, from results/*.json only (no recomputation)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
OUT = os.path.join(os.path.dirname(R), "figs")
os.makedirs(OUT, exist_ok=True)
CONDS = ["d0o0", "d0o1", "d1o0", "d1o1"]
LABELS = ["near\nno conflict", "near\nconflict", "far\nno conflict", "far\nconflict"]
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#888888", "axes.labelcolor": "#333333", "xtick.color": "#555555",
                     "ytick.color": "#555555", "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6})
# categorical slots in fixed order: removal, width, quantization, other selection, extra
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GRAY = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#8a8a8a"


def load(name):
    return json.load(open(os.path.join(R, name)))


def save(fig, name):
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), dpi=200)
    plt.close(fig)


def fig_cells(hold):
    """Error rate per 2x2 cell for the main models (held-out set)."""
    models = [("orig", "original"), ("awq", "AWQ 4-bit"), ("wanda50", "Wanda 50%"), ("sim4", "BI 4 blocks")]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    w = 0.2
    for i, (m, lab) in enumerate(models):
        ax.bar([c + (i - 1.5) * w for c in range(4)], [hold["cells"][m][c] for c in CONDS], w * 0.92, label=lab,
               color=[GRAY, AQUA, ORANGE, BLUE][i])
    ax.set_xticks(range(4), LABELS)
    ax.set_ylabel("error rate")
    ax.set_ylim(0, 0.8)
    ax.legend(frameon=False, ncol=4, loc="upper left")
    save(fig, "f1_cells")


def nll_points(metric):
    """(label, wiki NLL increase over orig, Delta_placement, ci) for Qwen3 and, if present, Qwen2.5."""
    hold, gen = load("hold_all.json"), load("general.json")
    for f in ("general_wanda.json", "general_wanda30.json", "general_wanda60.json"):
        gen.update(load(f))
    v0 = load("general_vllm_orig.json")["orig"]["wiki_nll"]
    for q in ("awq", "nf4"):        # vLLM NLL shifted onto the HF scale (orig agrees to 2e-4)
        gen[q] = {"wiki_nll": load(f"general_vllm_{q}.json")[q]["wiki_nll"] - v0 + gen["orig"]["wiki_nll"]}
    hold["contrasts"].update({k: v for k, v in load("hold_nf4.json")["contrasts"].items() if k.startswith("nf4")})
    for k in (1, 2):
        gen[f"map{k}"] = load(f"general_map{k}.json")[f"map{k}"]
    pts = {"qwen3": [], "qwen25": []}
    for m in ["sim1", "sim2", "sim3", "sim4", "wanda30", "wanda50", "wanda60", "awq", "nf4", "rr4", "rand4_3",
              "task4", "map1", "map2"]:
        c = hold["contrasts"][f"{m}|{metric}"]["placement"]
        pts["qwen3"].append((m, gen[m]["wiki_nll"] - gen["orig"]["wiki_nll"], c["est"], c["ci"]))
    if os.path.exists(os.path.join(R, "general_q25.json")):
        g25, q = load("general_q25.json"), load("m2_q25_all.json")
        for m in ["sim1", "hist1", "hist2", "wanda50"]:
            c = q["contrasts"][f"{m}|{metric}"]["placement"]
            pts["qwen25"].append((m, g25[m]["wiki_nll"] - g25["orig"]["wiki_nll"], c["est"], c["ci"]))
    return pts


def fig_scatter():
    """General-ability loss (x) against history damage (y), on the error and the margin scale."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    for ax, metric, ylab in ((axes[0], "err", "error $\\Delta_{placement}$"),
                             (axes[1], "neg_margin", "margin $\\Delta_{placement}$ (drop larger when far)")):
        scatter_panel(ax, nll_points(metric), ylab, metric)
    save(fig, "f2_nll_vs_placement")


LABEL_OFFSET = {   # hand-placed labels where points crowd (points per offset)
    ("err", "wanda30"): (-14, 10), ("err", "sim1 (2.5)"): (40, 46), ("err", "map1"): (6, 4), ("err", "awq"): (8, -2),
    ("err", "nf4"): (-8, -16), ("err", "rand4_3"): (-10, 8),
    ("neg_margin", "sim1"): (-6, 8), ("neg_margin", "awq"): (6, -10),
}


def scatter_panel(ax, pts, ylab, metric):
    for key, mk, lab in (("qwen3", "o", "Qwen3-8B"), ("qwen25", "s", "Qwen2.5-7B")):
        for m, x, y, ci in pts[key]:
            col = (BLUE if m.startswith(("sim", "hist", "map")) else ORANGE if m.startswith("wanda")
                   else AQUA if m in ("awq", "nf4") else GRAY)
            ax.errorbar(x, y, yerr=[[y - ci[0]], [ci[1] - y]], fmt=mk, color=col, ms=6, capsize=2)
            name = m if key == "qwen3" else f"{m} (2.5)"
            off = LABEL_OFFSET.get((metric, name), (4, 3))
            far = abs(off[0]) + abs(off[1]) > 40                  # long offsets get a thin leader line
            ax.annotate(name, (x, y), textcoords="offset points", xytext=off, fontsize=8,
                        arrowprops={"arrowstyle": "-", "color": "#aaaaaa", "lw": 0.6} if far else None)
        ax.plot([], [], mk, color="#555555", label=lab)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlabel("general ability loss: WikiText NLL increase (nats/token)")
    ax.set_ylabel(ylab)
    ax.legend(frameon=False, loc="upper right" if metric == "err" else "lower right")


def fig_probes():
    """Recency probes on 1,024 held-out scenarios (numbers from docs/LOG.md 2026-12-06)."""
    models = ["original", "AWQ", "Wanda 50%", "rr4", "BI 4 blocks"]
    late_near = [.910, .710, .736, .746, .514]
    late_far = [.344, .240, .101, .163, .052]
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    x = range(len(models))
    ax.bar([i - 0.2 for i in x], late_near, 0.4, label="valid value near")
    ax.bar([i + 0.2 for i in x], late_far, 0.4, label="valid value far")
    ax.set_xticks(list(x), models)
    ax.set_ylabel("correct when the latest\nnumber is a distractor")
    ax.set_ylim(0, 1)
    ax.legend(frameon=False)
    save(fig, "f3_probes")


def fig_lens(mech):
    """Logit-lens margin by layer: near/no conflict vs far/conflict."""
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    removed = {"orig": [], "sim4": [18, 20, 31, 32], "rr4": [2, 16, 30, 31]}
    for m, col in (("orig", "k"), ("sim4", "C3"), ("rr4", "C0")):
        kept = [j for j in range(36) if j not in removed[m]]     # pruned index -> original block index
        for c, ls in (("d0o0", "--"), ("d1o1", "-")):
            y = mech["lens"][m][c]
            ax.plot(kept[:len(y)], y, ls, color=col, label=f"{m} {'near, no conflict' if c == 'd0o0' else 'far, conflict'}")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlabel("block output (original block index)")
    ax.set_ylabel("log P(valid) - log P(earlier)")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    save(fig, "f4_lens")


def fig_dose(hold):
    """Delta_placement against compression strength."""
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for ms, lab, xs in ((["sim1", "sim2", "sim3", "sim4"], "BI blocks removed (1-4 of 36)", [1, 2, 3, 4]),
                        (["wanda30", "wanda50", "wanda60"], "Wanda sparsity (30/50/60%)", [30, 50, 60])):
        est = [hold["contrasts"][f"{m}|err"]["placement"] for m in ms]
        xx = [i + 1 for i in range(len(ms))]
        ax.errorbar(xx, [e["est"] for e in est], yerr=[[e["est"] - e["ci"][0] for e in est], [e["ci"][1] - e["est"] for e in est]],
                    marker="o", capsize=2, label=lab)
        for x, v in zip(xx, xs):
            ax.annotate(str(v), (x, 0), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=8)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks([])
    ax.set_xlabel("compression strength")
    ax.set_ylabel("error $\\Delta_{placement}$")
    ax.legend(frameon=False, fontsize=9)
    save(fig, "f5_dose")


def fig_distance():
    """Mean margin by distance of the valid value from the end (96 scenarios x 8 positions)."""
    d = load("dist.json")
    x = [b + 250 for b in d["bins"]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, o, title in ((axes[0], "0", "no conflict"), (axes[1], "1", "conflict")):
        for m, col, lab in (("orig", GRAY, "original"), ("awq", AQUA, "AWQ"), ("wanda50", ORANGE, "Wanda 50%"),
                            ("sim1", "#84b9f3", "BI 1 block"), ("sim4", BLUE, "BI 4 blocks")):
            y = d["margin"][m][o]
            ax.plot(x[:6], y[:6], "-o", color=col, lw=2, ms=4)
            ax.plot(x[5:], y[5:], ":", color=col, lw=1.5)          # 3,000+ bin: V next to D (confounded)
            dy = {"awq": 6, "orig": -6}.get(m, 0)
            ax.annotate(lab, (x[5], y[5]), textcoords="offset points", xytext=(4, dy), fontsize=8, va="center")
        ax.axhline(0, color="#555555", lw=0.6)
        ax.axvspan(3000, 3500, color="#f2f2f2", zorder=0)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("tokens from the valid value to the end")
    axes[0].set_ylabel("margin  log P(valid) - log P(earlier)")
    save(fig, "f6_distance")


def fig_sublayer():
    """Relative margin drop when one sublayer is zeroed (orig, 384 records): near vs far+conflict."""
    sub = load("sublayer.json")
    base = sub["none"]
    rows = [("18a+20a", "attn 18+20"), ("18m+20m", "MLP 18+20"), ("16m+19m", "MLP 16+19"), ("10m", "MLP 10"),
            ("20m", "MLP 20"), ("18m", "MLP 18"), ("16m", "MLP 16"), ("19a", "attn 19"), ("4m+7m", "MLP 4+7"),
            ("4m", "MLP 4"), ("7m", "MLP 7")]
    rel = lambda cfg, c: 1 - sub[cfg][c] / base[c]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for i, (cfg, lab) in enumerate(rows):
        near, far = rel(cfg, "d0o0"), rel(cfg, "d1o1")
        ax.plot([near, far], [i, i], color="#cccccc", lw=2, zorder=1)
        ax.scatter([near], [i], color=GRAY, s=36, zorder=2)
        ax.scatter([far], [i], color=MAGENTA if cfg in ("4m", "7m", "4m+7m", "16m", "16m+19m", "19a") else BLUE,
                   s=36, zorder=2)
    ax.set_yticks(range(len(rows)), [r[1] for r in rows])
    ax.invert_yaxis()
    ax.axvline(0, color="#555555", lw=0.6)
    ax.set_xlabel("relative margin drop  (gray: near, no conflict; color: far, conflict)")
    ax.text(0.98, 0.02, "pink = random control blocks", transform=ax.transAxes, ha="right", fontsize=8, color="#555555")
    save(fig, "f7_sublayer")


def fig_linear_map():
    """Far-minus-near residual after fitting m' = c*m + b per model, with the c = 1 bound."""
    lm, hold = load("linear_map.json"), load("hold_all.json")
    lm.update(load("linear_map_nf4.json"))
    hold["contrasts"].update(load("hold_nf4.json")["contrasts"])
    ms = ["sim4", "wanda50", "map1", "sim1", "wanda30", "awq", "nf4", "rr4"]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    for i, m in enumerate(ms):
        col = BLUE if m.startswith(("sim", "map")) else ORANGE if m.startswith("wanda") else AQUA if m in ("awq", "nf4") else GRAY
        r = lm[m]
        shift = -hold["contrasts"][f"{m}|neg_margin"]["placement"]["est"]
        ax.plot([r["far_minus_near_resid"], shift], [i, i], color="#cccccc", lw=3, zorder=1)
        ax.errorbar(r["far_minus_near_resid"], i, xerr=[[r["far_minus_near_resid"] - r["ci"][0]], [r["ci"][1] - r["far_minus_near_resid"]]],
                    fmt="o", color=col, ms=6, capsize=2, zorder=2)
        ax.scatter([shift], [i], marker="|", s=120, color=col, zorder=2)
    ax.set_yticks(range(len(ms)), ms)
    ax.invert_yaxis()
    ax.axvline(0, color="#555555", lw=0.6)
    ax.set_xlabel("far - near margin left over by the linear map  (dot: fitted c; bar: c = 1)")
    save(fig, "f8_linear_map")


def fig_q14():
    """Qwen3-14B held-out error by cell: BI blocks vs map blocks vs Wanda."""
    q = load("m2_q14.json")["cells"]
    models = [("orig", "original", GRAY), ("bi2", "BI 2 blocks [33,35]", "#84b9f3"), ("wanda50", "Wanda 50%", ORANGE),
              ("map1", "map 1 block [17]", BLUE), ("map2", "map 2 blocks [14,17]", "#1757ac")]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    w = 0.16
    for i, (m, lab, col) in enumerate(models):
        ax.bar([c + (i - 2) * w for c in range(4)], [q[m][c] for c in CONDS], w * 0.92, label=lab, color=col)
    ax.set_xticks(range(4), LABELS)
    ax.set_ylabel("error rate (Qwen3-14B)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "f9_q14")


def fig_wanda_parts():
    """Wanda 50% applied to one region or one sublayer type (Qwen3-8B): general loss vs margin placement."""
    w = load("abl_wanda.json")
    v0 = load("general_vllm_orig.json")["orig"]["wiki_nll"]
    gen = load("general.json")
    gen.update(load("general_wanda.json"))
    nll = {"wanda50": gen["wanda50"]["wiki_nll"] - gen["orig"]["wiki_nll"]}
    nll.update({k: v for k, v in ((m, load(f"general_vllm_{m}.json")[m]["wiki_nll"] - v0) for m in w if m != "wanda50")})
    names = {"wanda50": "all blocks", "wanda50_early": "blocks 0-11", "wanda50_mid": "blocks 12-23",
             "wanda50_late": "blocks 24-35", "wanda50_mlp": "MLP only", "wanda50_attn": "attention only"}
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for m, lab in names.items():
        c = w[m]["placement"]
        ax.errorbar(nll[m], c["est"], yerr=[[c["est"] - c["ci"][0]], [c["ci"][1] - c["est"]]], fmt="o",
                    color=ORANGE if m == "wanda50" else "#f7a072", ms=7, capsize=2)
        ax.annotate(lab, (nll[m], c["est"]), textcoords="offset points", xytext=(6, 2), fontsize=9)
    ax.axhline(0, color="#555555", lw=0.6)
    ax.set_xlabel("general ability loss: WikiText NLL increase")
    ax.set_ylabel("margin $\\Delta_{placement}$")
    ax.set_title("Wanda 50% on one part of Qwen3-8B", fontsize=11)
    save(fig, "f10_wanda_parts")


if __name__ == "__main__":
    hold = load("hold_all.json")
    fig_cells(hold)
    fig_scatter()
    fig_probes()
    fig_lens(load("mech.json"))
    fig_dose(hold)
    fig_distance()
    fig_sublayer()
    fig_linear_map()
    fig_q14()
    fig_wanda_parts()
    print("figures in", OUT)
