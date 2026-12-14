# Project rules for AI assistants (Claude Code, Cursor) and for us

INDENG 174 course project: simulation of FBO line service at Oakland North Field. Luca Caviness and
Patrick Yeh. We present and defend every design decision ourselves, so clarity and correctness
matter more than sophistication. Explain choices in plain language.

## Deadlines (11:00 PM PT)
- Draft report (Nov 30) and in-class presentation: done and submitted. The submitted draft is
  archived in `report/submitted/`; do not edit it.
- Final report (`report/final_report.md`), code with run instructions, 10-minute video:
  Wed Dec 16, 2026.

## Hard rules
1. **Course methods are hand-written.** Thinning for the NHPP, inversion and acceptance-rejection
   for variates, event-list DES. No SimPy, no library NHPP generator, no library distribution
   samplers (only `rng.random()` as the uniform source). SciPy is fine for tests, CIs and the
   shift-cover integer program.
2. **Every parameter lives in `config.yaml`** with a value, units and a source tag:
   DATA (with source), PUBLISHED (with citation) or ASSUMPTION. Never invent a value silently. A new
   or changed parameter goes in its own commit with an entry in `DECISIONS.md`.
3. **Domain facts not to override without asking us:** two work streams (random arrivals needing
   10-15 min parking; scheduled departures with deadlines); fueling needs one tech AND one truck of
   the right fuel type; headline metric is the share of departures with all jobs done by departure
   time, and 90% of arrivals must be met within 5 minutes (D-33); arrivals do not abandon; techs
   work fixed 8-hour shifts; jets call ahead, piston fuel may be a quick turn or deferred (D-31, D-32).
4. **Validation before experiments.** `python -m pytest -q` must pass before any experiment result
   is trusted or committed.
5. **Every number in the report is regenerable.** Change code or config -> rerun the affected
   experiment scripts -> rerun `python -m scripts.make_report_tables` -> update the report from
   `results/`. Do not hand-edit files in `results/`. Fixed seeds only (see README).
6. **Common random numbers** when comparing schedules; report chosen schedules on the hold-out
   replications (100000+), not the search replications.
7. **`[TEAM: ...]` sections in the report are ours.** Do not write a realism check, challenges,
   personal takeaways or the class-fit section for us, and do not fabricate them.
8. **Log decisions.** Any modeling choice with a real alternative gets a `DECISIONS.md` entry:
   decision, alternatives, why.
9. If something in the spec or the code is wrong or infeasible, say so; do not work around it quietly.

## Working together
- Work on a branch, open a pull request, the other person reads it before merging.
- To-do list: GitHub Issues on this repo.
- Run everything from the repo root with `.venv/bin/python -m ...` (see README).

## Current state
- Arrival and departure volume, hourly shapes, class mix and daily variation are DATA (OpenSky,
  May-Oct 2026; see DECISIONS D-24 to D-30). Everything else is still ASSUMPTION; results are provisional.
- Raw flight data lives in `data/` (git-ignored; do not commit or redistribute it). OpenSky API
  credentials stay outside the repo.
- Open decisions are listed in the GitHub issues and flagged in `DECISIONS.md` (D-06, D-14, D-15, D-25).
