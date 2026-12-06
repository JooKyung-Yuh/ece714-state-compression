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
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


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
        ax.bar([c + (i - 1.5) * w for c in range(4)], [hold["cells"][m][c] for c in CONDS], w, label=lab)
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
    gen["awq"] = {"wiki_nll": load("general_vllm_awq.json")["awq"]["wiki_nll"]
                  - load("general_vllm_orig.json")["orig"]["wiki_nll"] + gen["orig"]["wiki_nll"]}
    pts = {"qwen3": [], "qwen25": []}
    for m in ["sim1", "sim2", "sim3", "sim4", "wanda30", "wanda50", "wanda60", "awq", "rr4", "rand4_3",
              "task4"]:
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
        scatter_panel(ax, nll_points(metric), ylab)
    save(fig, "f2_nll_vs_placement")


def scatter_panel(ax, pts, ylab):
    for key, mk, lab in (("qwen3", "o", "Qwen3-8B"), ("qwen25", "s", "Qwen2.5-7B")):
        for m, x, y, ci in pts[key]:
            col = "C0" if m.startswith(("sim", "hist")) else "C1" if m.startswith("wanda") else "C2" if m == "awq" else "C7"
            ax.errorbar(x, y, yerr=[[y - ci[0]], [ci[1] - y]], fmt=mk, color=col, ms=6, capsize=2)
            ax.annotate(m if key == "qwen3" else f"{m} (2.5)", (x, y), textcoords="offset points", xytext=(4, 3), fontsize=8)
        ax.plot([], [], mk, color="k", label=lab)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlabel("general ability loss: WikiText NLL increase (nats/token)")
    ax.set_ylabel(ylab)
    ax.legend(frameon=False, loc="lower right")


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


if __name__ == "__main__":
    hold = load("hold_all.json")
    fig_cells(hold)
    fig_scatter()
    fig_probes()
    fig_lens(load("mech.json"))
    fig_dose(hold)
    print("figures in", OUT)
