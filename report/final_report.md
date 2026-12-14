---
title: "Staffing the Ramp"
subtitle: "A Simulation of FBO Line Service at Oakland Airport"
author: "Luca Caviness and Patrick Yeh"
date: "INDENG 174, Simulation for Enterprise-Scale Systems · December 2026"
---

## Executive summary {.unnumbered}

An FBO's line technicians park arriving aircraft and fuel and tow departing ones. We built a
discrete-event simulation of one FBO at Oakland Airport (OAK), driven by six months of OpenSky flight
data, and used it to choose technician shift start times and the number of fuel trucks. Every
schedule must get 95% of departures out on time and meet 90% of arriving aircraft within 5 minutes
if they called ahead (jets) or within 10 minutes if they did not (mostly pistons).

**Recommendation.** Six technicians starting at 06:00, 07:00, 10:00, 13:00, 14:00 and 22:00, one
Jet-A truck and one 100LL truck, and earliest-deadline-first dispatch that holds a technician free
for any jet that has called ahead. No more than four people are ever on duty at once. On 200 fresh
simulated weekdays it gets 98.9% of departures out on time, meets jets at the spot, and keeps the
90th-percentile piston wait at 7 minutes, for $2,483 a day. That is about $60 a day more than a
plausible current schedule of five technicians and two Jet-A trucks, which gets 96.6% out on time but
leaves one piston in ten waiting more than 23 minutes.

**What drives the answer.**

- _When shifts start matters more than how many technicians there are._ Four technicians reach
  anywhere from 51% to 92% on-time depending only on their start times.
- _The dispatch rule is free._ Letting departure work go ahead of a newly landed piston for up to an
  hour saves $39 a day at the optimum and still meets the piston standard.
- _The piston standard sets the headcount._ Five well-timed technicians would save about $260 a day
  if pistons could wait 15 to 20 minutes; meeting pistons within 5 minutes needs a seventh technician
  at $330 more. How much quick piston service is worth is the FBO's call, not the model's.
- _The cost assumption we were least sure of does not matter._ The same schedule is optimal for any
  late-departure penalty from $100 to $2,000.
- _Standard staffing formulas overstaff._ SIPP, the usual hour-by-hour queueing approach, meets the
  standards but costs $350 to $480 a day more.

**Robustness.** The recommended schedule holds the departure target under 20% more or less traffic,
more variable days, weekends, and extra jet traffic. It does not hold if jet fueling takes longer or on
a large event day. For a schedule that survives every scenario except the event day, the FBO would
need seven technicians and two Jet-A trucks, about $460 a day more.

## 1. Problem and motivation

A fixed-base operator (FBO) parks, fuels and tows business and general-aviation aircraft. At Oakland
Airport (OAK), general aviation uses North Field, which is separate from South Field, the side of the
airport most people know, where the airlines fly. Two FBOs share the general-aviation traffic. Line technicians handle two kinds of work.
Aircraft arrive at random and must be marshaled and parked, while scheduled departures request
fueling and hangar pull-outs in advance and need them finished before a known departure time. A
fueling job needs a technician and a fuel truck of the right type at the same moment.

The decision is how many technicians to put on each 8-hour shift, and how many Jet-A and 100LL trucks
(the two fuel types) to run, so as to minimize labor and truck cost plus the cost of service
failures. We hold every schedule to two service standards. At least 95% of departures must have all
their jobs finished by the scheduled departure time, and arriving aircraft must be met quickly: 90%
within 5 minutes if the crew called ahead, and within 10 minutes if they did not.

Queueing formulas handle some of these features, but not all of them together: a time-varying arrival
rate, jobs with deadlines, two resources held at once, and staffing that can only change in 8-hour
blocks. That combination is why we simulate. Section 6.3 shows what is at stake: with the same four
technicians, on-time performance ranges from 51% to 92% depending only on when their shifts start.

We chose this problem because Luca flies. Over the past five years he has kept building his skills
as a pilot, and he recently earned his instrument rating. He usually flies small four-seat planes out
of Oakland, and he deals with the FBOs on
every flight. Depending on which plane he is flying, he calls either Kaiser Air or Signature for
fuel. The flight clubs he rents from pay for it (like most renters, he pays a "wet" rate that
includes fuel), but he chooses how much to take. At other airports, fuel is either self-serve or,
as here, delivered by an FBO's fuel truck.

When fuel comes by truck, waiting time matters. OAK has no self-serve fuel, and some clubs park
their planes far from the FBOs, so a truck has to cross a runway to reach them. Luca has waited
30 minutes for a truck to drive over, at around 18:00, when the FBO had fewer technicians on
duty. (Our model covers both sides of that wait: how many technicians are free, and the extra
driving for aircraft parked at the far end of the field.) That is the kind of
problem simulation and optimization can help with. The people who would use our answer are FBO line
managers, who decide when technicians work and how many fuel trucks to run. Pilots like Luca would feel the result as less time waiting on the ramp.

## 2. Data

**Source.** We use the OpenSky Network (Schäfer et al., 2014) for May 1 to October 31, 2026. That
covers all 35,666 arrivals at OAK, taken from the REST API ("arrivals by airport"), and all 35,299
departures, taken from the Trino historical database (table `flights_data4`). Aircraft type comes
from OpenSky's public aircraft database (August 2025 snapshot), matched on each aircraft's ICAO
address, and 90% of arrivals have a type code. Timestamps are converted from UTC to Pacific time. An
arrival is timed at the moment a receiver last saw the aircraft, a departure at the moment one first
saw it.

**Filter.** Airline and cargo traffic uses South Field, so we drop it by callsign prefix (Southwest,
FedEx, UPS and their feeder operators, for example) and by airliner type. FedEx's feeder Caravans
park overnight at Signature and are fueled there, so Section 6.6 adds them back as a scenario. Helicopters and JSX's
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
took off from OAK (local and training flights). We keep them because, in our experience, these
aircraft are usually fueled by an FBO. JSX (1,317 arrivals, about 7 per day) flies scheduled service
from its own terminal on the general-aviation side of the field. We could not establish who fuels it, so it is excluded from the
baseline and added back as a sensitivity scenario. Finally, the data tells us when aircraft depart
but not which departures needed fuel or a tow, or how far ahead the request came. Those remain
assumptions (Section 3).

