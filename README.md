# Staffing the Ramp

**A simulation of FBO line service at Oakland Airport.** INDENG 174 (Simulation for Enterprise-Scale
Systems) course project, Fall 2026. Luca Caviness and Patrick Yeh.

A fixed-base operator's line technicians park arriving aircraft and fuel and tow departing ones. This
project builds a discrete-event simulation of one FBO at Oakland Airport (OAK), driven by six months
of OpenSky flight data, and uses it to choose technician shift start times and the number of fuel
trucks. The recommended schedule (six technicians starting at 06:00, 07:00, 10:00, 13:00, 14:00 and
22:00, with one Jet-A and one 100LL truck) gets 98.9% of departures out on time and meets arriving
aircraft within the service standards for about $60 a day more than a plausible current schedule.

## Deliverables

| What | Where |
|---|---|
| Final report | [`report/Staffing_the_Ramp_final.pdf`](report/Staffing_the_Ramp_final.pdf) (source: `report/final_report.md`) |
| Video (10 min) | [youtube.com/watch?v=CR-6c4WBTeE](https://www.youtube.com/watch?v=CR-6c4WBTeE) |
| Video slides and script | `slides/Staffing_the_Ramp_video.pptx`, `report/video_script.md` |
| Code | `src/` (model), `scripts/` (experiments, figures), `tests/` (validation); how to run it is below |
| Modeling decisions | `DECISIONS.md` (every choice with a real alternative, and why) |

Traffic volume, hourly pattern, class mix and daily variation come from OpenSky data (May-Oct 2026);
fuel margins are published figures; every other parameter is a labeled assumption in `config.yaml`.
The simulation, random-variate generators and arrival process are implemented from scratch (no
simulation library); see the report's AI-use disclosure for how the project was built.

## Setup
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
Developed on Python 3.14, macOS. Run everything from the repo root.

## Validation (run first)
```
.venv/bin/python -m pytest -q        # 35 tests, about 25 s
```

## Experiments
Everything at once, in dependency order (tests, experiments, figures, tables, report PDF):
```
sh run_all.sh        # about 1 h on 10 cores
```

| Command | What it does | Runtime (10 cores) |
|---|---|---|
| `.venv/bin/python -m scripts.exp1_baseline` | Baseline schedule, all metrics with 95% CIs, dispatch rules, EDF allowance sweep, sample size, CRN demo | ~10 s |
| `.venv/bin/python -m scripts.exp2_sipp` | SIPP and lagged SIPP staffing vs. simulation; 4x-longer-jobs what-if | ~5 s |
| `.venv/bin/python -m scripts.exp3_shift_opt` | Exact minimum-cost shift pattern and truck fleet, top 10 on hold-out days | ~2.5 min |
| `.venv/bin/python -m scripts.exp5_dispatch` | Shift search repeated for each dispatch rule (EDF 15/30/60 min, FCFS) | ~10 min |
| `.venv/bin/python -m scripts.exp6_service_price` | Every schedule up to 7 techs, re-scored under other service standards and late penalties | ~8 min |
| `.venv/bin/python -m scripts.exp7_robust` | Cheapest schedule meeting all standards in every scenario but the event day (needs exp3, exp6) | ~6 min |
| `.venv/bin/python -m scripts.exp8_feeders` | FedEx feeder Caravans added back (they park at Signature): fixed schedules and cheapest schedule meeting all standards (needs exp3, exp6, exp7) | ~5 min |
| `.venv/bin/python -m scripts.exp4_sensitivity` | Demand ±20%, event day, longer jet fueling, JSX, more variable days, weekend; re-optimized per scenario except the event day (needs exp3) | ~25 min |
| `.venv/bin/python -m scripts.fig_schedules` / `fig_service_price` / `fig_cost_vs_ontime` / `fig_hourly` / `fig_diagrams` | Report figures | seconds to ~1 min |
| `.venv/bin/python -m scripts.anim_same_day` | Video clip: one busy afternoon, baseline vs recommended (needs `ffmpeg`, e.g. `brew install ffmpeg`) | about 3 min |
| `.venv/bin/python report/video/make_sim_clip.py` | Slide-7 video clip: one afternoon on the ramp, replayed job by job (needs `ffmpeg`) | about 1 min |
| `.venv/bin/python -m scripts.make_report_tables` | `results/report_tables.md` and `results/report_appendix.md` | seconds |
| `sh report/build.sh` | Report PDF via pandoc + XeLaTeX (needs pandoc, a TeX distribution and the Libertinus fonts) | ~2 s |

Every script writes CSVs, PNGs (300 dpi) and vector PDFs to `results/`; every number in
`report/final_report.md` comes from those files.

## Seeds and reproducibility
- `run.master_seed` = 174 in `config.yaml`. Replication `r` uses `numpy.random.SeedSequence([174, r])`,
  split into separate streams (arrival times, departure times, arrival attributes, departure
  attributes, daily multiplier).
- Replications 0–199: search / main runs. 100000–100199: hold-out evaluation of chosen schedules.
  1000000+: workload estimation for SIPP. The M/M/k tests use their own seeds.
- All demand is generated before the staffing is known, so different schedules see identical demand
  (common random numbers). Re-running any command reproduces its CSVs exactly.

## Layout
```
config.yaml            every parameter: value, units, source tag (DATA / PUBLISHED / ASSUMPTION)
src/variates.py        inversion and acceptance-rejection generators
src/arrivals.py        NHPP by thinning
src/demand.py          one day's jobs from the generators (CRN streams)
src/simulator.py       event-list DES: techs, trucks, deadlines (no SimPy)
src/dispatch.py        pluggable dispatch rules
src/metrics.py         per-replication and per-hour metrics, costs
src/analysis.py        confidence intervals, paired differences, sample size
src/sipp.py            Erlang C, SIPP, lagged SIPP, shift cover
src/search.py          exact shift enumeration with a cost bound
src/data_checks.py     overdispersion test
src/flight_data.py     arrivals table -> lambda(t), class mix (for real data)
tests/                 validation suite
scripts/               one script per experiment + data scripts
results/               generated CSVs and figures
report/                final report source, PDF and build (report/submitted/ = draft as submitted Nov 30)
report/video/          slide-deck build, photos and the slide-7 simulation clip (make_sim_clip.py)
slides/                video slide deck (PowerPoint)
DECISIONS.md           modeling decisions, alternatives, reasons
```

## Rebuilding the data inputs from OpenSky
Raw data is not in the repo (`data/` is git-ignored). Arrivals come from the REST API (needs an API
client credential file, default `~/Downloads/credentials.json` or `$OPENSKY_CREDENTIALS`; six months
costs about 2,800 of the 4,000 daily credits). Departures come from the Trino database (needs Trino
access and `username = ...` in pyopensky's settings file; a browser window opens for login).
```
.venv/bin/python -m scripts.pull_opensky_api 2026-05-01 2026-10-31          # arrivals, ~5 min
.venv/bin/python -m scripts.pull_opensky departures 2026-05-01 2026-10-31   # departures, ~1 min
curl -L -o data/aircraft_db/aircraft-database-complete-2025-08.csv \
  https://s3.opensky-network.org/data-samples/metadata/aircraft-database-complete-2025-08.csv
.venv/bin/python -m scripts.join_aircraft_types arrivals
.venv/bin/python -m scripts.join_aircraft_types departures
.venv/bin/python -m scripts.build_profile data/koak_arrivals.csv     # results/data_profile*.json
.venv/bin/python -m scripts.build_profile data/koak_departures.csv   # results/departure_profile*.json
.venv/bin/python -m scripts.feeder_profile                           # results/feeder_profile.json (FedEx feeders, D-39)
```
The profile values are copied into `config.yaml` by hand with a DATA source tag (DECISIONS D-26,
D-30). OpenSky data must be cited (see the report's references) and not redistributed.

Print the parameter table for the report:
`.venv/bin/python -c "from src.config import load_config; print(load_config().assumption_table())"`
