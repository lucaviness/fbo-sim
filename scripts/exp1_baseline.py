"""Experiment 1: baseline schedule. All metrics with 95% CIs, dispatch-rule comparison on common
random numbers, weekend check, sample-size calculation, and a CRN variance-reduction demo.
Run:  .venv/bin/python -m scripts.exp1_baseline      (about 10 s)
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scripts.common import *
from src import plotting as P
from src.analysis import paired_diff, required_reps
from src.runner import make_demands, run_hourly, run_on_demands
from src.sipp import estimate_workload


def main():
    cfg = load_config()
    N = cfg.run.n_reps
    base = {int(k): v for k, v in cfg.shifts.baseline_starts.items()}
    staff = staff_of(cfg, base)
    dem = make_demands(cfg, N)                                   # replications 0..N-1, weekday

    # --- all metrics with CIs, three dispatch rules, same demand (CRN)
    runs = {r: run_on_demands(cfg, dem, staff, rule=r) for r in ("edf_fcfs", "fcfs", "arrivals_first")}
    rows = [ci_row(f"weekday / {r}", df) for r, df in runs.items()]
    wk = run_on_demands(cfg, make_demands(cfg, N, weekend=True), staff)
    rows.append(ci_row("weekend / edf_fcfs", wk))
    pd.DataFrame(rows).to_csv(out("exp1_baseline_metrics.csv"), index=False)

    # --- paired differences between rules (CRN)
    pr = []
    for other in ("fcfs", "arrivals_first"):
        for col in ("on_time", "mean_wait", "total_cost"):
            m, hw, _ = paired_diff(runs["edf_fcfs"][col], runs[other][col])
            pr.append({"comparison": f"edf_fcfs - {other}", "metric": col, "mean_diff": m, "half_width": hw})
    pd.DataFrame(pr).to_csv(out("exp1_rule_differences.csv"), index=False)

    # --- sweep of the EDF interleaving parameter (D-06): arrival effective deadline = arrival + x min.
    # Only priorities change; aircraft, gallons and times are identical across x (CRN).
    sw = []
    for x in (5, 15, 30, 45, 60, 90, 120):
        c2 = cfg.override({"service.arrival_target_wait": x})
        df = run_on_demands(c2, make_demands(c2, N), staff)
        sw.append(ci_row(f"edf_fcfs, arrival slack {x} min", df, ["on_time", "mean_wait", "p90_wait", "total_cost"]))
    sw.append(ci_row("fcfs", runs["fcfs"], ["on_time", "mean_wait", "p90_wait", "total_cost"]))
    pd.DataFrame(sw).to_csv(out("exp1_edf_slack_sweep.csv"), index=False)

    # --- anatomy of late departure jobs under the baseline rule (why are they late?)
    from src.runner import _sim
    late = []
    for jobs in dem:
        _sim(cfg, jobs, staff, dict(cfg.resources.trucks), "edf_fcfs")
        late += [{"minutes_late": j.finish - j.deadline, "lead_time": j.deadline - j.release, "duration": j.dur,
                  "waited": j.start - j.release, "kind": j.kind, "fuel_type": j.ftype, "departure_hour": int(j.deadline // 60)}
                 for j in jobs if j.origin == "dep" and 0 <= j.deadline < 1440 and j.finish is not None and j.finish > j.deadline]
    late = pd.DataFrame(late)
    late.to_csv(out("exp1_late_jobs.csv"), index=False)
    print("late jobs:", len(late), late[["minutes_late", "lead_time", "duration", "waited"]].median().round(1).to_dict(),
          "| share that could not have made it even if started at once:", round(float((late.duration > late.lead_time).mean()), 3))

    # --- sample size: replications needed for a target CI half-width (pilot = these N reps)
    b = runs["edf_fcfs"]
    targets = {"on_time": 0.005, "mean_wait": 0.25, "total_cost": 25.0}
    ss = [{"metric": k, "pilot_std": b[k].std(ddof=1), "half_width_at_pilot_n": ci_row("", b)[k + "_hw"],
           "target_half_width": h, "required_reps": required_reps(b[k], h)} for k, h in targets.items()]
    pd.DataFrame(ss).to_csv(out("exp1_sample_size.csv"), index=False)

    # --- CRN demo: baseline vs baseline + 1 tech at 10:00; same demand vs independent demand
    plus = dict(base); plus[10] = plus.get(10, 0) + 1
    a = run_on_demands(cfg, dem, staff)
    b_crn = run_on_demands(cfg, dem, staff_of(cfg, plus))
    b_ind = run_on_demands(cfg, make_demands(cfg, N, first_rep=N), staff_of(cfg, plus))
    crn = []
    for col in ("on_time", "total_cost"):
        m1, h1, _ = paired_diff(b_crn[col], a[col])
        d_ind = b_ind[col].values - a[col].values
        m2, h2, _ = paired_diff(b_ind[col], a[col])
        crn.append({"metric": col, "diff_crn": m1, "hw_crn": h1, "diff_independent": m2, "hw_independent": h2,
                    "variance_ratio_ind_over_crn": np.var(d_ind, ddof=1) / np.var(b_crn[col].values - a[col].values, ddof=1)})
    pd.DataFrame(crn).to_csv(out("exp1_crn_demo.csv"), index=False)

    # --- figures
    P.style()
    lam, s_bar = estimate_workload(cfg)
    load = lam * s_bar / 60.0                                    # offered load in techs
    fig, ax = plt.subplots(figsize=(7, 3.2))
    P.step_hours(ax, staff, color=P.SERIES[0], label="Techs on shift (baseline)")
    P.step_hours(ax, list(load), color=P.SERIES[1], label="Offered load (job-hours per hour)")
    ax.text(10.2, staff[10] + 0.08, "techs on shift", color=P.MUTED, fontsize=8)
    ax.text(10.2, load[10] + 0.08, "offered load", color=P.MUTED, fontsize=8)
    ax.set_ylabel("Techs"); ax.set_ylim(0, max(staff) + 0.8); P.hour_axis(ax)
    ax.set_title("Baseline staffing vs. offered work, weekday"); ax.legend(loc="upper left")
    fig.tight_layout(); P.save(fig, out("exp1_staffing_vs_load.png")); plt.close(fig)

    hr = run_hourly(cfg, dem, staff, tau=cfg.sipp.wait_threshold_min)
    hourly = pd.DataFrame({"hour": range(24), "staff": staff, "offered_load_techs": load,
                           "departures_per_day": hr["dep_n"] / N,
                           "on_time_share": 1 - hr["dep_late"] / np.maximum(hr["dep_n"], 1),
                           "arrivals_per_day": hr["arr_n"] / N,
                           "mean_arrival_wait_min": hr["arr_wait_sum"] / np.maximum(hr["arr_n"], 1)})
    hourly.to_csv(out("exp1_hourly.csv"), index=False)
    fig, axes = plt.subplots(2, 1, figsize=(7, 5), sharex=True)
    lim = 100 * (1 - cfg.costs.target_on_time)
    axes[0].bar(hourly.hour + 0.5, 100 * (1 - hourly.on_time_share), width=0.8, color=P.SERIES[0])
    axes[0].axhline(lim, color=P.MUTED, lw=1, ls="--")
    axes[0].text(0.2, lim + 0.12, f"target: at most {lim:.0f}% late", ha="left", fontsize=8, color=P.MUTED)
    axes[0].set_ylim(0, lim + 1); axes[0].set_ylabel("Departures late, %")
    axes[0].set_title("Baseline: late departures by scheduled departure hour")
    axes[1].bar(hourly.hour + 0.5, hourly.mean_arrival_wait_min, width=0.8, color=P.SERIES[0])
    axes[1].set_ylabel("Mean wait to be parked (min)")
    axes[1].set_title("Baseline: arrival wait by arrival hour"); P.hour_axis(axes[1])
    fig.tight_layout(); P.save(fig, out("exp1_hourly_service.png")); plt.close(fig)
    print(pd.DataFrame(rows).round(3).T); print(pd.DataFrame(sw).round(3)); print(pd.DataFrame(pr).round(4)); print(pd.DataFrame(ss).round(4)); print(pd.DataFrame(crn).round(4))


if __name__ == "__main__":
    main()
