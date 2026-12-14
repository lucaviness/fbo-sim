"""Generate one replication's demand (jobs with pre-drawn durations) -- independent of staffing.

Common random numbers: every random quantity is drawn here from per-purpose streams seeded by
(master_seed, replication). Two staffing schedules simulated on the same replication therefore see
exactly the same aircraft, gallons, service times and lead times.

Window: [-warmup, 1440]. Rates repeat the daily profile for the warm-up part.
"""
import numpy as np

from . import variates as V
from .arrivals import hourly_rate_fn, thin_nhpp
from .simulator import Job

DAY = 1440.0


def hourly_counts(cfg, weekend=False, departures=False):
    """Expected FBO events per hour (24 values): arrivals, or scheduled departures. Each stream has
    its own daily volume and hourly shape from the data; both are scaled by the FBO share."""
    d = cfg.demand
    if departures:
        field = d.field_departures_weekend if weekend else d.field_departures_weekday
        shape = np.asarray(d.dep_hourly_shape, dtype=float)
    else:
        field = d.field_arrivals_weekend if weekend else d.field_arrivals_weekday
        shape = np.asarray(d.hourly_shape, dtype=float)
    return field * d.fbo_share * d.demand_mult * shape / shape.sum()


def rep_streams(master_seed, rep):
    ss = np.random.SeedSequence([master_seed, rep])
    # "arr_extra" was added later (call-ahead, quick turn); spawn keys of the first five are unchanged
    # "feeder" (FedEx feeders, D-39) was appended last for the same reason
    names = ["arr_t", "dep_t", "arr_attr", "dep_attr", "day", "arr_extra", "dep_extra", "feeder"]
    return dict(zip(names, (np.random.default_rng(s) for s in ss.spawn(len(names)))))


def gallons(cfg, rng, c):
    s = cfg.service
    return V.truncated_gamma_ar(rng, s.gallons_shape[c], s.gallons_scale[c], s.gallons_lo[c], s.gallons_hi[c])


def fuel_time(cfg, c, gal):
    s, d = cfg.service, cfg.demand
    return s.fuel_setup_min[c] + gal / s.pump_rate[d.fuel_type[c]]


def daily_multiplier(cfg, rng):
    """Doubly stochastic extension: today's rates are multiplied by a random factor with mean ~1 and
    coefficient of variation daily_cv (Gamma(k, 1/k) with k = 1/cv^2, truncated to [0.2, 3], drawn
    by our own acceptance-rejection generator). cv = 0 switches it off."""
    cv = cfg.demand.daily_cv
    if cv <= 0:
        return 1.0
    k = 1.0 / cv ** 2
    return V.truncated_gamma_ar(rng, k, 1.0 / k, 0.2, 3.0)


