"""Experiment 5: staffing and dispatch rule chosen together.

For each dispatch rule, run the exact shift search (src/search.py) on the search replications, then
evaluate on the hold-out days: the rule's optimum, and the best schedule for each tech count.
Every rule sees the same days (common random numbers), so differences come from the rule.
Run:  .venv/bin/python -m scripts.exp5_dispatch      (about 1 min on 10 cores)
"""
import pandas as pd

from scripts.common import *
from scripts.exp3_shift_opt import feasible_mask, label, to_frame
from src.analysis import paired_diff
from src.runner import make_demands, run_on_demands
from src.search import enumerate_optimum, truck_options

# (label, rule name in src/dispatch.py, arrival slack in minutes or None if the rule ignores it)
RULES = [("EDF, slack 15 min", "edf_fcfs", 15),
         ("EDF, slack 30 min", "edf_fcfs", 30),
         ("EDF, slack 60 min", "edf_fcfs", 60),
         ("FCFS", "fcfs", None),
         ("Arrivals first", "arrivals_first", None)]


def main():
    cfg0 = load_config()
    N, target = cfg0.run.n_reps, cfg0.costs.target_on_time
    rows, ref = [], None
    for name, rule, slack in RULES:
        cfg = cfg0.override({"service.arrival_target_wait": slack}) if slack is not None else cfg0
        fresh = make_demands(cfg, N, first_rep=FRESH)
        ev, best = enumerate_optimum(cfg, truck_options(cfg), rule=rule, log=lambda s: None)
        df = to_frame(ev)
        feas = df[feasible_mask(df, cfg)]
        picks = [("optimum", best[0], best[1])]
        for n in sorted(feas.n_techs.unique()):
            r = feas[feas.n_techs == n].nsmallest(1, "total_cost").iloc[0]
            picks.append((f"best {n} techs", r.starts, r.trucks))
        for kind, starts, trucks in picks:
            d = run_on_demands(cfg, fresh, staff_of(cfg, starts), trucks, rule)
            row = ci_row(name, d) | {"pick": kind, "schedule": label(starts), "n_techs": sum(starts.values()),
                                     "jeta_trucks": trucks["JetA"], "avgas_trucks": trucks["100LL"]}
            if kind == "optimum":
                if ref is None:
                    ref = d
                m, hw, _ = paired_diff(d.total_cost, ref.total_cost)
                row["cost_minus_edf15_opt"], row["cost_minus_edf15_opt_hw"] = m, hw
            rows.append(row)
        print(f"{name}: optimum {label(best[0])} {best[1]}", flush=True)
    out_df = pd.DataFrame(rows)
    out_df.to_csv(out("exp5_dispatch.csv"), index=False)
    show = ["case", "pick", "schedule", "jeta_trucks", "on_time", "on_time_hw", "mean_wait", "mean_wait_hw",
            "p90_wait_called", "p90_wait_unannounced", "total_cost", "total_cost_hw", "cost_minus_edf15_opt", "cost_minus_edf15_opt_hw"]
    print(out_df[[c for c in show if c in out_df]].round(3).to_string())


if __name__ == "__main__":
    main()
