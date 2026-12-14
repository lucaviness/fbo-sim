<!-- Editing notes (delete before submitting):
  - Layout: title page and executive summary are fenced divs (::: {.titlepage}, ::: {.summary});
    key findings use ::: {.finding}; TEAM markers are highlighted yellow in the PDF.
  - Every number comes from results/. If code or config changes, rerun the experiments and
    `python -m scripts.make_report_tables`, then update the text here.
  - Build the PDF: sh report/build.sh  ->  report/Staffing_the_Ramp_final.pdf
-->

::: {.titlepage}
[INDENG 174 · Simulation for Enterprise-Scale Systems · Final report]{.kicker}

# Staffing the Ramp

[A simulation of FBO line service at Oakland North Field]{.subtitle}

::: {.answer}
[RESULT PENDING: one-sentence answer, filled in from the final experiments.]
:::

![](../results/fig_schedules.png)

[Luca Caviness and Patrick Yeh · December 2026]{.authors}
:::

::: {.summary}
## Executive summary

[RESULT PENDING: drafted from the final experiments; Luca and Patrick to edit.]
:::

## 1. Problem and motivation

A fixed-base operator (FBO) parks, fuels and tows business and general-aviation aircraft. On Oakland
Airport's North Field (KOAK), two FBOs share the traffic. Line technicians handle two kinds of work.
Aircraft arrive at random and must be marshaled and parked, while scheduled departures request
fueling and hangar pull-outs in advance and need them finished before a known departure time. A
fueling job needs a technician and a fuel truck of the right type at the same moment.

The decision is how many technicians to put on each 8-hour shift, and how many Jet-A and 100LL trucks
(the two fuel types) to run, so as to minimise labor and truck cost plus the cost of service
failures. Our headline service measure is the share of departures whose jobs are finished by the
scheduled departure time. The secondary measure is how long an arriving aircraft waits to be parked.

Queueing formulas handle some of these features, but not all of them together: a time-varying arrival
rate, jobs with deadlines, two resources held at once, and staffing that can only change in 8-hour
blocks. That combination is why we simulate. Section 6.3 shows what is at stake: with the same four
technicians, on-time performance ranges from 65% to 97% depending only on when their shifts start.

We chose this problem because Luca flies. Over the past five years he has kept building his skills
as a pilot, and he recently earned his instrument rating. He usually flies small four-seat planes out
of North Field, the general-aviation side of Oakland Airport (KOAK), and he deals with the FBOs on
every flight. Depending on which plane he is flying, he calls either Kaiser Air or Signature for
fuel. The flight clubs he rents from pay for it (like most renters, he pays a "wet" rate that
includes fuel), but he chooses how much to take. At other airports, fuel is either self-serve or,
as here, delivered by an FBO's fuel truck.

When fuel comes by truck, waiting time matters. KOAK has no self-serve fuel, and some clubs park
their planes far from the FBOs, so a truck has to cross a runway to reach them. Just last week Luca
waited 30 minutes for a truck to drive over, at around 18:00, when the FBO had fewer technicians on
duty. (Our model studies the staffing side of that wait. It does not yet include the time a truck
spends driving across the field; we list that as further work in Section 8.) That is the kind of
problem simulation and optimization can help with. The people who would use our answer are FBO line
managers, who decide when technicians work and how many fuel trucks to run. Pilots like Luca would feel the result as less time waiting on the ramp.

## 2. Data

**Source.** We use the OpenSky Network (Schäfer et al., 2014) for 1 May to 31 October 2026. That
covers all 35,666 arrivals at KOAK, taken from the REST API ("arrivals by airport"), and all 35,299
departures, taken from the Trino historical database (table `flights_data4`). Aircraft type comes
from OpenSky's public aircraft database (August 2025 snapshot), matched on each aircraft's ICAO
address, and 90% of arrivals have a type code. Timestamps are converted from UTC to Pacific time. An
arrival is timed at the moment a receiver last saw the aircraft, a departure at the moment one first
saw it.

**Filter.** Airline and cargo traffic uses South Field, so we drop it by callsign prefix (Southwest,
FedEx, UPS and their feeder operators, for example) and by airliner type. Helicopters and JSX's
scheduled charter flights are dropped as well, for reasons given below. That leaves 10,738 general
and business aviation arrivals and 10,523 departures. Types are mapped to our four classes, and where
the type code is unknown the engine type in the database decides. About 10% of kept arrivals end up
with no class and are left out of the class mix.

