"""Slide 7 clip: one simulated afternoon at the ramp, replayed job by job from the simulator.

Runs the recommended schedule (06, 07, 10, 13, 14, 22; one Jet-A and one 100LL truck; EDF with the
60-minute allowance) on one hold-out weekday, then draws what happened from 12:30 to 14:30: aircraft
landing and departing, techs and trucks going out to jobs, the dispatcher's waiting list, and a
running tally. Every start and finish time comes from the simulator; only the movement between places
(landing roll, taxiing, walking) is drawn for the eye and takes no simulated time.

Which tech or truck did a job is not recorded by the simulator (it only counts busy techs), so jobs
are handed to free on-duty techs in the order they start; this never changes a start or finish time.

Run from the repo root (needs ffmpeg: imageio-ffmpeg in the environment, or FFMPEG=/path/to/ffmpeg):
    .venv/bin/python report/video/make_sim_clip.py            # writes report/video/slide07_sim_clip.mp4
    .venv/bin/python report/video/make_sim_clip.py --frames 2,12,25   # preview stills only
"""
import argparse
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from src.config import load_config          # noqa: E402
from src.demand import generate_demand      # noqa: E402
from src.runner import _sim                 # noqa: E402
from src.schedules import staffing_from_starts  # noqa: E402

OUT = REPO / "report" / "video" / "slide07_sim_clip.mp4"

# ---------------- what to show ----------------
REP = 100074                 # a hold-out replication (never used by the search)
W0, W1 = 13 * 60, 15 * 60
STARTS = {6: 1, 7: 1, 10: 1, 13: 1, 14: 1, 22: 1}
TRUCKS = {"100LL": 1, "JetA": 1}

# ---------------- clip timing ----------------
W, H, SS, FPS = 1640, 1000, 2, 30
DUR = 30.0
INTRO, OUTRO = 2.6, 3.6
PLAY0, PLAY1 = INTRO, DUR - OUTRO
RATE = (W1 - W0) / (PLAY1 - PLAY0)          # simulated minutes per second of video

# drawn-only movement, in simulated minutes
LAND_ROLL, LAND_TAXI = 3.0, 4.0
DEP_TAXI, DEP_ROLL = 4.0, 3.0
MOVE = 2.5                                   # tech/truck walking or driving on the ramp
LINGER = 12.0                                # a finished arrival stays this long, then fades
FADE = 4.0

# ---------------- look ----------------
BLUE, GOLD, INK, MUTED = (0, 38, 118), (253, 181, 21), (31, 36, 48), (91, 101, 119)
TINT, WHITE = (238, 242, 249), (255, 255, 255)
GRASS, RAMP, RUNWAY = (214, 226, 208), (236, 239, 243), (84, 91, 104)
MARK, GREEN, RED = (222, 186, 70), (38, 128, 74), (164, 36, 24)
JET_BLUE, PISTON_GOLD = (0, 38, 118), (253, 181, 21)
FONT_DIR = Path("/System/Library/Fonts/Supplemental")


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), int(size * SS))


F = {k: font(n, s) for k, (n, s) in {
    "clock": ("Georgia.ttf", 78), "h": ("Georgia.ttf", 30), "title": ("Georgia.ttf", 54),
    "sub": ("Georgia.ttf", 30), "b26": ("Arial Bold.ttf", 26), "r26": ("Arial.ttf", 26),
    "r22": ("Arial.ttf", 22), "b22": ("Arial Bold.ttf", 22), "r20": ("Arial.ttf", 20),
    "b20": ("Arial Bold.ttf", 20), "r18": ("Arial.ttf", 18), "b18": ("Arial Bold.ttf", 18),
    "b16": ("Arial Bold.ttf", 16), "r16": ("Arial.ttf", 16), "cap": ("Arial.ttf", 29),
    "fbo": ("Georgia.ttf", 34), "big": ("Georgia.ttf", 44)}.items()}


def S(v):
    return v * SS


def mix(c1, c2, a):
    a = max(0.0, min(1.0, a))
    return tuple(int(round(x + (y - x) * a)) for x, y in zip(c1, c2))


def hhmm(t):
    t = int(round(t)) % 1440
    return f"{t // 60:02d}:{t % 60:02d}"


def ease(a):
    a = max(0.0, min(1.0, a))
    return a * a * (3 - 2 * a)


# =====================================================================================
# 1. Simulate and build the cast
# =====================================================================================
cfg = load_config()
staff = staffing_from_starts(STARTS)
JOBS, _ = generate_demand(cfg, REP)
_sim(cfg, JOBS, staff, dict(TRUCKS), "edf_fcfs")
INF = float("inf")
for j in JOBS:
    if j.start is None:
        j.start = j.finish = INF
    if j.release is None:
        j.release = INF
CLASS = ["Piston", "Turboprop", "Jet", "Jet"]


