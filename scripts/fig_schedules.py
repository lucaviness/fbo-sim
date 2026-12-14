"""Figure: the schedules side by side as shift bars, over the day's workload.

One panel per schedule (baseline, Experiment-3 optimum, Experiment-7 robust schedule). Each bar is
one technician's 8-hour shift (wrapping past midnight); the shaded area is the offered load in
tech-hours per hour (mean over generated days). Needs results/exp3_best.json and exp7_robust.json.
Run:  .venv/bin/python -m scripts.fig_schedules
"""
import os

import matplotlib.pyplot as plt

from scripts.common import *
from src import plotting as P
from src.sipp import estimate_workload


def shifts(starts, hours):
    """List of (start, n) expanded to one entry per tech."""
    return [h for h, n in sorted((int(k), v) for k, v in starts.items()) for _ in range(n)]


def main():
    cfg = load_config()
    H = cfg.shifts.shift_hours
    panels = [("Baseline (assumed current practice)", {int(k): v for k, v in cfg.shifts.baseline_starts.items()},
               dict(cfg.resources.trucks))]
    for name, title in [("exp3_best.json", "Minimum cost, base weekday (Experiment 3)"),
                        ("exp7_robust.json", "Robust: meets both targets in every scenario (Experiment 7)")]:
        if os.path.exists(out(name)):
            b = load_json(name)
            panels.append((title, {int(k): v for k, v in b["starts"].items()}, b["trucks"]))
    lam, s_bar = estimate_workload(cfg)
    load = list(lam * s_bar / 60)
    P.style()
    fig, axes = plt.subplots(len(panels), 1, figsize=(7, 1.6 + 1.25 * len(panels)), sharex=True)
    nmax = max(sum(p[1].values()) for p in panels)
    for ax, (title, starts, trucks) in zip(axes, panels):
        techs = shifts(starts, H)
        ax2 = ax.twinx()
        ax2.fill_between(range(25), load + [load[-1]], step="post", color=P.GRID, alpha=0.9, lw=0)
        ax2.set_ylim(0, max(load) * 1.15); ax2.set_yticks([]); ax2.grid(False)
        for s in ("top", "right", "left"):
            ax2.spines[s].set_visible(False)
        ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
        for i, h in enumerate(techs):
            y = len(techs) - 1 - i
            for a, b in [(h, min(h + H, 24)), (0, h + H - 24)] if h + H > 24 else [(h, h + H)]:
                if b > a:
                    ax.barh(y, b - a, left=a, height=0.62, color=P.SERIES[0], alpha=0.9)
            ax.text(h + 0.15 if h + H <= 24 else h + 0.15, y, f"{h:02d}:00", va="center", ha="left", fontsize=7, color="white")
        n = len(techs)
        ax.set_ylim(-0.6, nmax - 0.4); ax.set_yticks([])
        ax.set_title(f"{title}: {n} techs, {trucks['JetA']} Jet-A + {trucks['100LL']} 100LL truck", fontsize=9)
        ax.grid(axis="y", visible=False)
    P.hour_axis(axes[-1])
    axes[-1].set_xlabel("Hour of day (local)   ·   blue bars: one technician's 8-hour shift   ·   grey: workload, tech-hours per hour")
    fig.tight_layout(); P.save(fig, out("fig_schedules.png")); plt.close(fig)
    print("wrote results/fig_schedules.png")


if __name__ == "__main__":
    main()
