"""Figure: every schedule evaluated in the Experiment 3 search, cost against on-time share.

Reads results/exp3_all_evaluated.csv and results/exp3_best.json (no simulation), so it can be
redrawn without rerunning the search. Experiment 3 calls it at the end.
Run:  .venv/bin/python -m scripts.fig_cost_vs_ontime
"""
import json

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd

from scripts.common import load_config, out
from src import plotting as P
from src.search import meets_targets

TINTS = {3: "#e3e7ec", 4: "#c3ccd7", 5: "#7f9bb8", 6: "#1f3a5f"}   # one hue, darker = more techs


def main():
    cfg = load_config()
    c = cfg.costs
    df = pd.read_csv(out("exp3_all_evaluated.csv"))
    best = json.load(open(out("exp3_best.json")))
    ok = [meets_targets(a, b, d, c) for a, b, d in zip(df.on_time, df.p90_wait_called, df.p90_wait_unannounced)]
    df["ok"] = ok
    is_best = (df.schedule == " ".join(f"{int(h):02d}:00x{n}" for h, n in sorted(best["starts"].items(), key=lambda kv: int(kv[0])))) \
        & (df.jeta_trucks == best["trucks"]["JetA"])
    b = df[is_best].iloc[0]

    P.style()
    fig, (a0, a1) = plt.subplots(1, 2, figsize=(7.2, 3.9), gridspec_kw={"width_ratios": [1, 1.35]})
    sched = ", ".join(f"{int(h):02d}" + (f" ×{n}" if n > 1 else "") for h, n in sorted(best["starts"].items(), key=lambda kv: int(kv[0])))
    X0, X1, Y0, Y1 = 94, 99.6, 2150, 2950                               # zoom window
    for ax, size in ((a0, 4), (a1, 9)):
        ax.axvspan(100 * c.target_on_time, 101, color="#f0f0f0", lw=0, zorder=0)
        for n in sorted(df.n_techs.unique()):
            d = df[(df.n_techs == n) & ~df.ok]
            ax.scatter(100 * d.on_time, d.total_cost, s=size, color=TINTS[n], alpha=0.9, linewidths=0, zorder=2)
        d = df[df.ok]
        ax.scatter(100 * d.on_time, d.total_cost, s=size + 3, facecolors="white", edgecolors=P.INK, linewidths=0.6, zorder=3)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    a0.set_xlim(50, 100.5); a0.set_ylim(2000, 5300)
    a0.add_patch(plt.Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fill=False, ec=P.CRITICAL, lw=1, zorder=5))
    a0.set_title("All 10,875 schedule and truck combinations", fontsize=8.5, loc="left", color=P.INK)
    a0.set_ylabel("Mean total cost, USD per day")
    a0.set_xlabel("Departures on time, %")
    a1.set_xlim(X0, X1); a1.set_ylim(Y0, Y1)
    a1.set_title("Close-up near the targets (red box)", fontsize=8.5, loc="left", color=P.INK)
    a1.set_xlabel("Departures on time, % (gray area: 95% target met)")
    a1.scatter([100 * b.on_time], [b.total_cost], s=110, facecolors="none", edgecolors=P.CRITICAL, linewidths=1.8, zorder=4)
    a1.annotate(f"Recommended:\n{sched}\n1 Jet-A + 1 100LL truck", (100 * b.on_time, b.total_cost), xytext=(98.35, 2290),
                textcoords="data", ha="center", va="center", fontsize=7.5, zorder=6,
                bbox={"boxstyle": "square,pad=0.25", "fc": "white", "ec": "none"},
                arrowprops={"arrowstyle": "-", "color": P.CRITICAL, "lw": 0.9, "shrinkB": 7})
    handles = [Line2D([], [], marker="o", ls="", ms=4.5, color=TINTS[n], label=f"{n} techs") for n in (4, 5, 6)]
    handles.append(Line2D([], [], marker="o", ls="", ms=4.5, mfc="white", mec=P.INK, label="Meets all three\nstandards"))
    a0.legend(handles=handles, loc="upper right", fontsize=7, frameon=False, handletextpad=0.2)
    fig.tight_layout(); P.save(fig, out("exp3_cost_vs_ontime.png")); plt.close(fig)
    print("wrote results/exp3_cost_vs_ontime.png")


if __name__ == "__main__":
    main()
