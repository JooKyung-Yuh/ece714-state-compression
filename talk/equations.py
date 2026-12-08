"""Render the talk's equations with LaTeX (newtx, Times-matched) to PNG."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs")
plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",
    "text.latex.preamble": r"\usepackage{newtxtext}\usepackage{newtxmath}\usepackage{amsmath}",
})

EQS = {
    "eq_margin": r"$m = \log P(V \mid \text{prefix}) - \log P(S \mid \text{prefix})$",
    "eq_drop": r"$\mathrm{drop}(c) = m_{\text{orig}}(c) - m_{\text{comp}}(c)$",
    "eq_dplace": (r"$\Delta_{\text{placement}} = \tfrac{1}{2}\Big[\big(\mathrm{drop}(\text{far}) - \mathrm{drop}(\text{near})\big)"
                  r" + \big(\mathrm{drop}(\text{far}{+}\text{stale}) - \mathrm{drop}(\text{near}{+}\text{stale})\big)\Big]$"),
    "eq_change": (r"$\text{near change} = \dfrac{\bar m_{\text{comp}}(\text{near}) - \bar m_{\text{orig}}(\text{near})}"
                  r"{\bar m_{\text{orig}}(\text{near})}, \qquad \bar m(\text{near}) = \text{mean over near and near}{+}\text{stale}$"),
    "eq_linmap": (r"$m_{\text{comp}} = c\, m_{\text{orig}} + b + r, \qquad"
                  r" \text{report } \bar r(\text{far}) - \bar r(\text{near})$"),
    "eq_rel": (r"$\text{relative far} - \text{near loss} = "
               r"\dfrac{\Delta \bar m(\text{far})}{\bar m_{\text{orig}}(\text{far})} - \dfrac{\Delta \bar m(\text{near})}{\bar m_{\text{orig}}(\text{near})}$"),
}


def render(name, tex, size=20):
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, tex, fontsize=size, color="#222222")
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300, bbox_inches="tight",
                pad_inches=0.04, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    for k, v in EQS.items():
        render(k, v)
        print("wrote", k)
