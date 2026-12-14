"""Figure: the price of the arrival-service standard (from Experiment 6, hold-out days).

One bar per arrival standard (called-ahead / unannounced 90th-percentile targets) at the 95% on-time
target: minimum daily cost of the cheapest schedule that meets it, labelled with its technician count,
with the baseline schedule as a reference line.
Run:  .venv/bin/python -m scripts.fig_service_price      (needs results/exp6_service_price.csv, exp3_top10_holdout.csv)
"""
import matplotlib.pyplot as plt
import pandas as pd

from scripts.common import out
from src import plotting as P

ORDER = [("none", "No arrival\ntarget"), ("10/20", "Jets 10 min\npistons 20 min"), ("5/15", "Jets 5 min\npistons 15 min"),
         ("5/10", "Jets 5 min\npistons 10 min\n(base case)"), ("5/5", "Jets 5 min\npistons 5 min")]


def main():
    d = pd.read_csv(out("exp6_service_price.csv"))
    d = d[(d.grid == "targets") & (d.on_time_target == 0.95)].set_index("wait_target")
    base = pd.read_csv(out("exp3_top10_holdout.csv"))
    base = base[base.case.str.startswith("BASELINE")].iloc[0]
    P.style()
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    xs = range(len(ORDER))
    for x, (key, lab) in zip(xs, ORDER):
        r = d.loc[key]
        dark = key == "5/10"
        ax.bar(x, r.total_cost, width=0.62, color=P.SERIES[0] if dark else "#b8c2cf", edgecolor=P.INK, lw=0.6)
        ax.errorbar(x, r.total_cost, yerr=r.total_cost_hw, color=P.INK, lw=0.9, capsize=3)
        ax.text(x, r.total_cost + r.total_cost_hw + 25, f"{int(r.n_techs)} techs\n${r.total_cost:,.0f}", ha="center", va="bottom", fontsize=7.5)
    ax.axhline(base.total_cost, color=P.INK, lw=0.9, ls="--",
               label=f"Baseline schedule: ${base.total_cost:,.0f} per day (5 techs, 2 Jet-A trucks; misses the piston target)")
    ax.legend(loc="upper left", fontsize=7)
    ax.set_xticks(list(xs)); ax.set_xticklabels([lab for _, lab in ORDER], fontsize=7.5)
    ax.set_ylabel("Minimum cost, USD per day"); ax.set_ylim(1800, 3150)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Arrival standard: 90% of aircraft met within ...", labelpad=6)
    fig.tight_layout(); P.save(fig, out("fig_service_price.png")); plt.close(fig)
    print("wrote results/fig_service_price.png")


if __name__ == "__main__":
    main()
