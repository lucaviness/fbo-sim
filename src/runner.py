"""Run replications of a (schedule, trucks, rule) on common random numbers.

make_demands() builds the demand for replications first_rep..first_rep+n-1 once; run_on_demands()
then evaluates any staffing/trucks/rule on exactly that demand (CRN). Job objects are reused, so
their start/finish are reset before each run.
"""
import numpy as np
import pandas as pd

from .demand import generate_demand
from .metrics import hourly_metrics, replication_metrics
from .simulator import simulate


def make_demands(cfg, n_reps=None, first_rep=0, weekend=False):
    n = cfg.run.n_reps if n_reps is None else n_reps
    return [generate_demand(cfg, r, weekend)[0] for r in range(first_rep, first_rep + n)]


def _sim(cfg, jobs, staff, trucks, rule):
    for j in jobs:
        j.start = j.finish = None
    return simulate(jobs, staff, trucks, rule, t_start=-float(cfg.run.warmup_min),
                    t_stop=1440.0, drain_min=cfg.run.drain_hours * 60.0)


def run_on_demands(cfg, demands, staff, trucks=None, rule="edf_fcfs"):
    """One row of metrics per replication."""
    trucks = dict(cfg.resources.trucks) if trucks is None else trucks
    return pd.DataFrame([replication_metrics(_sim(cfg, jobs, staff, trucks, rule), cfg, staff, trucks)
                         for jobs in demands])


def run_hourly(cfg, demands, staff, trucks=None, rule="edf_fcfs", tau=15.0):
    """Hour-of-day totals summed over replications (for 'where does the schedule miss' plots)."""
    trucks = dict(cfg.resources.trucks) if trucks is None else trucks
    tot = None
    for jobs in demands:
        h = hourly_metrics(_sim(cfg, jobs, staff, trucks, rule), tau)
        tot = h if tot is None else {k: tot[k] + h[k] for k in h}
    return tot


def run_rep(cfg, rep, staff, trucks=None, rule="edf_fcfs", weekend=False):
    return run_on_demands(cfg, [generate_demand(cfg, rep, weekend)[0]], staff, trucks, rule).iloc[0].to_dict()


def run_reps(cfg, staff, trucks=None, rule="edf_fcfs", weekend=False, n_reps=None, first_rep=0):
    return run_on_demands(cfg, make_demands(cfg, n_reps, first_rep, weekend), staff, trucks, rule)
