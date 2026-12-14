"""Experiment 8: FedEx feeders at our FBO (D-39).

The base case drops the FedEx feeder Caravans with the other cargo callsigns, but they park at and are
served by Signature. This adds them back on weekdays (about 9 arrivals and 9 departures; arrivals
mostly 17:00-19:00, departures mostly 06:00-08:00) and evaluates the three fixed schedules of
Experiment 7 on the 200 hold-out weekdays, with and without the feeders, on common random numbers.
It then finds the cheapest schedule that meets all three standards with the feeders: candidates from
Experiment 6 (every schedule up to 7 techs) in order of base-weekday cost, checked on the search days
(as in Experiment 7); the winner is reported on the hold-out days.
Needs results/exp3_best.json, results/exp6_all_evaluated.csv and results/exp7_robust.json.
Run:  .venv/bin/python -m scripts.exp8_feeders      (a few minutes on 10 cores)
"""
import pandas as pd

from scripts.common import *
from scripts.exp3_shift_opt import label
from scripts.exp7_robust import TOP, _eval, _init, parse
from src.runner import make_demands, run_on_demands
from src.search import meets_targets
import multiprocessing as mp


def cheapest_with_feeders(cfg, ov):
    c, N = cfg.costs, cfg.run.n_reps
    ev = pd.read_csv(out("exp6_all_evaluated.csv"))
    ev["total_cost"] = ev.labor_cost + ev.truck_cost + c.late_departure * ev.n_late + ev.wait_cost
    ev = ev.sort_values("total_cost")
    cand = [(parse(r.schedule), {"100LL": 1, "JetA": int(r.jeta_trucks)}) for r in ev.itertuples()]
    with mp.Pool(None, initializer=_init, initargs=(cfg.override(ov)._raw, N, False)) as pool:
        for start in range(0, len(cand), TOP):
            res = pool.map(_eval, cand[start:start + TOP])
            ok = [k for k, r in enumerate(res) if meets_targets(*r, c)]
            print(f"  candidates {start}-{start + len(res)}: {len(ok)} pass", flush=True)
            if ok:
                return cand[start + ok[0]], start + ok[0] + 1
    return None, len(cand)


def main():
    cfg = load_config()
    N = cfg.run.n_reps
    best, rob = load_json("exp3_best.json"), load_json("exp7_robust.json")
    fixed = {"baseline": ({int(k): v for k, v in cfg.shifts.baseline_starts.items()}, dict(cfg.resources.trucks)),
             "exp3 optimum": ({int(k): v for k, v in best["starts"].items()}, best["trucks"]),
             "robust": ({int(k): v for k, v in rob["starts"].items()}, rob["trucks"])}
    FEED = {"demand.feeder_share": 1.0}
    win, checked = cheapest_with_feeders(cfg, FEED)
    print(f"cheapest schedule meeting all standards with feeders: {label(win[0])} {win[1]} (candidate {checked})", flush=True)
    save_json("exp8_feeders_best.json", {"starts": {str(k): v for k, v in win[0].items()}, "trucks": win[1],
                                         "label": label(win[0]), "candidates_checked": checked})
    fixed["cheapest with feeders"] = win
    rows = []
    for scen, ov in [("base (weekday)", {}), ("FedEx feeders at our FBO", {"demand.feeder_share": 1.0})]:
        cc = cfg.override(ov)
        dem = make_demands(cc, N, first_rep=FRESH)
        for name, (starts, trucks) in fixed.items():
            rows.append(ci_row(name, run_on_demands(cc, dem, staff_of(cc, starts), trucks)) |
                        {"scenario": scen, "schedule": label(starts), "n_techs": sum(starts.values()),
                         "jeta_trucks": trucks["JetA"]})
    df = pd.DataFrame(rows)
    df.to_csv(out("exp8_feeders.csv"), index=False)
    for _, r in df.iterrows():
        print(f"{r.scenario:26s} {r.case:22s} {r.schedule:46s} JetA {r.jeta_trucks}  on time {100*r.on_time:.1f}±{100*r.on_time_hw:.1f}  "
              f"p90 called {r.p90_wait_called:.1f} unann {r.p90_wait_unannounced:.1f}  util {100*r.tech_util:.0f}% JetA {100*r.util_JetA:.0f}%  "
              f"cost {r.total_cost:.0f}±{r.total_cost_hw:.0f}")


if __name__ == "__main__":
    main()
