"""Render one grouped bar chart for the deck as a PNG (so it shows in any viewer).

usage: render_bar.py SPEC.json OUT.png   (spec written by build_deck.js bars())
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
font_manager.fontManager.addfont(FONT)
plt.rcParams.update({"font.family": [font_manager.FontProperties(fname=FONT).get_name(), "DejaVu Sans"], "axes.unicode_minus": False,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9AA0A8"})

spec = json.load(open(sys.argv[1]))
labels, series, o = spec["labels"], spec["series"], spec["opt"]
w_in, h_in = o.get("w", 11.7), o.get("h", 4.3)
fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=200)
n = len(series); stacked = o.get("stacked", False)
width = 0.6 if stacked else 0.8 / n
for i, s in enumerate(series):
    pts = [(j, v) for j, v in enumerate(s["values"]) if v is not None]
    xs = [j if stacked else j + (i - (n - 1) / 2) * width for j, _ in pts]
    vals = [v for _, v in pts]
    bars = ax.bar(xs, vals, width * 0.92, color="#" + s["color"], label=s["name"], zorder=2)
    fmt = o.get("fmt", "{:+.0f}")
    if o.get("nolabel"):
        continue
    for b, v in zip(bars, vals):
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, v), xytext=(0, 3 if v >= 0 else -3),
                    textcoords="offset points", ha="center", va="bottom" if v >= 0 else "top", fontsize=11, color="#333333")
ax.set_xticks(range(len(labels)), labels, fontsize=o.get("catfs", 12), color="#333333")
ax.tick_params(axis="y", labelsize=10, colors="#666666")
if "min" in o or "max" in o:
    ax.set_ylim(o.get("min"), o.get("max"))
ax.axhline(0, color="#555555", lw=0.8, zorder=3)
ax.grid(axis="y", color="#E3E6EC", lw=0.8, zorder=0)
if o.get("ytitle"):
    ax.set_ylabel(o["ytitle"], fontsize=12, color="#333333")
if n > 1:
    ax.legend(frameon=False, fontsize=12, ncol=n, loc="upper center", bbox_to_anchor=(0.5, 1.12))
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=200, transparent=False, facecolor="white")
