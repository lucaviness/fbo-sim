"""Figure: where in the day each schedule misses, baseline vs recommended (hold-out weekdays).

Top: share of departures late, by scheduled departure hour (target: at most 5%).
Bottom: share of unannounced arrivals (pistons and some turboprops) waiting more than 10 minutes to
be parked, by arrival hour; the standard is that 90% are met within 10 minutes, so at most 10%.
Hours with fewer than MIN_OBS observations over all days are shaded gray (too few flights to say).
Simulates both schedules on the 200 hold-out days (common random numbers): a few seconds.
Run:  .venv/bin/python -m scripts.fig_hourly      (needs results/exp3_best.json)
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

from scripts.common import FRESH, load_config, load_json, out, staff_of
from src import plotting as P
from src.runner import _sim, make_demands

MIN_OBS = 100            # observations per hour over all replications (0.5 per day)


def hourly(cfg, demands, starts, trucks):
    staff = staff_of(cfg, starts)
    late_n, late_k, arr_n, arr_k = (np.zeros(24) for _ in range(4))
    tau = cfg.costs.target_p90_wait_unannounced
    for jobs in demands:
        res = _sim(cfg, jobs, staff, trucks, "edf_fcfs")
        dep = {}
        for j in res.jobs:
            if j.origin == "dep" and 0 <= j.deadline < 1440:
                ok = j.finish is not None and j.finish <= j.deadline
                dep[j.ac] = (dep.get(j.ac, (True, 0))[0] and ok, j.deadline)
            if j.kind == "park" and j.announce is None and 0 <= j.ready < 1440:
                h = int(j.ready // 60)
                arr_n[h] += 1
                arr_k[h] += (j.start is None or j.start - j.ready > tau)
        for ok, D in dep.values():
            h = int(D // 60)
            late_n[h] += 1
            late_k[h] += not ok
    pct = lambda k, n: np.where(n >= MIN_OBS, 100 * k / np.maximum(n, 1), np.nan)
    return pct(late_k, late_n), pct(arr_k, arr_n)


def main():
    cfg = load_config()
    best = load_json("exp3_best.json")
    dem = make_demands(cfg, cfg.run.n_reps, first_rep=FRESH)
    cases = [("Baseline (5 techs)", {int(k): v for k, v in cfg.shifts.baseline_starts.items()}, dict(cfg.resources.trucks), "#b8c2cf"),
             ("Recommended (6 techs)", {int(k): v for k, v in best["starts"].items()}, best["trucks"], P.SERIES[0])]
    data = [(name, col, *hourly(cfg, dem, s, t)) for name, s, t, col in cases]

    P.style()
    fig, axes = plt.subplots(2, 1, figsize=(7, 5.0), sharex=True)
    h = np.arange(24)
    w = 0.4
    for k, (ax, target, ylab) in enumerate(zip(axes, [100 * (1 - cfg.costs.target_on_time), 10.0],
                                                ["Departures late, %", "Unannounced arrivals\nwaiting > 10 min, %"])):
        for i, (name, col, late, arr) in enumerate(data):
            y = late if k == 0 else arr
            ax.bar(h + 0.5 + (i - 0.5) * w, np.nan_to_num(y), width=w, color=col, edgecolor=P.INK, lw=0.3)
        masked = np.isnan(data[0][2 + k]) & np.isnan(data[1][2 + k])
        for hh in np.where(masked)[0]:
            ax.axvspan(hh, hh + 1, color="#efefef", lw=0, zorder=0)
        runs = np.split(np.where(masked)[0], np.where(np.diff(np.where(masked)[0]) != 1)[0] + 1)
        first = max(runs, key=len) if masked.any() else []
        if len(first) >= 3:
            ax.text((first[0] + first[-1] + 1) / 2, 0.97, "Too few\nflights", transform=ax.get_xaxis_transform(),
                    ha="center", va="top", fontsize=7, color=P.MUTED)
        ax.axhline(target, color=P.INK, lw=0.9, ls="--")
        ax.text(23.9, target, f"limit {target:.0f}% ", va="bottom", ha="right", fontsize=7.5, color=P.INK)
        ax.set_ylabel(ylab)
        ymax = np.nanmax([np.nanmax(d[2 + k]) for d in data])
        ax.set_ylim(0, max(ymax * 1.12, target * 1.5))
        ax.grid(axis="x", visible=False)
    axes[0].legend(handles=[Patch(fc=c, ec=P.INK, lw=0.3, label=n) for n, c, *_ in data], loc="upper right",
                   fontsize=7.5, frameon=False)
    axes[1].set_xlim(0, 24); axes[1].set_xticks(range(0, 25, 3)); axes[1].set_xlabel("Hour of day (local)")
    fig.tight_layout(); P.save(fig, out("fig_hourly.png")); plt.close(fig)
    print("wrote results/fig_hourly.png")


if __name__ == "__main__":
    main()