## 3. Model and assumptions

![How the simulation works. Arrivals and scheduled departures create jobs; the dispatcher assigns them to technicians and fuel trucks; every simulated day is scored on departures, arrival waits and cost.](../results/fig_model.pdf)

![Three kinds of work on the ramp (minutes, not to scale). A departure's jobs can be done any time between the request and the departure; a jet that calls ahead is met at the spot; an unannounced piston may wait, and its fuel can be deferred if the pilot did not ask for a quick turn.](../results/fig_timelines.pdf)

**Time and replications.** Time is measured in minutes. One replication is one operating day,
00:00 to 24:00, preceded by a 4-hour warm-up that is simulated and then discarded so the day does not
start empty.

**Arrivals.** Arrivals follow a non-homogeneous Poisson process with the hourly rate from Section 2.
Scaled by a 50% market share, that gives our FBO about 29 arrivals per weekday. Each arrival needs
parking, which occupies one technician for Uniform(10, 15) minutes, and then requests fuel with a
probability that depends on its class.

**Call-ahead.** Jet crews call the FBO about 30 minutes before landing, and so do half of turboprop
crews; pistons arrive unannounced. For an announced aircraft a technician walks out 5 minutes before
touchdown and waits at the spot, so the aircraft is met the moment it lands. The FBO uses the notice
in two ways: announced parking jobs go before any other work, and a technician will not start a job
that would still be running when an announced aircraft needs someone, if that would leave nobody
free for it. These numbers come from Luca's experience on the ramp at Oakland. We found no published
figure for turboprops, so half is our estimate.

**Quick turn or not.** A piston pilot who wants fuel either asks for a quick turn, and the truck is
sent right away, or does not, and the FBO fits the fueling in within about two hours. We assume half
of piston requests are quick turns; turbine aircraft are always treated as quick turns.

**The old T-hangars.** About 30% of piston flights use aircraft based at the old T-hangars at the far
end of the field. A fuel job there takes an extra 10 minutes of driving each way.

**Scheduled departures.** Departures form a second, independent non-homogeneous Poisson process built
from the departure volume and hourly pattern in Section 2, again scaled by 50%. A departure needs fuel
only (70%), a tow only (20%) or both (10%). Its jobs become available one lead time before departure
(30 minutes plus a truncated exponential with mean 90 minutes) and are due at the departure time.

**Aircraft classes.** Light piston aircraft burn 100LL; turboprops, light/mid jets and large-cabin
jets burn Jet-A. Class proportions come from the data. Gallons requested follow a truncated gamma
distribution for each class, and fueling time is setup plus gallons divided by pump rate.

**Resources.** The number of technicians on duty follows the shift pattern. Shifts last 8 hours and
start on the hour between 04:00 and 16:00, or at 22:00, with at least one technician on duty at all
times. A technician whose shift ends finishes the job in hand. Trucks are counted per fuel type and
held for the whole fueling job.

**Dispatch rule.** After announced parking, work is done in earliest-deadline-first (EDF) order. A
departure job's deadline is its departure time, a deferred fuel request's is touchdown plus two hours,
and an unannounced arrival is treated as due 60 minutes after it lands. Section 6.2 shows why 60
minutes: it was the best of the rules we compared. Jobs are never interrupted.

**Costs per day.** Labor costs $45 per technician-hour. A Jet-A truck costs $150 and a 100LL truck
$100. Each late departure costs $200. Each minute an arriving aircraft waits costs an amount
proportional to the fuel profit at stake: expected gallons times the margin per gallon (Jet-A $1.45,
100LL $1.00; ACUKWIK, 2011; City of Arlington), scaled so the average over all arrivals is $1 per
minute. That puts a minute of waiting at $0.05 for a piston, $0.47 for a turboprop, $1.17 for a
light or mid-size jet and $3.21 for a large jet. Oakland margins are not published, so these
are proxies: the Arlington schedule is used only for the ratio of the avgas margin to the Jet-A
margin, and because the rates are scaled to average $1, the absolute margin level drops out. The
differences between classes come mostly from gallons.

**Service standards.** A schedule is acceptable if at least 95% of departures are on time, 90% of
called-ahead arrivals are met within 5 minutes, and 90% of unannounced arrivals within 10 minutes
(each 90th percentile is computed per day and averaged over days).

**Simplifications.** Departures are independent of arrivals (no based aircraft, no stay duration).
Arrivals do not leave if they wait, trucks never need refilling, and every job takes one technician.
Apart from the old T-hangars, there is no travel time on the ramp.

Appendix A lists the key inputs and whether each is measured, published or assumed; every
parameter, with its source, is in `config.yaml`. Modeling decisions and the alternatives we
considered are logged in `DECISIONS.md`.

## 4. Methods

Everything below is written by hand in Python. No simulation or distribution-sampling library is
used, and NumPy supplies only Uniform(0,1) numbers.

**Thinning for arrivals** (`src/arrivals.py`). To generate a non-homogeneous Poisson process with
rate λ(t) ≤ λ_max, we draw candidate events from a homogeneous process of rate λ_max (exponential
gaps) and keep a candidate at time t with probability λ(t)/λ_max (Lewis and Shedler, 1979).

**Inversion** (`src/variates.py`). We use inversion wherever the inverse CDF has a closed form: the
exponential (−mean · ln U), the uniform, the truncated exponential lead time
(−mean · ln(1 − U(1 − e^(−L/mean)))), and the discrete choices (class, job set, call-ahead, quick
turn, old T-hangars).

**Acceptance–rejection** (`src/variates.py`). Gallons requested follow a gamma density truncated to a
class-specific range, which has no closed-form inverse. We propose X from Uniform(lo, hi) and accept
it with probability f(X)/M, where M is the density at its mode. The same generator draws the daily
rate multiplier.

**Discrete-event logic** (`src/simulator.py`). A heap ordered by time serves as the event list and
holds four event types: a job is announced (call-ahead), a job becomes available, a job finishes, and
an hourly tick at which staffing may change. Once every event at an instant has been processed, the
dispatcher starts waiting jobs for as long as a technician is free: first any released call-ahead
parking, then the eligible job with the earliest deadline. A fuel job is eligible only if a truck of
its fuel type is free, and any job is held back if starting it would leave no technician for an
announced aircraft.

**Output analysis** (`src/analysis.py`). Replications are independent days. For each metric we report
the mean across replications with a 95% confidence interval, mean ± t · s/√n. Comparisons between
schedules use the paired difference per day.

**Common random numbers.** All randomness for a day is generated before the staffing is known, from
separate random streams seeded by the master seed and the replication number. Every schedule is
therefore tested on exactly the same days.

**Schedule search** (`src/search.py`). We enumerate every feasible shift pattern by total number of
technicians, for each truck fleet, on the same 200 search days. A schedule with n technicians costs
at least n × $360 plus the cheapest fleet, so once that bound exceeds the best feasible cost found,
no larger n can win and the search stops. The result is the exact optimum for those days. Because
the winner of any search looks better on the days it was picked on, every chosen schedule is re-run
on 200 fresh hold-out days, and those are the numbers we report.

**Price of service and robust schedule.** The late penalty and the service standards change only how
a day is scored, not what happens in it. Experiment 6 therefore simulates every schedule with up to
seven technicians once and re-scores the stored results under different standards and penalties.
Experiment 7 takes candidate schedules in order of cost and keeps the first one that meets all three
standards in every scenario of Section 6.6 except the event day. Experiment 8 adds the FedEx feeder
flights and repeats that search with them included.

## 5. Validation

Running `python -m pytest -q` executes 35 tests, all of which pass.

| Check                 | Result                                                                                                                                                                                                                                                                                                            |
| :------------------ | :-------------------------------------------------------------------------------- |
| Thinning              | Over 2,000 simulated days, the mean count in each of the 24 hours matches the integral of λ(t) within its confidence interval (Bonferroni-adjusted for 24 intervals); variance/mean ≈ 1 in every hour.                                                                                                            |
| Variate generators    | Kolmogorov–Smirnov tests pass for the uniform, exponential, truncated exponential, and the truncated gamma in all four classes (20,000 draws each); chi-square passes for the class choice; the acceptance–rejection generator's average number of trials matches M(hi − lo)/∫f.                                  |
| M/M/k                 | With one job type, constant λ, exponential service and technicians only, the probability of waiting and the mean wait match the Erlang C formulas within confidence intervals for (λ, μ, k) = (0.8, 1, 1), (1.5, 1, 2), (4, 1, 5), (8, 1, 10); 30 replications of 20,000 jobs each, first 2,000 deleted.          |
| Little's law          | The time-average number in system, integrated by the event loop, equals arrival rate × mean time in system and matches the M/M/5 value.                                                                                                                                                                           |
| Call-ahead            | A technician who walks out before touchdown waits at the spot and the aircraft waits 0; with one technician, a 40-minute job is held back for an announced jet, while a job that ends in time is not; the generated share of quick turns matches its probability.                                                 |
| Edge cases            | Zero arrivals; one technician serving in sequence; with one truck and four technicians, three fuel jobs run one after another while a tow starts immediately; a technician finishes the current job after the shift ends; deferred fuel yields to urgent work; the old T-hangar drive is added to fuel jobs only. |
| Common random numbers | Two schedules see identical demand; adding the new random streams left the earlier streams unchanged.                                                                                                                                                                                                             |
| FedEx feeders | Switched off, the base-case demand is unchanged; switched on, the generated volume and the evening arrival wave match the data, and feeders need no service on arrival. |
| Data pipeline         | On synthetic input, airline traffic is dropped, UTC converts to Pacific time, and the overdispersion test recovers a planted day-to-day variation.                                                                                                                                                                |

Table: Validation tests (`tests/`).

Since eight confidence intervals are tested at once in the M/M/k check, each is set at level
1 − 0.05/8. With plain 95% intervals, one of the eight missed on the first run; another 300
replications showed no bias (0.645, 0.642 and 0.641 against the exact 0.643).

## 6. Results

### 6.1 Today's schedule meets the departure target but leaves pistons waiting

We do not know the FBO's real schedule, so the baseline is a plausible one: two technicians at 06:00,
two at 14:00 and one at 22:00, with two Jet-A trucks and one 100LL truck. On 200 simulated weekdays
it gets 96.1 ± 1.1% of departures out on time, about 1.3 late departures a day, and meets called-ahead
aircraft at the spot (90th-percentile wait 0.3 minutes). Unannounced aircraft fare worse: one in ten
waits more than 24.6 ± 3.1 minutes to be parked. Technicians are busy 41% of the time, the Jet-A
trucks 9.5% and the 100LL truck 11.7%. Daily cost is $2,471 ± 77: $1,800 of labor, $400 of trucks,
$251 of late-departure penalties and $20 of waiting.

The problems are concentrated in the afternoon (Figure 3, light bars). Work peaks between 11:00 and
18:00, but the baseline has the same two technicians on duty from 06:00 to 22:00, so between 14:00
and 17:00 up to 9% of departures are late, and from 11:00 to 18:00 a third to a half of unannounced
arrivals wait more than 10 minutes.

![Where each schedule falls short, by hour of day (200 hold-out weekdays). Top: share of departures late, by scheduled departure hour. Bottom: share of unannounced arrivals waiting more than 10 minutes to be parked, by arrival hour. Dashed lines are the limits implied by the standards. Gray hours had fewer than 100 flights over the 200 days, too few to estimate; elsewhere a missing bar means zero.](../results/fig_hourly.pdf)

Two further checks set up the rest of the study. With 200 replications the on-time share has a
half-width of about one point, enough to separate the schedules we compare once common random
numbers remove the shared day-to-day noise: for one baseline comparison, common random numbers cut
the variance of the cost difference by a factor of 1.4 and of the on-time difference by 1.5 compared
with independent days. And the weekend looks like a lighter weekday (96.9% on time, $2,394).

### 6.2 The dispatch rule is a free lever

The order in which waiting jobs are served costs nothing to change. Table 2 runs the exact shift
search of Section 6.3 once for each rule and reports each rule's best schedule on the hold-out days.

| Rule                                   | Best schedule          | On time %      | Pistons, 90th pct wait (min) | Total cost $/day | vs. EDF 15 min |
| :------------------------------------- | :--------------------- | :------------- | :--------------------------- | :--------------- | :------------- |
| EDF, arrivals due 15 min after landing | 06, 07, 10, 13, 14, 22 | 98.2 ± 0.4     | 6.4                          | 2,522 ± 28       |                |
| EDF, 30 min                            | same                   | 98.3 ± 0.4     | 6.5                          | 2,518 ± 27       | −4 ± 5         |
| **EDF, 60 min**                        | **same**               | **98.9 ± 0.3** | **7.3**                      | **2,483 ± 21**   | **−39 ± 15**   |
| First come, first served               | 06 ×2, 09, 13, 14, 22  | 98.4 ± 0.4     | 9.0                          | 2,517 ± 26       | −5 ± 17        |

Table: Each dispatch rule with its own optimal schedule (one Jet-A and one 100LL truck in every case), 200 hold-out days (`results/exp5_dispatch.csv`).

Every EDF variant picks the same six-technician schedule; what changes is how well it performs.
Treating an unannounced arrival as due 60 minutes after landing gets the most departures out on time
and costs $39 ± 15 a day less than a 15-minute allowance, while unannounced aircraft still meet the
10-minute standard. The reason is that a short allowance makes every arriving piston outrank a
departure job due in 40 minutes, so in the afternoon peak departure jobs are pushed back repeatedly.
On the baseline schedule the same effect is larger: going from 15 to 60 minutes raises on-time share
from 93.6% to 96.1% and cuts cost by $152 a day (Appendix B). We use EDF with 60 minutes from here
on. Called-ahead aircraft are not affected by this choice, since their parking is assigned in advance.

### 6.3 Shift timing matters more than headcount

We enumerated every feasible shift pattern with up to six technicians for one to three Jet-A trucks
and one 100LL truck: 10,875 combinations, each simulated on the same 200 days, in 134 seconds. The
bound for seven technicians ($2,770) exceeds the best cost found ($2,474), so the result is the
exact optimum for those days.

Headcount alone decides little. With four technicians, on-time share ranges from 51% to 92%
depending only on when the shifts start, and no four-technician schedule meets any of the
standards. With five, the best schedules get 98% of departures out on time, but even the best
still leaves one in ten unannounced aircraft waiting 16.6 minutes. Six technicians are the fewest
that meet all three standards, and 453 six-technician schedules do (Figure 4).

![Every schedule and truck fleet evaluated in the search, on the 200 search days. Left: all of them; right: close-up of the red box. Each diagonal band is one headcount with one, two or three Jet-A trucks (each extra truck adds $150 a day). Within a band, labor and truck costs are fixed and only the start times differ, so cost falls as on-time share rises: each late departure adds a $200 penalty, about $60 per percentage point. Five-technician schedules reach 98% on time but none meets the piston standard; the open circles, all with six technicians, meet all three standards, and the cheapest of them is the recommended schedule.](../results/exp3_cost_vs_ontime.pdf)

The cheapest is **06:00, 07:00, 10:00, 13:00, 14:00 and 22:00, with one truck of each type**. On
the hold-out days:

| Schedule                   | Techs | Jet-A trucks | On time %      | Jets, 90th pct wait (min) | Pistons, 90th pct wait (min) | Total cost $/day |
| :------------------------- | :---- | :----------- | :------------- | :------------------------ | :--------------------------- | :--------------- |
| **06, 07, 10, 13, 14, 22** | **6** | **1**        | **98.9 ± 0.3** | **0.1**                   | **7.3**                      | **2,483 ± 21**   |
| 06, 07, 10, 14 ×2, 22      | 6     | 1            | 98.9 ± 0.3     | 0.0                       | 6.6                          | 2,484 ± 21       |
| 06, 07, 09, 13, 14, 22     | 6     | 1            | 98.9 ± 0.3     | 0.0                       | 8.3                          | 2,484 ± 20       |
| Baseline: 06 ×2, 14 ×2, 22 | 5     | 2            | 96.6 ± 0.8     | 0.3                       | 22.9                         | 2,422 ± 50       |

Table: The three cheapest schedules that meet all standards, and the baseline, on 200 hold-out days; all ten are in `results/exp3_top10_holdout.csv`.

Against the baseline, the recommended schedule adds one technician and drops one Jet-A truck. It
costs $61 ± 41 a day more, and for that it gets 2.3 more points of on-time departures and cuts the
90th-percentile piston wait from 22.9 to 7.3 minutes. Three things make it work (Figure 5). The day
shift is split between 06:00 and 07:00, a 10:00 start covers the late morning, and the 13:00 and
14:00 starts overlap so that four technicians are on duty through the 13:00–15:00 peak. At no time
are more than four on duty. That shape follows, almost step for step, the number of arriving aircraft
that need a technician at the same moment on a busy day (dashed line in Figure 5), while the
baseline's flat two technicians fall short of it from 10:00 to 20:00. The one remaining gap, from
18:00 to 20:00, is where the recommended schedule's piston waits are longest (Figure 3). The ten cheapest schedules all have six technicians and cost within $10
of each other, so the exact start hours matter less than the overall shape. The second Jet-A truck
does not earn its keep on a normal day: it runs under 10% of the time and costs $150.

Hour by hour (Figure 3, dark bars), the recommended schedule removes the afternoon problem: late
departures stay at or below about 2% in every hour, and in the 11:00–18:00 peak at most about 8% of
unannounced arrivals wait more than 10 minutes. Its tightest hours are the shoulders: around 09:00
and from 18:00 to 21:00, 10–16% of unannounced arrivals wait longer than 10 minutes. The daily
standard is still met, but those are the hours to watch if traffic grows.

![The baseline, recommended and robust schedules. Bars along the top of each panel are individual 8-hour shifts, labeled by start time. Below them, the navy line is the number of technicians on duty. The dashed line shows how many arriving aircraft need a technician at the same moment (parking or quick-turn fuel), at the busiest moment of each hour on a busy day (90th percentile over 200 days); it depends only on traffic, so it is the same in every panel. The gray area is the average workload in technician-hours per hour. Staffing has to follow the dashed line, not the average, because arrivals bunch up and must be met within minutes; departure work can wait for its deadline and fills the gaps.](../results/fig_schedules.pdf)

### 6.4 The piston standard decides the headcount

The late-departure penalty and the service standards are our least certain inputs, so Experiment 6
re-scores every schedule with up to seven technicians under other choices (Figure 6).

![Minimum daily cost for each arrival standard, with departures held to 95% on time (hold-out days). Labels give the number of technicians. The dashed line is the baseline.](../results/fig_service_price.pdf)

Three results stand out. First, **the departure target hardly matters**: every schedule that meets
an arrival standard is already above 97% on time, so moving the departure target anywhere from 90% to
99% changes nothing. Second, **the late penalty does not change the answer**: with only the base-case
arrival standard and no departure target at all, the same six-technician schedule is cheapest for any
penalty from $100 to $2,000 per late departure. Third, **the standard for unannounced aircraft sets
the headcount**:

- with no arrival standard, or with pistons allowed 20 minutes, the cheapest schedule has five
  technicians (06, 09, 13, 14, 22, one Jet-A truck): $2,225 ± 45 a day, 97.4% on time, one in ten
  pistons waiting more than 15.5 minutes. That is about $200 a day cheaper than the baseline with the
  same headcount and better service;
- a 10- or 15-minute standard for pistons needs a sixth technician: $2,483, about $260 a day more;
- holding pistons to the same 5 minutes as jets needs a seventh: $2,811, a further $330.

Whether the sixth technician is worth it is therefore a business question rather than a modeling
one. In our cost model a piston's waiting minute is worth only $0.05 of fuel margin, so the sixth
technician is justified by the service standard, not by the fuel margin it protects. An FBO that
sees good piston service as worth protecting (OAK has no self-serve fuel, and flight schools are
repeat customers) would pay the $260; one that sees pistons as low-margin would not.

### 6.5 SIPP overstaffs

SIPP treats each hour as a separate steady-state M/M/k queue at that hour's average job rate and
picks the fewest technicians with P(wait > 15 min) ≤ 5%. Lagged SIPP does the same after shifting
the rate later by one mean service time (Green, Kolesar and Whitt, 2007). Here the mean job takes
12.4 minutes, and the two methods give the same total requirement of 53 technician-hours: 1 overnight,
2 in the shoulders and 3 from 08:00 to 18:00.

| Schedule                       | Tech-hours/day | On time %  | Pistons, 90th pct wait (min) | Total cost $/day |
| :----------------------------- | :------------- | :--------- | :--------------------------- | :--------------- |
| SIPP, hourly headcount         | 53             | 99.3 ± 0.2 | 7.3                          | 2,831 ± 15       |
| SIPP, covered by 8-hour shifts | 56             | 99.4 ± 0.2 | 5.8                          | 2,961 ± 14       |
| Our optimum (Section 6.3)      | 48             | 98.9 ± 0.3 | 7.3                          | 2,483 ± 21       |

Table: SIPP staffing against the simulated optimum.

SIPP meets every standard but costs $350 to $480 a day more than the optimum. With so few servers,
rounding each hour up to a whole technician adds a large share of capacity; SIPP also treats departure
jobs as needing service the moment they are requested, although they can wait for their deadline; and
covering an hourly requirement with 8-hour shifts adds hours nobody needs. The lag correction matters
only when jobs are long relative to the hour (ratio 12.4/60 ≈ 0.2 here). To illustrate, we made every
job four times longer (mean 46 minutes) with ample trucks: standard SIPP then misses its 5% target in
four hours, lagged SIPP in three, with smaller misses (`results/exp2b_long_service.png`).

### 6.6 Sensitivity and a robust schedule

[SENSITIVITY PENDING: filled in when Experiment 4 finishes.]

Experiment 7 searched for the cheapest schedule that meets all three standards in every scenario
except the event day. It is **seven technicians (06 ×2, 08, 11, 14 ×2, 22) with two Jet-A trucks**,
at $2,942 ± 10 a day on a normal weekday, $459 more than the recommended schedule. The scenario that
forces it is slower jet fueling, which needs the second Jet-A truck; higher demand forces the seventh
technician. It also holds up best on the event day (95.2% on time).

| Scenario               | Baseline: on time % | Pistons p90 | Recommended (6): on time % | Pistons p90 | Robust (7): on time % | Pistons p90 |
| :--------------------- | :------------------ | :---------- | :------------------------- | :---------- | :-------------------- | :---------- |
| Base weekday           | 96.6                | 22.9        | 98.9                       | 7.3         | 99.7                  | 3.6         |
| Demand −20%            | 98.4                | 14.3        | 99.6                       | 4.5         | 99.8                  | 1.9         |
| Demand +20%            | 90.6                | 41.5        | 98.3                       | 12.1        | 99.3                  | 6.9         |
| More variable days     | 92.8                | 36.6        | 98.4                       | 8.3         | 99.5                  | 4.6         |
| JSX handled by our FBO | 84.0                | 64.1        | 96.2                       | 17.2        | 98.9                  | 9.4         |
| Longer jet fueling     | 82.2                | 50.8        | 88.0                       | 14.7        | 97.2                  | 7.0         |
| Weekend                | 97.2                | 20.1        | 99.1                       | 5.1         | 99.7                  | 2.1         |
| Busy event day         | 52.8                | 210         | 69.6                       | 51.4        | 95.2                  | 26.4        |

Table: Three fixed schedules across scenarios, 200 hold-out days each (`results/exp7_robust.csv`). Pistons p90 is the 90th-percentile wait of unannounced arrivals in minutes; called-ahead aircraft are met within a minute in every case except the baseline on the event day.

The recommended schedule keeps departures above 95% in every scenario except slower jet fueling and
the event day, and keeps jets met at the spot throughout. Its piston standard slips first: one in ten
pistons waits 12 to 17 minutes when demand rises 20% or the FBO takes on JSX.

**FedEx feeders.** The data filter drops FedEx's feeder Caravans (West Air and Baron Aviation, callsigns
PCM and BXR) along with the other cargo flights. But they park at Signature, and Signature serves
them, so Experiment 8 adds them back using the data: 9.2 arrivals and 9.0 departures per weekday
(almost none at weekends), with 78% of arrivals between 17:00 and 19:00 and 54% of departures between
06:00 and 08:00. A feeder comes back empty in the evening, needs nothing from the FBO when it lands,
and stays overnight. It is fueled overnight or early the next morning, never as a quick turn. It then
moves to the FedEx ramp to load packages, so its fuel must be done an hour before its recorded
departure. We assume all feeders use our FBO.

