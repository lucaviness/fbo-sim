# FBO ramp operations simulation (INDENG 174 course project)

Luca Caviness and Patrick Yeh. Discrete-event simulation of line service (parking, fueling, towing)
at a fixed-base operator on Oakland North Field, used to choose tech shift patterns and fuel-truck
counts. Arrival volume, hourly pattern, class mix and daily variation come from OpenSky data
(May-Oct 2026); **all other parameters are still ASSUMPTIONS** (see `config.yaml`), so results are
provisional.

## Setup
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
Developed on Python 3.14, macOS. Run everything from the repo root.

## Validation (run first)
```
.venv/bin/python -m pytest -q        # 22 tests, about 15 s
```

## Experiments
| Command | What it does | Runtime (10 cores) |
|---|---|---|
| `.venv/bin/python -m scripts.exp1_baseline` | Baseline schedule, all metrics with 95% CIs, dispatch rules, sample size, CRN demo | ~10 s |
| `.venv/bin/python -m scripts.exp2_sipp` | SIPP and lagged SIPP staffing vs. simulation | ~5 s |
| `.venv/bin/python -m scripts.exp3_shift_opt` | Minimum-cost shift pattern and truck fleet | ~15 s |
| `.venv/bin/python -m scripts.exp4_sensitivity` | Demand ±20%, event day, longer jet fueling, JSX, more variable days, weekend | ~25 min (the event day takes 18) |
| `.venv/bin/python -m scripts.exp4b_robust` | Three fixed schedules (baseline, exp3 optimum, staggered five) across all exp4 scenarios | ~5 s |

Run exp3 before exp4 (exp4 reads `results/exp3_best.json`). Every script writes CSVs and PNGs to
`results/`; every number in `report/final_report.md` comes from those files.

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
src/variates.py        inversion and acceptance-rejection generators (hand-written)
src/arrivals.py        NHPP by thinning (hand-written)
src/demand.py          one day's jobs from the generators (CRN streams)
src/simulator.py       event-list DES: techs, trucks, deadlines (hand-written, no SimPy)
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
report/final_report.md final report (report/submitted/ = draft as submitted Nov 30)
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
```
The profile values are copied into `config.yaml` by hand with a DATA source tag (DECISIONS D-26,
D-30). OpenSky data must be cited (see the report's references) and not redistributed.

Print the parameter table for the report:
`.venv/bin/python -c "from src.config import load_config; print(load_config().assumption_table())"`
