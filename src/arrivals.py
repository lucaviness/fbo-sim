"""Non-homogeneous Poisson process by THINNING (Lewis-Shedler; Lecture 9). Hand-written.

Algorithm for rate lambda(t) <= lam_max on [t0, t1]:
  1. Generate candidate events of a HOMOGENEOUS Poisson process of rate lam_max
     (exponential gaps, by inversion).
  2. Keep a candidate at time t with probability lambda(t)/lam_max.
Kept events form an NHPP with intensity lambda(t).
"""
import math
import numpy as np


def thin_nhpp(rate_fn, lam_max, t0, t1, rng):
    """rate_fn(t) in events per minute. Returns sorted list of event times in (t0, t1]."""
    out = []
    if lam_max <= 0:
        return out
    t = t0
    while True:
        t += -math.log(1.0 - rng.random()) / lam_max      # inversion, rate lam_max
        if t > t1:
            return out
        if rng.random() * lam_max <= rate_fn(t):          # accept with prob lambda(t)/lam_max
            out.append(t)


def hourly_rate_fn(per_hour, period=1440.0):
    """Piecewise-constant lambda(t): per_hour[h] = expected events in hour h (24 values).
    Returns (rate_fn in events/min periodic with `period`, lam_max)."""
    per_min = np.asarray(per_hour, dtype=float) / 60.0

    def f(t):
        return per_min[int((t % period) // 60)]
    return f, float(per_min.max())
