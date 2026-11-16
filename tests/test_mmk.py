"""Validation 3: simulator vs M/M/k (Erlang C) and Little's law.
Single class, constant lambda, exponential service, techs only, no trucks, no deadlines."""
import math
import numpy as np
import pytest

from src.analysis import mean_ci
from src.simulator import Job, simulate
from src import variates as V


def erlang_c(lam, mu, k):
    a = lam / mu
    rho = a / k
    top = a ** k / math.factorial(k) / (1 - rho)
    return top / (sum(a ** n / math.factorial(n) for n in range(k)) + top)


def mmk_jobs(lam, mu, n, rng):
    t, jobs = 0.0, []
    for i in range(n):
        t += V.exponential_inv(rng, 1 / lam)
        jobs.append(Job(i, "park", "arr", i, t, V.exponential_inv(rng, 1 / mu), prio_deadline=t))
    return jobs


CASES = [(0.8, 1.0, 1), (1.5, 1.0, 2), (4.0, 1.0, 5), (8.0, 1.0, 10)]


@pytest.mark.parametrize("lam,mu,k", CASES)
def test_mmk_wait_prob_and_mean_wait(lam, mu, k):
    reps, n, burn = 30, 20000, 2000
    pw, wq = [], []
    for r in range(reps):
        rng = np.random.default_rng([174, k, r])
        res = simulate(mmk_jobs(lam, mu, n, rng), staff=k, trucks={}, rule="fcfs")
        w = np.array([j.start - j.release for j in res.jobs[burn:]])
        pw.append(np.mean(w > 1e-12))
        wq.append(w.mean())
    C = erlang_c(lam, mu, k)
    Wq = C / (k * mu - lam)
    # 4 settings x 2 metrics = 8 simultaneous CIs -> Bonferroni: each at level 1 - 0.05/8
    lvl = 1 - 0.05 / 8
    m1, h1, _ = mean_ci(pw, lvl)
    m2, h2, _ = mean_ci(wq, lvl)
    assert abs(m1 - C) <= h1, f"P(wait): sim {m1:.4f}+-{h1:.4f} vs Erlang C {C:.4f}"
    assert abs(m2 - Wq) <= h2, f"Wq: sim {m2:.4f}+-{h2:.4f} vs theory {Wq:.4f}"


def test_littles_law():
    """L (time-average number in system, integrated by the event loop) = lambda_hat * W (mean sojourn)."""
    lam, mu, k = 4.0, 1.0, 5
    rng = np.random.default_rng(7)
    res = simulate(mmk_jobs(lam, mu, 50000, rng), staff=k, trucks={}, rule="fcfs")
    T = res.t_last - res.t_first
    L = res.area_system / T
    W = np.mean([j.finish - j.release for j in res.jobs])
    lam_hat = len(res.jobs) / T
    assert L == pytest.approx(lam_hat * W, rel=1e-6)
    # and it matches queueing theory: L = lam (Wq + 1/mu)
    C = erlang_c(lam, mu, k)
    assert L == pytest.approx(lam * (C / (k * mu - lam) + 1 / mu), rel=0.05)