| Schedule | On time % | Jets p90 (min) | Pistons p90 (min) | Total cost $/day |
|:--|:--|:--|:--|:--|
| Baseline: 06 ×2, 14 ×2, 22; 2 Jet-A trucks | 97.4 ± 0.6 | 0.2 | 22.9 | 2,423 ± 50 |
| Recommended: 06, 07, 10, 13, 14, 22; 1 Jet-A | 99.2 ± 0.2 | 0.1 | 7.3 | 2,482 ± 20 |
| Robust: 06 ×2, 08, 11, 14 ×2, 22; 2 Jet-A | 99.8 ± 0.1 | 0.0 | 3.7 | 2,942 ± 10 |

Table: Weekdays with the FedEx feeders served by our FBO, 200 hold-out days (`results/exp8_feeders.csv`).

The feeders change almost nothing. Their fueling falls overnight and in the early morning, when
technicians and the Jet-A truck are otherwise idle; the recommended schedule's technicians go from 35%
to 36% busy, and the Jet-A truck from 20% to 22%. Arrival waits and cost are unchanged. On-time share
rises slightly only because the feeders add about nine departures a day that are all on time. Searching
again as in Experiment 7, the cheapest schedule that meets all three standards with the feeders is the
recommended schedule itself. Leaving the feeders out of the base case therefore does not affect the
recommendation. It would matter only if feeders needed service on arrival or a quick turn: in an earlier
version of this check, where a technician met and parked each feeder as it landed, the evening wave
pushed the piston 90th-percentile wait to about 20 minutes.

