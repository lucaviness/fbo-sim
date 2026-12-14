"""Experiment 7: a robust schedule chosen by search, not by eye (replaces the hand-picked candidate of D-29).

Robust = the cheapest schedule (base-weekday cost) that meets both service targets (on-time share and
90th-percentile arrival wait) in EVERY Experiment-4 scenario except the busy event day, which needs
its own plan. Candidates are taken in order of base-weekday cost from Experiment 6's full evaluation
and checked scenario by scenario on the search replications; the first that passes everywhere is the
robust schedule. It is then evaluated on the hold-out days in every scenario, next to the baseline and
the Experiment-3 optimum.
Needs results/exp6_all_evaluated.csv and results/exp3_best.json.
Run:  .venv/bin/python -m scripts.exp7_robust      (a few minutes on 10 cores)
"""
import multiprocessing as mp

import numpy as np
import pandas as pd

from scripts.common import *
from scripts.exp3_shift_opt import label
from scripts.exp4_sensitivity import scenarios
from src.config import Cfg
from src.runner import make_demands, run_on_demands
from src.schedules import staffing_from_starts
from src.search import meets_targets

TOP = 300          # candidates checked per round, cheapest first
EXCLUDE = {"busy event day"}
_W = {}


def parse(schedule):
    """'06:00x1 10:00x2' -> {6: 1, 10: 2}"""
    return {int(p[:2]): int(p.split("x")[1]) for p in schedule.split()}


def _init(raw, n, weekend):
    _W["cfg"] = Cfg(raw)
    _W["dem"] = make_demands(_W["cfg"], n, weekend=weekend)


def _eval(task):
    starts, trucks = task
    cfg = _W["cfg"]
    df = run_on_demands(cfg, _W["dem"], staffing_from_starts(starts, cfg.shifts.shift_hours), trucks)
    return float(np.nanmean(df.on_time)), float(np.nanmean(df.p90_wait_called)), float(np.nanmean(df.p90_wait_unannounced))


def main():
    cfg = load_config()
    c, N = cfg.costs, cfg.run.n_reps
    ev = pd.read_csv(out("exp6_all_evaluated.csv"))
    ev["total_cost"] = ev.labor_cost + ev.truck_cost + c.late_departure * ev.n_late + ev.wait_cost
    cand = ev[[meets_targets(a, b, d, c) for a, b, d in zip(ev.on_time, ev.p90_wait_called, ev.p90_wait_unannounced)]]
    cand = cand.sort_values("total_cost")
    cand = [(parse(r.schedule), {"100LL": 1, "JetA": int(r.jeta_trucks)}) for r in cand.itertuples()]
    scs = [s for s in scenarios(cfg) if s[0] not in EXCLUDE]
    robust, start = None, 0
    while robust is None and start < len(cand):
        alive = list(range(start, min(start + TOP, len(cand))))
        for name, ov, wk in scs:                     # filter the candidates scenario by scenario
            with mp.Pool(None, initializer=_init, initargs=(cfg.override(ov)._raw, N, wk)) as pool:
                res = pool.map(_eval, [cand[k] for k in alive])
            alive = [k for k, r in zip(alive, res) if meets_targets(*r, c)]
            print(f"  {name}: {len(alive)} candidates still pass", flush=True)
            if not alive:
                break
        if alive:
            robust = cand[alive[0]]                  # cheapest on the base weekday among survivors
        start += TOP
    checked = min(start, len(cand))
    if robust is None:
        print(f"no robust schedule among {checked} candidates")
        return
    print(f"robust schedule: {label(robust[0])} {robust[1]} (checked {checked} candidates)", flush=True)
    save_json("exp7_robust.json", {"starts": {str(k): v for k, v in robust[0].items()}, "trucks": robust[1],
                                   "label": label(robust[0]), "candidates_checked": checked})

    best = load_json("exp3_best.json")
    fixed = {"baseline": ({int(k): v for k, v in cfg.shifts.baseline_starts.items()}, dict(cfg.resources.trucks)),
             "exp3 optimum": ({int(k): v for k, v in best["starts"].items()}, best["trucks"]),
             "robust": robust}
    rows = []
    for name, ov, wk in scenarios(cfg):
        cc = cfg.override(ov)
        fresh = make_demands(cc, N, first_rep=FRESH, weekend=wk)
        for sname, (starts, trucks) in fixed.items():
            rows.append(ci_row(sname, run_on_demands(cc, fresh, staff_of(cc, starts), trucks)) |
                        {"scenario": name, "schedule": label(starts), "n_techs": sum(starts.values()),
                         "jeta_trucks": trucks["JetA"]})
    df = pd.DataFrame(rows)
    df.to_csv(out("exp7_robust.csv"), index=False)
    for _, r in df.iterrows():
        print(f"{r.scenario:28s} {r.case:13s} {r.schedule:40s} on time {100*r.on_time:.1f}±{100*r.on_time_hw:.1f}  "
              f"p90 wait called {r.p90_wait_called:.1f} unann {r.p90_wait_unannounced:.1f}  cost {r.total_cost:.0f}±{r.total_cost_hw:.0f}")


if __name__ == "__main__":
    main()