def cap_at(t):
    return staff[int((t % 1440) // 60)]


class Plane:
    pass


planes = {}
for j in JOBS:
    p = planes.setdefault(j.ac, Plane())
    p.key, p.cls = j.ac, j.cls
    p.kind = "arr" if j.ac[0] == "a" else "dep"
    p.jobs = getattr(p, "jobs", []) + [j]
for p in planes.values():
    p.jobs.sort(key=lambda j: (j.release, j.id))
    p.remote = any(j.kind == "fuel" and j.cls == 0 and j.dur > 15 for j in p.jobs)
    p.jet = p.cls >= 2
    if p.kind == "arr":
        pk = next(j for j in p.jobs if j.kind == "park")
        p.park, p.ready, p.announce = pk, pk.ready, pk.announce
        p.fuel = next((j for j in p.jobs if j.kind == "fuel"), None)
        p.done = max(j.finish for j in p.jobs)
        p.t_in = p.ready - LAND_ROLL - LAND_TAXI
        p.t_out = p.done + LINGER
        p.reserve = p.announce if p.announce is not None else None
        p.occ0 = min(p.t_in, p.announce if p.announce is not None else INF, pk.start)
        p.occ1 = p.t_out + FADE
    else:
        p.dep = p.jobs[0].deadline
        p.request = min(j.release for j in p.jobs)
        p.ready_t = max(j.finish for j in p.jobs)
        p.late = p.ready_t > p.dep + 1e-9
        p.t_in = p.request - FADE          # the aircraft is pulled out when the pilot asks for service
        p.occ0 = p.t_in
        p.occ1 = p.dep + DEP_TAXI + DEP_ROLL

# who is on screen: anything active in the window
shown = []
for p in planes.values():
    if p.kind == "arr" and p.occ1 > W0 and p.occ0 < W1:
        shown.append(p)
    if p.kind == "dep" and p.dep >= W0 and p.request < W1:
        shown.append(p)
shown.sort(key=lambda p: p.occ0)
JOB_SHOWN = [j for p in shown for j in p.jobs]

# ---------------- spots ----------------
# ramp: row A (y 340, entered from the top lane, nose down), row B (y 575, from the bottom lane, nose up)
COLS = [108, 262, 416, 570, 724]
RAMP_SPOTS = [(x, 340, "A") for x in COLS] + [(x, 575, "B") for x in COLS]
T_SPOTS = [(925, 350, "T"), (925, 495, "T"), (925, 640, "T")]
TAXI_X, LANE_A, LANE_B, RWY_Y = 815, 212, 703, 80


def assign_spots():
    used = {}
    for p in shown:
        pool = T_SPOTS if p.remote else RAMP_SPOTS
        free = [s for s in pool if all(not (p.occ0 < q.occ1 and q.occ0 < p.occ1) for q in used.get(s, []))]
        if not free:
            raise SystemExit(f"no free spot for {p.key}; shorten LINGER or pick another window")
        # departures fill from the left of row B, arrivals from the left of row A
        pref = sorted(free, key=lambda s: (s[2] != ("B" if p.kind == "dep" else "A"), s[0]))
        p.spot = pref[0]
        used.setdefault(p.spot, []).append(p)


if os.environ.get("NOSPOT") is None:
    assign_spots()


def spot_path(spot):
    """Polyline from the runway turn-off to the spot, and the parked heading (degrees, 0 = nose up)."""
    x, y, row = spot
    if row == "A":
        return [(TAXI_X, RWY_Y), (TAXI_X, LANE_A), (x, LANE_A), (x, y)], 180
    if row == "B":
        return [(TAXI_X, RWY_Y), (TAXI_X, LANE_B), (x, LANE_B), (x, y)], 0
    return [(TAXI_X, RWY_Y), (TAXI_X, y), (x, y)], 90


def along(path, a):
    a = max(0.0, min(1.0, a))
    seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]
    d = a * sum(seg)
    for i, L in enumerate(seg):
        if d <= L or i == len(seg) - 1:
            f = 0 if L == 0 else min(1.0, d / L)
            (x0, y0), (x1, y1) = path[i], path[i + 1]
            hdg = math.degrees(math.atan2(x1 - x0, -(y1 - y0)))
            return (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f), hdg
        d -= L


def plane_pose(p, t):
    """Position, heading and opacity of a plane at time t (None if not on screen)."""
    path, park_hdg = spot_path(p.spot)
    if p.kind == "arr":
        if t < p.t_in or t > p.t_out + FADE:
            return None
        if t < p.ready - LAND_TAXI:                       # landing roll, slowing down
            a = 1 - (1 - (t - p.t_in) / LAND_ROLL) ** 2
            return (-90 + (TAXI_X + 90) * a, RWY_Y), 90, 1.0
        if t < p.ready:
            pos, hdg = along(path, ease((t - (p.ready - LAND_TAXI)) / LAND_TAXI))
            return pos, hdg, 1.0
        op = 1.0 - max(0.0, (t - p.t_out) / FADE)
        return (p.spot[0], p.spot[1]), park_hdg, op
    if t > p.dep + DEP_TAXI + DEP_ROLL:
        return None
    if t < p.t_in:
        return None
    if t <= p.dep:
        return (p.spot[0], p.spot[1]), park_hdg, min(1.0, (t - p.t_in) / FADE)
    if t < p.dep + DEP_TAXI:
        pos, hdg = along(list(reversed(path)), ease((t - p.dep) / DEP_TAXI))
        return pos, hdg, 1.0
    a = ((t - p.dep - DEP_TAXI) / DEP_ROLL) ** 2
    return (TAXI_X + (1250 - TAXI_X) * a, RWY_Y), 90, 1.0


# ---------------- techs ----------------
class Tech:
    def __init__(self, start_h, slot):
        self.start = start_h * 60.0
        self.end = self.start + 480.0
        self.slot = slot
        self.home = (150 + slot * 58, 885)
        self.jobs = []

    def on(self, t):
        return self.start <= t < self.end


techs = [Tech(h, i) for i, h in enumerate(sorted(h for h, n in STARTS.items() for _ in range(n)
                                                  if (h * 60 < W1 + 60 and h * 60 + 480 > W0 - 120)))]
JOB_TECH, last_free = {}, {}
for j in sorted([j for j in JOBS if j.start < INF], key=lambda j: (j.start, j.id)):
    cands = [k for k in techs if k.on(j.start) and all(o.finish <= j.start + 1e-9 for o in k.jobs)]
    if not cands:
        if W0 - 120 < j.start < W1 + 60:
            raise SystemExit(f"no free tech for job {j.id} at {hhmm(j.start)}")
        continue
    k = min(cands, key=lambda k: (k.jobs[-1].finish if k.jobs else -1e9, k.slot))
    k.jobs.append(j)
    JOB_TECH[j.id] = k
TRUCK_HOME = {"JetA": (560, 872), "100LL": (700, 872)}


def job_place(j):
    """Where the tech (and truck) stand during job j."""
    p = planes[j.ac]
    if not hasattr(p, "spot"):
        return None, None                       # off screen (outside the window)
    x, y, row = p.spot
    if row == "T":
        return (x - 18, y + 52), (x + 52, y + 44)
    return (x - 46, y + 46), (x + 44, y + 38)


ROAD = [(430, 728), (TAXI_X + 40, 728)]


def in_t_zone(pt):
    return pt[0] > 840 and pt[1] < 724


def route(a, b):
    """Straight across the ramp, or by the service road when going to or from the old T-hangars."""
    ta, tb = in_t_zone(a), in_t_zone(b)
    if ta == tb:
        return [a, b]
    if tb:
        return [a, (a[0], 729), (858, 729), (858, b[1]), b]
    return list(reversed(route(b, a)))


def travel(a, b, f):
    if f <= 0:
        return a
    return along(route(a, b), f)[0]


def remote_leg(j):
    return cfg.service.remote_drive_min if (j.kind == "fuel" and j.cls == 0 and j.dur > 15) else 0.0


def worker_pos(home, jobs, t, which):
    """Where a tech (which=0) or truck (which=1) is at time t, given the jobs it did in order."""
    loc, prev_end = home, None            # where it was left after the previous job, and when
    for j in jobs:
        if t < j.start:
            break
        place, leg = job_place(j)[which] or home, remote_leg(j)
        if t <= j.finish:
            src = home if prev_end is None else travel(loc, home, ease((j.start - prev_end) / MOVE))
            if leg:                                    # long drive out to the old T-hangars and back
                depot = TRUCK_HOME[j.ftype]            # the tech rides in the truck
                off = (-22, 0) if which == 0 else (0, 0)
                tplace = job_place(j)[1]
                if t < j.start + leg:
                    q = travel(depot, tplace, ease((t - j.start) / leg))
                    return (q[0] + off[0], q[1] + off[1])
                if t > j.finish - leg:
                    q = travel(tplace, depot, ease((t - (j.finish - leg)) / leg))
                    return (q[0] + off[0], q[1] + off[1])
                return place
            return travel(src, place, ease((t - j.start) / MOVE))
        prev_end, loc = j.finish, ((TRUCK_HOME[j.ftype][0] - 22, TRUCK_HOME[j.ftype][1]) if leg else place)
    if prev_end is None:
        return home
    return travel(loc, home, ease((t - prev_end) / MOVE))


truck_jobs = {f: sorted([j for j in JOBS if j.kind == "fuel" and j.ftype == f and j.start < INF], key=lambda j: j.start)
              for f in TRUCKS}
for f, js in truck_jobs.items():
    for a, b in zip(js, js[1:]):
        assert b.start >= a.finish - 1e-9, "truck double-booked"


def busy_techs(t):
    return sum(1 for k in techs for j in k.jobs if j.start <= t < j.finish)


def in_queue(j, t):
    return j.release <= t < j.start


# =====================================================================================
# 2. Captions: the moments worth naming, taken from the trace
# =====================================================================================
events = []      # (time, priority, category, text)
calls = sorted([p for p in shown if p.kind == "arr" and p.announce is not None and W0 <= p.announce < W1 - 20],
               key=lambda p: p.announce)
for n, p in enumerate(calls):
    events.append((p.announce, 4 if n == 0 else 1, "call",
                   f"A {CLASS[p.cls].lower()} calls ahead: it lands at {hhmm(p.ready)}, and its spot is held"))
for p in shown:
    if p.kind != "arr":
        continue
    name = CLASS[p.cls].lower()
    if p.announce is not None and W0 <= p.ready < W1 and p.park.start <= p.ready + 1e-9:
        events.append((p.ready - 1.0, 4 if p is (calls[0] if calls else None) else 2, "met",
                       f"The {name} lands with a tech already waiting at its spot"))
    if p.announce is None and W0 <= p.ready < W1 - 5:
        wait = p.park.start - p.ready
        if wait >= 2:
            free = cap_at(p.ready) - busy_techs(p.ready)
            events.append((p.ready, 5 if wait >= 5 else 3, "wait", f"A {name} lands unannounced. Every tech is busy, so it waits"
                           if free <= 0 else
                           f"A {name} lands unannounced. The free tech is kept for a jet about to land, so it waits"))
        else:
            events.append((p.ready, 2, "quick", f"A {name} lands without calling ahead; a free tech heads out"))
for p in shown:
    fuel = [j for j in p.jobs if j.kind == "fuel"]
    if p.remote and fuel and W0 <= fuel[0].start < W1 - 10:
        events.append((fuel[0].start, 3, "remote", "Fuel at the old T-hangars: a 10-minute drive each way"))
for p in sorted([p for p in shown if p.kind == "dep" and W0 <= p.dep < W1 - 2 and not p.late and p.ready_t > W0],
                key=lambda p: p.dep - p.ready_t)[:1]:
    what = " and ".join(sorted({"fueled" if j.kind == "fuel" else "towed" for j in p.jobs}))
    events.append((p.dep - 1.5, 3, "ontime", f"{what.capitalize()} by {hhmm(p.ready_t)}, it leaves on time at {hhmm(p.dep)}"))
# deadline first: a job starts while other jobs that could also have started wait
def could_start(o, t):
    """o was waiting at t and was not blocked by its truck (a truck of its fuel free just before t)."""
    if o.kind != "fuel":
        return True
    out = sum(1 for x in JOBS if x.kind == "fuel" and x.ftype == o.ftype and x.start < t < x.finish)
    return out < TRUCKS[o.ftype]


for j in JOB_SHOWN:
    if W0 <= j.start < W1 - 5 and j.announce is None:
        others = [o for o in JOB_SHOWN if o is not j and in_queue(o, j.start) and o.announce is None
                  and could_start(o, j.start) and o.prio_deadline > j.prio_deadline]
        if others:
            events.append((j.start, 5 if len(others) >= 2 else 4, "edf",
                           f"{len(others) + 1} jobs wait. The one due soonest ({hhmm(j.prio_deadline)}) goes first"))
# a fuel job held up by its truck while a tech is free
for j in JOB_SHOWN:
    if j.kind == "fuel" and W0 <= j.release < W1 - 5 and j.start - j.release > 1.5:
        t = j.release + 0.01
        other = [o for o in JOBS if o is not j and o.kind == "fuel" and o.ftype == j.ftype and o.start <= t < o.finish]
        if other and cap_at(t) - busy_techs(t) > 0:
            name = "Jet-A" if j.ftype == "JetA" else "100LL"
            events.append((t, 4, "truck", f"A tech is free, but the only {name} truck is out: this fuel job waits"))
for k in techs:
    if W0 < k.end < W1:
        newcomer = [m for m in techs if abs(m.start - k.end) < 1e-6]
        events.append((k.end, 3, "shift", f"{hhmm(k.end)}: the {hhmm(k.start)} tech goes home"
                                          + (f", the {hhmm(newcomer[0].start)} tech takes over" if newcomer else "")))
    elif W0 < k.start < W1:
        events.append((k.start, 3, "shift", f"{hhmm(k.start)}: the {hhmm(k.start)} tech clocks in"))

HOLD = 2.7 * RATE            # each caption stays this many simulated minutes
MAX_DELAY = 3.0              # a caption may come up to this long after its moment
LIMIT = {"call": 1, "met": 1, "wait": 2, "quick": 1, "remote": 1, "ontime": 1, "edf": 1, "truck": 1, "shift": 1}
slots, used = [], {}
for t, pr, cat, txt in sorted(events, key=lambda e: (-e[1], e[0])):
    if used.get(cat, 0) >= LIMIT[cat]:
        continue
    for start in [t + k * 0.5 for k in range(int(MAX_DELAY / 0.5) + 1)]:
        if start >= W0 + 0.3 * RATE and start + HOLD <= W1 + 1 and all(abs(start - s0) >= HOLD for s0, _ in slots):
            slots.append((start, txt))
            used[cat] = used.get(cat, 0) + 1
            break
captions = sorted(slots)
FIRST_CAPTION = "Aircraft land at random. Departures need fuel or a tow by a deadline"
captions.insert(0, (W0 - 1, FIRST_CAPTION))


def caption_at(t):
    cur = None
    for i, (ct, txt) in enumerate(captions):
        if ct <= t:
            cur = (i, ct, txt)
    return cur


# =====================================================================================
# 3. Drawing
# =====================================================================================
def poly(d, pts, fill, outline=None, width=0):
    d.polygon([(S(x), S(y)) for x, y in pts], fill=fill, outline=outline, width=int(S(width)) if width else 0)


def rect(d, x0, y0, x1, y1, fill, r=0, outline=None, width=0):
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(r), fill=fill, outline=outline,
                        width=int(S(width)) if width else 0)


