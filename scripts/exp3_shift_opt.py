"""Experiment 3: minimum-cost shift pattern + truck fleet meeting the on-time target.

Exact enumeration with a cost lower bound (src/search.py) on search replications 0..N-1 (CRN),
then the 10 cheapest feasible schedules are re-run on fresh replications (hold-out) so the reported
numbers are not biased by having been selected. Also repeated under the FCFS dispatch rule.
Run:  .venv/bin/python -m scripts.exp3_shift_opt      (about 1-3 min on 8 cores)
"""
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scripts.common import *
from src import plotting as P
from src.analysis import paired_diff
from src.runner import make_demands, run_on_demands
from src.search import enumerate_optimum, truck_options
from src.sipp import estimate_workload


def label(starts):
    return " ".join(f"{int(h):02d}:00x{n}" for h, n in sorted((int(k), v) for k, v in starts.items()))


def to_frame(rows):
    return pd.DataFrame([{"schedule": label(s), "n_techs": sum(s.values()), "jeta_trucks": t["JetA"],
                          "avgas_trucks": t["100LL"], "total_cost": c, "on_time": ot, "mean_wait": w, "p90_wait_called": pc,
                          "p90_wait_unannounced": pu, "starts": s, "trucks": t} for s, t, c, ot, w, pc, pu in rows])


def feasible_mask(df, cfg):
    c = cfg.costs
    return ((df.on_time >= c.target_on_time) & (df.p90_wait_called <= c.target_p90_wait_called)
            & (df.p90_wait_unannounced <= c.target_p90_wait_unannounced))


