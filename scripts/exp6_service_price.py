"""Experiment 6: the price of service. How the minimum-cost schedule depends on the service targets
and on the assumed cost of a late departure.

Every feasible shift pattern with 3..MAX_TECHS techs is simulated once on the search replications
(common random numbers) and its cost components are stored. Late penalty and targets do not change
the simulation, only the scoring, so any (penalty, on-time target, wait target) can be re-scored
from the stored components without re-simulating. The schedules chosen are then re-run on the
hold-out days, and those are the numbers reported.
Run:  .venv/bin/python -m scripts.exp6_service_price      (about 10 min on 10 cores)
"""
import multiprocessing as mp

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scripts.common import *
from scripts.exp3_shift_opt import label
from src import plotting as P
from src.config import Cfg
from src.runner import make_demands, run_on_demands
from src.schedules import staffing_from_starts
from src.search import patterns

MAX_TECHS = 7
FLEETS = [{"100LL": 1, "JetA": 1}, {"100LL": 1, "JetA": 2}]
ON_TIME_TARGETS = [0.90, 0.95, 0.97, 0.99]
# (called-ahead, unannounced) 90th-percentile arrival-wait targets in minutes; None = no wait target.
# (5, 5) holds pistons to the jet standard; (5, 10) is the base case (D-33).
WAIT_TARGETS = [(5, 5), (5, 10), (5, 15), (10, 20), None]
PENALTIES = [0, 100, 200, 500, 1000, 2000]       # USD per late departure
COLS = ["labor_cost", "truck_cost", "n_late", "wait_cost", "on_time", "p90_wait_called", "p90_wait_unannounced", "mean_wait"]
_W = {}


def _init(raw, n):
    _W["cfg"] = Cfg(raw)
    _W["dem"] = make_demands(_W["cfg"], n)


def _eval(task):
    starts, trucks = task
    cfg = _W["cfg"]
    df = run_on_demands(cfg, _W["dem"], staffing_from_starts(starts, cfg.shifts.shift_hours), trucks)
    return {"starts": starts, "trucks": trucks, **{c: float(np.nanmean(df[c])) for c in COLS}}


def wlabel(w):
    return "none" if w is None else f"{w[0]}/{w[1]}"


def cost(df, penalty):
    return df.labor_cost + df.truck_cost + penalty * df.n_late + df.wait_cost


def pick(df, penalty, on_time=None, wait=None):
    f = df
    if on_time is not None:
        f = f[f.on_time >= on_time]
    if wait is not None:
        f = f[(f.p90_wait_called <= wait[0]) & (f.p90_wait_unannounced <= wait[1])]
    if f.empty:
        return None
    return f.loc[cost(f, penalty).idxmin()]


def main():
    cfg = load_config()
    N, base_pen = cfg.run.n_reps, cfg.costs.late_departure
    tasks = [(p, t) for n in range(3, MAX_TECHS + 1)
             for p in patterns(cfg.shifts.start_hours, n, cfg.shifts.min_staff, cfg.shifts.shift_hours) for t in FLEETS]
    print(f"{len(tasks)} schedule x fleet combinations", flush=True)
    with mp.Pool(None, initializer=_init, initargs=(cfg._raw, N)) as pool:
        ev = pd.DataFrame(pool.map(_eval, tasks, chunksize=32))
    ev["schedule"] = [label(s) for s in ev.starts]
    ev["n_techs"] = [sum(s.values()) for s in ev.starts]
    ev["jeta_trucks"] = [t["JetA"] for t in ev.trucks]
    ev.drop(columns=["starts", "trucks"]).to_csv(out("exp6_all_evaluated.csv"), index=False)

    # choices: (a) service-target grid at the assumed penalty, (b) penalty sweep with only the wait target
    choices = []
    for ot in ON_TIME_TARGETS:
        for w in WAIT_TARGETS:
            r = pick(ev, base_pen, ot, w)
            choices.append({"grid": "targets", "on_time_target": ot, "wait_target": wlabel(w), "penalty": base_pen, "row": r})
    for pen in PENALTIES:
        base_w = (cfg.costs.target_p90_wait_called, cfg.costs.target_p90_wait_unannounced)
        r = pick(ev, pen, None, base_w)
        choices.append({"grid": "penalty", "on_time_target": None, "wait_target": wlabel(base_w), "penalty": pen, "row": r})

    fresh = make_demands(cfg, N, first_rep=FRESH)
    hold = {}
    rows = []
    for ch in choices:
        r = ch.pop("row")
        if r is None:
            rows.append(ch | {"schedule": f"none with <= {MAX_TECHS} techs"})
            continue
        key = (r.schedule, r.jeta_trucks)
        if key not in hold:
            starts = tasks[r.name][0]
            hold[key] = run_on_demands(cfg, fresh, staff_of(cfg, starts), tasks[r.name][1])
        d = hold[key].copy()
        d["total_cost"] = d.labor_cost + d.truck_cost + ch["penalty"] * d.n_late + d.wait_cost
        rows.append(ch | {"schedule": r.schedule, "n_techs": r.n_techs, "jeta_trucks": r.jeta_trucks}
                    | {k: v for k, v in ci_row("", d).items() if k not in ("case",)})
    res = pd.DataFrame(rows)
    res.to_csv(out("exp6_service_price.csv"), index=False)

    # figure: minimum daily cost vs on-time target, one line per arrival-wait target (hold-out)
    P.style()
    fig, ax = plt.subplots(figsize=(7, 4.2))
    t = res[res.grid == "targets"]
    for i, w in enumerate(WAIT_TARGETS):
        d = t[t.wait_target == wlabel(w)].dropna(subset=["total_cost"])
        lab = (f"arrivals met: called-ahead {w[0]} min, unannounced {w[1]} min" if w is not None else "no arrival target")
        ax.errorbar(100 * d.on_time_target, d.total_cost, yerr=d.total_cost_hw, marker="o", color=P.SERIES[i], lw=1.5, capsize=0, label=lab)
        for _, r in d.iterrows():
            ax.annotate(f"{int(r.n_techs)}", (100 * r.on_time_target, r.total_cost), xytext=(4, 4), textcoords="offset points", fontsize=7, color=P.SERIES[i])
    ax.set_xlabel("On-time target, % of departures"); ax.set_ylabel("Minimum total cost, USD per day (hold-out)")
    ax.set_title("The price of service (labels = technicians)"); ax.legend(loc="upper left")
    fig.tight_layout(); P.save(fig, out("exp6_service_price.png")); plt.close(fig)

    show = ["grid", "on_time_target", "wait_target", "penalty", "schedule", "jeta_trucks", "on_time", "on_time_hw", "p90_wait_called", "p90_wait_unannounced", "total_cost", "total_cost_hw"]
    print(res[[c for c in show if c in res]].round(3).to_string())


if __name__ == "__main__":
    main()