def text(d, xy, s, f, fill, anchor="la"):
    d.text((S(xy[0]), S(xy[1])), s, font=F[f], fill=fill, anchor=anchor)


def text_w(s, f):
    return F[f].getlength(s) / SS


def wrap(s, f, width):
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial, f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


SHAPES = {
    # top-down silhouettes, nose up, units in px; (fuselage, wings, tailplane, extras)
    "piston": dict(fus=[(0, -46), (6, -38), (7, 30), (3, 44), (-3, 44), (-7, 30), (-6, -38)],
                   wing=[(-54, -16), (54, -16), (54, -2), (-54, -2)],
                   tail=[(-20, 34), (20, 34), (20, 44), (-20, 44)], extra=[[(-12, -48), (12, -48), (12, -45), (-12, -45)]]),
    "turbo": dict(fus=[(0, -50), (7, -40), (8, 34), (3, 48), (-3, 48), (-8, 34), (-7, -40)],
                  wing=[(-58, -12), (58, -12), (58, 3), (-58, 3)],
                  tail=[(-22, 38), (22, 38), (22, 48), (-22, 48)],
                  extra=[[(-30, -26), (-22, -26), (-22, 8), (-30, 8)], [(22, -26), (30, -26), (30, 8), (22, 8)]]),
    "jet": dict(fus=[(0, -54), (8, -42), (9, 36), (4, 52), (-4, 52), (-9, 36), (-8, -42)],
                wing=[(-8, -12), (-54, 18), (-54, 26), (-8, 8), (8, 8), (54, 26), (54, 18), (8, -12)],
                tail=[(-4, 36), (-24, 50), (-24, 55), (24, 55), (24, 50), (4, 36)],
                extra=[[(-17, 18), (-10, 18), (-10, 34), (-17, 34)], [(10, 18), (17, 18), (17, 34), (10, 34)]]),
}