## 7. Discussion

These conclusions rest on measured traffic but on assumed market share, service times and costs.
With that caveat, the model points to a clear recommendation and two alternatives.

**Recommendation.** Six technicians starting at 06:00, 07:00, 10:00, 13:00, 14:00 and 22:00, one
Jet-A and one 100LL truck, earliest-deadline-first dispatch with arrivals treated as due an hour
after landing, and a technician held free for any jet that has called ahead. Never more than four
people are on duty at once. Compared with the baseline it costs about $60 a day more, gets 98.9% of
departures out on time, meets jets at the spot, and cuts the long piston waits by two thirds.

**If piston waits of about 15 minutes are acceptable,** five technicians at 06, 09, 13, 14 and 22
with one Jet-A truck do almost as well on departures for about $200 a day less than the baseline.
That is the cheapest change available: the same five people, retimed, and one truck fewer.

**If the FBO wants one schedule that holds in bad weeks too,** seven technicians with two Jet-A
trucks meet every standard in every scenario except the event day, for about $460 a day more than
the recommendation. Event days need their own staffing plan under any schedule.

Across all of this, when shifts start matters more than how many technicians there are, the dispatch
rule is a free improvement, and the late-departure penalty we were most unsure about turned out not
to matter. What does matter is a judgment the model cannot make for the FBO: how quickly an
unannounced piston should be met.

