# Video script: Staffing the Ramp (10 minutes)

INDENG 174 final video. Luca Caviness and Patrick Yeh. Format: screen capture of slides with voice-over,
plus one short terminal clip.

**How to use this file**
- Each segment has a time budget, a suggested speaker, what goes on the slide, and the narration.
  The speaker split is only a suggestion; swap freely.
- Narration is written for about 140 words per minute. The parts already written come to about 8.5 minutes (1,180 words),
  which leaves about 1.5 minutes for the `[TEAM: ...]` parts. Time a read-through before filming.
- Every number below comes from `report/draft_report.md` (the draft results, seed 174). If code or
  `config.yaml` change before filming, rerun the experiments and `make_report_tables`, then update
  these numbers from `results/` (CLAUDE.md rule 5).
- `[TEAM: ...]` marks parts only we can say: our own story, challenges, takeaways and how the project
  fits the class. They are left blank on purpose.
- Figures are already in `results/`. Paste them into the slides as they are, or re-export them larger.

| # | Segment | Time | Running total |
|---|---|---|---|
| 1 | Title and hook | 0:25 | 0:25 |
| 2 | Why this problem | 0:40 | 1:05 |
| 3 | The system and the decision | 0:50 | 1:55 |
| 4 | Data | 0:55 | 2:50 |
| 5 | Model and course methods | 1:05 | 3:55 |
| 6 | Validation | 0:35 | 4:30 |
| 7 | Baseline and dispatch rule | 0:45 | 5:15 |
| 8 | SIPP versus simulation | 0:40 | 5:55 |
| 9 | Shift optimisation | 1:10 | 7:05 |
| 10 | Sensitivity and a robust schedule | 1:00 | 8:05 |
| 11 | Recommendation and limits | 0:45 | 8:50 |
| 12 | Challenges, takeaways, class fit | 0:55 | 9:45 |
| 13 | Close | 0:15 | 10:00 |

---

## 1. Title and hook (0:00–0:25) · Patrick

**Slide:** "Staffing the Ramp: A Simulation of FBO Line Service at Oakland North Field".
INDENG 174, Luca Caviness and Patrick Yeh. Small subtitle: "Same four technicians: 65% to 97% on
time, depending only on when their shifts start."

**Narration:**
> Hi, we're Luca and Patrick, and this is our INDENG 174 project: a simulation of line service at a
> fixed-base operator on Oakland's North Field. Here is the result that surprised us most. With the
> same four technicians, between 65 and 97 percent of departures are ready on time, and the only
> thing that changes is when their shifts start. Over the next ten minutes we'll show how we got
> there.

## 2. Why this problem (0:25–1:05) · Luca

**Slide:** a photo of North Field or of Luca's plane, if we have one of our own. Two lines:
"Users: FBO line managers" and "Felt by: pilots waiting on the ramp".

**Narration:** (based on the motivation paragraph in our Word draft)
> We chose this problem because I fly. I've been flying for five years, I recently earned my
> instrument rating, and I usually fly small four-seat planes out of North Field, the
> general-aviation side of Oakland Airport.
> [TEAM: Luca's specific example: how long he waited, what time of day, what it cost him.]
> The people who would use our answer are FBO line managers, who decide when technicians work and how
> many fuel trucks to run. Pilots like me would notice the result as less time waiting on the ramp.

## 3. The system and the decision (1:05–1:55) · Patrick

**Slide:** a simple diagram. On the left, two inputs:
"Random arrivals → park (10–15 min)" and "Scheduled departures → fuel / tow by departure time".
In the middle, a shared pool: "Technicians (8-hour shifts)" and "Fuel trucks: Jet-A, 100LL".
On the right: "Headline metric: % of departures on time" and "Secondary: arrival wait to park".

**Narration:**
> An FBO parks, fuels and tows business and general-aviation aircraft. Line technicians have two
> kinds of work. Arriving aircraft show up at random and need to be marshaled and parked, which takes
> 10 to 15 minutes. Departing aircraft request fuel or a tow from the hangar ahead of time, and that
> work has a hard deadline: the departure time. A fueling job also needs a technician and a truck
> with the right fuel, Jet-A or avgas, at the same time.
>
> The decision is how many technicians to start on each 8-hour shift, and how many trucks of each
> fuel type to run, at the lowest cost. Our main measure is the share of departures that are ready
> on time. The secondary measure is how long an arriving aircraft waits to be parked.

## 4. Data (1:55–2:50) · Luca

**Slide:** left half, the funnel: "35,666 arrivals and 35,299 departures at KOAK, May–Oct 2026
(OpenSky)" → "drop airline and cargo, helicopters, JSX" → "10,738 GA and business arrivals, 10,523
departures". Right half, the hourly arrival profile (a chart of `results/data_profile.json`, or
just the numbers) and a callout: "Daily counts: variance/mean = 1.59".