def generate_demand(cfg, rep, weekend=False):
    """Return (jobs, info) with info = {n_arr, n_dep} (counts over the whole window incl. warm-up)."""
    rs = rep_streams(cfg.run.master_seed, rep)
    W = float(cfg.run.warmup_min)
    d, s = cfg.demand, cfg.service
    jobs, nid = [], [0]

    def new(*a, **k):
        j = Job(nid[0], *a, **k)
        nid[0] += 1
        jobs.append(j)
        return j

    mult = daily_multiplier(cfg, rs["day"])            # 1.0 unless daily_cv > 0
    dm = s.duration_mult
    # ---- arrivals: NHPP by thinning, each needs parking; some then request fuel
    f, lmax = hourly_rate_fn(hourly_counts(cfg, weekend) * mult)
    t_arr = thin_nhpp(f, lmax, -W, DAY, rs["arr_t"])
    ra, rx = rs["arr_attr"], rs["arr_extra"]
    tgt = s.arrival_target_wait
    for i, t in enumerate(t_arr):
        c = V.discrete_inv(ra, d.class_probs)
        park = dm * V.uniform_inv(ra, s.park_min, s.park_max)
        wants = ra.random() < d.p_fuel_on_arrival[c]
        calls = rx.random() < d.p_call_ahead[c]          # both drawn for every arrival (stream stays in step)
        quick = rx.random() < d.p_quick_turn[c]
        remote = rx.random() < d.p_remote[c]             # parked at the old T-hangars (D-34)
        fj = None
        if wants:
            g = gallons(cfg, ra, c)
            drive = 2 * s.remote_drive_min if remote else 0.0
            fdl = t + (tgt if quick else s.defer_window_min)   # no quick turn: fold into quieter time (D-32)
            fj = new("fuel", "arr", ("a", i), None, dm * fuel_time(cfg, c, g) + drive, ftype=d.fuel_type[c],
                     prio_deadline=fdl, deferred=not quick, cls=c)  # release set when parking ends; clock from arrival (D-07)
        if calls:                                          # call-ahead (D-31): tech walks out before touchdown
            new("park", "arr", ("a", i), max(t - d.call_ahead_walkout_min, -W), park, prio_deadline=t, follow=fj,
                ready=t, announce=t - d.call_ahead_min, cls=c)
        else:
            new("park", "arr", ("a", i), t, park, prio_deadline=t + tgt, follow=fj, ready=t, cls=c)

    # ---- scheduled departures: NHPP by thinning on the departure profile; jobs released one lead time before
    fd, lmaxd = hourly_rate_fn(hourly_counts(cfg, weekend, departures=True) * mult)
    t_dep = thin_nhpp(fd, lmaxd, -W, DAY, rs["dep_t"])
    rd, ry = rs["dep_attr"], rs["dep_extra"]
    for i, D in enumerate(t_dep):
        c = V.discrete_inv(rd, d.class_probs)
        js = V.discrete_inv(rd, d.dep_jobset_probs)        # 0 fuel, 1 tow, 2 both
        lead = d.lead_min + V.truncated_exponential_inv(rd, d.lead_mean_excess, d.lead_max - d.lead_min)
        rel = max(D - lead, -W)
        drive = 2 * s.remote_drive_min if ry.random() < d.p_remote[c] else 0.0   # old T-hangars (D-34)
        if js in (0, 2):
            g = gallons(cfg, rd, c)
            new("fuel", "dep", ("d", i), rel, dm * fuel_time(cfg, c, g) + drive, ftype=d.fuel_type[c], deadline=D, cls=c)
        if js in (1, 2):
            new("tow", "dep", ("d", i), rel, dm * V.uniform_inv(rd, s.tow_min, s.tow_max), deadline=D, cls=c)
    n_fa = n_fd = 0
    if d.feeder_share > 0 and not weekend:                 # FedEx feeders (D-39): weekday scenario only
        n_fa, n_fd = add_feeders(cfg, rs["feeder"], new, W)
    return jobs, {"n_arr": len(t_arr) + n_fa, "n_dep": len(t_dep) + n_fd}


FEEDER_CLASS = 1   # Cessna 208 Caravan: turboprop, Jet-A


def add_feeders(cfg, rng, new, W):
    """FedEx feeder Caravans (D-39). They arrive empty in the evening and stay overnight at Signature.
    By default they need no service on arrival (feeder_needs_parking; if true, each is met and parked
    like a called-ahead aircraft). Each departure needs Jet-A, never as a quick turn: available
    feeder_fuel_window_min before it is due (overnight for the morning wave) and due when the aircraft
    leaves for the FedEx ramp, feeder_reposition_min before its recorded departure. Times come from
    NHPPs on the feeder hourly profiles from the data."""
    d, s = cfg.demand, cfg.service
    c = FEEDER_CLASS
    dm = s.duration_mult
    shape = np.asarray(d.feeder_hourly_shape, dtype=float)
    f, lmax = hourly_rate_fn(d.feeder_share * d.feeder_arrivals_weekday * shape / shape.sum())
    t_arr = thin_nhpp(f, lmax, -W, DAY, rng)
    for i, t in enumerate(t_arr):
        park = dm * V.uniform_inv(rng, s.park_min, s.park_max)   # drawn either way (stream stays in step)
        if d.feeder_needs_parking:
            new("park", "arr", ("fa", i), max(t - d.call_ahead_walkout_min, -W), park, prio_deadline=t,
                ready=t, announce=t - d.call_ahead_min, cls=c)
    shape = np.asarray(d.feeder_dep_hourly_shape, dtype=float)
    f, lmax = hourly_rate_fn(d.feeder_share * d.feeder_departures_weekday * shape / shape.sum())
    t_dep = thin_nhpp(f, lmax, -W, DAY, rng)
    for i, D in enumerate(t_dep):
        g = gallons(cfg, rng, c)
        due = D - d.feeder_reposition_min                  # leaves Signature for the FedEx ramp to load
        new("fuel", "dep", ("fd", i), max(due - d.feeder_fuel_window_min, -W), dm * fuel_time(cfg, c, g),
            ftype=d.fuel_type[c], deadline=due, cls=c)
    return len(t_arr), len(t_dep)
