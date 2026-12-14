"""Hand-written discrete-event simulator for tech/truck line service.

State: queue of released-but-unstarted jobs, busy techs, free trucks per fuel type.
Events (in a heap ordered by time): RELEASE (job becomes available), DONE (job finishes),
TICK (hourly: the staffing level may change).  All events at the same instant are processed
together, then dispatch runs once.

Dispatch: while busy techs < techs on shift, pick the eligible waiting job with smallest rule key.
A job is eligible unless it is a fuel job and no truck of its fuel type is free.
Fuel job needs 1 tech + 1 truck of its type held for the whole job. Jobs are never preempted.
If the staffing level drops below the number busy, nobody is dispatched until enough jobs finish
(a tech whose shift ends finishes the current job first).

Call-ahead arrivals (DECISIONS D-31): a parking job may be ANNOUNCED before it is released. The
FBO then (a) does not start a job that would still be running when an announced parking job is
released, if that would leave no tech free for it (reservation), and (b) starts released announced
parking jobs before anything else. A tech who starts a parking job before the aircraft has landed
(job.ready) waits at the spot: the job lasts (ready - start) + parking time.
"""
import heapq
import itertools

from .dispatch import RULES

DONE, RELEASE, TICK, ANNOUNCE = 0, 1, 2, 3


class Job:
    __slots__ = ("id", "kind", "origin", "ac", "release", "dur", "ftype", "deadline",
                 "prio_deadline", "follow", "start", "finish", "ready", "announce", "deferred", "cls")

    def __init__(self, id, kind, origin, ac, release, dur, ftype=None, deadline=None,
                 prio_deadline=None, follow=None, ready=None, announce=None, deferred=False, cls=None):
        self.id = id
        self.kind = kind            # 'park' | 'fuel' | 'tow'
        self.origin = origin        # 'arr' (arrival stream) | 'dep' (scheduled departure)
        self.ac = ac                # aircraft/departure id (groups jobs)
        self.release = release      # time job becomes available (follow jobs: set when parent ends)
        self.dur = dur              # service time, pre-drawn (common random numbers)
        self.ftype = ftype          # fuel type for fuel jobs
        self.deadline = deadline    # departure time (dep jobs)
        self.prio_deadline = prio_deadline if prio_deadline is not None else deadline
        self.follow = follow        # job released when this one finishes (fuel after parking)
        self.ready = ready          # park jobs: touchdown time (a tech starting earlier waits at the spot)
        self.announce = announce    # call-ahead time (None = unannounced)
        self.deferred = deferred    # fuel without quick turn: may be folded into quieter time
        self.cls = cls              # aircraft class index (0 piston .. 3 large jet)
        self.start = None
        self.finish = None


class SimResult:
    def __init__(self, jobs, area_system, area_queue, area_busy, t_first, t_last):
        self.jobs = jobs
        self.area_system = area_system   # integral of (# jobs released and unfinished) dt
        self.area_queue = area_queue     # integral of (# jobs waiting) dt
        self.area_busy = area_busy       # integral of (# busy techs) dt
        self.t_first, self.t_last = t_first, t_last


def simulate(jobs, staff, trucks, rule="edf_fcfs", t_start=0.0, t_stop=None, drain_min=1440.0):
    """jobs: list of Job (those with `release` set are scheduled; follow jobs are released later).
    staff: int (constant) or list of 24 hourly tech counts (periodic daily).
    trucks: dict fuel_type -> count.  t_stop: last time new hourly ticks are generated
    (default = last release); the run continues until all events are done or t_stop+drain_min."""
    key = RULES[rule] if isinstance(rule, str) else rule
    followers = {id(j.follow) for j in jobs if j.follow is not None}
    seq = itertools.count()
    heap = []
    for j in jobs:
        if id(j) not in followers:
            heapq.heappush(heap, (j.release, RELEASE, next(seq), j))
            if j.announce is not None:
                heapq.heappush(heap, (max(j.announce, t_start), ANNOUNCE, next(seq), j))
    if t_stop is None:
        t_stop = max((j.release for j in jobs), default=t_start)
    t_end = t_stop + drain_min
    if not isinstance(staff, int):                      # hourly ticks for varying staffing
        h = (int(t_start // 60)) * 60.0
        while h <= t_end:
            if h >= t_start:
                heapq.heappush(heap, (h, TICK, next(seq), None))
            h += 60.0

    def staff_at(t):
        return staff if isinstance(staff, int) else staff[int((t % 1440.0) // 60)]

    free = dict(trucks)
    queue, busy = [], 0
    announced = []                                      # announced, not yet released

    n_sys = 0
    area_sys = area_q = area_busy = 0.0
    t_prev = t_start
    t_last = t_start

    while heap:
        t = heap[0][0]
        if t > t_end:
            break
        dt = t - t_prev
        area_sys += n_sys * dt
        area_q += len(queue) * dt
        area_busy += busy * dt
        t_prev = t
        while heap and heap[0][0] == t:                 # process all events at this instant
            _, kind, _, job = heapq.heappop(heap)
            if kind == DONE:
                busy -= 1
                n_sys -= 1
                job.finish = t
                if job.kind == "fuel":
                    free[job.ftype] += 1
                if job.follow is not None:              # e.g. fuel request after parking
                    job.follow.release = t
                    heapq.heappush(heap, (t, RELEASE, next(seq), job.follow))
            elif kind == RELEASE:
                queue.append(job)
                n_sys += 1
                if job.announce is not None and job in announced:
                    announced.remove(job)
            elif kind == ANNOUNCE:
                if job.start is None and job.release > t:
                    announced.append(job)
            # TICK: nothing to do except trigger dispatch below
        cap = staff_at(t)
        while busy < cap and queue:
            best = None
            for j in queue:
                if j.kind == "fuel" and free.get(j.ftype, 0) <= 0:
                    continue                            # no truck: skip even though tech is free
                if j.announce is not None:              # pre-assigned call-ahead parking goes first
                    if best is None or best.announce is None or key(j) < key(best):
                        best = j
                    continue
                if best is not None and best.announce is not None:
                    continue
                if announced:                           # keep a tech for announced aircraft
                    k = sum(1 for a in announced if a.release < t + j.dur)
                    if busy + 1 + k > cap:
                        continue
                if best is None or key(j) < key(best):
                    best = j
            if best is None:
                break
            queue.remove(best)
            best.start = t
            busy += 1
            if best.kind == "fuel":
                free[best.ftype] -= 1
            stand_by = max(0.0, best.ready - t) if best.ready is not None else 0.0
            heapq.heappush(heap, (t + stand_by + best.dur, DONE, next(seq), best))
        t_last = t
    return SimResult(jobs, area_sys, area_q, area_busy, t_start, t_last)