**Narration:**
> Our data comes from the OpenSky Network, which collects ADS-B signals from aircraft. We pulled six
> months of flights at Oakland and dropped airline and cargo traffic, which uses the South Field.
> That leaves about 59 general-aviation and business arrivals on a weekday, and we assume our FBO
> gets half of them.
>
> The data gave us the hourly pattern, with a peak from 11 AM to 6 PM, the aircraft mix, and one
> less obvious finding. For a Poisson process the variance of the daily count equals its mean; here
> it was 1.59 times the mean, so some days are simply busier. We model that with a random daily
> multiplier on the arrival rate, which keeps arrivals Poisson within a day.

## 5. Model and course methods (2:50–3:55) · Patrick

**Slide:** four boxes, each with the file it lives in:
- "Thinning: arrivals and departures as non-homogeneous Poisson processes" (`src/arrivals.py`)
- "Inversion: exponential, uniform, truncated-exponential lead times" (`src/variates.py`)
- "Acceptance–rejection: gallons from a truncated gamma" (`src/variates.py`)
- "Event-list DES: a heap of job-ready, job-done and hourly shift-change events" (`src/simulator.py`)

Footer: "Written by hand. No SimPy, no library samplers; only Uniform(0,1) from NumPy."

**Narration:**
> We wrote every course method by hand. Arrivals are generated by thinning: draw candidates at the
> peak rate and keep each with probability lambda of t over lambda max. Service and lead times use
> inversion. Fuel quantities follow a truncated gamma with no closed-form inverse, so we use
> acceptance–rejection.
>
> The simulator is an event list: jobs becoming available, jobs finishing, and hourly shift changes.
> Whenever a technician is free, the dispatcher picks the waiting job with the earliest deadline, and
> a fuel job starts only if a truck of the right type is free.
>
> And all of a day's randomness is generated before the staffing is known, so every schedule faces
> exactly the same days. That's common random numbers, and we compare schedules day by day.

## 6. Validation (3:55–4:30) · Luca

**Slide:** a checklist: "Thinning matches ∫λ(t) in all 24 hours", "KS / chi-square tests on every
generator", "M/M/k matches Erlang C at 4 settings", "Little's law holds", "Edge cases: zero arrivals,
one truck, shift handover", "22 tests pass".

**Screen clip (about 10 seconds):** terminal in the repo running `.venv/bin/python -m pytest -q`,
ending on "22 passed". Recreate `.venv` first (README → Setup); right now there is no `.venv` in the
repo folder.

**Narration:**
> Before trusting any result, we checked the model against what we can compute exactly. Thinning
> reproduces the expected count in every hour. Each random-variate generator passes a
> Kolmogorov–Smirnov or chi-square test. With the simulator reduced to a plain M/M/k queue, the
> waiting probability and mean wait match the Erlang C formulas, and Little's law holds. The whole
> suite is 22 tests, and it runs before every experiment.

## 7. Baseline and dispatch rule (4:30–5:15) · Patrick

**Slide:** `results/exp1_staffing_vs_load.png` (techs on shift vs. offered load), with three numbers
beside it: "98.8% on time", "35% technician utilisation", "$2,346 / day".

**Narration:**
> Our assumed baseline is two technicians at 6 AM, two at 2 PM, one overnight, two Jet-A trucks and
> one avgas truck. Over 200 simulated weekdays, 98.8 percent of departures are on time, but
> technicians are busy only 35 percent of the time.
>
> The dispatch rule matters too. We gave arrivals a 15-minute deadline, so a parking job always
> outranks a departure due in 40 minutes, and in the afternoon peak departure jobs kept getting
> pushed back. Plain first-come-first-served did slightly better.

## 8. SIPP versus simulation (5:15–5:55) · Luca

**Slide:** `results/exp2a_sipp_vs_sim.png`, and a three-row table:
SIPP hourly (51 tech-hours, $2,720/day), SIPP with 8-hour shifts (56 tech-hours, $2,937/day),
baseline (40 tech-hours, $2,346/day).

**Narration:**
> The textbook shortcut is SIPP: treat each hour as its own steady-state queue and staff it to a
> target. In our model SIPP doesn't miss; it overshoots. In 8-hour shifts it needs seven technicians
> and costs about 600 dollars a day more than the baseline, because rounding up adds a lot of
> capacity when there are so few servers. Lagged SIPP changed nothing, since our jobs are short
> compared with an hour. With jobs four times longer it did help, as Green, Kolesar and Whitt
> predict.

## 9. Shift optimisation (5:55–7:05) · Patrick

**Slide A:** `results/exp3_cost_vs_ontime.png` (every evaluated schedule, cost vs. on-time share,
with the 95% target line and the circled minimum).

