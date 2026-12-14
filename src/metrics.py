"""Per-replication metrics from a finished simulation. Only things that happen inside the
measured day [0, 1440) count; the warm-up period is discarded."""
import numpy as np

DAY = 1440.0


def expected_gallons(cfg, c, n=20001):
    """Mean of the truncated gamma used for gallons (numerical integration of the density)."""
    s = cfg.service
    k, th, lo, hi = s.gallons_shape[c], s.gallons_scale[c], s.gallons_lo[c], s.gallons_hi[c]
    x = np.linspace(lo, hi, n)
    f = x ** (k - 1) * np.exp(-x / th)
    return float(np.trapezoid(x * f, x) / np.trapezoid(f, x))


_RATES = {}


def wait_cost_rates(cfg):
    """Cached version of _wait_cost_rates (it depends only on a few config values)."""
    d, c, s = cfg.demand, cfg.costs, cfg.service
    key = (tuple(d.class_probs), tuple(d.fuel_type), tuple(sorted(c.fuel_margin.items())), c.arrival_wait_per_min,
           tuple(s.gallons_shape), tuple(s.gallons_scale), tuple(s.gallons_lo), tuple(s.gallons_hi))
    if key not in _RATES:
        _RATES[key] = _wait_cost_rates(cfg)
    return _RATES[key]


def _wait_cost_rates(cfg):
    """USD per minute of arrival wait, by class (D-35). Proportional to the fuel margin at stake on a
    fueling visit (expected gallons x margin per gallon), scaled so that the average over arriving
    aircraft equals costs.arrival_wait_per_min. A jet kept waiting costs more than a piston."""
    d, c = cfg.demand, cfg.costs
    stake = np.array([expected_gallons(cfg, k) * c.fuel_margin[d.fuel_type[k]] for k in range(len(d.class_probs))])
    p = np.asarray(d.class_probs, float) / np.sum(d.class_probs)
    return c.arrival_wait_per_min * stake / float(p @ stake)


def replication_metrics(res, cfg, staff, trucks):
    c = cfg.costs
    jobs = res.jobs
    # --- departures: on time iff every required job finished by the departure time
    deps = {}
    for j in jobs:
        if j.origin == "dep" and 0.0 <= j.deadline < DAY:
            ok = j.finish is not None and j.finish <= j.deadline
            deps.setdefault(j.ac, []).append(ok)
    n_dep = len(deps)
    n_late = sum(1 for v in deps.values() if not all(v))
    on_time = (n_dep - n_late) / n_dep if n_dep else float("nan")
    # --- arrival wait to start parking (arrivals that arrive in the measured day)
    # wait = time from touchdown until a tech starts parking it (0 if a tech was already at the spot)
    parked = [j for j in jobs if j.kind == "park" and 0.0 <= j.ready < DAY and j.start is not None]
    waits = [max(0.0, j.start - j.ready) for j in parked]
    w_called = [max(0.0, j.start - j.ready) for j in parked if j.announce is not None]
    w_unann = [max(0.0, j.start - j.ready) for j in parked if j.announce is None]
    rates = wait_cost_rates(cfg)
    n_unparked = sum(1 for j in jobs if j.kind == "park" and 0.0 <= j.ready < DAY and j.start is None)
    # deferred (no quick turn) fuel: share finished within the deferral window
    dfr = [j.finish is not None and j.finish <= j.prio_deadline for j in jobs
           if j.kind == "fuel" and j.deferred and 0.0 <= j.prio_deadline - cfg.service.defer_window_min < DAY]
    # quick-turn arrival fuel: minutes from aircraft touchdown until fueling is finished
    qt = [j.finish - (j.prio_deadline - cfg.service.arrival_target_wait) for j in jobs
          if j.kind == "fuel" and j.origin == "arr" and not j.deferred and j.finish is not None
          and 0.0 <= j.prio_deadline - cfg.service.arrival_target_wait < DAY]
    mean_wait = float(np.mean(waits)) if waits else float("nan")
    p90_wait = float(np.percentile(waits, 90)) if waits else float("nan")
    # --- utilisation inside [0, DAY)
    busy_min = 0.0
    truck_min = {k: 0.0 for k in trucks}
    for j in jobs:
        if j.start is None or j.finish is None:
            continue
        ov = max(0.0, min(j.finish, DAY) - max(j.start, 0.0))
        busy_min += ov
        if j.kind == "fuel":
            truck_min[j.ftype] += ov
    staff_min = (sum(staff) * 60.0) if not isinstance(staff, int) else staff * DAY
    tech_util = busy_min / staff_min if staff_min else float("nan")
    # --- costs for the day
    tech_hours = staff_min / 60.0
    labor = tech_hours * c.labor_per_tech_hour
    penalty = n_late * c.late_departure
    wait_cost = float(sum(max(0.0, j.start - j.ready) * rates[j.cls] for j in parked))
    truck_cost = sum(n * c.truck_per_day[k] for k, n in trucks.items())
    out = {
        "on_time": on_time, "n_dep": n_dep, "n_late": n_late,
        "mean_wait": mean_wait, "p90_wait": p90_wait,
        "p90_wait_called": float(np.percentile(w_called, 90)) if w_called else float("nan"),
        "p90_wait_unannounced": float(np.percentile(w_unann, 90)) if w_unann else float("nan"), "n_arr": len(waits) + n_unparked,
        "tech_util": tech_util,
        "deferred_in_window": float(np.mean(dfr)) if dfr else float("nan"),
        "quick_turn_minutes": float(np.mean(qt)) if qt else float("nan"),
        "labor_cost": labor, "penalty_cost": penalty, "wait_cost": wait_cost,
        "truck_cost": truck_cost,
        "total_cost": labor + truck_cost + penalty + wait_cost,
    }
    for k, n in trucks.items():
        out[f"util_{k}"] = truck_min[k] / (n * DAY) if n else float("nan")
    return out


def hourly_metrics(res, tau):
    """Counts by hour of day (24 values each): departures and late departures by scheduled
    departure hour; arrivals, arrivals waiting > tau minutes, and summed wait by arrival hour."""
    z = lambda: np.zeros(24)
    dep_ok = {}
    for j in res.jobs:
        if j.origin == "dep" and 0.0 <= j.deadline < DAY:
            ok = j.finish is not None and j.finish <= j.deadline
            prev = dep_ok.get(j.ac, (True, j.deadline))[0]
            dep_ok[j.ac] = (prev and ok, j.deadline)
    out = {"dep_n": z(), "dep_late": z(), "arr_n": z(), "arr_gt_tau": z(), "arr_wait_sum": z()}
    for ok, D in dep_ok.values():
        h = int(D // 60)
        out["dep_n"][h] += 1
        out["dep_late"][h] += (not ok)
    for j in res.jobs:
        if j.kind == "park" and 0.0 <= j.ready < DAY:
            h = int(j.ready // 60)
            w = max(0.0, j.start - j.ready) if j.start is not None else float("inf")
            out["arr_n"][h] += 1
            out["arr_gt_tau"][h] += (w > tau)
            out["arr_wait_sum"][h] += min(w, DAY)
    return out
