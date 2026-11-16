"""Random variate generators written from scratch (Lectures 4, 5, 8, 9).

Only rng.random() (Uniform(0,1)) is used as the primitive. No library distribution samplers.

INVERSION  (closed-form inverse CDF):  X = F^{-1}(U)
  exponential, uniform, truncated shifted exponential, discrete categorical.
ACCEPTANCE-REJECTION (awkward density, no closed-form inverse):
  truncated gamma for gallons requested.
"""
import math


def uniform_inv(rng, a, b):
    """F(x) = (x-a)/(b-a)  =>  F^{-1}(u) = a + (b-a) u."""
    return a + (b - a) * rng.random()


def exponential_inv(rng, mean):
    """F(x) = 1 - exp(-x/mean)  =>  F^{-1}(u) = -mean ln(1-u); 1-U ~ U so use -mean ln(U)."""
    u = 1.0 - rng.random()  # in (0,1], avoids log(0)
    return -mean * math.log(u)


def truncated_exponential_inv(rng, mean, upper):
    """Exponential(mean) conditioned on X <= upper.
    F(x) = (1-exp(-x/mean)) / (1-exp(-upper/mean)); inverting gives
    x = -mean ln(1 - u (1 - exp(-upper/mean)))."""
    u = rng.random()
    return -mean * math.log(1.0 - u * (1.0 - math.exp(-upper / mean)))


def discrete_inv(rng, probs):
    """Inversion for a discrete distribution: smallest i with u <= cumulative prob."""
    u = rng.random()
    c = 0.0
    for i, p in enumerate(probs):
        c += p
        if u <= c:
            return i
    return len(probs) - 1  # guards float round-off


def gamma_pdf_unnorm(x, shape, scale):
    """Unnormalised gamma density x^(k-1) exp(-x/scale). Normalisation cancels in A-R."""
    return x ** (shape - 1.0) * math.exp(-x / scale)


def truncated_gamma_ar(rng, shape, scale, lo, hi, return_trials=False):
    """Acceptance-rejection for the Gamma(shape, scale) density truncated to [lo, hi].

    Target f(x) ∝ x^(k-1) e^{-x/scale} on [lo, hi]  (shape k >= 1).
    Proposal g = Uniform(lo, hi), density 1/(hi-lo).
    Bound c with f <= c*g: take M = max of the unnormalised f on [lo, hi]
    (the mode (k-1)*scale clipped into [lo, hi]).
    Loop: draw X ~ g, U ~ U(0,1); accept if U*M <= f(X); else repeat.
    Expected trials = M*(hi-lo)/integral(f).
    """
    mode = min(max((shape - 1.0) * scale, lo), hi)
    m = gamma_pdf_unnorm(mode, shape, scale)
    trials = 0
    while True:
        trials += 1
        x = lo + (hi - lo) * rng.random()
        u = rng.random()
        if u * m <= gamma_pdf_unnorm(x, shape, scale):
            return (x, trials) if return_trials else x
