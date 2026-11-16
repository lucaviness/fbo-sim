"""Validation 2: every generator vs its target distribution (KS test, chi-square, A-R efficiency)."""
import math
import numpy as np
from scipy import stats, integrate

from src import variates as V
from src.config import load_config

N = 20000
ALPHA = 0.001   # strict level: a correct generator fails with prob 0.1%; the seeds are fixed anyway


def test_uniform_inv():
    rng = np.random.default_rng(1)
    x = [V.uniform_inv(rng, 10, 15) for _ in range(N)]
    assert stats.kstest(x, "uniform", args=(10, 5)).pvalue > ALPHA


def test_exponential_inv():
    rng = np.random.default_rng(2)
    x = [V.exponential_inv(rng, 7.0) for _ in range(N)]
    assert stats.kstest(x, "expon", args=(0, 7.0)).pvalue > ALPHA


def test_truncated_exponential_inv():
    rng = np.random.default_rng(3)
    mean, up = 90.0, 450.0
    x = [V.truncated_exponential_inv(rng, mean, up) for _ in range(N)]
    assert max(x) <= up
    cdf = lambda v: (1 - np.exp(-v / mean)) / (1 - math.exp(-up / mean))
    assert stats.kstest(x, cdf).pvalue > ALPHA


def test_discrete_inv_chi_square():
    rng = np.random.default_rng(4)
    p = [0.30, 0.15, 0.35, 0.20]
    obs = np.bincount([V.discrete_inv(rng, p) for _ in range(N)], minlength=4)
    assert stats.chisquare(obs, np.array(p) * N).pvalue > ALPHA


def test_truncated_gamma_ar_each_class():
    cfg = load_config()
    s = cfg.service
    for c in range(4):
        rng = np.random.default_rng(10 + c)
        k, th, lo, hi = s.gallons_shape[c], s.gallons_scale[c], s.gallons_lo[c], s.gallons_hi[c]
        x = np.array([V.truncated_gamma_ar(rng, k, th, lo, hi) for _ in range(N)])
        assert x.min() >= lo and x.max() <= hi
        g = stats.gamma(k, scale=th)
        cdf = lambda v: (g.cdf(v) - g.cdf(lo)) / (g.cdf(hi) - g.cdf(lo))
        assert stats.kstest(x, cdf).pvalue > ALPHA, f"class {c}"


def test_ar_acceptance_rate_matches_theory():
    """Expected trials per sample = M (hi-lo) / integral f. Checks the bound c is what we think."""
    k, th, lo, hi = 2, 175.0, 100.0, 900.0
    f = lambda v: V.gamma_pdf_unnorm(v, k, th)
    area = integrate.quad(f, lo, hi)[0]
    m = f(min(max((k - 1) * th, lo), hi))
    expected = m * (hi - lo) / area
    rng = np.random.default_rng(99)
    trials = [V.truncated_gamma_ar(rng, k, th, lo, hi, return_trials=True)[1] for _ in range(N)]
    mean_t, se = np.mean(trials), np.std(trials, ddof=1) / math.sqrt(N)
    assert abs(mean_t - expected) < 3 * se
