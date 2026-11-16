# FBO ramp operations simulation (INDENG 174 course project)

Luca Caviness and Patrick Yeh. Discrete-event simulation of line service (parking, fueling, towing)
at a fixed-base operator on Oakland North Field, used to choose tech shift patterns and fuel-truck
counts. **All parameters are currently ASSUMPTIONS** (see `config.yaml`); results are provisional
until real data replaces them.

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
| `.venv/bin/python -m scripts.exp3_shift_opt` | Minimum-cost shift pattern and truck fleet | ~1.5 min |
| `.venv/bin/python -m scripts.exp4_sensitivity` | Demand ±20%, event day, longer jet fueling, overdispersion, weekend | see results/exp4_log.txt |

Run exp3 before exp4 (exp4 reads `results/exp3_best.json`). Every script writes CSVs and PNGs to
`results/`; every number in `report/draft_report.md` comes from those files.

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
report/draft_report.md draft report
DECISIONS.md           modeling decisions, alternatives, reasons
```

## Using real data later
1. `scripts/pull_opensky.py START STOP` writes `data/koak_arrivals.csv` (UNTESTED: written without
   credentials). Any CSV with columns `arrival_time_utc, callsign, typecode` works.
2. `.venv/bin/python -m scripts.build_profile data/koak_arrivals.csv` writes
   `results/data_profile.json` (hourly shape, daily counts, class mix, overdispersion test).
3. Copy the values into `config.yaml`, change their source tag to `DATA`, rerun the experiments.

Print the parameter table for the report:
`.venv/bin/python -c "from src.config import load_config; print(load_config().assumption_table())"`