def draw_plane(d, pos, hdg, cls, op, bg, k=1.0):
    kind = "piston" if cls == 0 else ("turbo" if cls == 1 else "jet")
    scale = {0: 0.95, 1: 1.0, 2: 1.0, 3: 1.18}[cls] * k
    body = PISTON_GOLD if cls == 0 else JET_BLUE
    edge = (120, 84, 0) if cls == 0 else (0, 20, 70)
    body, edge = mix(bg, body, op), mix(bg, edge, op)
    c, s = math.cos(math.radians(hdg)), math.sin(math.radians(hdg))

    def tf(pts):
        return [(pos[0] + (x * c - y * s) * scale, pos[1] + (x * s + y * c) * scale) for x, y in pts]
    sh = SHAPES[kind]
    for part in [sh["wing"], sh["tail"]] + sh["extra"]:
        poly(d, tf(part), body, edge, 1.2)
    poly(d, tf(sh["fus"]), body, edge, 1.2)


def draw_truck(d, pos, ftype, vertical=True):
    x, y = pos
    body = BLUE if ftype == "JetA" else GOLD
    ink = WHITE if ftype == "JetA" else BLUE
    if vertical:
        rect(d, x - 16, y - 24, x + 16, y + 24, body, r=5, outline=(20, 24, 32), width=1.2)
        rect(d, x - 13, y + 12, x + 13, y + 21, ink, r=2)
    else:
        rect(d, x - 34, y - 16, x + 34, y + 16, body, r=5, outline=(20, 24, 32), width=1.2)
        rect(d, x + 20, y - 13, x + 30, y + 13, ink, r=2)


