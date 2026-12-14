"""Video clip: the same afternoon under the baseline and the recommended schedule, side by side.

Both schedules are simulated on exactly the same hold-out day (common random numbers), so every
aircraft lands at the same moment in both panels; only the staffing differs. The clip runs from
12:00 to 19:00. In each panel:
- circles: technicians on duty (navy = working, white = free, gray = off duty);
- plane symbols: aircraft waiting right now (to be parked, or for quick-turn fuel), with how long each
  has waited, brick red once past 10 minutes; "no truck" when every truck of its fuel type is busy;
- counters: arrivals that waited more than 10 minutes, and late departures, so far today.
Below, one chart traces the number of aircraft waiting under each schedule.

Simulation only reports when each job started and finished, not which technician did it; the circles
show how many technicians are working, which is all the animation needs.

The day is chosen by rule, not by eye: among the 200 hold-out days, the one at the 90th percentile of
the baseline's afternoon long waits (a busy afternoon, busier than nine days in ten; staffing is set for
busy days, as in Figure 5). The choice is printed.

Needs ffmpeg and results/exp3_best.json.
Run:  .venv/bin/python -m scripts.anim_same_day        -> results/anim_same_day.mp4 (+ poster PNG)
"""
import copy

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter
import numpy as np

from scripts.common import *
from src import plotting as P
from src.runner import _sim, make_demands

T0, T1 = 12 * 60.0, 19 * 60.0      # clip window, minutes after midnight
FPS, SECONDS = 30, 28               # 7 simulated hours in 28 s (one minute = 2 frames)
LONG = 10.0                         # "long wait" threshold for unannounced arrivals (the standard)
NAVY, GRAY, BRICK, INK = P.SERIES[0], "#b8c2cf", P.CRITICAL, "#222222"


def staff_curve(starts, H):
    c = np.zeros(24, int)
    for h, n in starts.items():
        for t in range(int(h), int(h) + H):
            c[t % 24] += n
    return c


def run(cfg, jobs, starts, trucks):
    jobs = copy.deepcopy(jobs)
    _sim(cfg, jobs, staff_of(cfg, starts), trucks, "edf_fcfs")
    return jobs


def waits(jobs):
    """Intervals during which an aircraft is waiting: (start, end, is_jet, fuel type or None).
    Parking: from touchdown until a technician starts (called-ahead jets are usually met at once).
    Quick-turn fuel: from the end of parking until fueling starts."""
    out = []
    for j in jobs:
        if j.kind == "park" and j.start is not None and j.start > j.ready:
            out.append((j.ready, j.start, j.cls >= 2, None))
        if j.kind == "fuel" and j.origin == "arr" and not j.deferred and j.start is not None and j.start > j.release:
            out.append((j.release, j.start, j.cls >= 2, j.ftype))
    return out


def late_times(jobs):
    """Departure time of each departure that left late (any of its jobs finished after the deadline)."""
    late = {}
    for j in jobs:
        if j.origin == "dep" and j.deadline is not None and (j.finish is None or j.finish > j.deadline + 1e-9):
            late[j.ac] = j.deadline
    return sorted(late.values())


def long_wait_times(jobs):
    """Moment each unannounced arrival crossed the 10-minute mark."""
    return sorted(j.ready + LONG for j in jobs
                  if j.kind == "park" and j.announce is None and j.start is not None and j.start - j.ready > LONG)


def working(jobs, t):
    return sum(1 for j in jobs if j.start is not None and j.start <= t < (j.finish or 1e18))


def pick_day(cfg, demands, base, rec):
    scores = []
    for jobs in demands:
        b = run(cfg, jobs, *base)
        scores.append(sum(1 for x in long_wait_times(b) if T0 <= x < T1))
    q = np.quantile(scores, 0.9, method="inverted_cdf")
    i = int(np.argmin([abs(s - q) + 1e-3 * k for k, s in enumerate(scores)]))
    return i, scores[i], float(np.median(scores))