**What the data says.**

| Quantity                                                   | Value used in the model                                                                                       |
| :--------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------ |
| GA/business arrivals on the field, weekday                 | 58.8 per day                                                                                                  |
| GA/business arrivals on the field, weekend                 | 56.2 per day                                                                                                  |
| GA/business departures on the field, weekday / weekend     | 58.5 / 52.9 per day                                                                                           |
| Class mix (piston / turboprop / light-mid jet / large jet) | 0.42 / 0.08 / 0.33 / 0.17                                                                                     |
| Arrival hourly pattern                                     | Almost nothing from midnight to 06:00 (about 2% of arrivals); peak 11:00–18:00 (about 8% per hour)            |
| Departure hourly pattern                                   | Same shape about one hour earlier (mean departure hour 13.2 against mean arrival hour 14.2); peak 09:00–18:00 |

**Overdispersion check.** For a Poisson process the variance of a count equals its mean. Weekday daily
totals have a variance-to-mean ratio of 1.59 (index-of-dispersion test, p < 0.001), so days differ
more than a Poisson process with a fixed profile would allow. Hour by hour, though, the ratio stays
close to 1 (0.81 to 1.27 between 06:00 and 22:00). We therefore use a doubly stochastic extension in
which each day's rate is multiplied by a random factor with mean 1 and coefficient of variation 0.10,
the value implied by Var = m + cv²m². Within a day, arrivals remain Poisson.

**Limits of the data.** OpenSky only sees aircraft with ADS-B that its receivers picked up, so our
counts are a lower bound, most of all for piston aircraft. It also cannot tell which FBO served an
aircraft, which is why the 50% market share stays an assumption. Some 53% of piston arrivals also
took off from KOAK (local and training flights). We keep them because, in our experience, these
aircraft are usually fueled by an FBO. JSX (1,317 arrivals, about 7 per day) flies scheduled service
from its own terminal on North Field. We could not establish who fuels it, so it is excluded from the
baseline and added back as a sensitivity scenario. Finally, the data tells us when aircraft depart
but not which departures needed fuel or a tow, or how far ahead the request came. Those remain
assumptions (Section 3).

## 3. Model and assumptions

![How the simulation works. Arrivals and scheduled departures create jobs; the dispatcher assigns them to technicians and fuel trucks; every simulated day is scored on departures, arrival waits and cost.](../results/fig_model.png)

