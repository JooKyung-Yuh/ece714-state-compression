"""Concept diagrams for the talk (no data; illustrative only). Writes talk/figs/c*.png."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
font_manager.fontManager.addfont(FONT)
plt.rcParams.update({"font.family": [font_manager.FontProperties(fname=FONT).get_name(), "DejaVu Sans"],
                     "axes.unicode_minus": False})
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs")
os.makedirs(OUT, exist_ok=True)
NEAR, FAR, HI, GRAY, NAVY, GREEN = "#84B9F3", "#1F5FBF", "#C2185B", "#8A8F98", "#16213E", "#16A085"


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def timeline():
    """Four cells of one scenario: same length, only where V (valid) and D (earlier) sit."""
    rows = [("d0o0", "near · 충돌 없음", 3820, None), ("d0o1", "near · 충돌", 3820, 2900),
            ("d1o0", "far · 충돌 없음", 1950, None), ("d1o1", "far · 충돌", 1950, 1000)]
    fig, ax = plt.subplots(figsize=(10.5, 3.9))
    for i, (cid, lab, v, d) in enumerate(rows):
        y = 3 - i
        ax.add_patch(Rectangle((0, y - 0.18), 4000, 0.36, color="#EEF1F5", zorder=1))
        for t in range(150, 3700, 230):                       # filler turns
            ax.add_patch(Rectangle((t, y - 0.12), 150, 0.24, color="#D9DEE6", zorder=2))
        if d is not None:
            ax.add_patch(Rectangle((d - 60, y - 0.22), 120, 0.44, color=HI, zorder=3))
            ax.text(d, y + 0.3, "D 옛 값", ha="center", fontsize=10, color=HI)
        col = FAR if v < 3000 else NEAR
        ax.add_patch(Rectangle((v - 60, y - 0.22), 120, 0.44, color=col, zorder=3))
        ax.text(v, y + 0.3, "V 정답 값", ha="center", fontsize=10, color=col, fontweight="bold")
        ax.add_patch(Rectangle((3950, y - 0.22), 50, 0.44, color=NAVY, zorder=3))
        ax.text(-80, y, f"{cid}\n{lab}", ha="right", va="center", fontsize=11, color=NAVY)
    ax.text(3975, -0.45, "호출 시점", ha="center", fontsize=10, color=NAVY)
    ax.annotate("", xy=(3975, -0.75), xytext=(1950, -0.75), arrowprops=dict(arrowstyle="<->", color=FAR, lw=1.4))
    ax.text(2960, -1.05, "far: 끝에서 약 2,050 토큰  /  near: 약 130 토큰", ha="center", fontsize=10, color=NAVY)
    ax.text(0, 3.55, "D(옛 값) 위치는 예시. 네 칸은 길이(약 4,090 토큰)와 문장이 같고 값의 자리만 다르다", fontsize=9, color=GRAY)
    ax.set_xlim(-900, 4150); ax.set_ylim(-1.25, 3.8)
    ax.set_xticks([0, 1000, 2000, 3000, 4000], ["0", "1,000", "2,000", "3,000", "4,000 토큰"], fontsize=10)
    ax.set_yticks([])
    for sp in ("left", "right", "top"):
        ax.spines[sp].set_visible(False)
    save(fig, "c1_timeline.png")


def margin():
    """Next-token log-probabilities at the forced prefix: original vs compressed (illustrative)."""
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.2), sharey=True)
    for ax, (title, lv, ld) in zip(axes, [("원본", -0.3, -9.0), ("압축 후", -1.6, -4.4)]):
        ax.bar([0, 1], [-lv, -ld], color=[FAR, HI], width=0.55)
        ax.set_xticks([0, 1], ["V (정답 값)", "D (옛 값)"], fontsize=11)
        ax.set_title(title, fontsize=13, color=NAVY)
        ax.annotate("", xy=(0.5, -lv), xytext=(0.5, -ld), arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1.3))
        ax.text(0.5, (-lv - ld) / 2, f"m = {lv - ld:.1f}", fontsize=12, color=NAVY, va="center", ha="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=2), zorder=4)
        for sp in ("right", "top"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("−log P (작을수록 확신)", fontsize=10)
    axes[0].invert_yaxis()
    fig.text(0.5, -0.03, "개념도: 숫자는 예시이며 측정값이 아니다", ha="center", fontsize=9, color=GRAY)
    save(fig, "c2_margin.png")


def methods():
    """Where each compression method acts: whole blocks, individual weights, weight precision."""
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    ax = axes[0]                                              # layer removal
    for i in range(10):
        gone = i == 6
        ax.add_patch(FancyBboxPatch((0.15, i * 0.9), 0.7, 0.7, boxstyle="round,pad=0.02",
                                    color="#F7D3E0" if gone else "#DCE7F7", zorder=2))
        ax.text(0.5, i * 0.9 + 0.35, "블록 6 — 제거" if gone else f"블록 {i}", ha="center", va="center", fontsize=9,
                color=HI if gone else NAVY)
    ax.set_title("층 제거 (BI · 위치 손상 지도)\n블록 하나를 통째로 뺀다", fontsize=12, color=NAVY)
    ax.set_xlim(0, 1); ax.set_ylim(-0.3, 9.2)
    rng = np.random.default_rng(0)
    w = rng.normal(size=(10, 10))
    ax = axes[1]                                              # Wanda
    score = np.abs(w) * rng.uniform(0.3, 1.7, size=(1, 10))   # |W| x input activation norm
    keep = score >= np.median(score, axis=1, keepdims=True)
    ax.imshow(np.where(keep, w, np.nan), cmap="Blues", vmin=-3, vmax=3)
    ax.imshow(np.where(keep, np.nan, 0), cmap="Reds", vmin=-1, vmax=3, alpha=0.35)
    ax.set_title("Wanda 50%\n|W| × 입력 크기가 작은 절반을 0으로", fontsize=12, color=NAVY)
    ax = axes[2]                                              # 4-bit quantization
    x = np.sort(rng.normal(size=60))
    q = np.round((x + 3) / 6 * 15) / 15 * 6 - 3
    ax.scatter(range(60), x, s=10, color=GRAY, label="원래 가중치")
    ax.step(range(60), q, where="mid", color=GREEN, lw=1.6, label="4-bit (16단계)")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.set_title("양자화 (AWQ · NF4)\n모든 가중치를 남기고 정밀도만 줄인다", fontsize=12, color=NAVY)
    for a in axes:
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    save(fig, "c3_methods.png")


if __name__ == "__main__":
    timeline(); margin(); methods()
