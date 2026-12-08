"""Concept diagrams for the talk (illustrative, no measured data). Writes talk/figs/k*.png."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

for f in ("Times New Roman.ttf", "Times New Roman Bold.ttf", "Times New Roman Italic.ttf"):
    fp = os.path.join("/System/Library/Fonts/Supplemental", f)
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
plt.rcParams.update({"font.family": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix",
                     "font.size": 13, "savefig.dpi": 300})
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs")
os.makedirs(OUT, exist_ok=True)
VAL, STALE, INK, EDGE = "#1f77b4", "#d62728", "#222222", "#6E6E6E"
FILL = {"gray": "#F4F4F4", "lav": "#EEF0FB", "peach": "#FDF0E1", "mint": "#E9F6EC"}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), facecolor="white", bbox_inches="tight")
    plt.close(fig)


def bare(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def card(ax, x, y, w, h, title, body, fill="lav"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=FILL[fill], ec=EDGE,
                                lw=0.8))
    ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontweight="bold", fontsize=13)
    ax.text(x + w / 2, y + h * 0.32, body, ha="center", va="center", fontsize=11.5, linespacing=1.15)


def arrow(ax, p, q):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, color="#555555", lw=0.8))


def overview():
    """Pipeline of the study, in the style of a paper's Figure 1."""
    fig, ax = plt.subplots(figsize=(10.4, 1.7))
    steps = [("2×2 conversations", "same length; move the\nvalid value near / far", "gray"),
             ("Compress", "layer pruning, Wanda,\n4-bit quantization", "lav"),
             ("Score each cell", "error rate and\nmargin $m$", "lav"),
             ("Contrast", "near vs. far change\nand Δplacement", "peach"),
             ("Locate", "pilot map → held-out\nblocks and sublayers", "lav")]
    w, gap = 1.9, 0.3
    for i, (t, b, f) in enumerate(steps):
        x = i * (w + gap)
        card(ax, x, 0, w, 1.0, t, b, f)
        if i:
            arrow(ax, (x - gap + 0.02, 0.5), (x - 0.02, 0.5))
    ax.set_xlim(-0.05, 5 * w + 4 * gap + 0.05); ax.set_ylim(-0.05, 1.05)
    bare(ax)
    save(fig, "k0_overview.png")


def timeline():
    """The 2x2 design: same history length; the stale value S stays in the first exchange, only V moves."""
    rows = [("near", 3880, None), ("near + stale", 3880, 260), ("far", 1960, None), ("far + stale", 1960, 260)]
    fig, ax = plt.subplots(figsize=(7.4, 2.9))
    for i, (lab, v, s) in enumerate(rows):
        y = 3 - i
        ax.add_patch(FancyBboxPatch((0, y - 0.16), 4090, 0.32, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc=FILL["gray"], ec=EDGE, lw=0.6, mutation_aspect=1 / 1000))
        if s is not None:
            ax.add_patch(Rectangle((s - 45, y - 0.2), 90, 0.4, color=STALE, lw=0))
            ax.text(s, y + 0.27, "stale $S$", ha="center", fontsize=12, color=STALE)
        ax.add_patch(Rectangle((v - 45, y - 0.2), 90, 0.4, color=VAL, lw=0))
        ax.text(v, y + 0.27, "valid $V$", ha="center", fontsize=12, color=VAL)
        ax.add_patch(Rectangle((4090, y - 0.2), 40, 0.4, color=INK, lw=0))
        ax.text(-70, y, lab, ha="right", va="center", fontsize=13, fontweight="bold")
    ax.text(4170, 3.0, "tool call", fontsize=12, va="center")
    arrow(ax, (1960, -0.6), (4090, -0.6))
    arrow(ax, (4090, -0.6), (1960, -0.6))
    ax.text(3025, -0.95, "far: ≈2,050 tokens before the call     near: ≈130 tokens", ha="center", fontsize=12)
    ax.set_xlim(-1000, 4650); ax.set_ylim(-1.15, 3.5)
    bare(ax)
    save(fig, "k1_design.png")


def margin():
    """Margin m = log P(V) - log P(S) at the forced argument prefix (illustrative values)."""
    fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.5), sharey=True)
    for ax, (title, lv, ls) in zip(axes, [("original", -0.3, -9.0), ("compressed", -1.6, -4.4)]):
        ax.hlines([lv, ls], [0, 1.2], [0.8, 2.0], colors=[VAL, STALE], lw=3)
        ax.text(0.4, lv + 0.45, "$V$", ha="center", color=VAL)
        ax.text(1.6, ls - 1.0, "$S$", ha="center", color=STALE)
        ax.annotate("", xy=(1.0, lv), xytext=(1.0, ls), arrowprops=dict(arrowstyle="<->", lw=0.8, color=INK))
        ax.text(1.08, (lv + ls) / 2, f"$m$ = {lv - ls:.1f}", va="center")
        ax.set_title(title)
        ax.set_xlim(-0.2, 2.6); ax.set_xticks([])
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("log-probability")
    axes[0].set_ylim(-10.5, 1)
    save(fig, "k2_margin.png")


def methods():
    """Where each method acts: whole blocks, individual weights, numeric precision."""
    fig, axes = plt.subplots(1, 3, figsize=(7.8, 2.6))
    ax = axes[0]
    for i in range(7):
        gone = i == 4
        ax.add_patch(FancyBboxPatch((0.15, i * 1.0), 0.7, 0.72, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc="white" if gone else FILL["lav"], ec=STALE if gone else EDGE,
                                    lw=1 if gone else 0.6, ls="--" if gone else "-"))
        ax.text(0.5, i + 0.36, "removed" if gone else f"block {i}", ha="center", va="center", fontsize=11.5,
                color=STALE if gone else INK)
    ax.set_xlim(0, 1); ax.set_ylim(-0.2, 7)
    ax.set_title("layer pruning\n(BI, sensitivity map)", fontsize=13)
    rng = np.random.default_rng(0)
    w = rng.normal(size=(9, 9))
    score = np.abs(w) * rng.uniform(0.3, 1.7, size=(1, 9))
    keep = score >= np.median(score, axis=1, keepdims=True)
    axes[1].imshow(np.where(keep, np.abs(w), np.nan), cmap="Blues", vmin=-0.5, vmax=3)
    axes[1].set_title("unstructured pruning\n(Wanda: 50% of weights → 0)", fontsize=13)
    x = np.sort(rng.normal(size=40))
    q = np.round((x + 3) / 6 * 15) / 15 * 6 - 3
    axes[2].plot(x, color="#999999", lw=0, marker="o", ms=2.5)
    axes[2].step(range(40), q, where="mid", color=VAL, lw=1.1)
    axes[2].set_title("4-bit quantization\n(AWQ, NF4: 16 levels)", fontsize=13)
    for a in axes:
        bare(a)
    save(fig, "k3_methods.png")


if __name__ == "__main__":
    overview(); timeline(); margin(); methods()
