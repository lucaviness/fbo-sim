"""Validation 1: thinning reproduces the integral of lambda(t)."""
import math
import numpy as np
from scipy import stats

from src.arrivals import hourly_rate_fn, thin_nhpp
from src.config import load_config
from src.demand import hourly_counts


def test_hourly_counts_match_integral_and_are_poisson():
    cfg = load_config()
    per_hour = hourly_counts(cfg)                 # expected events in each hour = integral of lambda over the hour
    f, lmax = hourly_rate_fn(per_hour)
    rng = np.random.default_rng(5)
    days = 2000
    counts = np.zeros((days, 24))
    for d in range(days):
        for t in thin_nhpp(f, lmax, 0.0, 1440.0, rng):
            counts[d, int(t // 60)] += 1
    level = 1 - 0.05 / 24                          # Bonferroni across 24 hourly intervals
    for h in range(24):
        m, s = counts[:, h].mean(), counts[:, h].std(ddof=1)
        hw = stats.t.ppf(0.5 + level / 2, days - 1) * s / math.sqrt(days)
        assert abs(m - per_hour[h]) <= hw, f"hour {h}: mean {m:.3f} vs {per_hour[h]:.3f} +- {hw:.3f}"
    # Poisson check: variance/mean ~ 1 per hour
    vmr = counts.var(axis=0, ddof=1) / counts.mean(axis=0)
    assert np.all(np.abs(vmr - 1) < 0.2)


def test_thinning_with_zero_rate_hours():
    per_hour = np.zeros(24); per_hour[10] = 30
    f, lmax = hourly_rate_fn(per_hour)
    ts = thin_nhpp(f, lmax, 0.0, 1440.0, np.random.default_rng(6))
    assert all(600 <= t < 660 for t in ts)
