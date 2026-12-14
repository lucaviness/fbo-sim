"""SIPP (stationary independent period-by-period) staffing and its lagged variant.
Green, Kolesar & Whitt (2007), Production and Operations Management 16(1).

Each hour is treated as its own steady-state M/M/k queue with that hour's average job arrival
rate lambda_h and the overall mean job service time. We pick the smallest k with
P(wait > tau) <= alpha, where for M/M/k  P(Wq > tau) = C(k, a) * exp(-(k*mu - lambda) * tau).
Lagged SIPP uses the rate shifted LATER by one mean service time: lambda_lag(t) = lambda(t - s).
"""
import math
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

from .demand import generate_demand


def erlang_c(lam, mu, k):
    """P(wait > 0) in M/M/k. Requires lam < k*mu."""
    a = lam / mu
    rho = a / k
    top = a ** k / math.factorial(k) / (1 - rho)
    return top / (sum(a ** n / math.factorial(n) for n in range(k)) + top)


def prob_wait_exceeds(lam, mu, k, tau):
    if lam <= 0:
        return 0.0
    if lam >= k * mu:
        return 1.0
    return erlang_c(lam, mu, k) * math.exp(-(k * mu - lam) * tau)


def min_servers(lam, mu, tau, alpha, k_min=1):
    k = k_min
    while prob_wait_exceeds(lam, mu, k, tau) > alpha:
        k += 1
    return k


def estimate_workload(cfg, n_days=2000, first_rep=1_000_000, weekend=False):
    """Hourly job-release rate (jobs/hour, 24 values) and mean job duration (min), estimated from
    n_days generated days (replication ids far from the experiment ids, so independent of them).
    An arrival's fuel job is counted at arrival time + parking time."""
    counts = np.zeros(24)
    dur_sum, n_jobs = 0.0, 0
    for r in range(first_rep, first_rep + n_days):
        jobs, _ = generate_demand(cfg, r, weekend)
        park_end = {j.ac: max(j.release, j.ready if j.ready is not None else j.release) + j.dur for j in jobs if j.kind == "park"}
        for j in jobs:
            rel = j.release if j.release is not None else park_end[j.ac]
            if 0.0 <= rel < 1440.0:
                counts[int(rel // 60)] += 1
                dur_sum += j.dur
                n_jobs += 1
    return counts / n_days, dur_sum / n_jobs


def lagged_rates(lam_hour, mean_service_min):
    """Hourly average of lambda(t - s) for piecewise-constant hourly lambda and lag s minutes.
    Works for any s: hour h averages the original rate over [h*60 - s, (h+1)*60 - s)."""
    lam = np.asarray(lam_hour, dtype=float)
    out = np.zeros(24)
    for h in range(24):
        a = h * 60.0 - mean_service_min
        # integrate lam over [a, a+60) minute by minute (exact for hourly steps at 1-min resolution)
        ts = a + np.arange(60) + 0.5
        out[h] = lam[((ts % 1440) // 60).astype(int)].mean()
    return out


def sipp_requirements(lam_hour, mean_service_min, tau, alpha, k_min=1):
    mu = 1.0 / mean_service_min
    return [min_servers(l / 60.0, mu, tau, alpha, k_min) for l in lam_hour]


def cover_with_shifts(req, start_hours, shift_hours=8):
    """Fewest 8-hour shifts covering the hourly requirement: integer program
    min sum x_s  s.t.  sum_{s on duty in hour h} x_s >= req[h]. Returns {start_hour: n}."""
    A = np.zeros((24, len(start_hours)))
    for i, s in enumerate(start_hours):
        for k in range(shift_hours):
            A[(s + k) % 24, i] = 1
    res = milp(c=np.ones(len(start_hours)), constraints=LinearConstraint(A, lb=np.asarray(req, float)),
               integrality=np.ones(len(start_hours)), bounds=Bounds(0, np.inf))
    if not res.success:
        raise RuntimeError("shift cover infeasible")
    x = np.round(res.x).astype(int)
    return {int(s): int(n) for s, n in zip(start_hours, x) if n > 0}
