"""FedEx feeder scenario (D-39)."""
import numpy as np

from src.config import load_config
from src.demand import generate_demand


def _sig(jobs):
    return [(j.kind, j.origin, j.ac, j.release if j.release is None else round(j.release, 6), round(j.dur, 6)) for j in jobs]


def test_feeders_off_by_default_and_base_demand_unchanged():
    cfg = load_config()
    assert cfg.demand.feeder_share == 0
    on = cfg.override({"demand.feeder_share": 1.0})
    for rep in range(5):
        base, _ = generate_demand(cfg, rep)
        with_f, _ = generate_demand(on, rep)
        assert all(j.ac[0] in ("a", "d") for j in base)
        assert _sig([j for j in with_f if j.ac[0] in ("a", "d")]) == _sig(base)   # feeders only add jobs


def test_feeder_volume_timing_and_jobs():
    cfg = load_config().override({"demand.feeder_share": 1.0, "demand.feeder_needs_parking": True})
    n_arr, n_dep, evening = [], [], 0
    for rep in range(400):
        jobs, _ = generate_demand(cfg, rep)
        fa = [j for j in jobs if j.ac[0] == "fa" and 0 <= j.ready < 1440]
        fd = [j for j in jobs if j.ac[0] == "fd" and 0 <= j.deadline < 1440]
        assert all(j.kind == "park" and j.announce is not None and j.cls == 1 for j in fa)
        assert all(j.kind == "fuel" and j.ftype == "JetA" and j.deadline - j.release <= 720 + 1e-9 for j in fd)
        assert all(j.deadline <= 1440 - 60 for j in fd)
        n_arr.append(len(fa)); n_dep.append(len(fd))
        evening += sum(17 * 60 <= j.ready < 19 * 60 for j in fa)
    assert abs(np.mean(n_arr) - 9.15) < 0.5 and abs(np.mean(n_dep) - 9.01) < 0.5
    assert abs(evening / sum(n_arr) - 0.78) < 0.05


def test_no_feeders_on_weekends():
    cfg = load_config().override({"demand.feeder_share": 1.0})
    jobs, _ = generate_demand(cfg, 0, weekend=True)
    assert not [j for j in jobs if j.ac[0] in ("fa", "fd")]


def test_feeders_need_no_arrival_service_by_default():
    cfg = load_config().override({"demand.feeder_share": 1.0})
    jobs, _ = generate_demand(cfg, 3)
    assert not [j for j in jobs if j.ac[0] == "fa"]
    assert [j for j in jobs if j.ac[0] == "fd"]