def draw_tech(d, pos, label, op=1.0, bg=RAMP):
    x, y = pos
    fill = mix(bg, BLUE, op)
    d.ellipse([S(x - 17), S(y - 17), S(x + 17), S(y + 17)], fill=fill, outline=mix(bg, WHITE, op), width=int(S(2.5)))
    text(d, (x, y + 1), label, "b16", mix(fill, WHITE, op), anchor="mm")


def arc(d, center, r, frac, color, width):
    x, y = center
    box = [S(x - r), S(y - r), S(x + r), S(y + r)]
    d.arc(box, 0, 360, fill=(208, 214, 224), width=int(S(width)))
    if frac > 0:
        d.arc(box, -90, -90 + 360 * min(1.0, frac), fill=color, width=int(S(width)))


def pill(d, cx, y, s, fill, ink, f="b18"):
    w = text_w(s, f) + 18
    rect(d, cx - w / 2, y, cx + w / 2, y + 26, fill, r=13)
    text(d, (cx, y + 13), s, f, ink, anchor="mm")


def background():
    im = Image.new("RGB", (S(W), S(H)), WHITE)
    d = ImageDraw.Draw(im)
    rect(d, 0, 0, 1100, H, GRASS)
    # runway
    rect(d, 0, RWY_Y - 38, 1100, RWY_Y + 38, RUNWAY)
    for x in range(20, 1100, 70):
        rect(d, x, RWY_Y - 3, x + 38, RWY_Y + 3, (235, 235, 235))
    text(d, (20, RWY_Y - 32), "Runway", "b20", (235, 235, 235))
    # taxiway and lanes
    rect(d, TAXI_X - 26, RWY_Y + 30, TAXI_X + 26, LANE_B + 26, RAMP)
    rect(d, 30, 186, 845, 724, RAMP, r=14)
    rect(d, TAXI_X, 186, 1090, 724, RAMP, r=14)
    rect(d, 430, 716, 872, 742, RAMP)
    for x, y, row in RAMP_SPOTS:
        d.line([S(x - 75), S(y - 95), S(x - 75), S(y + 95)], fill=MARK, width=int(S(2)))
        d.line([S(x + 75), S(y - 95), S(x + 75), S(y + 95)], fill=MARK, width=int(S(2)))
        yy = y + 70 if row == "A" else y - 70
        d.line([S(x - 22), S(yy), S(x + 22), S(yy)], fill=MARK, width=int(S(3)))
    for x, y, _ in T_SPOTS:
        rect(d, 1005, y - 58, 1088, y + 58, (196, 188, 170), r=4, outline=(150, 140, 120), width=1.5)
        d.line([S(x - 70), S(y - 66), S(1000), S(y - 66)], fill=MARK, width=int(S(2)))
        d.line([S(x - 70), S(y + 66), S(1000), S(y + 66)], fill=MARK, width=int(S(2)))
    text(d, (TAXI_X + 44, 196), "Old T-hangars", "b20", INK)
    text(d, (TAXI_X + 44, 220), "10 min drive from the FBO", "r18", MUTED)
    text(d, (44, 196), "Ramp", "b20", INK)
    # FBO and fuel trucks
    rect(d, 30, 752, 430, 975, (226, 232, 243), r=10, outline=BLUE, width=3)
    text(d, (50, 764), "FBO", "fbo", BLUE)
    text(d, (50, 812), "Techs waiting for work", "r18", MUTED)
    rect(d, 470, 790, 790, 975, (226, 229, 233), r=10)
    text(d, (488, 800), "Fuel trucks", "r18", MUTED)
    text(d, (TRUCK_HOME["JetA"][0], 925), "Jet-A", "b18", INK, anchor="mm")
    text(d, (TRUCK_HOME["100LL"][0], 925), "100LL", "b18", INK, anchor="mm")
    # legend
    lx, ly = 830, 770
    draw_plane(d, (lx + 22, ly + 22), 0, 0, 1.0, GRASS, 0.42)
    text(d, (lx + 56, ly + 22), "Piston", "r20", INK, anchor="lm")
    draw_plane(d, (lx + 22, ly + 76), 0, 2, 1.0, GRASS, 0.42)
    text(d, (lx + 56, ly + 76), "Jet or turboprop", "r20", INK, anchor="lm")
    draw_tech(d, (lx + 22, ly + 130), "13", 1.0, GRASS)
    text(d, (lx + 56, ly + 130), "Tech (shift start)", "r20", INK, anchor="lm")
    arc(d, (lx + 22, ly + 184), 13, 0.65, GOLD, 4)
    text(d, (lx + 56, ly + 184), "Job in progress", "r20", INK, anchor="lm")
    # right panel
    rect(d, 1100, 0, W, H, WHITE)
    d.line([S(1100), 0, S(1100), S(H)], fill=(205, 212, 224), width=int(S(2)))
    return im


