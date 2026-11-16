# DECISIONS.md — running log

Format: ID, decision, alternatives, why. Add to this as we go; it feeds the report and presentation.

**D-01 Data status.** No OpenSky credentials, no FBO data. All parameters are ASSUMPTION (config.yaml).
Real data drops in by replacing `demand.hourly_shape` / daily counts / class mix with DATA-tagged values. Plan: apply for OpenSky research access in parallel.

**D-02 Hand-written DES, event list.** Heap of (time, type, seq, job). Alternatives: SimPy (banned), next-free-time recursion (breaks with time-varying staffing and with truck blocking). Event list handles both.

**D-03 Job-level model.** Each task is one job with a pre-drawn duration. Park/tow need 1 tech; fuel needs 1 tech + 1 truck of its type for the whole job (setup + gallons/pump rate). Non-preemptive.

**D-04 Common random numbers.** All randomness is drawn in `demand.py` from 4 streams seeded by (master_seed, replication), before any staffing is known. Schedules compared on the same replication see identical aircraft, gallons, service and lead times. Streams are separate so changing e.g. gallons parameters does not shift arrival times.

**D-05 Staffing = hourly on-shift counts derived from shift starts (8 h, wraps midnight).** The schedule repeats daily; the warm-up uses the same profile. A tech whose shift ends finishes the current job (no preemption): if busy > on-shift count, no new job starts until enough finish.

**D-06 EDF with arrivals interleaved.** The spec says "EDF for departure jobs, arrivals interleaved FCFS". We implement this as one deadline order where an arrival gets the effective deadline = arrival time + `arrival_target_wait` (15 min, ASSUMPTION). Alternatives: arrivals strictly first (`arrivals_first`, implemented), pure FCFS (variant). **Open for team review**: 15 min is a tunable that affects the EDF-vs-FCFS result.

**D-07 Arrival fuel job.** Released when parking ends; its priority clock starts at arrival time (the aircraft has already waited). Alternative: restart the clock at release. Simpler to explain as one clock per aircraft.

**D-08 Departures independent of arrivals.** A second NHPP (thinning) with the arrival profile shifted 2 h earlier and ratio 1.0. Ignores based aircraft and stay duration. Extension if time: link departures to arrivals via a stay-time distribution.

**D-09 Departure lead time.** lead = 30 + truncated Exponential(mean 90, cap 480 total) by inversion (closed-form truncated inverse). Release = max(departure − lead, −warm-up): a request older than the warm-up window is treated as already pending at start (small, only for early-day departures).

**D-10 Late departure.** Any required job unfinished at the departure time. Jobs unfinished at day end keep running for `drain_hours`, so none are lost to truncation; if still unfinished, they count as late.

**D-11 Per-replication on-time rate** = on-time departures / departures that day, averaged across replications (each day equal weight). Alternative: pooled ratio.

**D-12 Gallons by acceptance–rejection.** Truncated Gamma(shape, scale) with a Uniform(lo, hi) proposal and bound M = density at the (clipped) mode. Chosen for clarity over efficiency (acceptance ~ 20–50%).

**D-13 M/M/k validation.** 30 independent replications × 20 000 jobs, first 2 000 deleted; 4 (λ, μ, k) settings; Bonferroni-adjusted CI level (1 − 0.05/8) because 8 CIs are checked at once. A first run with plain 95% CIs missed by 1.5 half-widths in one of 8 checks; 300 further replications on 3 other seeds showed no bias (0.645, 0.642, 0.641 vs 0.643), so it was multiple-comparison chance.

