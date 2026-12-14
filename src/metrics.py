"""Per-replication metrics from a finished simulation. Only things that happen inside the
measured day [0, 1440) count; the warm-up period is discarded."""
import numpy as np

DAY = 1440.0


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
    waits = [max(0.0, j.start - j.ready) for j in jobs
             if j.kind == "park" and 0.0 <= j.ready < DAY and j.start is not None]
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
    wait_cost = float(np.sum(waits)) * c.arrival_wait_per_min
    truck_cost = sum(n * c.truck_per_day[k] for k, n in trucks.items())
    out = {
        "on_time": on_time, "n_dep": n_dep, "n_late": n_late,
        "mean_wait": mean_wait, "p90_wait": p90_wait, "n_arr": len(waits) + n_unparked,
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