Several limits bear on these results. Volume could be off in either direction, since the 50% market
share is assumed and the data undercounts aircraft without ADS-B. Service times, fuel quantities,
fuel-request probabilities, call-ahead behavior and costs are assumed as well. Technicians also do
work we left out (lavatory and ground-power service, catering, crew cars, repositioning aircraft),
which would raise the load, so our headcounts are a floor. Departures are generated independently of
arrivals, trucks never refill, and travel on the ramp is modeled only for the old T-hangars. Finally,
each optimum is exact only for the sampled days, although the hold-out results agree closely.

**Do the results look realistic?** _[DRAFT: Luca and Patrick to check against what we see on the ramp.]_
Mostly, yes, and where they surprised us at first, the explanation held up. The first reaction to a
recommendation of six technicians was that it sounded like a lot for one FBO at Oakland. But six is the
total over a 24-hour day: the schedule never has more than four people on duty at once, and only one
overnight, which matches what we see on the ramp. Technicians in the model are busy 35–41% of the
time. That is believable because the model leaves out much of what technicians actually do (lavatory
and ground-power service, crew cars, catering, moving aircraft in hangars), so real technicians would
be busier and our headcounts are a lower bound. Called-ahead jets are met at the spot, as they are in
practice. The baseline's long piston waits fall in the afternoon and early evening, which matches
Luca's own 30-minute wait at around 18:00. The inputs we trust least are the 50% market share, the
service times and the share of aircraft that ask for fuel; none of them is measured. They also matter
most: 20% more traffic is enough to push the recommended schedule past the piston standard (Section 6.6).