**D-14 The EDF interleaving parameter matters (finding, needs a team decision).** With arrival slack 15 min, EDF is *worse* than FCFS on on-time departures (98.0% vs 99.4%, paired difference −1.3 ± 0.5 points) and total cost (+$70 ± 32/day), though arrivals are parked faster (−0.8 ± 0.2 min). Reason: an arriving aircraft (deadline = arrival + 15 min) always outranks a departure job due in, say, 40 min, so at the midday peak departure jobs are bumped repeatedly; the 170 late jobs in 200 days had a median 47-min lead time and waited a median 46 min (results/exp1_late_jobs.csv). FCFS works on departure jobs the moment they are requested. Sweeping the slack (results/exp1_edf_slack_sweep.csv): at 60 min EDF beats FCFS on on-time (99.8%), arrival wait (3.5 vs 3.7 min) and cost ($2,367 vs $2,413). We kept 15 min as the provisional baseline because it was the value proposed to the team; changing it is one config line and a rerun.

**D-15 Truck cost added.** The spec makes truck count a decision but gives trucks no cost, so more trucks would always be free. Added `costs.truck_per_day` (ASSUMPTION: $150 Jet-A, $100 100LL per day).

**D-16 Minimum staffing.** At least 1 tech on shift every hour (`shifts.min_staff`), since arrivals occur at all hours. With the allowed start hours this forces one 22:00 shift and at least 3 techs in total.

**D-17 Shift optimisation is exact, not heuristic.** We first planned a local search because full enumeration up to 12 techs is ~10 million patterns. A cost lower bound makes that unnecessary: a schedule with n techs costs at least n × 8 h × wage + the cheapest truck fleet, so after enumerating n = 3, 4, 5 the bound for n = 6 ($2,410) already exceeds the best cost found ($2,346) and nothing larger can win. 630 patterns × 6 fleets were evaluated, each on the same 200 days. This is the exact optimum of the *sample-average* problem on those 200 days.

**D-18 Hold-out evaluation.** The winner of a search looks better on the days it was selected on than it really is. The top 10 schedules are therefore re-run on 200 fresh days (replications 100000+), and those are the numbers we report.

**D-19 Baseline schedule.** 06:00 ×2, 14:00 ×2, 22:00 ×1 with 2 Jet-A trucks and 1 100LL truck (ASSUMPTION: a plausible day/swing/night pattern, not observed).

**D-20 SIPP set-up.** Hourly job-release rates and mean job time are estimated from 2,000 generated days. Each hour is an M/M/k with target P(wait > 15 min) ≤ 5% (ASSUMPTION, `sipp` section). Departure jobs are counted when they are requested, not when they are due. SIPP ignores trucks, deadlines and the 8-hour shift constraint; the shift cover is the fewest shifts covering the hourly requirement (integer program).

**D-21 Experiment 2b (what-if).** In the real model the mean job takes 11.6 min, so shifting the rate by one service time changes nothing and SIPP = lagged SIPP. To show when the lag matters we multiply every job duration by 4 (mean 46 min) with ample trucks. This is an illustration, not a claim about the FBO.

**D-22 Doubly stochastic extension.** `demand.daily_cv` > 0 multiplies the day's rates by a Gamma factor with mean ≈ 1 (drawn by our acceptance–rejection generator). Off by default: without data there is nothing to test for overdispersion. The test itself (`src/data_checks.py`) is ready and recovers a planted cv of 0.3 from synthetic days.

**D-23 Sensitivity scenarios (ASSUMPTION, `scenarios` section).** Event day = demand ×1.6 with a jet-heavy mix; longer jet fueling = Jet-A pump rate halved and setup doubled; overdispersed = daily cv 0.3.

