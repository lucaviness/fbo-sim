"""Figure: the schedules side by side, shift by shift, against the day's workload.

One panel per schedule (baseline, recommended = Experiment-3 optimum, Experiment-7 robust). In each:
- gray area: workload, the mean tech-hours of work arriving per hour (offered load);
- navy step line: technicians on duty in each hour (same scale, people);
- dashed line: arrival jobs needing a technician at the same moment, at the busiest moment of the
  hour on a busy day (90th percentile over hold-out days; see busy_moments);
- thin bars along the top: each technician's 8-hour shift (wrapping past midnight), labeled with
  its start time, so the overlaps are visible.
Needs results/exp3_best.json and exp7_robust.json.
Run:  .venv/bin/python -m scripts.fig_schedules
"""
import os

import matplotlib.pyplot as plt
import numpy as np

from scripts.common import *
from src.runner import make_demands
from src import plotting as P
from src.sipp import estimate_workload


def shifts(starts):
    return [h for h, n in sorted((int(k), v) for k, v in starts.items()) for _ in range(n)]


def on_duty(techs, H):
    c = np.zeros(24)
    for h in techs:
        for t in range(h, h + H):
            c[t % 24] += 1
    return c


def busy_moments(cfg, n_days, q=0.9):
    """Schedule-free measure of how many people arrivals need at their busiest moments. Arrival work
    must start at once (parking, then quick-turn fuel); departure work and deferred fuel can wait for
    their deadline, so they are left out. If every arrival job started the moment it became available,
    how many would run at the same time? For each hold-out day and hour take the maximum, then the
    q-quantile over days (a busy day)."""
    peaks = np.zeros((n_days, 24))
    for d, jobs in enumerate(make_demands(cfg, n_days, first_rep=FRESH)):
        iv = []
        for j in jobs:
            if j.kind == "park":
                iv.append((j.ready, j.ready + j.dur))
                if j.follow is not None and not j.follow.deferred:     # quick-turn fuel after parking
                    t0 = j.ready + j.dur
                    iv.append((t0, t0 + j.follow.dur))
        pts = sorted({a for a, _ in iv} | {60.0 * h for h in range(24)})
        for t in pts:
            if 0 <= t < 1440:
                h = int(t // 60)
                peaks[d, h] = max(peaks[d, h], sum(1 for a, b in iv if a <= t < b))
    return np.quantile(peaks, q, axis=0, method="inverted_cdf")


def label(starts):
    return ", ".join(f"{h:02d}" + (f" ×{n}" if n > 1 else "") for h, n in sorted((int(k), v) for k, v in starts.items()))


def main():
    cfg = load_config()
    H = cfg.shifts.shift_hours
    panels = [("Baseline (assumed)", {int(k): v for k, v in cfg.shifts.baseline_starts.items()},
               dict(cfg.resources.trucks))]
    for name, title in [("exp3_best.json", "Recommended"),
                        ("exp7_robust.json", "Robust")]:
        if os.path.exists(out(name)):
            b = load_json(name)
            panels.append((title, {int(k): v for k, v in b["starts"].items()}, b["trucks"]))
    lam, s_bar = estimate_workload(cfg)
    load = np.asarray(lam * s_bar / 60)
    peak = busy_moments(cfg, cfg.run.n_reps)
    nmax = max(sum(p[1].values()) for p in panels)
    top = max(4.6, float(np.max(peak)) + 0.6)                                                   # people scale shown (max on duty is 4)
    P.style()
    fig, axes = plt.subplots(len(panels), 1, figsize=(7, 1.2 + 2.0 * len(panels)), sharex=True)
    for ax, (title, starts, trucks) in zip(axes, panels):
        techs = shifts(starts)
        duty = on_duty(techs, H)
        x = np.arange(25)
        ax.fill_between(x, np.append(load, load[-1]), step="post", color="#d9d9d9", lw=0, zorder=1,
                        label="Average workload (tech-hours per hour)")
        ax.step(x, np.append(duty, duty[-1]), where="post", color=P.SERIES[0], lw=1.8, zorder=3,
                label="Technicians on duty")
        ax.step(x, np.append(peak, peak[-1]), where="post", color=P.INK, lw=1.0, ls=(0, (3, 2)), zorder=3,
                label="Arrivals needing a tech at once (busy moments)")
        # shift bars in a band above the people scale
        lane_h, base = 0.42, top + 0.35
        for i, h in enumerate(techs):
            y = base + i * lane_h
            for a, b in ([(h, 24), (0, h + H - 24)] if h + H > 24 else [(h, h + H)]):
                ax.barh(y, b - a, left=a, height=lane_h * 0.78, color=P.SERIES[0], alpha=0.85, zorder=2)
            ax.text(h + 0.12, y, f"{h:02d}:00", va="center", ha="left", fontsize=6.3, color="white", zorder=4)
        ax.set_ylim(0, base + nmax * lane_h)
        ax.set_yticks(range(0, int(top) + 1)); ax.set_ylabel("People")
        ax.axhline(top + 0.12, color=P.GRID, lw=0.8)
        n = len(techs)
        ax.set_title(f"{title}: {label(starts)} · {n} techs · {trucks['JetA']} Jet-A + {trucks['100LL']} 100LL truck",
                     fontsize=8.3, loc="left")
        ax.grid(axis="y", visible=False)
    P.hour_axis(axes[-1]); axes[-1].set_xlabel("Hour of day (local)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.2, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.035, 1, 1)); P.save(fig, out("fig_schedules.png")); plt.close(fig)
    print("wrote results/fig_schedules.png")


if __name__ == "__main__":
    main()