![Three kinds of work on the ramp. A departure's jobs can be done any time between the request and the departure; a jet that calls ahead is met at the spot; an unannounced piston may wait, and its fuel can be deferred if the pilot did not ask for a quick turn.](../results/fig_timelines.png)

**Time and replications.** Time is measured in minutes. One replication is one operating day,
00:00 to 24:00, preceded by a 4-hour warm-up that is simulated and then discarded so the day does not
start empty.

**Two work streams.** Arrivals follow a non-homogeneous Poisson process with the hourly rate from
Section 2. Scaled by the 50% share, that gives our FBO about 29 arrivals per weekday. Each one needs
parking, which occupies one technician for Uniform(10, 15) minutes, and then requests fuel with a
probability that depends on its class. Scheduled departures form a second, independent
non-homogeneous Poisson process built from the departure volume and hourly rate in Section 2, again
scaled by 50%. A departure needs fuel only (70%), a tow only (20%) or both (10%). Its jobs become
available one lead time before departure (30 minutes plus a truncated exponential with mean
90 minutes) and are due at the departure time.

**Aircraft classes.** Light piston aircraft burn 100LL; turboprops, light/mid jets and large-cabin
jets burn Jet-A. Class proportions come from the data. Gallons requested follow a truncated gamma
distribution for each class, and fueling time is setup plus gallons divided by pump rate.

**Resources.** The number of technicians on duty follows the shift pattern. Shifts last 8 hours and
start on the hour between 04:00 and 16:00, or at 22:00, with at least one technician on duty at all
times. A technician whose shift ends finishes the job in hand. Trucks are counted per fuel type and
held for the whole fueling job.

**Dispatch rule.** The baseline uses earliest deadline first (EDF). To let arrivals and departure
jobs sort in a single list, an arrival gets an effective deadline of its arrival time plus 15 minutes.
We also test pure first-come-first-served (FCFS) and an arrivals-always-first rule. Jobs are never
interrupted.

**Costs per day.** Labor costs $45 per technician-hour. A Jet-A truck costs $150 and a 100LL truck
$100. Each late departure costs $200, and each minute an arrival waits to be parked costs $1. The
target is at least 95% of departures on time.

**Simplifications.** Departures are independent of arrivals (no based aircraft, no stay duration).
Arrivals do not leave if they wait, trucks never need refilling, every job takes one technician, and
there is no travel time across the ramp.

The full parameter table is `config.yaml`, which lists units and a source tag (DATA or ASSUMPTION)
for every value; the command at the end of `README.md` prints it. Modeling decisions and the
alternatives we considered are logged in `DECISIONS.md`.

## 4. Methods

Everything below is written by hand in Python. No simulation or distribution-sampling library is
used, and NumPy supplies only Uniform(0,1) numbers.

**Thinning for arrivals (**`src/arrivals.py`**).** To generate a non-homogeneous Poisson process with
rate λ(t) ≤ λ_max, we draw candidate events from a homogeneous process of rate λ_max (exponential
gaps) and keep a candidate at time t with probability λ(t)/λ_max (Lewis and Shedler, 1979).

**Inversion (**`src/variates.py`**).** We use inversion wherever the inverse CDF has a closed form: the
exponential (−mean · ln U), the uniform, the truncated exponential lead time
(−mean · ln(1 − U(1 − e^(−L/mean)))), and the discrete class and job-set choices.

**Acceptance–rejection (**`src/variates.py`**).** Gallons requested follow a gamma density truncated to a
class-specific range, which has no closed-form inverse. We propose X from Uniform(lo, hi) and accept
it with probability f(X)/M, where M is the density at its mode. The same generator draws the daily
rate multiplier.

**Discrete-event logic (**`src/simulator.py`**).** A heap ordered by time serves as the event list and
holds three event types: a job becomes available, a job finishes, and an hourly tick at which
staffing may change. Once every event at an instant has been processed, the dispatcher starts waiting
jobs for as long as a technician is free, each time choosing the eligible job with the smallest
priority key. A fuel job counts as eligible only if a truck of its fuel type is free. If none is, the
dispatcher skips it and may start a tow or parking job instead.

**Output analysis (**`src/analysis.py`**).** Replications are independent days. For each metric we report
the mean across replications with a 95% confidence interval, mean ± t · s/√n. The number of
replications needed for a target half-width h is the smallest n with t · s/√n ≤ h, using the
standard deviation from a pilot run.

**Common random numbers.** All randomness for a day (arrival times, classes, gallons, service times,
lead times) is generated before the staffing is known, from separate random streams seeded by the
master seed and replication number. Every schedule is therefore tested on exactly the same days, and
we compare schedules by the paired difference per day.

## 5. Validation

Running `python -m pytest -q` executes 22 tests, all of which pass.

| Check              | Result                                                                                                                                                                                                                                                                                                   |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Thinning           | Over 2,000 simulated days, the mean count in each of the 24 hours matches the integral of λ(t) within its confidence interval (Bonferroni-adjusted for 24 intervals); variance/mean ≈ 1 in every hour.                                                                                                   |
| Variate generators | Kolmogorov–Smirnov tests pass for the uniform, exponential, truncated exponential, and the truncated gamma in all four classes (20,000 draws each); chi-square passes for the class choice; the acceptance–rejection generator's average number of trials matches M(hi − lo)/∫f.                         |
| M/M/k              | With one job type, constant λ, exponential service and technicians only, the probability of waiting and the mean wait match the Erlang C formulas within confidence intervals for (λ, μ, k) = (0.8, 1, 1), (1.5, 1, 2), (4, 1, 5), (8, 1, 10); 30 replications of 20,000 jobs each, first 2,000 deleted. |
| Little's law       | The time-average number in system, integrated by the event loop, equals arrival rate × mean time in system and matches the M/M/5 value.                                                                                                                                                                  |
| Edge cases         | Zero arrivals; one technician serving in sequence; with one truck and four technicians, three fuel jobs run one after another while a tow starts immediately; a technician finishes the current job after the shift ends; EDF and FCFS order jobs differently; two schedules see identical demand.       |
| Data pipeline      | On synthetic input, airline traffic is dropped, UTC converts to Pacific time, and the overdispersion test recovers a planted day-to-day variation.                                                                                                                                                       |

A note on the M/M/k check: since eight confidence intervals are tested at once, each is set at level
1 − 0.05/8. With plain 95% intervals, one of the eight missed on the first run. Another 300
replications showed no bias (0.645, 0.642 and 0.641 against the exact 0.643).

## 6. Results

### 6.1 Baseline

The baseline schedule is assumed rather than observed: two technicians at 06:00, two at 14:00 and one
at 22:00, with two Jet-A trucks and one 100LL truck. Results are from 200 replications, shown as
mean ± 95% half-width.

| Case                    | On time %  | Late departures/day | Arrival wait, mean (min) | Arrival wait, P90 (min) | Tech utilisation % | Total cost $/day |
| :---------------------- | :--------- | :------------------ | :----------------------- | :---------------------- | :----------------- | :--------------- |
| Weekday, EDF (baseline) | 98.8 ± 0.5 | 0.39 ± 0.15         | 2.04 ± 0.23              | 7.0 ± 0.8               | 34.6 ± 0.9         | 2346 ± 37        |
| Weekday, FCFS           | 99.7 ± 0.2 | 0.10 ± 0.06         | 2.28 ± 0.29              | 7.7 ± 0.9               | 34.6 ± 0.9         | 2298 ± 21        |
| Weekday, arrivals first | 98.8 ± 0.5 | 0.40 ± 0.16         | 2.00 ± 0.21              | 6.9 ± 0.8               | 34.6 ± 0.9         | 2346 ± 38        |
| Weekend, EDF            | 99.3 ± 0.3 | 0.21 ± 0.10         | 1.89 ± 0.21              | 6.6 ± 0.8               | 32.4 ± 0.9         | 2301 ± 25        |

Weekday cost breaks down into $1,800 of labor, $400 of trucks, $78 ± 30 of late-departure penalties
and $68 ± 10 of arrival waiting. The baseline is comfortably staffed. Technicians are busy 35% of the
time, and the trucks far less (Jet-A 9.6 ± 0.3%, 100LL 5.6 ± 0.2%). Every late departure falls
between 10:00 and 19:00, peaking at about 4% of departures in the 14:00 and 16:00 hours
(`results/exp1_hourly_service.png`), which is when offered work is highest
(`results/exp1_staffing_vs_load.png`).

**Dispatch rule.** On the same 200 days, EDF with a 15-minute arrival slack gives 0.87 ± 0.38
percentage points _fewer_ on-time departures than FCFS and costs $48 ± 22 more per day, while parking
arrivals only 0.23 ± 0.15 minutes sooner. The cause lies in how arrivals get interleaved. An arriving
aircraft, with its effective deadline 15 minutes away, always outranks a departure job due in
40 minutes, so during the afternoon peak departure jobs are bumped again and again. The 86 late jobs
in these 200 days had a median lead time of 45 minutes and waited a median of 44 minutes before
starting. Every one of them could have finished on time had it started when requested
(`results/exp1_late_jobs.csv`). FCFS, by contrast, starts departure jobs as soon as they are
requested. Loosening the arrival slack makes the effect disappear:

| Rule                                 | On time %   | Arrival wait, mean (min) | Total cost $/day |
| :----------------------------------- | :---------- | :----------------------- | :--------------- |
| EDF, arrival slack 5 min             | 98.8 ± 0.5  | 2.03 ± 0.22              | 2345 ± 37        |
| EDF, arrival slack 15 min (baseline) | 98.8 ± 0.5  | 2.04 ± 0.23              | 2346 ± 37        |
| EDF, arrival slack 30 min            | 99.2 ± 0.4  | 2.12 ± 0.24              | 2323 ± 32        |
| EDF, arrival slack 60 min            | 99.9 ± 0.1  | 2.42 ± 0.29              | 2288 ± 16        |
| EDF, arrival slack 90 min            | 100.0 ± 0.0 | 2.65 ± 0.34              | 2291 ± 15        |
| FCFS                                 | 99.7 ± 0.2  | 2.28 ± 0.29              | 2298 ± 21        |

Given the baseline's spare capacity the differences are small, and at a slack of 60 minutes or more
EDF and FCFS cost the same within their confidence intervals. The rule matters more once staffing
gets tight (Section 6.3).

**Sample size.** Based on the 200-replication pilot, a half-width of ±0.5 points on on-time share
needs 173 replications, ±0.25 minutes on mean arrival wait needs 163, and ±$25 on total cost needs 443. Daily cost is the noisiest metric because each late departure adds $200.

**Common random numbers.** We compared the baseline with the baseline plus one technician at 10:00.
The half-width of the cost difference is $34 with common random numbers and $38 with independent
days, a variance ratio of 1.21 (1.09 for on-time share). So the gain is real, if small here.

### 6.2 SIPP versus simulation

SIPP treats each hour as a separate steady-state M/M/k queue at that hour's average job rate and
picks the fewest technicians with P(wait > 15 min) ≤ 5%. Lagged SIPP does the same after shifting the
rate later by one mean service time (Green, Kolesar and Whitt, 2007). In our model the mean job takes
11.3 minutes.

_Here the two methods give identical answers._ Shifting the hourly rate by 11.3 minutes moves each
hour's average too little to change any integer requirement. Both call for 1 technician from 23:00 to
05:00, 2 in the shoulder hours and 3 from 09:00 to 18:00, for a total of 51 technician-hours.
Covering that requirement with 8-hour shifts takes 7 shifts, or 56 technician-hours.

| Schedule                               | Tech-hours/day | On time %   | Arrival wait, mean (min) | Total cost $/day |
| :------------------------------------- | :------------- | :---------- | :----------------------- | :--------------- |
| SIPP = lagged SIPP, hourly headcount   | 51             | 99.9 ± 0.1  | 0.62 ± 0.10              | 2720 ± 7         |
| SIPP = lagged SIPP, 8-hour shift cover | 56             | 100.0 ± 0.1 | 0.41 ± 0.07              | 2937 ± 4         |
| Baseline                               | 40             | 98.8 ± 0.5  | 2.04 ± 0.23              | 2346 ± 37        |

Far from missing its target in the full model, SIPP overshoots it. It meets both service targets in
every hour (`results/exp2a_sipp_vs_sim.png`) but costs roughly $375 to $590 more per day than the
baseline, which is itself more than the optimum needs (Section 6.3). Three things drive this. With so
few servers the integer step is coarse, so rounding up adds a large share of capacity. SIPP also
treats every job as needing service the moment it is requested, whereas departure jobs come with a
lead time and can wait. And covering an hourly requirement with 8-hour shifts adds hours nobody
needs.

_When does the lag matter?_ Green, Kolesar and Whitt show that SIPP is reliable when service times
are short relative to the staffing period. When they are not, it understaffs after the peak, because
work started in a busy hour is still in progress in the next. Our service-to-period ratio is
11.3/60 ≈ 0.19. To illustrate, we made every job four times longer (mean 45 minutes, ratio 0.75) and
made trucks plentiful to isolate the technician queue. Standard SIPP then cuts staff as soon as the
rate drops and breaches its 5% target in six evening and night hours (19:00 and 21:00 to 02:00), with
up to 10.1% of arrivals waiting more than 15 minutes at 23:00. Lagged SIPP places the same
123 technician-hours one step later and breaches the target in only three hours (21:00, 00:00 and
01:00), at most 7.1% (`results/exp2b_long_service.png`, `results/exp2b_hourly.csv`).

### 6.3 Shift optimisation

We enumerate every feasible shift pattern by total number of technicians, for six truck fleets
(1 to 3 Jet-A, 1 to 2 100LL), on the same 200 days. A schedule with n technicians costs at least
n × $360 plus the cheapest fleet ($250), so once that lower bound exceeds the best cost found, no
larger n can win. The search stopped after n = 4, where the bound for n = 5 is $2,050 against a best
cost of $2,039. For those 200 days the result is therefore the exact optimum (65 patterns × 6 fleets
= 390 combinations, 7 seconds).

**Shift timing matters more than headcount.** The only 3-technician pattern reaches 65% on time.
Among the 64 four-technician patterns with one truck of each type, on-time share ranges from 65% to
97%, and just 5 reach the 95% target:

| Four technicians starting at | On time % | Arrival wait, mean (min) | Total cost $/day |
| :--------------------------- | :-------- | :----------------------- | :--------------- |
| 06:00, 10:00, 14:00, 22:00   | 96.9      | 4.5                      | 2039             |
| 06:00, 12:00, 14:00, 22:00   | 93.7      | 5.0                      | 2266             |
| 06:00, 08:00, 14:00, 22:00   | 93.3      | 8.2                      | 2386             |
| 06:00 ×2, 14:00, 22:00       | 85.6      | 15.1                     | 3104             |
| 06:00, 14:00 ×2, 22:00       | 85.2      | 9.9                      | 2969             |

These figures are from the search replications (`results/exp3_all_evaluated.csv`). What makes the
difference is a fourth technician who bridges the 11:00 to 18:00 peak across the day/swing handover.
Doubling up either regular shift does not do that.

The winner of any search is flattered by the days it was selected on, so we re-ran the ten cheapest
feasible schedules on 200 fresh days:

| Schedule                                     | Jet-A / 100LL trucks | On time %  | Arrival wait, mean (min) | Total cost $/day | Cost vs baseline $/day |
| :------------------------------------------- | :------------------- | :--------- | :----------------------- | :--------------- | :--------------------- |
| **06:00, 10:00, 14:00, 22:00 (4 techs)**     | 1 / 1                | 96.5 ± 0.7 | 4.30 ± 0.43              | 2045 ± 58        | −267 ± 45              |
| 06:00, 11:00, 14:00, 22:00 (4 techs)         | 1 / 1                | 96.0 ± 0.9 | 4.35                     | 2091 ± 75        | −222 ± 65              |
| 06:00, 10:00, 15:00, 22:00 (4 techs)         | 1 / 1                | 95.4 ± 0.8 | 5.31                     | 2142 ± 65        | −170 ± 50              |
| 06:00, 10:00, 14:00, 22:00 (4 techs)         | 2 / 1                | 96.7 ± 0.7 | 4.42                     | 2184 ± 57        | −128 ± 44              |
| Baseline 06:00 ×2, 14:00 ×2, 22:00 (5 techs) | 2 / 1                | 99.2 ± 0.3 | 1.91 ± 0.18              | 2312 ± 25        |                        |

Four of the ten are shown; all ten are in `results/exp3_top10_holdout.csv`.

The recommended schedule uses **four technicians instead of five, with the fourth starting at 10:00,
and one Jet-A truck instead of two**. On the same fresh days it saves $267 ± 45 per day against the
baseline. That saving comes out of service. On-time share falls from 99.2% to 96.5%, which means
about one late departure a day rather than one every four days, and the mean arrival wait rises from
1.9 to 4.3 minutes. The schedule still meets the 95% target, with its confidence interval entirely
above 95%. Adding the second Jet-A truck back costs about $140 per day for 0.2 points of on-time
share. The margin is thin, however. Starting the swing shift at 15:00 instead of 14:00 leaves the
on-time estimate at 95.4 ± 0.8%, which no longer clearly meets the target.

Under FCFS dispatch the same schedule is optimal and performs better, at 98.2 ± 0.4% on time and
$1,962 ± 43 per day. With four technicians, then, the dispatch rule is worth 1.7 points of on-time
share. Every evaluated schedule is plotted in `results/exp3_cost_vs_ontime.png`, and
`results/exp3_staffing.png` compares optimised and baseline staffing.

### 6.4 Sensitivity

Each scenario is run on 200 hold-out days for three schedules: the baseline, the Section 6.3 optimum,
and a schedule re-optimised for that scenario by exact enumeration on 100 search days. The scenario
definitions are assumptions (see the `scenarios` section of `config.yaml`).

| Scenario                                          | Baseline (5 techs, 2 Jet-A) on time % | 6.3 optimum (4 techs) on time % | Re-optimised schedule                     | Re-optimised on time % | Re-optimised cost $/day |
| :------------------------------------------------ | :------------------------------------ | :------------------------------ | :---------------------------------------- | :--------------------- | :---------------------- |
| Base weekday                                      | 99.2 ± 0.3                            | 96.5 ± 0.7                      | 06, 10, 14, 22 (4 techs), 1 Jet-A         | 96.5 ± 0.7             | 2045 ± 58               |
| Demand −20%                                       | 99.8 ± 0.2                            | 98.6 ± 0.5                      | same                                      | 98.6 ± 0.5             | 1835 ± 29               |
| Demand +20%                                       | 98.0 ± 0.6                            | 92.9 ± 1.2                      | 06, 09, 13, 14, 22 (5 techs), 1 Jet-A     | 97.8 ± 0.5             | 2291 ± 46               |
| Busy event day (demand ×1.6, jet-heavy)           | 74.4 ± 2.9                            | 50.7 ± 3.5                      | 06, 07, 10, 13, 14, 22 (6 techs), 2 Jet-A | 97.8 ± 0.6             | 2922 ± 88               |
| Longer jet fueling (half pump rate, double setup) | 92.7 ± 1.3                            | 80.1 ± 2.4                      | 06, 08, 12, 14, 22 (5 techs), 2 Jet-A     | 95.1 ± 0.9             | 2644 ± 72               |
| JSX handled by our FBO (+7 large jets/day)        | 95.8 ± 1.0                            | 87.8 ± 1.7                      | 06, 09, 12, 14, 22 (5 techs), 1 Jet-A     | 96.2 ± 0.8             | 2465 ± 74               |
| More variable days (daily cv 0.3)                 | 97.8 ± 0.9                            | 94.5 ± 1.6                      | 06, 08, 13, 14, 22 (5 techs), 1 Jet-A     | 98.1 ± 0.8             | 2281 ± 102              |
| Weekend                                           | 99.3 ± 0.3                            | 97.1 ± 0.6                      | 06, 10, 14, 22 (4 techs), 1 Jet-A         | 97.1 ± 0.6             | 1957 ± 40               |

Source: `results/exp4_sensitivity.csv`; plotted in `results/exp4_on_time.png` and
`results/exp4_cost.png`.

The four-technician optimum turns out to be fragile. It holds for the base weekday, for lower demand
and for the weekend, but drops below 95% when demand rises 20% (92.9%), when we also handle JSX
(87.8%) and when jet fueling slows (80.1%). With more variable days it sits right at the target
(94.5 ± 1.6%).

A busy event day needs its own plan. Neither regular schedule copes, at 74% and 51% on time, whereas
six technicians with staggered starts and a second Jet-A truck bring it back to 98%. That second
truck earns its place only when jet work grows, as on the event day and with longer fueling times.

One staffing shape keeps reappearing. In four scenarios the re-optimised schedule has five
technicians: 06:00, two staggered mid-day starts (08:00 or 09:00, then 12:00 or 13:00), 14:00 and
22:00. This keeps three people on duty through the early afternoon, where the baseline has two.

**One schedule for all scenarios.** Prompted by that pattern, we tested "staggered five" (06, 08, 12,
14, 22, with one truck of each type) as a fixed schedule in every scenario
(`results/exp4b_robust.csv`):

| Scenario               | Staggered five: on time % | Cost $/day | Baseline: on time % | Cost $/day |
| :--------------------- | :------------------------ | :--------- | :------------------ | :--------- |
| Base weekday           | 99.3 ± 0.3                | 2146 ± 21  | 99.2 ± 0.3          | 2312 ± 25  |
| Demand −20%            | 99.7 ± 0.2                | 2091 ± 10  | 99.8 ± 0.2          | 2245 ± 12  |
| Demand +20%            | 98.1 ± 0.5                | 2274 ± 46  | 98.0 ± 0.6          | 2470 ± 55  |
| JSX handled by our FBO | 96.2 ± 0.8                | 2464 ± 78  | 95.8 ± 1.0          | 2714 ± 107 |
| More variable days     | 98.3 ± 0.7                | 2261 ± 88  | 97.8 ± 0.9          | 2506 ± 132 |
| Weekend                | 99.1 ± 0.3                | 2137 ± 19  | 99.3 ± 0.3          | 2288 ± 18  |
| Longer jet fueling     | 89.1 ± 1.5                | 2859 ± 120 | 92.7 ± 1.3          | 2839 ± 107 |
| Busy event day         | 73.8 ± 2.7                | 5233 ± 400 | 74.4 ± 2.9          | 5818 ± 512 |

The staggered schedule uses the same five technicians as the baseline and one truck fewer. In the
first six scenarios its on-time share matches the baseline within the confidence intervals, and it
costs about $150 to $250 less per day. Compared with the four-technician optimum on a base weekday it
costs about $100 more per day, and in return it stays above 95% when demand, variability or the
customer mix shifts. It does not fix the two scenarios driven by jet fueling load. With longer
fueling the single Jet-A truck becomes the bottleneck, and the event day simply needs more people.

## 7. Discussion

These conclusions rest on measured arrivals but on assumed market share, service times and costs.
With that caveat, four technicians can meet a 95% on-time target on a typical weekday, provided the
fourth works a mid-day shift that spans the afternoon peak. Three technicians cannot. A fifth adds
nearly three points of on-time share for $360 a day. Across all of these comparisons, when shifts
start matters more than how many technicians there are.

The four-technician optimum has no slack, however, and a 20% rise in demand puts it below target.
Five technicians with staggered starts (06, 08, 12, 14, 22) and one Jet-A truck cost about $100 a day
more, are still cheaper than the baseline at the same on-time share, and hold up across most
scenarios. If we had to recommend one schedule today, it would be that one. Event days call for a
separate staffing plan, and a second Jet-A truck running at under 10% utilisation is hard to justify.

Two further results are worth noting. The dispatch rule is a free lever: at four technicians, serving
departure requests in the order they come in beats the deadline rule with a short arrival slack by
1.7 points. And for a system this small, SIPP is a safe but expensive rule of thumb, with the lag
correction mattering only when jobs are long relative to the hour.

Several limits bear on all of this. Volume could be off in either direction, since the 50% market
share is assumed and the data undercounts aircraft without ADS-B. Service times, fuel quantities,
fuel-request probabilities and all costs are assumed as well, and the $200 late penalty together with
the 95% target decides whether four or five technicians is "right". Technicians may also do work we
left out (lavatory and ground-power service, catering, crew cars, repositioning aircraft), which
would raise the load. Departure times follow the data, but departures are generated independently of
arrivals, which of them need service is assumed, and trucks never refill. Finally, the optimum is
exact only for the sampled days, and the best four-technician schedule clears the target by less than
two points.

[\[TEAM: Realism check. Do the baseline outputs (utilisation, waits, late departures) look like what we see on the ramp at North Field? Which assumptions do we trust least?\]]{.team}

## 8. Limitations and further work

- **FBO data.** Actual volumes, market share, staffing, service times and costs from an FBO would
  replace the remaining assumptions, including the assumed baseline schedule.
- **Input uncertainty.** Bootstrapping the days in the arrival data, rebuilding λ(t) and rerunning
  would show how much the confidence intervals widen once uncertainty in the inputs is included.
- **More history.** Earlier years of OpenSky data would firm up the hourly profile and the
  overdispersion estimate.
- **Linked departures.** Generating departures from arrivals through a stay-time distribution would
  capture based and visiting aircraft more faithfully.
- **Truck capacity.** Finite truck capacity with refill trips to the fuel farm.
- **Lost business.** Customers who leave or buy fuel elsewhere when waits are long.
- **Travel time on the ramp.** Driving time between the FBO and each aircraft's parking spot, since
  some club aircraft sit across a runway from the fuel trucks (Section 1).
- **Robust schedule search.** A formal search that minimises worst-case or average cost across the
  scenarios, instead of the one fixed candidate tested in Section 6.4.

## 9. Reflection

[\[TEAM: Challenges. What was hard (data access, filtering, the dispatch-rule surprise, ...) and how we handled it.\]]{.team}

[\[TEAM: Takeaways. What we learned about the problem and about simulation.\]]{.team}

[\[TEAM: How the project fits the class. Which lecture methods we used and where (thinning, inversion, acceptance-rejection, DES, output analysis, CRN), with lecture references.\]]{.team}

## AI-use disclosure

[\[TEAM: review and finalise this disclosure.\]]{.team}

We built this project in collaboration with Claude (Anthropic), used through Claude Code. We set the
problem, the model specification, the required methods and the domain judgments, such as which
traffic counts as FBO customers. Claude wrote the simulation code and tests, ran the experiments,
pulled and processed the OpenSky data, and drafted this report from the results. Modeling decisions
made along the way, and the alternatives considered, are logged in `DECISIONS.md`.

## References

Green, L. V., Kolesar, P. J., and Whitt, W. (2007). Coping with time-varying demand when setting
staffing requirements for a service system. _Production and Operations Management_ 16(1), 13–39.

Lewis, P. A. W., and Shedler, G. S. (1979). Simulation of nonhomogeneous Poisson processes by
thinning. _Naval Research Logistics Quarterly_ 26(3), 403–413.

Schäfer, M., Strohmeier, M., Lenders, V., Martinovic, I., and Wilhelm, M. (2014). Bringing up
OpenSky: A large-scale ADS-B sensor network for research. _ACM/IEEE International Conference on
Information Processing in Sensor Networks_, April 2014.
