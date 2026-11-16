"""Output analysis across independent replications: CLT/t confidence intervals, sample size."""
import math
import numpy as np
from scipy import stats

import pandas as pd


def mean_ci(x, level=0.95):
    """Mean and half-width of the t-based CI (= CLT interval with the t quantile). NaNs dropped."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    m = x.mean()
    if n < 2:
        return m, float("nan"), n
    hw = stats.t.ppf(0.5 + level / 2, n - 1) * x.std(ddof=1) / math.sqrt(n)
    return float(m), float(hw), n


def summarize(df, level=0.95):
    """DataFrame (one row per replication) -> table of mean, half-width, n for every column."""
    rows = []
    for col in df.columns:
        m, hw, n = mean_ci(df[col], level)
        rows.append({"metric": col, "mean": m, "half_width": hw, "lo": m - hw, "hi": m + hw, "n": n})
    return pd.DataFrame(rows).set_index("metric")


def required_reps(pilot, target_hw, level=0.95):
    """Smallest n with t_{n-1} * s / sqrt(n) <= target_hw, using the pilot sample std dev s."""
    x = np.asarray(pilot, dtype=float)
    x = x[~np.isnan(x)]
    s = x.std(ddof=1)
    n = max(2, len(x))
    while stats.t.ppf(0.5 + level / 2, n - 1) * s / math.sqrt(n) > target_hw:
        n += 1
        if n > 10_000_000:
            raise RuntimeError("target half-width unreachable")
    return n


def paired_diff(a, b, level=0.95):
    """CI for mean(a - b) when a and b were run on the SAME replications (common random numbers)."""
    return mean_ci(np.asarray(a, dtype=float) - np.asarray(b, dtype=float), level)
