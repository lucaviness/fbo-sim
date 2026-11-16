"""Experiment 4b: one schedule for all scenarios? The re-optimised schedules in Experiment 4 keep
coming back to five technicians with staggered starts. This script runs three fixed schedules through
every Experiment-4 scenario on the hold-out days (no searching, so it takes seconds):
baseline, the Experiment-3 optimum, and the staggered five (06, 08, 12, 14, 22; one truck of each type).
Run:  .venv/bin/python -m scripts.exp4b_robust
"""
import pandas as pd

from scripts.common import *
from scripts.exp3_shift_opt import label
from scripts.exp4_sensitivity import scenarios
from src.runner import make_demands, run_on_demands

STAGGERED = ({6: 1, 8: 1, 12: 1, 14: 1, 22: 1}, {"100LL": 1, "JetA": 1})


def main():
    cfg = load_config()
    best = load_json("exp3_best.json")
    fixed = {"baseline": ({int(k): v for k, v in cfg.shifts.baseline_starts.items()}, dict(cfg.resources.trucks)),
             "exp3 optimum": ({int(k): v for k, v in best["starts"].items()}, best["trucks"]),
             "staggered five": STAGGERED}
    rows = []
    for name, ov, weekend in scenarios(cfg):
        c = cfg.override(ov)
        fresh = make_demands(c, c.run.n_reps, first_rep=FRESH, weekend=weekend)
        for sname, (starts, trucks) in fixed.items():
            rows.append(ci_row(sname, run_on_demands(c, fresh, staff_of(c, starts), trucks)) |
                        {"scenario": name, "schedule": label(starts), "jeta_trucks": trucks["JetA"]})
    df = pd.DataFrame(rows)
    df.to_csv(out("exp4b_robust.csv"), index=False)
    for _, r in df.iterrows():
        print(f"{r.scenario:28s} {r.case:15s} on time {100*r.on_time:.1f}±{100*r.on_time_hw:.1f}  wait {r.mean_wait:.2f}  cost {r.total_cost:.0f}±{r.total_cost_hw:.0f}")


if __name__ == "__main__":
    main()