BG = background()

JOB_WORD = {"park": "Park", "fuel": "Fuel", "tow": "Tow"}


def plane_name(p):
    return f"{CLASS[p.cls].lower()}"


def draw_frame(t, tau):
    im = BG.copy()
    d = ImageDraw.Draw(im)
    # spots held for announced aircraft
    for p in shown:
        if p.kind == "arr" and p.announce is not None and p.announce <= t < p.t_in:
            x, y, row = p.spot
            for k in range(-90, 90, 16):
                d.line([S(x - 71), S(y + k), S(x - 71), S(y + k + 8)], fill=GOLD, width=int(S(3)))
                d.line([S(x + 71), S(y + k), S(x + 71), S(y + k + 8)], fill=GOLD, width=int(S(3)))
            text(d, (x, y - 12), "Held", "b20", BLUE, anchor="mm")
            text(d, (x, y + 14), f"lands {hhmm(p.ready)}", "r18", INK, anchor="mm")
    # planes
    for p in shown:
        pose = plane_pose(p, t)
        if pose is None:
            continue
        pos, hdg, op = pose
        draw_plane(d, pos, hdg, p.cls, op, RAMP)
        parked = (p.kind == "arr" and t >= p.ready) or (p.kind == "dep" and t <= p.dep)
        if not parked or op < 0.5:
            continue
        x, y, row = p.spot
        top = y - 92
        active = [j for j in p.jobs if j.start <= t < j.finish]
        waiting = [j for j in p.jobs if in_queue(j, t)]
        if active:
            j = active[0]
            s0 = max(j.start, j.ready or j.start) + remote_leg(j)
            span = max(1e-6, j.finish - remote_leg(j) - s0)
            frac = (t - s0) / span if t >= s0 else 0.0
            arc(d, (x, y), 64, frac, GOLD, 6)
            if not (j.kind == "park" and t < (j.ready or 0)):
                word = {"park": "Parking", "fuel": "Fueling", "tow": "Towing"}[j.kind]
                if remote_leg(j) and (t < j.start + remote_leg(j) or t > j.finish - remote_leg(j)):
                    word = "Truck driving"
                pill(d, x, top, word, BLUE, WHITE)
        elif p.kind == "arr" and waiting and waiting[0].kind == "park":
            w = t - p.ready
            pulse = 0.5 + 0.5 * math.sin(tau * 7)
            d.ellipse([S(x - 64 - 4 * pulse), S(y - 64 - 4 * pulse), S(x + 64 + 4 * pulse), S(y + 64 + 4 * pulse)],
                      outline=GOLD, width=int(S(5)))
            pill(d, x, top, f"Waiting {w:.0f} min", GOLD, BLUE)
        elif waiting:
            j = waiting[0]
            pill(d, x, top, f"{JOB_WORD[j.kind]} requested", (214, 220, 232), INK)
        if p.kind == "dep":
            pending = any(j.finish > t for j in p.jobs)
            requested = p.request <= t
            if pending and t > p.dep:
                s, fill, ink = "Late", RED, WHITE
            elif pending or not requested:
                s, fill, ink = f"Leaves {hhmm(p.dep)}", WHITE, INK
            else:
                s, fill, ink = f"Ready · {hhmm(p.dep)}", GREEN, WHITE
            pill(d, x, y + 68, s, fill, ink, "b16")
    # trucks
    for f, home in TRUCK_HOME.items():
        pos = worker_pos(home, truck_jobs[f], t, 1)
        draw_truck(d, pos, f, vertical=pos != home)
    # techs
    for k in techs:
        pos = worker_pos(k.home, k.jobs, t, 0)
        at_home = math.dist(pos, k.home) < 1
        if at_home and not k.on(t):
            continue
        op = 1.0
        if at_home and k.start <= t < k.start + 3:
            op = (t - k.start) / 3
        draw_tech(d, pos, f"{int(k.start // 60):02d}", op, (226, 232, 243) if at_home else RAMP)
    draw_panel(d, t, tau)
    return im


