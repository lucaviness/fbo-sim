"""Experiment 4: sensitivity. For each scenario: (a) how the baseline and the Experiment-3 schedule
hold up, on fresh replications with CIs; (b) the re-optimized schedule for that scenario
(exact enumeration on REOPT_REPS search replications, then hold-out evaluation).
Needs results/exp3_best.json (run exp3 first).
Run:  .venv/bin/python -m scripts.exp4_sensitivity      (about 15-30 min on 8 cores; the event day dominates)
"""
import time

import pandas as pd
import matplotlib.pyplot as plt

from scripts.common import *
from scripts.exp3_shift_opt import label
from src import plotting as P
from src.runner import make_demands, run_on_demands
from src.search import enumerate_optimum, truck_options

REOPT_REPS = 100
EVENT_DAY_REPS = 50      # event day needs 8-10 techs (hundreds of thousands of patterns); its pick is still judged on 200 hold-out days (D-37)
EVENT_DAY_CAP = 9        # search the event day up to 9 techs only (D-40): 10 techs alone is ~960,000 combinations


def scenarios(cfg):
    sc = cfg.scenarios
    base = cfg.demand.field_arrivals_weekday * cfg.demand.fbo_share       # our weekday arrivals
    jsx = sc.jsx_arrivals_per_day                                         # all JSX flights come to us
    jsx_mix = [(base * p + jsx * (i == 3)) / (base + jsx) for i, p in enumerate(cfg.demand.class_probs)]
    return [
        ("base (weekday)", {}, False),
        ("demand -20%", {"demand.demand_mult": 0.8}, False),
        ("demand +20%", {"demand.demand_mult": 1.2}, False),
        ("busy event day", {"demand.demand_mult": sc.event_day_mult, "demand.class_probs": sc.event_day_class_probs}, False),
        ("longer jet fueling", {"service.pump_rate": {"100LL": cfg.service.pump_rate["100LL"], "JetA": sc.slow_fuel_pump_jeta},
                                "service.fuel_setup_min": sc.slow_fuel_setup}, False),
        ("JSX handled by our FBO", {"demand.demand_mult": (base + jsx) / base, "demand.class_probs": jsx_mix}, False),
        ("more variable days (cv 0.3)", {"demand.daily_cv": sc.overdispersed_cv}, False),
        ("weekend", {}, True),
    ]


def main():
    cfg = load_config()
    N = cfg.run.n_reps
    best = load_json("exp3_best.json")
    base_starts = {int(k): v for k, v in cfg.shifts.baseline_starts.items()}
    fixed = {"baseline": (base_starts, dict(cfg.resources.trucks)),
             "exp3 optimum": ({int(k): v for k, v in best["starts"].items()}, best["trucks"])}
    rows = []
    for name, ov, weekend in scenarios(cfg):
        c = cfg.override(ov)
        fresh = make_demands(c, N, first_rep=FRESH, weekend=weekend)
        for sname, (starts, trucks) in fixed.items():
            rows.append(ci_row(sname, run_on_demands(c, fresh, staff_of(c, starts), trucks)) |
                        {"scenario": name, "schedule": label(starts), "jeta_trucks": trucks["JetA"],
                         "avgas_trucks": trucks["100LL"], "n_techs": sum(starts.values())})
        t0 = time.time()
        event = name == "busy event day"
        cs = c.override({"shifts.tech_cap": EVENT_DAY_CAP}) if event else c
        _, b = enumerate_optimum(cs, truck_options(c), n_reps=EVENT_DAY_REPS if event else REOPT_REPS,
                                weekend=weekend, log=lambda m: print(f"  {name}: {m}", flush=True))
        if b is None:                                   # nothing up to the cap meets all standards
            rows.append({"case": "re-optimized", "scenario": name, "schedule": f"none with up to {cs.shifts.tech_cap} techs",
                         "n_techs": None})
            print(f"{name}: no schedule with up to {cs.shifts.tech_cap} techs meets all standards", flush=True)
            pd.DataFrame(rows).to_csv(out("exp4_sensitivity.csv"), index=False)
            continue
        starts, trucks = b[0], b[1]
        rows.append(ci_row("re-optimized", run_on_demands(c, fresh, staff_of(c, starts), trucks)) |
                    {"scenario": name, "schedule": label(starts), "jeta_trucks": trucks["JetA"],
                     "avgas_trucks": trucks["100LL"], "n_techs": sum(starts.values())})
        print(f"{name}: re-optimized in {time.time() - t0:.0f} s -> {label(starts)} {trucks}", flush=True)
        pd.DataFrame(rows).to_csv(out("exp4_sensitivity.csv"), index=False)
    df = pd.DataFrame(rows)

    P.style()
    names = [s[0] for s in scenarios(cfg)]
    cases = ["baseline", "exp3 optimum", "re-optimized"]
    for metric, hw, xlabel, fname, scale in [("on_time", "on_time_hw", "Departures on time, %", "exp4_on_time.png", 100),
                                             ("total_cost", "total_cost_hw", "Total cost, USD per day", "exp4_cost.png", 1)]:
        fig, ax = plt.subplots(figsize=(7, 4.6))
        for i, cs in enumerate(cases):
            d = df[df.case == cs].set_index("scenario").reindex(names)
            y = [len(names) - 1 - k + (1 - i) * 0.22 for k in range(len(names))]
            ax.errorbar(scale * d[metric], y, xerr=scale * d[hw], fmt="o", ms=5, color=P.SERIES[i], lw=1.5, capsize=0, label={"baseline": "Baseline", "exp3 optimum": "Cost optimum (base weekday)", "re-optimized": "Re-optimized for scenario"}[cs])
        if metric == "on_time":
            ax.axvline(100 * cfg.costs.target_on_time, color=P.MUTED, lw=1, ls="--")
            ax.text(100 * cfg.costs.target_on_time, len(names) - 0.4, " target 95%", fontsize=8, color=P.MUTED)
        ax.set_yticks(range(len(names))); ax.set_yticklabels(names[::-1]); ax.set_ylim(-0.6, len(names) - 0.2)
        ax.set_xlabel(xlabel + "  (dot = mean, bar = 95% CI, hold-out replications)")
        ax.set_title("Sensitivity: " + xlabel.split(",")[0]); ax.legend(loc="lower left" if metric == "on_time" else "lower right")
        ax.grid(axis="y", visible=False)
        fig.tight_layout(); P.save(fig, out(fname)); plt.close(fig)
    print(df[["scenario", "case", "schedule", "jeta_trucks", "avgas_trucks", "on_time", "on_time_hw", "mean_wait", "mean_wait_hw", "total_cost", "total_cost_hw"]].round(3).to_string())


if __name__ == "__main__":
    main()
