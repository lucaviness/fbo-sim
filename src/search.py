"""Shift-pattern optimisation by exact enumeration with a cost bound, on common random numbers.

A schedule = {start_hour: n_techs} + truck counts. Objective: mean daily total cost
(labor + trucks + late-departure penalties + arrival-wait cost), subject to mean on-time share
>= target and the tiered 90th-percentile arrival-wait targets (D-33). Enumerate by total techs n = n_min, n_min+1, ...  Any schedule with n techs costs at
least n * 8 h * wage + cheapest truck fleet, so once that lower bound exceeds the best feasible
cost found, no larger n can win and we stop. The result is the exact optimum of the
sample-average problem on the search replications (not a heuristic).
"""
import itertools
import multiprocessing as mp

import numpy as np

from .config import Cfg
from .runner import make_demands, run_on_demands
from .schedules import staffing_from_starts


def patterns(start_hours, n_total, min_staff, shift_hours=8):
    """All ways to place n_total techs on the start hours such that every hour has >= min_staff."""
    m = len(start_hours)

    def rec(i, left):
        if i == m - 1:
            yield (left,)
            return
        for k in range(left + 1):
            for rest in rec(i + 1, left - k):
                yield (k,) + rest
    for x in rec(0, n_total):
        starts = {s: n for s, n in zip(start_hours, x) if n}
        if min(staffing_from_starts(starts, shift_hours)) >= min_staff:
            yield starts


_W = {}


def _init(raw, n_reps, first_rep, weekend):
    _W["cfg"] = Cfg(raw)
    _W["dem"] = make_demands(_W["cfg"], n_reps, first_rep, weekend)


def _eval(task):
    starts, trucks, rule = task
    cfg = _W["cfg"]
    df = run_on_demands(cfg, _W["dem"], staffing_from_starts(starts, cfg.shifts.shift_hours), trucks, rule)
    return (starts, trucks, float(df["total_cost"].mean()), float(np.nanmean(df["on_time"])),
            float(df["mean_wait"].mean()), float(np.nanmean(df["p90_wait_called"])),
            float(np.nanmean(df["p90_wait_unannounced"])))


def enumerate_optimum(cfg, truck_options, n_reps=None, first_rep=0, weekend=False, rule="edf_fcfs",
                      processes=None, log=print):
    """Returns (list of all evaluated rows, best row). Row = (starts, trucks, cost, on_time, wait, p90 wait called-ahead, p90 wait unannounced)."""
    sh, c = cfg.shifts, cfg.costs
    n_reps = cfg.run.n_reps if n_reps is None else n_reps
    per_tech = sh.shift_hours * c.labor_per_tech_hour
    min_truck_cost = min(sum(n * c.truck_per_day[k] for k, n in t.items()) for t in truck_options)
    rows, best = [], None
    with mp.Pool(processes, initializer=_init, initargs=(cfg._raw, n_reps, first_rep, weekend)) as pool:
        for n in range(1, sh.tech_cap + 1):
            if best is not None and n * per_tech + min_truck_cost >= best[2]:
                log(f"n={n}: lower bound {n * per_tech + min_truck_cost:.0f} >= best {best[2]:.0f} -> stop (optimum proven)")
                break
            pats = list(patterns(sh.start_hours, n, sh.min_staff, sh.shift_hours))
            tasks = [(p, t, rule) for p in pats for t in truck_options]
            out = pool.map(_eval, tasks, chunksize=64) if tasks else []
            rows += out
            feas = [r for r in out if feasible(r, c)]
            if feas:
                b = min(feas, key=lambda r: r[2])
                if best is None or b[2] < best[2]:
                    best = b
            log(f"n={n}: {len(pats)} patterns x {len(truck_options)} truck fleets, "
                f"{len(feas)} feasible, best so far {best[2] if best else None}")
    return rows, best


def meets_targets(on_time, p90_called, p90_unann, costs):
    """Service targets (D-33): departures on time, and arrivals met quickly (tiered by call-ahead)."""
    return (on_time >= costs.target_on_time and p90_called <= costs.target_p90_wait_called
            and p90_unann <= costs.target_p90_wait_unannounced)


def feasible(row, costs):
    return meets_targets(row[3], row[5], row[6], costs)


def truck_options(cfg, max_jeta=3, max_100ll=1):   # a 2nd 100LL truck never helped (D-36)
    return [{"100LL": a, "JetA": j} for a in range(1, max_100ll + 1) for j in range(1, max_jeta + 1)]
