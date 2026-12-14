"""Experiment 2: SIPP and lagged SIPP staffing vs. simulation (Green, Kolesar & Whitt 2007).

2a  Real model. Hourly requirements from M/M/k per hour, simulated (i) as raw hourly headcounts and
    (ii) as the cheapest 8-hour shift cover, next to the baseline schedule.
2b  What-if with every job 4x longer (mean service ~47 min, close to the 60-min staffing period) and
    plenty of trucks, to show when the lag correction matters. Arrival-wait metric only.
Run:  .venv/bin/python -m scripts.exp2_sipp      (about 20 s)
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scripts.common import *
from src import plotting as P
from src.runner import make_demands, run_hourly, run_on_demands
from src.sipp import (cover_with_shifts, estimate_workload, lagged_rates, prob_wait_exceeds,
                      sipp_requirements)


def plans_for(cfg):
    tau, alpha = cfg.sipp.wait_threshold_min, cfg.sipp.max_prob
    lam, s_bar = estimate_workload(cfg)
    lam_lag = lagged_rates(lam, s_bar)
    req = sipp_requirements(lam, s_bar, tau, alpha, cfg.shifts.min_staff)
    req_lag = sipp_requirements(lam_lag, s_bar, tau, alpha, cfg.shifts.min_staff)
    return lam, lam_lag, s_bar, req, req_lag


def hourly_table(cfg, dem, plans, tau):
    frames = []
    for name, staff in plans.items():
        h = run_hourly(cfg, dem, staff, tau=tau)
        frames.append(pd.DataFrame({"plan": name, "hour": range(24), "staff": staff,
                                    "p_arrival_wait_gt_tau": h["arr_gt_tau"] / np.maximum(h["arr_n"], 1),
                                    "late_share": h["dep_late"] / np.maximum(h["dep_n"], 1),
                                    "arrivals": h["arr_n"], "departures": h["dep_n"]}))
    return pd.concat(frames)


def main():
    cfg = load_config()
    N, tau, alpha = cfg.run.n_reps, cfg.sipp.wait_threshold_min, cfg.sipp.max_prob
    P.style()

    # ---------------- 2a: the real model
    lam, lam_lag, s_bar, req, req_lag = plans_for(cfg)
    cover = cover_with_shifts(req, cfg.shifts.start_hours, cfg.shifts.shift_hours)
    cover_lag = cover_with_shifts(req_lag, cfg.shifts.start_hours, cfg.shifts.shift_hours)
    base = staff_of(cfg, cfg.shifts.baseline_starts)
    mu = 1 / s_bar
    pd.DataFrame({"hour": range(24), "jobs_per_hour": lam, "jobs_per_hour_lagged": lam_lag,
                  "sipp_techs": req, "lagged_sipp_techs": req_lag,
                  "sipp_shift_cover": staff_of(cfg, cover), "lagged_shift_cover": staff_of(cfg, cover_lag),
                  "baseline": base,
                  "mmk_p_wait_gt_tau_at_sipp": [prob_wait_exceeds(l / 60, mu, k, tau) for l, k in zip(lam, req)],
                  }).to_csv(out("exp2_requirements.csv"), index=False)
    save_json("exp2_sipp_covers.json", {"mean_service_min": s_bar, "sipp_cover": cover, "lagged_cover": cover_lag,
                                        "sipp_tech_hours": int(sum(req)), "lagged_tech_hours": int(sum(req_lag))})
    dem = make_demands(cfg, N)
    plans = {"SIPP hourly": req, "lagged SIPP hourly": req_lag, "SIPP 8h-shift cover": staff_of(cfg, cover),
             "lagged SIPP 8h-shift cover": staff_of(cfg, cover_lag), "baseline": base}
    rows = [ci_row(name, run_on_demands(cfg, dem, st)) for name, st in plans.items()]
    pd.DataFrame(rows).to_csv(out("exp2a_metrics.csv"), index=False)
    ht = hourly_table(cfg, dem, plans, tau)
    ht.to_csv(out("exp2a_hourly.csv"), index=False)

    fig, axes = plt.subplots(3, 1, figsize=(7, 7.2), sharex=True)
    show = ["SIPP hourly", "baseline"]
    for i, name in enumerate(show):
        P.step_hours(axes[0], plans[name], color=P.SERIES[i], label=name)
        d = ht[ht.plan == name]
        P.step_hours(axes[1], list(100 * d.p_arrival_wait_gt_tau), color=P.SERIES[i], label=name)
        P.step_hours(axes[2], list(100 * d.late_share), color=P.SERIES[i], label=name)
    axes[0].set_ylabel("Techs on shift"); axes[0].set_title("Staffing: SIPP requirement vs. baseline"); axes[0].legend()
    axes[1].axhline(100 * alpha, color=P.MUTED, lw=1, ls="--")
    axes[1].text(6.2, 100 * alpha + 0.2, f"SIPP target {100*alpha:.0f}%", ha="left", fontsize=8, color=P.MUTED)
    axes[1].set_ylabel(f"Arrivals waiting > {tau} min, %"); axes[1].set_title("Simulated arrival delay by hour")
    axes[2].axhline(100 * (1 - cfg.costs.target_on_time), color=P.MUTED, lw=1, ls="--")
    axes[2].text(24, 100 * (1 - cfg.costs.target_on_time) - 0.15, "on-time target: at most 5% late", ha="right", va="top", fontsize=8, color=P.MUTED)
    axes[2].set_ylabel("Departures late, %"); axes[2].set_title("Simulated late departures by scheduled hour")
    P.hour_axis(axes[2]); fig.tight_layout(); P.save(fig, out("exp2a_sipp_vs_sim.png")); plt.close(fig)

    # ---------------- 2b: long service times (what-if), where the lag matters
    c2 = cfg.override({"service.duration_mult": 4.0})
    big = {"100LL": 20, "JetA": 20}                      # trucks never bind: isolates the tech queue
    lam2, lam2_lag, s2, req2, req2_lag = plans_for(c2)
    dem2 = make_demands(c2, N)
    plans2 = {"SIPP hourly": req2, "lagged SIPP hourly": req2_lag}
    rows2 = [ci_row(name, run_on_demands(c2, dem2, st, trucks=big), ["mean_wait", "p90_wait", "tech_util"]) | {"tech_hours": int(sum(st)), "mean_service_min": s2}
             for name, st in plans2.items()]
    pd.DataFrame(rows2).to_csv(out("exp2b_metrics.csv"), index=False)
    frames = []
    for name, st in plans2.items():
        h = run_hourly(c2, dem2, st, trucks=big, tau=tau)
        frames.append(pd.DataFrame({"plan": name, "hour": range(24), "staff": st,
                                    "p_arrival_wait_gt_tau": h["arr_gt_tau"] / np.maximum(h["arr_n"], 1)}))
    h2 = pd.concat(frames); h2.to_csv(out("exp2b_hourly.csv"), index=False)
    fig, axes = plt.subplots(2, 1, figsize=(7, 5), sharex=True)
    for i, name in enumerate(plans2):
        d = h2[h2.plan == name]
        P.step_hours(axes[0], list(d.staff), color=P.SERIES[i], label=name)
        P.step_hours(axes[1], list(100 * d.p_arrival_wait_gt_tau), color=P.SERIES[i], label=name)
    axes[0].set_ylabel("Techs on shift"); axes[0].legend()
    axes[0].set_title(f"What-if: jobs 4x longer (mean service {s2:.0f} min vs. 60-min periods)")
    axes[1].axhline(100 * alpha, color=P.MUTED, lw=1, ls="--")
    axes[1].text(6.2, 100 * alpha + 0.2, f"SIPP target {100*alpha:.0f}%", ha="left", fontsize=8, color=P.MUTED)
    axes[1].set_ylabel(f"Arrivals waiting > {tau} min, %"); axes[1].set_title("Simulated arrival delay by hour")
    P.hour_axis(axes[1]); fig.tight_layout(); P.save(fig, out("exp2b_long_service.png")); plt.close(fig)

    print("mean service", s_bar, "| 4x:", s2)
    print(pd.read_csv(out("exp2_requirements.csv")).round(3).to_string())
    print(pd.DataFrame(rows)[["case", "on_time", "on_time_hw", "mean_wait", "mean_wait_hw", "labor_cost", "total_cost", "total_cost_hw"]].round(3))
    print(pd.DataFrame(rows2).round(3).to_string())
    print(h2.pivot(index="hour", columns="plan", values=["staff", "p_arrival_wait_gt_tau"]).round(3).to_string())
    print(ht[ht.plan.isin(show)].pivot(index="hour", columns="plan", values=["p_arrival_wait_gt_tau", "late_share"]).round(3).to_string())


if __name__ == "__main__":
    main()