## 8. Limitations and further work

- **FBO data.** Actual volumes, market share, staffing, service times and costs from an FBO would
  replace the remaining assumptions, including the assumed baseline schedule.
- **Dispatch allowance.** We compared allowances of 15, 30 and 60 minutes. On the baseline, longer
  allowances kept improving departures at the cost of longer piston waits (Appendix B); a finer search
  together with the schedule would settle the best value.
- **Input uncertainty.** Bootstrapping the days in the arrival data, rebuilding λ(t) and rerunning
  would show how much the confidence intervals widen once uncertainty in the inputs is included.
- **More history.** Earlier years of OpenSky data would firm up the hourly profile and the
  overdispersion estimate.
- **Linked departures.** Generating departures from arrivals through a stay-time distribution would
  capture based and visiting aircraft more faithfully.
- **Truck capacity and batching.** Finite truck capacity with refill trips, and the setup time saved
  when one truck run serves several deferred piston requests.
- **Lost business.** Customers who leave or buy fuel elsewhere when waits are long.
- **Ramp geography.** Driving time between every job and the next, not only for the old T-hangars.

## 9. Reflection

_[DRAFT: Claude's first pass from our work together. Luca and Patrick to edit into our own words.]_

### 9.1 Major design decisions

- **A hand-written event-list simulation.** The course asks for the methods to be implemented, so
  every random variate, the arrival process and the event loop are our own code (Section 4).
- **Data where we had it, labeled assumptions where we did not.** Volumes, hourly patterns, class mix
  and day-to-day variation come from OpenSky. Every other input is tagged as published or assumed in
  `config.yaml`, and each modeling choice with a real alternative is logged in `DECISIONS.md` with the
  options we rejected (40 entries).
- **Two separate service standards instead of one cost.** We first scored schedules mainly by cost,
  with an assumed penalty per late departure. Since that penalty is a guess, we made departures (95% on
  time) and arrival waits (tiered by call-ahead) hard standards, and kept cost as the thing to minimize.
- **Exact search instead of a heuristic.** A simple lower bound on cost made it possible to enumerate
  every shift pattern and prove the optimum for the sampled days, rather than hoping a local search
  found it.
- **Common random numbers and hold-out days.** Every schedule sees the same simulated days, and every
  reported number comes from days the search never saw.
- **Realism from the ramp.** Call-ahead jets, quick turns versus deferred fuel, the drive to the old
  T-hangars and the FedEx feeders all came from Luca's experience as a pilot at Oakland, and several of
  them changed the answer.

### 9.2 Challenges

- **Getting the data.** OpenSky's historical database needed an access request. Until it came through we
  pulled arrivals from the regular API under a daily credit limit, two days at a time. Departures came
  later, once access was granted. ADS-B also misses some aircraft, mostly pistons, so the counts are a
  lower bound.
- **Deciding what counts as FBO traffic.** Airline, cargo and helicopter flights had to be removed by
  callsign and aircraft type, and some cases needed judgment: JSX runs from its own terminal, local
  training flights are fueled by the FBOs, and the FedEx feeders, which our filter removed, turn out to
  park overnight at Signature. We handled the uncertain ones as sensitivity scenarios.
- **A dispatch rule that backfired.** Earliest-deadline-first is the textbook choice, yet our first
  version did worse than first come, first served. Treating every newly landed aircraft as due within
  15 minutes made it outrank departure work that was about to run late. Sweeping that allowance
  (Appendix B) and then re-running the full search under each rule (Section 6.2) fixed it.
- **A validation test that failed.** One of eight M/M/k confidence intervals missed on the first run.
  Running more replications showed the simulator had no bias, and that with eight intervals one miss is
  expected by chance; the fix was a Bonferroni correction, not a code change.
- **Search size.** With arrival standards, the event day needs eight to ten technicians, which means
  hundreds of thousands of shift patterns. Caching, a reduced truck search space and parallel
  evaluation brought one schedule to about 0.16 seconds for 200 days.
- **Assumptions that turned out to be wrong.** Our first feeder scenario had a technician park every
  feeder on arrival, which made the feeders look expensive. Luca pointed out that they land empty, need
  nothing on arrival and are fueled overnight; with that corrected, they hardly matter (Section 6.6).

### 9.3 What we learned

- **When people work matters more than how many.** The same four technicians range from 51% to 92%
  on-time depending only on start times. Staffing to the shape of demand matters more than adding staff.
- **The answer is only as good as the service standard.** In our draft the optimum was four technicians.
  Once arrivals had to be met within minutes, as pilots expect, it became six; holding pistons to the
  jet standard would make it seven. Choosing what to measure turned out to matter more than the
  optimizer.
- **Small rule changes can be worth real money.** The dispatch allowance costs nothing to change and
  moved cost by $39–152 a day.
- **Queueing formulas are a starting point.** SIPP was easy to compute and overstaffed by $350–480 a
  day, because it cannot see deadlines, two-resource jobs or 8-hour shifts.
- **Variance reduction and honest reporting are not optional.** Common random numbers made differences
  of a few dollars a day detectable, and the hold-out days kept us from reporting the optimistic
  in-sample cost of whichever schedule happened to win.
- **Domain knowledge changes models.** The most important model changes came from asking how the ramp
  actually works, not from the mathematics.

### 9.4 Software: how it works, alternatives and trade-offs

The simulator is plain Python. NumPy supplies only Uniform(0,1) random numbers; thinning, inversion and
acceptance–rejection turn them into arrivals, service times and fuel quantities. The core is an event
list kept in a binary heap (Python's `heapq`): the loop takes the next event, updates the state, and
runs the dispatcher. All randomness for a day is generated before the simulation starts, which is what
makes common random numbers exact. Python's `multiprocessing` evaluates schedules in parallel, pandas
collects results, SciPy is used only for confidence intervals, test statistics and the small integer
program that covers SIPP's hourly requirement with 8-hour shifts, and matplotlib draws the figures.
The report is built from Markdown with pandoc and LaTeX, and `run_all.sh` regenerates every number.

Other approaches would work. **SimPy**, a process-based library, would let us write each aircraft as a
process and hide the event list, which is quicker to write but less transparent, and the course asked
for the methods themselves. **Commercial tools** (Arena, Simio, AnyLogic) offer drag-and-drop models and
built-in animation, which suits communicating with an FBO manager, but they are harder to version,
test and run thousands of times in a search. For the optimization, **simulation-optimization methods**
(ranking and selection, or search heuristics such as OptQuest) scale to larger problems than our exact
enumeration, but give no proof of optimality; enumeration with a bound was possible only because the
schedule space is small. **Analytical staffing** (SIPP and its lagged version) is fast and needs no
simulation, but, as Section 6.5 shows, misses the features that drive this problem. Our choice traded
speed of building for transparency, testability and exact answers.

### 9.5 How the project fits the class and the field

_[DRAFT: add lecture numbers.]_ The project uses most of the course's toolkit. It generates arrivals
by thinning a non-homogeneous Poisson process, draws variates by inversion and by acceptance–rejection,
and runs a discrete-event simulation with an event list. It validates the simulator against Erlang C
and Little's law. It uses output analysis (independent replications and confidence intervals, sample
size planning), and common random numbers for variance reduction. In IEOR terms, it is a workforce
scheduling problem with time-varying, stochastic demand: the same structure as staffing call centers,
hospitals and airport ground handling. It shows the field's usual progression: a queueing
approximation (SIPP) gives a quick answer, simulation tests it against the real constraints, and
optimization on top of the simulation finds a better schedule. And it shows that the hardest modeling
decision is often what to optimize: the service standard set the answer more than any parameter did.

## AI-use disclosure

**[TEAM: review and finalize this disclosure.]**

We built this project in collaboration with Claude (Anthropic), used through Claude Code. We set the
problem, the model specification, the required methods and the domain judgments, such as which
traffic counts as FBO customers. Claude wrote the simulation code and tests, ran the experiments,
pulled and processed the OpenSky data, and drafted this report from the results. Modeling decisions
made along the way, and the alternatives considered, are logged in `DECISIONS.md`.

## References

ACUKWIK FBO Connection (2011). FBO fuel pricing: seeking a silver bullet. (Average Jet-A margin
of $1.30–1.60 per gallon, from NATA seminar feedback.)

City of Arlington, Texas. Arlington Municipal Airport FBO fuel markup schedule (100LL $1.75 and
Jet-A $2.50 per gallon over cost).

Green, L. V., Kolesar, P. J., and Whitt, W. (2007). Coping with time-varying demand when setting
staffing requirements for a service system. _Production and Operations Management_ 16(1), 13–39.

Lewis, P. A. W., and Shedler, G. S. (1979). Simulation of nonhomogeneous Poisson processes by
thinning. _Naval Research Logistics Quarterly_ 26(3), 403–413.

Schäfer, M., Strohmeier, M., Lenders, V., Martinovic, I., and Wilhelm, M. (2014). Bringing up
OpenSky: A large-scale ADS-B sensor network for research. _ACM/IEEE International Conference on
Information Processing in Sensor Networks_, April 2014.

\newpage

## Appendix A. Key inputs {.unnumbered}

The inputs that drive the results, and where each comes from: measured from the OpenSky data (Data),
taken from a published source (Published), or our own estimate (Assumption). Every other
parameter, with units and full source notes, is in `config.yaml`.

| Input | Value | Source |
|:------------------------------------------|:----------------------------|:-----------|
| Arrivals at Oakland (GA/business), weekday | 58.8 per day | Data |
| Departures at Oakland (GA/business), weekday | 58.5 per day | Data |
| Hourly pattern of arrivals and of departures | 24 hourly shares each (Section 2) | Data |
| Class mix: piston / turboprop / light-mid jet / large jet | 42% / 8% / 33% / 17% | Data |
| Day-to-day variation of traffic | coefficient of variation 0.1 | Data |
| Our FBO's share of that traffic | 50% | Assumption |
| Parking time | Uniform(10, 15) min | Assumption |
| Arrivals requesting fuel, by class | 35% / 50% / 40% / 50% | Assumption |
| Departure jobs: fuel / tow / both | 70% / 20% / 10% | Assumption |
| Departure request lead time | 30 + Exp(mean 90) min | Assumption |
| Gallons requested, by class | truncated gamma, 5-60 / 30-350 / 100-900 / 300-2200 gal | Assumption |
| Pump rate: 100LL / Jet-A | 30 / 100 gal/min | Assumption |
| Crews that call ahead, by class | 0% / 50% / 100% / 100%; 30 min notice | Assumption |
| Piston fuel as a quick turn (else within 2 h) | 50% | Assumption |
| Pistons at the old T-hangars; extra drive | 30%; 10 min each way | Assumption |
| Labor cost | $45 per tech-hour | Assumption |
| Truck cost: 100LL / Jet-A | $100 / $150 per day | Assumption |
| Late-departure penalty | $200 each | Assumption |
| Fuel margin: 100LL / Jet-A (weights the waiting cost) | $1.00 / $1.45 per gal | Published |
| Service standards | 95% on time; p90 wait 5 min called ahead, 10 min unannounced | Assumption |

Table: Key model inputs (`config.yaml`).

## Appendix B. Dispatch allowance on the baseline schedule {.unnumbered}

| Rule | On time % | Arrival wait, mean (min) | Arrival wait, P90 (min) | Total cost $/day |
|:------------------------------|:-----------|:-----------|:-----------|:-----------|
| EDF, arrivals due 5 min after landing | 93.6 ± 1.3 | 3.21 | 11.0 | 2,625 ± 97 |
| EDF, arrivals due 15 min after landing | 93.6 ± 1.3 | 3.29 | 11.4 | 2,623 ± 95 |
| EDF, arrivals due 30 min after landing | 94.1 ± 1.3 | 3.48 | 12.2 | 2,596 ± 92 |
| EDF, arrivals due 45 min after landing | 95.1 ± 1.2 | 3.79 | 13.6 | 2,537 ± 84 |
| EDF, arrivals due 60 min after landing | 96.1 ± 1.1 | 4.14 | 15.1 | 2,471 ± 77 |
| EDF, arrivals due 90 min after landing | 97.1 ± 0.9 | 4.87 | 17.8 | 2,412 ± 66 |
| EDF, arrivals due 120 min after landing | 97.5 ± 0.8 | 5.43 | 19.9 | 2,382 ± 56 |
| First come, first served | 95.3 ± 1.0 | 4.49 | 16.5 | 2,524 ± 77 |

Table: EDF with different allowances for unannounced arrivals, and first come first served, on the baseline schedule (200 days, `results/exp1_edf_slack_sweep.csv`).