def main():
    cfg = load_config()
    N, target = cfg.run.n_reps, cfg.costs.target_on_time
    opts = truck_options(cfg)
    t0 = time.time()
    rows, best = enumerate_optimum(cfg, opts)
    print(f"search took {time.time() - t0:.0f} s, {len(rows)} schedule x fleet combinations")
    df = to_frame(rows)
    df.drop(columns=["starts", "trucks"]).to_csv(out("exp3_all_evaluated.csv"), index=False)

    # --- hold-out evaluation of the top 10 feasible + the baseline, all on the same fresh demand
    top = df[feasible_mask(df, cfg)].nsmallest(10, "total_cost")
    fresh = make_demands(cfg, N, first_rep=FRESH)
    base_starts = {int(k): v for k, v in cfg.shifts.baseline_starts.items()}
    base_df = run_on_demands(cfg, fresh, staff_of(cfg, base_starts))
    out_rows, runs = [], {}
    for _, r in top.iterrows():
        d = run_on_demands(cfg, fresh, staff_of(cfg, r.starts), r.trucks)
        runs[r.name] = d
        row = ci_row(r.schedule, d) | {"jeta_trucks": r.jeta_trucks, "avgas_trucks": r.avgas_trucks,
                                       "n_techs": r.n_techs, "search_cost": r.total_cost, "search_on_time": r.on_time}
        m, hw, _ = paired_diff(d.total_cost, base_df.total_cost)
        row["cost_minus_baseline"], row["cost_minus_baseline_hw"] = m, hw
        out_rows.append(row)
    out_rows.append(ci_row("BASELINE " + label(base_starts), base_df) | {
        "jeta_trucks": cfg.resources.trucks["JetA"], "avgas_trucks": cfg.resources.trucks["100LL"],
        "n_techs": sum(base_starts.values())})
    pd.DataFrame(out_rows).to_csv(out("exp3_top10_holdout.csv"), index=False)
    b = top.iloc[0]
    save_json("exp3_best.json", {"starts": {str(k): v for k, v in b.starts.items()}, "trucks": b.trucks,
                                 "label": b.schedule, "search_cost": b.total_cost, "search_on_time": b.on_time})

    # --- truck decision: best shift pattern for each fleet
    fleet = (df[feasible_mask(df, cfg)].sort_values("total_cost")
             .groupby(["jeta_trucks", "avgas_trucks"], as_index=False).first()
             .drop(columns=["starts", "trucks"]))
    fleet.to_csv(out("exp3_best_by_fleet.csv"), index=False)

    # --- same search under FCFS dispatch (does the best schedule depend on the rule?)
    rows_f, best_f = enumerate_optimum(cfg, opts, rule="fcfs")
    bf = to_frame([best_f]).iloc[0]
    d_f = run_on_demands(cfg, fresh, staff_of(cfg, bf.starts), bf.trucks, rule="fcfs")
    pd.DataFrame([ci_row("FCFS optimum: " + bf.schedule, d_f) | {"jeta_trucks": bf.jeta_trucks, "avgas_trucks": bf.avgas_trucks},
                  ci_row("EDF optimum: " + b.schedule, runs[b.name]) | {"jeta_trucks": b.jeta_trucks, "avgas_trucks": b.avgas_trucks}]
                 ).to_csv(out("exp3_rule_comparison.csv"), index=False)

    # --- figures
    P.style()
    fig, ax = plt.subplots(figsize=(7, 4.2))
    xmin = 60
    ns = sorted(df.n_techs.unique())
    for i, n in enumerate(ns):
        d = df[(df.n_techs == n) & (df.on_time >= xmin / 100)]
        if d.empty:                                   # colour still follows n, slot is just unused
            continue
        ax.scatter(100 * d.on_time, d.total_cost, s=9, color=P.SERIES[i], alpha=0.45, linewidths=0, label=f"{n} techs")
    ax.axvline(100 * target, color=P.MUTED, lw=1, ls="--")
    ax.text(100 * target - 0.15, ax.get_ylim()[1], "target 95%", ha="right", va="top", fontsize=8, color=P.MUTED)
    ax.scatter([100 * b.on_time], [b.total_cost], s=70, facecolors="none", edgecolors=P.INK, linewidths=1.5)
    ax.annotate(f"minimum cost\n{b.schedule}", (100 * b.on_time, b.total_cost), xytext=(-40, 70),
                textcoords="offset points", ha="center", fontsize=8, arrowprops={"arrowstyle": "-", "color": P.MUTED})
    ax.set_xlabel("Departures on time, % (search replications)"); ax.set_ylabel("Mean total cost, USD per day")
    ax.set_xlim(xmin, 100.5)
    ax.set_title("Every evaluated schedule: cost vs. on-time share")
    leg = ax.legend(loc="upper left", markerscale=2.5)
    for h in leg.legend_handles:
        h.set_alpha(1)
    fig.tight_layout(); P.save(fig, out("exp3_cost_vs_ontime.png")); plt.close(fig)

    lam, s_bar = estimate_workload(cfg)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    P.step_hours(ax, staff_of(cfg, b.starts), color=P.SERIES[0], label=f"Optimized ({b.schedule})")
    P.step_hours(ax, staff_of(cfg, base_starts), color=P.SERIES[1], label=f"Baseline ({label(base_starts)})", ls="--")
    P.step_hours(ax, list(lam * s_bar / 60), color=P.SERIES[2], label="Offered load (job-hours per hour)")
    ax.set_ylabel("Techs"); ax.set_ylim(0, 4.2); P.hour_axis(ax); ax.legend(loc="upper left")
    ax.set_title("Optimized vs. baseline staffing")
    fig.tight_layout(); P.save(fig, out("exp3_staffing.png")); plt.close(fig)

    show = ["case", "n_techs", "jeta_trucks", "avgas_trucks", "on_time", "on_time_hw", "mean_wait", "total_cost", "total_cost_hw", "cost_minus_baseline", "cost_minus_baseline_hw", "search_cost", "search_on_time"]
    print(pd.DataFrame(out_rows)[show].round(3).to_string())
    print(fleet.round(3).to_string())
    print(pd.read_csv(out("exp3_rule_comparison.csv"))[["case", "jeta_trucks", "avgas_trucks", "on_time", "on_time_hw", "mean_wait", "total_cost", "total_cost_hw"]].round(3).to_string())


if __name__ == "__main__":
    main()
