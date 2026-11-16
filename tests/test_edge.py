"""Validation 4: edge cases, plus rule ordering and common random numbers."""
import numpy as np

from src.config import load_config
from src.demand import generate_demand
from src.runner import run_reps, run_rep
from src.simulator import Job, simulate
from src.schedules import staffing_from_starts


def test_zero_arrivals():
    cfg = load_config().override({"demand.demand_mult": 0.0})
    jobs, info = generate_demand(cfg, 0)
    assert jobs == [] and info == {"n_arr": 0, "n_dep": 0}
    m = run_rep(cfg, 0, staffing_from_starts({8: 2}))
    assert m["n_arr"] == 0 and m["n_late"] == 0 and np.isnan(m["on_time"])
    assert m["total_cost"] == m["labor_cost"] + m["truck_cost"]   # no penalties, no wait cost


def test_single_tech_serves_in_sequence():
    jobs = [Job(i, "park", "arr", i, 0.0, 10.0, prio_deadline=float(i)) for i in range(3)]
    res = simulate(jobs, staff=1, trucks={}, rule="fcfs")
    assert [j.start for j in res.jobs] == [0.0, 10.0, 20.0]
    assert [j.finish for j in res.jobs] == [10.0, 20.0, 30.0]


def test_truck_shortage_blocks_fueling_even_with_free_techs():
    # 4 techs, 1 Jet-A truck: three simultaneous fuel jobs must run one after another
    jobs = [Job(i, "fuel", "dep", i, 0.0, 20.0, ftype="JetA", deadline=100.0) for i in range(3)]
    res = simulate(jobs, staff=4, trucks={"JetA": 1}, rule="edf_fcfs")
    assert sorted(j.start for j in res.jobs) == [0.0, 20.0, 40.0]
    # a tow (tech only) is NOT blocked by the truck shortage
    jobs2 = [Job(0, "fuel", "dep", 0, 0.0, 20.0, ftype="JetA", deadline=100.0),
             Job(1, "fuel", "dep", 1, 0.0, 20.0, ftype="JetA", deadline=100.0),
             Job(2, "tow", "dep", 2, 0.0, 10.0, deadline=200.0)]
    res2 = simulate(jobs2, staff=2, trucks={"JetA": 1}, rule="edf_fcfs")
    tow = [j for j in res2.jobs if j.kind == "tow"][0]
    assert tow.start == 0.0                         # skips past the blocked fuel job


def test_edf_vs_fcfs_order():
    a = Job(0, "tow", "dep", 0, 0.0, 10.0, deadline=500.0)   # released first, loose deadline
    b = Job(1, "tow", "dep", 1, 1.0, 10.0, deadline=50.0)    # released later, tight deadline
    blocker = Job(2, "tow", "dep", 2, -1.0, 10.0, deadline=900.0)
    r1 = simulate([blocker, a, b], staff=1, trucks={}, rule="edf_fcfs")
    assert b.start < a.start
    for j in (a, b, blocker):
        j.start = j.finish = None
    r2 = simulate([blocker, a, b], staff=1, trucks={}, rule="fcfs")
    assert a.start < b.start


def test_staff_drop_lets_running_job_finish():
    stf = [1] * 24
    stf[1] = 0                                       # nobody on shift 01:00-02:00
    j = Job(0, "park", "arr", 0, 55.0, 30.0, prio_deadline=55.0)
    k = Job(1, "park", "arr", 1, 70.0, 10.0, prio_deadline=70.0)
    simulate([j, k], staff=stf, trucks={}, rule="fcfs", t_stop=200.0)
    assert j.finish == 85.0                          # started before the drop, finishes anyway
    assert k.start == 120.0                          # waits for 02:00 staffing


def test_common_random_numbers_same_demand_across_schedules():
    cfg = load_config()
    j1, _ = generate_demand(cfg, 3)
    j2, _ = generate_demand(cfg, 3)
    assert [(j.release, j.dur) for j in j1] == [(j.release, j.dur) for j in j2]
    # different schedules: identical workload, so only staffing differs
    s_small = staffing_from_starts({6: 1, 14: 1})
    s_big = staffing_from_starts({6: 4, 14: 4, 22: 1})
    a = run_reps(cfg, s_small, n_reps=5)
    b = run_reps(cfg, s_big, n_reps=5)
    assert list(a["n_dep"]) == list(b["n_dep"]) and list(a["n_arr"]) == list(b["n_arr"])
    assert b["on_time"].mean() >= a["on_time"].mean()
