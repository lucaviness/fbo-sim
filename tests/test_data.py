"""Data pipeline and overdispersion check, on synthetic inputs (no real data yet)."""
import numpy as np
import pandas as pd

from src.config import load_config
from src.data_checks import daily_dispersion, overdispersion_by_hour
from src.demand import generate_demand
from src.flight_data import build_profile


def _daily_counts(cfg, n):
    return np.array([[generate_demand(cfg, r)[1]["n_arr"]] for r in range(n)])


def test_poisson_demand_is_not_overdispersed_and_extension_is():
    cfg = load_config().override({"demand.daily_cv": 0.0})
    plain = daily_dispersion(_daily_counts(cfg, 400))
    assert 0.8 < plain["vmr"] < 1.2
    od = daily_dispersion(_daily_counts(cfg.override({"demand.daily_cv": 0.3}), 400))
    assert od["vmr"] > 2 and od["p_value_overdispersed"] < 0.001
    assert abs(od["implied_daily_cv"] - 0.3) < 0.06          # the check recovers the cv we put in


def test_hourly_vmr_shape():
    rng = np.random.default_rng(0)
    t = overdispersion_by_hour(rng.poisson(3.0, size=(500, 24)))
    assert len(t) == 24 and np.all(np.abs(t.vmr - 1) < 0.25)


def test_build_profile_filters_and_converts_timezone():
    rows = []
    for day in range(1, 15):                                   # 1-14 June 2026
        for hh in (17, 18, 18, 20):                            # UTC -> 10, 11, 11, 13 PDT
            rows.append((f"2026-06-{day:02d}T{hh}:30:00Z", "N123AB", "C56X"))
        rows.append((f"2026-06-{day:02d}T19:00:00Z", "SWA1234", "B738"))   # airline: dropped
        rows.append((f"2026-06-{day:02d}T19:10:00Z", "N55GV", "GLF5"))
        rows.append((f"2026-06-{day:02d}T02:10:00Z", "N7PX", "SR22"))      # 19:10 PDT the previous day
    prof = build_profile(pd.DataFrame(rows, columns=["arrival_time_utc", "callsign", "typecode"]))
    assert prof["n_dropped_as_airline_or_cargo"] == 14
    shape = prof["hourly_shape"]
    assert shape[11] > shape[10] > 0 and shape[17] == 0 and shape[19] > 0
    assert prof["class_probs"][2] > prof["class_probs"][3] > 0
    assert abs(sum(prof["class_probs"]) - 1) < 1e-9