**Slide B:** `results/exp3_staffing.png` (optimised vs. baseline staffing over the day), plus a
two-row comparison on fresh hold-out days:
"Optimum 06/10/14/22, 1 Jet-A: 96.5% on time, $2,045/day" and
"Baseline 06×2/14×2/22, 2 Jet-A: 99.2% on time, $2,312/day".

**Narration:**
> Next we searched for the cheapest schedule with at least 95 percent of departures on time. We
> enumerated every shift pattern for each truck fleet, with a cost bound to stop once more
> technicians could no longer win, so the result is exact for the sampled days.
>
> [Slide A] Each dot is a schedule. Three technicians reach only 65 percent. Four range from 65 to 97
> percent depending only on start times, and just five patterns clear the target.
>
> [Slide B] The winner: four technicians starting at 6, 10, 2 PM and 10 PM, with one Jet-A truck. The
> 10 AM shift bridges the afternoon peak. A search winner is flattered by the days it was picked on,
> so we re-ran it on 200 fresh days: 96.5 percent on time, saving 267 dollars a day. The price is
> about one late departure a day instead of one every four days.

## 10. Sensitivity and a robust schedule (7:05–8:05) · Luca

**Slide A:** `results/exp4_on_time.png` (on-time share by scenario for each schedule).

**Slide B:** table from `results/exp4b_robust.csv`, columns "Staggered five" and "Baseline", rows:
base weekday, demand ±20%, JSX, more variable days, weekend, and the two failures (longer jet
fueling, event day) shown in grey.

**Narration:**
> Then we stress-tested it: demand up or down 20 percent, more variable days, weekends, slower jet
> fueling, a busy event day, and our FBO also fueling JSX, the charter airline on the North Field.
>
> [Slide A] The four-technician optimum is fragile. Twenty percent more demand drops it to 93
> percent; taking on JSX drops it to 88.
>
> [Slide B] Re-optimising each scenario, one shape kept coming back: five technicians starting at 6,
> 8, noon, 2 PM and 10 PM. As a fixed schedule it matches the baseline's on-time share in six of the
> eight scenarios, with one truck fewer, for 150 to 250 dollars a day less. It doesn't fix slower jet
> fueling, where one Jet-A truck is the bottleneck, or event days, which need more people.

## 11. Recommendation and limits (8:05–8:50) · Patrick

**Slide:** two columns.
Left, "What the model says": "Timing beats headcount"; "Recommend: 5 techs at 06/08/12/14/22,
one truck of each fuel"; "Plan event days separately"; "Dispatch rule is a free lever".
Right, "What could change it": "50% market share assumed"; "Service times, fuel amounts, costs
assumed"; "OpenSky undercounts aircraft without ADS-B"; "No extra tasks (GPU, lav, crew cars)".

**Narration:**
> So what would we tell an FBO manager? When shifts start matters more than how many technicians you
> hire. If we had to pick one schedule today, it would be the staggered five, with one truck of each
> fuel type: about a hundred dollars a day more than the lean optimum, but it holds up when things
> change. Event days need their own plan.
>
> The limits are real. The traffic comes from data, but the market share, service times, fuel
> amounts and costs are assumptions, and the 200-dollar late penalty together with the 95 percent
> target decides whether four or five technicians is right. With real numbers from an FBO, the
> same code would give a firmer answer.

## 12. Challenges, takeaways, class fit (8:50–9:45) · both

**Slide:** our own three headings: "What was hard", "What we learned", "Where it came from in
INDENG 174".

**Narration:**
> [TEAM: challenges we ran into and how we dealt with them.]
>
> [TEAM: takeaways. What we learned from doing this.]
>
> [TEAM: how the project fits the class: which lectures each method came from and what we had to
> extend beyond them.]

## 13. Close (9:45–10:00) · Luca

**Slide:** "Thank you". Repository link and run instructions ("see README: `pytest`, then
`scripts.exp1`–`exp4b`"). Small print: "Flight data: OpenSky Network (Schäfer et al., 2014)". Add
an AI-use note if the course asks for one in the video; it is already in the report.

**Narration:**
> Everything in this video can be regenerated from the repository with fixed seeds, and the README
> lists the commands. Thanks for watching.

---

## Before filming

- [ ] Fill in the `[TEAM: ...]` parts and time a full read-through. If it runs long, cut the last two
      sentences of segment 8 (lagged SIPP) or the dispatch-rule paragraph of segment 7 first.
- [ ] Check every number against the final `results/` files and the final report.
- [ ] Recreate `.venv` and rehearse the `pytest` clip.
- [ ] Use only our own photos (or freely licensed ones with credit) on slide 2.
- [ ] Put the OpenSky citation on a slide; their terms of use require it.