**D-24 Real arrival data via the regular OpenSky API (Trino access pending, ticket #837863).** `scripts/pull_opensky_api.py` pulls KOAK arrivals in 2-day windows (30 credits each, 4,000 credits/day); 1 May – 31 Oct 2026 gave 35,666 arrivals. Aircraft type comes from OpenSky's public aircraft database (Aug 2025 snapshot; 90% of arrivals matched). Raw data stays in `data/` (git-ignored, not redistributed); only derived profiles go in `results/`. Limits: ADS-B-equipped aircraft seen by OpenSky receivers only, so counts are a lower bound, mostly for pistons; arrival time is "last seen", typically a little before touchdown.

**D-25 Filtering the data (OPEN, needs team decisions).** Dropped: airline and cargo callsigns incl. FedEx/UPS feeders, airliner types, helicopters. Open questions: (a) JSX (1,317 arrivals, scheduled public charter on ERJs from North Field) is excluded as scheduled, self-handled traffic: correct? (b) 53% of piston arrivals also departed from KOAK (local training flights by based aircraft); two profiles are saved, with and without them. Which matches FBO customers? (c) The FBO share of what remains is still an ASSUMPTION; OpenSky cannot tell which FBO an aircraft used. `config.yaml` is NOT yet changed to the data values.

**D-26 Switched the arrival inputs to data (16 Nov 2026).** `config.yaml` now takes weekday/weekend field arrivals (58.8 / 56.2 per day), the hourly shape, the class mix (0.418 / 0.081 / 0.328 / 0.173) and `daily_cv` = 0.10 from the OpenSky profile (`results/data_profile.json`), tagged DATA. Team decisions behind the filter: (a) local and flight-school flights are KEPT, because in Luca's experience they are usually fueled by an FBO (mostly Signature); (b) JSX is excluded from the baseline, since we could not establish who fuels it (it has its own terminal at 9351 Earhart Rd), and is a sensitivity scenario in Experiment 4; (c) FBO share stays 0.5 (ASSUMPTION) until we get FBO data. The weekend uses the weekday hourly shape with the weekend volume. Departures are still generated from the shifted arrival profile, not from data.

**D-27 Effect of the data on earlier entries.** The numbers quoted in D-14 and D-17 were computed with the assumed inputs (40 arrivals/day, flat overnight traffic) and are superseded. With data inputs: EDF (15-min slack) vs FCFS on the baseline is 99.0% vs 99.8% on time (paired −0.75 ± 0.35 points, +$38 ± 20/day); the enumeration stops after n = 4 (bound for n = 5 is $2,050 vs best $2,031; 390 combinations); the optimum is 06:00, 10:00, 14:00, 22:00 with one truck of each type. Current numbers are always the ones in `results/` and the report.

**D-28 Daily overdispersion is on by default.** Weekday daily totals have variance/mean 1.59 (p < 0.001); hourly ratios are near 1. So we model a random daily multiplier (cv 0.10) and keep Poisson arrivals within the day. Alternative: ignore it (understates day-to-day variation in workload).

**D-29 Robust schedule check (Experiment 4b).** The re-optimised schedules in Experiment 4 repeatedly came out as five technicians with staggered starts, so we evaluate one such schedule (06, 08, 12, 14, 22; one truck of each type) as a fixed candidate in every scenario. It was chosen after looking at the Experiment 4 search results, so it is a follow-up check, not an independent prediction; it is evaluated on the hold-out days. Alternative for the final report: a formal robust search (minimise the worst case, or the average, over scenarios).

**D-30 Departures from data (Trino access granted 16 Nov 2026).** `scripts/pull_opensky.py departures` pulls KOAK departures from the Trino table `flights_data4` (one month per query, filtered on the `day` partition, no track column): 35,299 departures 1 May – 31 Oct 2026, 10,523 after the same GA filter as arrivals. The departure stream now has its own DATA inputs: 58.5 per weekday and 52.9 per weekend day on the field, and its own hourly shape. This replaces the two assumptions `dep_ratio` = 1.0 and `dep_shift_hours` = 2. The data supports the first (58.5 departures vs 58.8 arrivals per weekday) and not the second: the mean departure hour is about 1 hour before the mean arrival hour (13.2 vs 14.2), not 2. Still assumed: which departures need fuel or a tow, and the request lead time. Departure time is "first seen" by a receiver, usually shortly after take-off. Conditions of access: cite Schäfer et al. (2014), send OpenSky a copy or link if we publish publicly, and feed data to OpenSky in return for continued access (team to arrange).
