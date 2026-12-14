"""Validation 5: call-ahead arrivals, the reservation rule, and deferred (no quick turn) fuel (D-31, D-32)."""
import numpy as np

from src.config import load_config
from src.demand import generate_demand
from src.simulator import Job, simulate


def test_tech_at_spot_waits_for_touchdown():
    # announced at 0, tech walks out at 25, aircraft lands at 30, parking takes 10
    p = Job(0, "park", "arr", 0, 25.0, 10.0, prio_deadline=30.0, ready=30.0, announce=0.0)
    simulate([p], staff=1, trucks={}, rule="edf_fcfs")
    assert p.start == 25.0 and p.finish == 40.0        # 5 min standing by + 10 min parking
    assert max(0.0, p.start - p.ready) == 0.0          # the aircraft did not wait


def test_reservation_keeps_a_tech_for_announced_aircraft():
    def run(announce):
        fuel = Job(0, "fuel", "dep", 0, 1.0, 40.0, ftype="JetA", deadline=500.0)
        park = Job(1, "park", "arr", 1, 25.0, 10.0, prio_deadline=30.0, ready=30.0, announce=announce)
        simulate([fuel, park], staff=1, trucks={"JetA": 1}, rule="fcfs")
        return fuel, park
    fuel, park = run(announce=0.0)          # FBO knows the jet is coming: does not start the 40-min job
    assert park.start == 25.0 and fuel.start == park.finish
    fuel, park = run(announce=None)         # unannounced: fuel starts at 1, the jet waits until 41
    assert fuel.start == 1.0 and park.start == 41.0


def test_reservation_does_not_block_a_job_that_finishes_in_time():
    tow = Job(0, "tow", "dep", 0, 1.0, 10.0, deadline=500.0)        # done at 11, before walk-out at 25
    park = Job(1, "park", "arr", 1, 25.0, 10.0, prio_deadline=30.0, ready=30.0, announce=0.0)
    simulate([tow, park], staff=1, trucks={}, rule="fcfs")
    assert tow.start == 1.0 and park.start == 25.0


def test_deferred_fuel_yields_to_urgent_work_under_edf():
    deferred = Job(0, "fuel", "arr", 0, 0.0, 15.0, ftype="100LL", prio_deadline=120.0, deferred=True)
    urgent = Job(1, "tow", "dep", 1, 0.0, 10.0, deadline=40.0)
    simulate([deferred, urgent], staff=1, trucks={"100LL": 1}, rule="edf_fcfs")
    assert urgent.start == 0.0 and deferred.start == 10.0


def test_generated_call_ahead_and_quick_turn_shares():
    cfg = load_config()
    quick = []
    for rep in range(300):
        jobs, _ = generate_demand(cfg, rep)
        park = {j.ac: j for j in jobs if j.kind == "park"}
        for j in park.values():                       # announced parking is due at touchdown
            assert (j.prio_deadline == j.ready) == (j.announce is not None)
        for j in jobs:
            if j.kind == "fuel" and j.origin == "arr":
                if j.ftype == "100LL":                # pistons: never announced, about half quick turns
                    assert park[j.ac].announce is None
                    quick.append(not j.deferred)
                else:                                 # turbine aircraft: always quick turns
                    assert not j.deferred
    p, n = cfg.demand.p_quick_turn[0], len(quick)
    assert abs(np.mean(quick) - p) < 4 * np.sqrt(p * (1 - p) / n)


def test_old_random_streams_unchanged_by_new_stream():
    # adding the arr_extra stream must not shift arrival times or departure attributes (CRN with old runs)
    from src.demand import rep_streams
    a = rep_streams(174, 3)
    import numpy as np
    ss = np.random.SeedSequence([174, 3]).spawn(5)
    for name, s in zip(["arr_t", "dep_t", "arr_attr", "dep_attr", "day"], ss):
        assert a[name].random() == np.random.default_rng(s).random()


def test_old_t_hangar_drive_added_to_piston_fuel_only():
    cfg = load_config()
    far = cfg.override({"demand.p_remote": [1.0, 1.0, 1.0, 1.0]})
    near = cfg.override({"demand.p_remote": [0.0, 0.0, 0.0, 0.0]})
    a, _ = generate_demand(far, 5)
    b, _ = generate_demand(near, 5)
    assert len(a) == len(b)
    for x, y in zip(a, b):
        extra = 2 * cfg.service.remote_drive_min if x.kind == "fuel" else 0.0
        assert abs((x.dur - y.dur) - extra) < 1e-9       # same aircraft, same draws; only the drive differs


def test_wait_cost_rates_average_to_base_rate_and_rank_by_stake():
    from src.metrics import wait_cost_rates
    cfg = load_config()
    r = wait_cost_rates(cfg)
    p = np.asarray(cfg.demand.class_probs) / np.sum(cfg.demand.class_probs)
    assert abs(p @ r - cfg.costs.arrival_wait_per_min) < 1e-9
    assert r[0] < r[1] < r[2] < r[3]                     # a large jet waiting costs the most


def test_tiered_wait_metrics():
    from src.metrics import replication_metrics
    cfg = load_config()
    called = Job(0, "park", "arr", 0, 95.0, 10.0, prio_deadline=100.0, ready=100.0, announce=70.0, cls=3)
    unann = Job(1, "park", "arr", 1, 100.0, 10.0, prio_deadline=115.0, ready=100.0, cls=0)
    res = simulate([called, unann], staff=1, trucks={}, rule="edf_fcfs")
    m = replication_metrics(res, cfg, [1] * 24, {"JetA": 1, "100LL": 1})
    assert m["p90_wait_called"] == 0.0                   # tech was at the spot
    assert m["p90_wait_unannounced"] == 10.0             # tech busy with the jet until 110
