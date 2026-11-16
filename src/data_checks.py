"""Data check: are hourly arrival counts overdispersed relative to Poisson?

For a Poisson count, variance = mean, so the variance-to-mean ratio (VMR) is 1.
Index-of-dispersion test: with n days, (n-1)*VMR ~ chi-square(n-1) under the Poisson hypothesis.
VMR clearly above 1 => day-to-day rate variation => use the doubly stochastic extension
(config demand.daily_cv > 0).
"""
import numpy as np
import pandas as pd
from scipy import stats


def overdispersion_by_hour(counts):
    """counts: array (n_days, 24). Returns DataFrame with mean, variance, VMR, one-sided p-value."""
    counts = np.asarray(counts, dtype=float)
    n = counts.shape[0]
    mean = counts.mean(axis=0)
    var = counts.var(axis=0, ddof=1)
    vmr = np.where(mean > 0, var / np.where(mean > 0, mean, 1), np.nan)
    p = stats.chi2.sf((n - 1) * vmr, n - 1)
    return pd.DataFrame({"hour": range(24), "mean": mean, "variance": var, "vmr": vmr, "p_value_overdispersed": p})


def daily_dispersion(counts):
    """Same test on daily totals. Also returns the implied daily_cv for the doubly stochastic model:
    Var(N) = m + cv^2 m^2  =>  cv = sqrt(max(Var - m, 0)) / m."""
    tot = np.asarray(counts, dtype=float).sum(axis=1)
    n, m, v = len(tot), tot.mean(), tot.var(ddof=1)
    return {"mean": m, "variance": v, "vmr": v / m, "p_value_overdispersed": float(stats.chi2.sf((n - 1) * v / m, n - 1)),
            "implied_daily_cv": float(np.sqrt(max(v - m, 0.0)) / m)}