def draw_panel(d, t, tau):
    x0 = 1130
    text(d, (x0, 28), hhmm(t), "clock", BLUE)
    on = sum(1 for k in techs if k.on(t))
    text(d, (x0 + 4, 122), f"Simulated weekday  ·  {on} techs on duty, {busy_techs(t)} busy", "r20", MUTED)
    # caption
    cap = caption_at(t)
    rect(d, x0 - 6, 162, W - 24, 296, TINT, r=10)
    if cap:
        i, ct, s = cap
        a = min(1.0, (t - ct) / (0.25 * RATE)) if i > 0 else 1.0
        lines = wrap(s, "cap", W - 24 - x0 - 26)
        for n, line in enumerate(lines[:3]):
            text(d, (x0 + 14, 178 + n * 36), line, "cap", mix(TINT, INK, a))
    # dispatcher's list
    text(d, (x0, 322), "Waiting jobs, in dispatch order", "b22", BLUE)
    text(d, (x0, 350), "Earliest deadline first: a free tech takes the top one", "r18", MUTED)
    q = [j for j in JOB_SHOWN if in_queue(j, t)]
    q.sort(key=lambda j: (j.announce is None, j.prio_deadline, j.release, j.id))
    y = 384
    if not q:
        text(d, (x0, y + 8), "Nothing waiting", "r20", MUTED)
    for n, j in enumerate(q[:6]):
        p = planes[j.ac]
        stuck = j.kind == "fuel" and any(o.kind == "fuel" and o.ftype == j.ftype and o.start <= t < o.finish for o in JOBS)
        rect(d, x0 - 6, y, W - 24, y + 44, (254, 241, 210) if n == 0 else (246, 248, 251), r=6)
        what = f"{JOB_WORD[j.kind]} · {plane_name(p)}"
        if p.kind == "arr" and j.kind == "park":
            what += ", called ahead" if j.announce is not None else ", just landed"
        else:
            what += " departure" if p.kind == "dep" else " arrival"
        text(d, (x0 + 6, y + 22), what, "b18" if n == 0 else "r18", INK, anchor="lm")
        right = f"no truck · due {hhmm(j.prio_deadline)}" if stuck else f"due {hhmm(j.prio_deadline)}"
        text(d, (W - 36, y + 22), right, "r18", RED if stuck else MUTED, anchor="rm")
        y += 50
    if len(q) > 6:
        text(d, (x0, y), f"+{len(q) - 6} more", "r18", MUTED)
    # tally
    yy = 700
    d.line([S(x0), S(yy), S(W - 24), S(yy)], fill=(214, 220, 232), width=int(S(2)))
    deps = [p for p in shown if p.kind == "dep" and W0 <= p.dep <= t]
    on_time = sum(1 for p in deps if not p.late)
    called = [p for p in shown if p.kind == "arr" and p.announce is not None and W0 <= p.ready <= t]
    met = sum(1 for p in called if p.park.start <= p.ready + 1e-9)
    unann = [p for p in shown if p.kind == "arr" and p.announce is None and W0 <= p.ready <= t]
    longest = max([min(p.park.start, t) - p.ready for p in unann], default=0.0)
    rows = [("Departures on time", f"{on_time} of {len(deps)}"),
            ("Called-ahead aircraft met at the spot", f"{met} of {len(called)}"),
            ("Longest wait, no call ahead", f"{longest:.0f} min")]
    for n, (lab, val) in enumerate(rows):
        y = yy + 22 + n * 88
        text(d, (x0, y), val, "big", BLUE)
        text(d, (x0, y + 52), lab, "r20", MUTED)