def main():
    P.style()
    cfg = load_config()
    H = cfg.shifts.shift_hours
    best = load_json("exp3_best.json")
    base = ({int(k): v for k, v in cfg.shifts.baseline_starts.items()}, dict(cfg.resources.trucks))
    rec = ({int(k): v for k, v in best["starts"].items()}, best["trucks"])
    demands = make_demands(cfg, cfg.run.n_reps, first_rep=FRESH)
    i, s, med = pick_day(cfg, demands, base, rec)
    print(f"hold-out day {FRESH + i}: baseline has {s} afternoon arrivals waiting >10 min (median day {med:.0f})")

    panels = []
    for name, (starts, trucks) in [("Baseline (assumed)", base), ("Recommended", rec)]:
        jobs = run(cfg, demands[i], starts, trucks)
        panels.append(dict(name=name, jobs=jobs, trucks=trucks, staff=staff_curve(starts, H), w=waits(jobs),
                           late=late_times(jobs), longw=long_wait_times(jobs)))
    slots = int(max(p["staff"][12:19].max() for p in panels))
    grid = np.arange(T0, T1 + 0.01, 1.0)
    for p in panels:
        p["n_wait"] = np.array([sum(1 for a, b, *_ in p["w"] if a <= t < b) for t in grid])

    fig = plt.figure(figsize=(12.8, 7.2), dpi=150)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1], hspace=0.28, wspace=0.08,
                          left=0.05, right=0.97, top=0.86, bottom=0.09)
    clock = fig.text(0.5, 0.935, "", ha="center", va="center", fontsize=26, weight="bold", color=INK)
    fig.text(0.5, 0.885, "A busy afternoon. Same aircraft in both. Only the staffing differs.", ha="center",
             fontsize=11.5, color="#555555")
    ramp = [fig.add_subplot(gs[0, k]) for k in range(2)]
    chart = fig.add_subplot(gs[1, :])
    nmax = max(p["n_wait"].max() for p in panels)

    def draw(t):
        clock.set_text(f"{int(t // 60):02d}:{int(t % 60):02d}")
        for ax, p in zip(ramp, panels):
            ax.clear(); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
            ax.add_patch(plt.Rectangle((0, 0), 10, 10, fc="#f6f7f9", ec="none"))
            on = int(p["staff"][int(t // 60) % 24]); busy = min(working(p["jobs"], t), max(on, 1))
            ax.text(0.35, 9.3, p["name"], fontsize=15, weight="bold", color=INK, va="center")
            ax.text(0.35, 8.45, f"{on} technician{'s' if on != 1 else ''} on duty", fontsize=11.5,
                    color="#444444", va="center")
            for k in range(slots):                                   # technicians
                x = 0.9 + 1.25 * k
                if k < busy:
                    fc, ec, ls = NAVY, NAVY, "-"
                elif k < on:
                    fc, ec, ls = "white", NAVY, "-"
                else:
                    fc, ec, ls = "none", GRAY, (0, (2, 2))
                ax.scatter([x], [7.0], s=900, marker="o", fc=fc, ec=ec, lw=2, ls=ls, zorder=3)
            ax.text(0.9 + 1.25 * slots - 0.2, 7.0, "navy = working", fontsize=9, color="#666666", va="center")
            ax.text(0.35, 5.6, "Aircraft waiting:", fontsize=11, color="#444444", va="center")
            now = sorted([(a, jet, ft) for a, b, jet, ft in p["w"] if a <= t < b])
            in_use = {}
            for j in p["jobs"]:
                if j.kind == "fuel" and j.start is not None and j.start <= t < (j.finish or 1e18):
                    in_use[j.ftype] = in_use.get(j.ftype, 0) + 1
            for k, (a, jet, ft) in enumerate(now[:8]):                # waiting aircraft
                x = 0.9 + 1.15 * k; m = t - a
                col = BRICK if m > LONG else (NAVY if jet else "#6d6d6d")
                ax.text(x, 4.35, "✈", fontsize=24 if jet else 18, color=col, ha="center", va="center")
                ax.text(x, 3.3, f"{m:.0f} min", fontsize=9, color=col, ha="center", va="center")
                if ft is not None and in_use.get(ft, 0) >= p["trucks"].get(ft, 0):
                    ax.text(x, 2.65, "no truck", fontsize=8, color="#666666", ha="center", va="center",
                            style="italic")
            if len(now) > 8:
                ax.text(9.6, 4.35, f"+{len(now) - 8}", fontsize=12, color=BRICK, va="center", ha="right")
            if not now:
                ax.text(0.9, 4.35, "none", fontsize=11, color="#999999", va="center", style="italic")
            nl = sum(1 for x in p["longw"] if T0 <= x <= t); nd = sum(1 for x in p["late"] if T0 <= x <= t)
            ax.text(0.35, 1.6, f"Arrivals waited over 10 min: {nl}", fontsize=12, va="center",
                    color=BRICK if nl else INK, weight="bold" if nl else "normal")
            ax.text(0.35, 0.65, f"Late departures: {nd}", fontsize=12, va="center",
                    color=BRICK if nd else INK, weight="bold" if nd else "normal")
        chart.clear()
        k = int(round(t - T0)) + 1
        for p, col, lw in zip(panels, ["#8c8c8c", NAVY], [1.6, 2.2]):
            chart.step(grid[:k] / 60, p["n_wait"][:k], where="post", color=col, lw=lw, label=p["name"])
        chart.axvline(t / 60, color="#999999", lw=0.8)
        chart.set_xlim(T0 / 60, T1 / 60); chart.set_ylim(0, nmax + 1)
        chart.set_xticks(range(12, 20)); chart.set_xticklabels([f"{h:02d}:00" for h in range(12, 20)])
        chart.set_ylabel("Aircraft waiting"); chart.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
        chart.legend(loc="upper left", frameon=False, fontsize=10)
        for s in ("top", "right"):
            chart.spines[s].set_visible(False)

    n_frames = FPS * SECONDS
    ts = np.linspace(T0, T1, n_frames)
    hold = [T1] * (FPS * 3)                                          # hold the last frame 3 s
    path = out("anim_same_day.mp4")
    writer = FFMpegWriter(fps=FPS, bitrate=6000, codec="libx264", extra_args=["-pix_fmt", "yuv420p"])
    with writer.saving(fig, path, dpi=150):
        for t in list(ts) + hold:
            draw(t); writer.grab_frame()
    draw(16 * 60.0); fig.savefig(out("anim_same_day_poster.png"), dpi=150)
    for p in panels:
        print(f"{p['name']}: {sum(1 for x in p['longw'] if T0 <= x <= T1)} long waits, "
              f"{sum(1 for x in p['late'] if T0 <= x <= T1)} late departures, max waiting {p['n_wait'].max()}")
    print("wrote", path)


if __name__ == "__main__":
    main()