def overlay_card(im, alpha, lines):
    card = Image.new("RGB", im.size, BLUE)
    d = ImageDraw.Draw(card)
    for (xy, s, f, fill) in lines:
        text(d, xy, s, f, fill)
    return Image.blend(im, card, alpha)


def summary():
    deps = [p for p in shown if p.kind == "dep" and W0 <= p.dep < W1]
    arrs = [p for p in shown if p.kind == "arr" and W0 <= p.ready < W1]
    jobs = [j for j in JOBS if W0 <= j.start < W1]
    called = [p for p in arrs if p.announce is not None]
    unann = [p for p in arrs if p.announce is None]
    return dict(n_arr=len(arrs), n_dep=len(deps), n_jobs=len(jobs),
                on_time=sum(1 for p in deps if not p.late), called=len(called),
                met=sum(1 for p in called if p.park.start <= p.ready + 1e-9),
                longest=max([p.park.start - p.ready for p in unann], default=0.0))


SUM = summary()


def frame_at(tau):
    if tau < PLAY0:
        im = draw_frame(W0, tau)
        a = 1.0 if tau < PLAY0 - 0.45 else (PLAY0 - tau) / 0.45
        return overlay_card(im, a, [
            ((90, 330), "One simulated afternoon at the ramp", "title", WHITE),
            ((90, 420), f"{hhmm(W0)} to {hhmm(W1)}, a weekday the search never saw", "sub", GOLD),
            ((90, 480), "Recommended schedule: 4 techs on duty, one Jet-A and one 100LL truck", "r26", (201, 211, 234)),
            ((90, 520), f"Every start and finish comes from the simulator. Two hours in {PLAY1 - PLAY0:.0f} seconds.",
             "r26", (201, 211, 234))])
    if tau <= PLAY1:
        return draw_frame(W0 + (tau - PLAY0) * RATE, tau)
    im = draw_frame(W1, tau)
    a = min(0.97, (tau - PLAY1) / 0.5 * 0.97)
    s = SUM
    return overlay_card(im, a, [
        ((90, 250), f"In these two hours", "title", WHITE),
        ((90, 345), f"{s['n_arr']} arrivals, {s['n_dep']} departures, {s['n_jobs']} jobs for the techs", "sub", GOLD),
        ((90, 440), f"{s['on_time']} of {s['n_dep']}", "title", WHITE),
        ((90, 510), "departures on time", "r26", (201, 211, 234)),
        ((560, 440), f"{s['met']} of {s['called']}", "title", WHITE),
        ((560, 510), "called-ahead aircraft met at the spot", "r26", (201, 211, 234)),
        ((1100, 440), f"{s['longest']:.0f} min", "title", WHITE),
        ((1100, 510), "longest wait, no call ahead", "r26", (201, 211, 234)),
        ((90, 640), "The same model runs 200 days for every schedule we compare.", "r26", (201, 211, 234))])


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return os.environ.get("FFMPEG") or shutil.which("ffmpeg") or sys.exit("needs ffmpeg (see docstring)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="comma-separated clip seconds to save as PNG previews instead of the video")
    ap.add_argument("--outdir", default=str(OUT.parent))
    a = ap.parse_args()
    print(f"rep {REP}, {hhmm(W0)}-{hhmm(W1)}: {len(shown)} aircraft on screen; {RATE:.2f} sim min per second")
    print("captions:")
    for ct, s in captions:
        print(f"  {hhmm(ct)}  ({PLAY0 + (ct - W0) / RATE:5.1f} s)  {s}")
    print("summary:", SUM)
    if a.frames:
        for sec in [float(x) for x in a.frames.split(",")]:
            fn = Path(a.outdir) / f"sim_preview_{sec:05.1f}.png"
            frame_at(sec).resize((W, H), Image.LANCZOS).save(fn)
            print("wrote", fn)
        return
    p = subprocess.Popen([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-profile:v", "high",
                          "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(OUT)],
                         stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(frame_at(i / FPS).resize((W, H), Image.LANCZOS).tobytes())
        if i % 150 == 0:
            print(f"  frame {i}/{n}")
    p.stdin.close()
    p.wait()
    print("wrote", OUT, "exit", p.returncode)


if __name__ == "__main__":
    main()
