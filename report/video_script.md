# Video script: Staffing the Ramp (10 minutes, hard cap)

INDENG 174 final video, due Wed Dec 16, 2026, 11:00 PM PT. Luca Caviness and Patrick Yeh.
PowerPoint slides in Berkeley colors, recorded with a webcam inset, plus one short terminal clip.

## Status (13 Dec 2026)

| Part | State |
|---|---|
| Structure, timing, slide plan, photos, design | Done (this file) |
| Model, data, methods, validation narration | Done; follows Luca's model changes D-31 to D-38 |
| Challenges, takeaways, class fit (segment 14) | **Drafted by Claude at Patrick's request. Both of us must read it, reword it in our own voice and agree to it.** CLAUDE.md rule 7 says these sections are ours; this draft only uses facts already recorded in `DECISIONS.md`, the commit history and the lecture slides. |
| Luca's waiting story (segment 2) | **Luca to supply.** The placeholder text is taken from his paragraph in `report/final_report.md`. |
| Results narration (segments 8–13) | **Waiting for Luca's full rerun.** The model changed on 13 Dec (D-31 to D-38). Only Experiment 5 has been rerun; Experiments 1–4, 6 and 7 still hold old-model numbers. Every `[RERUN: ...]` names the file the number comes from. |
| Naming the FBOs | **Waiting for Luca.** His motivation paragraph names Kaiser Air and Signature. Until he confirms, the script names them nowhere. |

## Production decisions

- **Slides:** PowerPoint, 16:9, Berkeley styling (see "Slide design").
- **Speakers:** alternate, as marked on each segment.
- **Webcam:** whoever is speaking appears in a webcam inset in the bottom-right corner (see "Recording").
- **Test clip:** yes, in segment 7.
- **Closing slide:** shows the repository link.
- **AI-use note:** not needed in the video (it is in the report).
- **Length:** hard cap 10:00. The spoken parts are budgeted at about **9:15**, which leaves about
  45 seconds for slide changes and pauses. Narration is written for about 140 words per minute. Time
  a full read-through once the `[RERUN]` and `[LUCA]` parts are filled in.

## Timing

| # | Segment | Speaker | Time | Ends at |
|---|---|---|---|---|
| 1 | Title and hook | Patrick | 0:20 | 0:20 |
| 2 | Why this problem | Luca | 0:40 | 1:00 |
| 3 | The system and the decision | Patrick | 0:50 | 1:50 |
| 4 | Data | Luca | 0:45 | 2:35 |
| 5 | What the ramp taught the model | Patrick | 0:45 | 3:20 |
| 6 | Course methods | Luca | 0:50 | 4:10 |
| 7 | Validation (with test clip) | Patrick | 0:30 | 4:40 |
| 8 | Baseline | Luca | 0:30 | 5:10 |
| 9 | Dispatch rule and SIPP | Patrick | 0:40 | 5:50 |
| 10 | Cheapest schedule that meets the targets | Luca | 0:50 | 6:40 |
| 11 | The price of service | Patrick | 0:35 | 7:15 |
| 12 | Sensitivity and a robust schedule | Luca | 0:45 | 8:00 |
| 13 | Recommendation and limits | Patrick | 0:35 | 8:35 |
| 14 | Challenges, takeaways, class fit | both | 1:05 | 9:40 |
| 15 | Close | Luca | 0:15 | 9:55 |

The budgets add up to 9:55, which includes the pauses; at 140 words per minute the narration itself
takes about 9:15.

---

## Segments

### 1. Title and hook (0:00–0:20) · Patrick

**Slide:** title "Staffing the Ramp", subtitle "A simulation of FBO line service at Oakland North
Field". "INDENG 174 · Luca Caviness and Patrick Yeh · December 2026". Background or right half:
**team photo [TEAM SUPPLIES]**.

**Narration:**
> Hi, we're Patrick and Luca. Recently Luca waited half an hour on the ramp at Oakland for a fuel
> truck. Our project asks how a fixed-base operator, or FBO, should schedule its line technicians and
> fuel trucks so that happens less, and we answer it with a simulation built on six months of real
> flight data.

### 2. Why this problem (0:20–1:00) · Luca

**Slide:** **Luca's plane and Luca in the cockpit [TEAM SUPPLIES]**. One line: "Users: FBO line
managers. Felt by: pilots on the ramp."

**Narration:** `[LUCA: replace with your own story. Placeholder drafted from your paragraph in final_report.md:]`
> I've been flying for five years and recently earned my instrument rating. I fly small four-seat
> planes out of North Field, the general-aviation side of Oakland Airport. There's no self-serve
> fuel there: a truck from one of the FBOs brings it. Last week, around 6 PM, when fewer technicians
> were on duty, I waited 30 minutes for that truck. The people who would use our answer are FBO line
> managers, who decide when technicians work and how many trucks to run. Pilots like me would notice
> it as less time waiting.

### 3. The system and the decision (1:00–1:50) · Patrick

**Slide:** three photos in a row, each with a caption, all feeding one box labelled
"Technicians (8-hour shifts) + fuel trucks (Jet-A, 100LL)":
- "Arrivals: meet and park" (photo S2, marshaller)
- "Fuel: a tech AND a truck" (photo S3, fueling from a truck)
- "Departures: fuel or tow before the deadline" (photo S5, tow)

Bottom strip: "Targets: 95% of departures on time · 90% of called-ahead arrivals met within 5 min ·
90% of unannounced arrivals within 10 min".

**Narration:**
> An FBO parks, fuels and tows private and business aircraft. Its line technicians have two kinds of
> work. Arriving aircraft land at random and need someone to meet them and park them. Departing
> aircraft ask ahead for fuel or a tow, and that work has a hard deadline: the departure time.
> Fueling also needs a truck with the right fuel, Jet-A or avgas, at the same moment as a technician.
>
> The decision is how many technicians to start on each 8-hour shift and how many trucks to run, at
> the lowest cost, while 95 percent of departures leave on time and arriving aircraft are met
> quickly.

### 4. Data (1:50–2:35) · Luca

**Slide:** left, photo S1 (aerial of KOAK) with two labels added: "North Field (general aviation)"
on the two parallel runways in the middle, "South Field (airlines, cargo)" on the long runway on
the right. Right, the funnel: "≈ 71,000 flights at KOAK, May–Oct 2026 (OpenSky)" → "drop airline,
cargo, helicopters, JSX" → "≈ 59 GA and business arrivals per weekday". Callout: "Daily counts:
variance = 1.59 × mean".

**Narration:**
> Our data comes from the OpenSky Network, which collects the ADS-B signals aircraft broadcast. We
> pulled six months of flights at Oakland and dropped airline and cargo traffic, which uses South
> Field. That leaves about 59 private and business arrivals on a weekday; we assume our FBO gets half.
> The data gives us the hourly pattern and the aircraft mix. It also showed that daily counts vary
> more than a Poisson process allows, so each simulated day gets its own random busyness factor.

### 5. What the ramp taught the model (2:35–3:20) · Patrick

**Slide:** `results/fig_timelines.png` (Luca's job-timeline diagram), with four short labels:
"Jets call ahead → tech waits at the spot", "Piston fuel: quick turn or later truck run",
"Old T-hangars: 10-min drive each way", "Wait cost weighted by fuel margin".

**Narration:**
> After the draft, we rebuilt the model around how the ramp really works, from Luca's experience as a
> customer there. Jets always call ahead, so a technician walks out and is waiting when they land.
> Small planes arrive unannounced, and their pilots can ask for fuel right away or let it come on a
> later truck run. Some small planes live at old hangars ten minutes' drive away. And because a jet
> buys far more fuel, a minute of a jet's waiting costs more than a minute of a Cessna's.

### 6. Course methods (3:20–4:10) · Luca

**Slide:** four boxes, each labelled with its file and lecture:
- "Thinning: time-varying arrivals" (`src/arrivals.py`, Lectures 9–10)
- "Inversion: exponential, uniform, lead times" (`src/variates.py`, Lectures 4–5)
- "Acceptance–rejection: gallons from a truncated gamma" (`src/variates.py`, Lectures 8–9)
- "Event-list simulation" (`src/simulator.py`, Lecture 12)

Footer: "All written by hand. NumPy supplies only Uniform(0,1) numbers."

**Narration:**
> Every course method is written by hand. Arrivals come from thinning: draw candidates at the peak
> rate and keep each one with probability lambda of t over lambda max. Service and lead times use
> inversion. Fuel quantities follow a truncated gamma with no closed-form inverse, so we use
> acceptance–rejection. The simulator is an event list, and a dispatcher hands the most urgent job to
> the next free technician; a fuel job starts only if a matching truck is free. All of a day's
> randomness is drawn before staffing is known, so every schedule faces exactly the same days:
> common random numbers.

### 7. Validation (4:10–4:40) · Patrick

**Slide:** checklist: "Thinning matches ∫λ(t) in all 24 hours" · "K-S and chi-square tests on every
generator" · "M/M/k matches Erlang C" · "Little's law" · "Call-ahead and reservation logic" ·
"`[RERUN: test count]` tests pass".

**Screen clip (about 8 seconds):** cut to the terminal in the repo running
`.venv/bin/python -m pytest -q`, ending on "`N` passed". Luca's branch currently has 28 tests;
use whatever the final count is. Recreate `.venv` first (README → Setup).

**Narration:**
> Before trusting any result, we test the model against things we can compute exactly. Thinning
> reproduces the expected count in every hour, every generator passes a goodness-of-fit test, and
> reduced to a plain M/M/k queue, the simulator matches the Erlang C formulas. The whole suite runs
> before every experiment.

### 8. Baseline (4:40–5:10) · Luca

**Slide:** `[RERUN: results/exp1_staffing_vs_load.png]` (techs on shift against offered work by
hour), with three numbers: on-time %, technician utilisation, cost per day
(`results/exp1_baseline_metrics.csv`).

**Narration:** `[RERUN: confirm the baseline schedule in config.yaml and fill in from exp1]`
> We start from an assumed baseline: two technicians at 6 AM, two at 2 PM and one overnight. On 200
> simulated weekdays it gets [RERUN] percent of departures out on time, but technicians are busy only
> [RERUN] percent of the time. [RERUN: one sentence on where it falls short, e.g. which arrival target
> it misses and at what hours, from `results/exp1_hourly.csv`.]

### 9. Dispatch rule and SIPP (5:10–5:50) · Patrick

**Slide:** left, a small table from `results/exp5_dispatch.csv` (already rerun on the new model;
hold-out days):

| Rule | On time | Cost/day |
|---|---|---|
| Deadline first, arrival slack 15 min | 98.2% | $2,522 |
| Deadline first, arrival slack 60 min (chosen, D-38) | 98.9% | $2,483 |
| First come, first served | 98.4% | $2,517 |

Right, `[RERUN: results/exp2a_sipp_vs_sim.png]` with SIPP's technician-hours and cost.

**Narration:**
> Which job should a free technician take first? We searched for the best schedule under four rules.
> The winner treats an unannounced arrival as due an hour after it lands and does all work in deadline
> order. It is 39 dollars a day cheaper than a 15-minute deadline, plus or minus 15, on the same days.
> We also tried the textbook shortcut, SIPP, which staffs each hour as its own queue.
> [RERUN: one sentence on how SIPP compares, from `results/exp2_requirements.csv` and
> `results/exp2a_metrics.csv`.]

### 10. Cheapest schedule that meets the targets (5:50–6:40) · Luca

**Slide A:** `[RERUN: results/exp3_cost_vs_ontime.png]` (every evaluated schedule, cost against
on-time share).
**Slide B:** `[RERUN: results/fig_schedules.png]` (optimum against baseline staffing over the day),
plus the optimum's hold-out numbers from `results/exp3_top10_holdout.csv`.

**Narration:** `[RERUN: fill from exp3. Experiment 5 currently gives the six-tech schedule below; confirm it.]`
> We searched every shift pattern and truck fleet, and used a cost lower bound to stop once adding
> technicians could no longer win, so the result is the exact optimum for the sampled days.
>
> [Slide A] No schedule with five or fewer technicians meets both targets.
>
> [Slide B] The cheapest has six technicians, starting at 6, 7, 10, 1 PM, 2 PM and 10 PM, with one
> truck of each fuel. A search winner looks better on the days it was picked from, so we re-ran it on
> 200 fresh days: [RERUN] percent on time at [RERUN] dollars a day.

### 11. The price of service (6:40–7:15) · Patrick

**Slide:** `[RERUN: the Experiment 6 figure]`: minimum daily cost for each combination of on-time
target and arrival-wait target (`results/exp6_*.csv`).

**Narration:** `[RERUN: fill from exp6]`
> The targets themselves are a business choice, so we priced them. Every schedule is simulated once,
> and then re-scored under each combination of targets. [RERUN: one sentence on the most expensive
> target, for example what it costs to hold small planes to the jet standard.] [RERUN: one sentence on
> how much the late-departure penalty changes the answer.]

### 12. Sensitivity and a robust schedule (7:15–8:00) · Luca

**Slide A:** `[RERUN: results/exp4_on_time.png]` (on-time share by scenario).
**Slide B:** `[RERUN]` table from the Experiment 7 output: the robust schedule against the optimum in
each scenario.

**Narration:** `[RERUN: fill from exp4 and exp7]`
> Then we stress-tested it: demand up or down 20 percent, more variable days, weekends, slower jet
> fueling, a busy event day, and our FBO also fueling JSX, the charter airline on North Field.
> [RERUN: one sentence on where the optimum breaks.] Instead of picking a robust schedule by eye, we
> searched for the cheapest one that meets both targets in every scenario except the event day.
> [RERUN: that schedule, its extra cost over the optimum, and what the event day needs.]

### 13. Recommendation and limits (8:00–8:35) · Patrick

**Slide:** two columns. Left, "What we'd tell an FBO": `[RERUN: 3 bullets]`. Right, "What could
change it": "50% market share assumed" · "Service times, fuel amounts, costs assumed" · "OpenSky
undercounts aircraft without ADS-B" · "Extra tasks left out (ground power, lavs, crew cars)".

**Narration:** `[RERUN: first two sentences]`
> So what would we tell a line manager? [RERUN: recommended schedule and why.] [RERUN: event days.]
> The limits are real. The traffic comes from data, but the market share, service times, fuel amounts
> and costs are assumptions. With real numbers from an FBO, the same code would give a firmer answer.

### 14. Challenges, takeaways, class fit (8:35–9:40) · both

`[DRAFT BY CLAUDE: Luca and Patrick to reword and agree. Everything here comes from DECISIONS.md, the
commit history or the lecture slides; nothing about how we felt is invented.]`

**Slide A, "What was hard":** "Separating GA from airline traffic" · "A validation false alarm" ·
"Making the model match the ramp".
**Slide B, "Where it came from in INDENG 174":** the class-fit table below, with the "beyond the
course" row highlighted.

**Narration, Patrick (challenges):**
> Three things were hard. First, the data: OpenSky doesn't say who's an airline, so we filtered by
> callsign and aircraft type, and we couldn't find out who fuels JSX, so it became a scenario.
> Second, one of our eight M/M/k checks failed at first. It was a multiple-comparisons effect, not a
> bug: with Bonferroni intervals and more replications it went away. Third, holding every arrival to
> five minutes pushed staffing way up, so we tiered the target by whether the pilot called ahead.

**Narration, Luca (takeaways and class fit):** `[RERUN: "four to six" assumes Experiment 3 confirms six]`
> What we learned: the input model drove the answer more than any statistics did. Knowing how the
> ramp works moved the optimum from four technicians to six. And a search winner is always
> optimistic, so we judge it on fresh days. That's sample average approximation from Lecture 17. The
> slide shows where every other method came from, lecture by lecture.

**Class-fit table for Slide B** (lecture numbers are from the files in `174 Lectures/`):

| Method in our project | Where in the code | Lecture |
|---|---|---|
| Inversion (exponential, uniform, truncated exponential, discrete choices) | `src/variates.py` | 4, 5 |
| Poisson process from exponential gaps | `src/arrivals.py` | 4, 5 |
| Queueing models (M/M/1, M/M/k, time-varying arrivals) as a check on the simulator | `tests/` | 6, 7 |
| Simulating a multi-server queue with one waiting line | `src/simulator.py` | 8 |
| Acceptance–rejection (truncated gamma gallons, daily multiplier) | `src/variates.py` | 8, 9 |
| Thinning for a time-inhomogeneous Poisson process | `src/arrivals.py` | 9, 10 |
| Confidence intervals and number of replications for a target half-width | `src/analysis.py` | 5–7, 10, 11 |
| Input modeling with data, K-S and chi-square tests | `src/data_checks.py`, `tests/` | 11 |
| Input modeling without data, model risk, sensitivity | `config.yaml`, Experiment 4 | 12, 13 |
| Discrete-event simulation (clock jumps from event to event) | `src/simulator.py` | 12 |
| Rough-cut queueing model for staffing first, then simulate (call-center example) | SIPP, Experiment 2 | 13 |
| Comparing scenarios with confidence intervals on the difference | `src/analysis.py` (paired differences) | 13, 14 |
| Optimization via simulation over many discrete designs | `src/search.py` | 13–15 |
| Common random numbers | `src/demand.py` | 15, 17 |
| Sample average approximation: optimize on fixed streams, validate on fresh ones, optimistic bias | search vs. hold-out replications | 17 |
| **Beyond the course:** SIPP and lagged SIPP (Green, Kolesar and Whitt 2007), Erlang C, a random daily rate (doubly stochastic arrivals), jobs with deadlines that need two resources at once, call-ahead reservations, and exact enumeration with a cost bound | `src/sipp.py`, `src/simulator.py`, `src/search.py` | none |

### 15. Close (9:40–9:55) · Luca

**Slide:** "Thank you". Repository: **github.com/lucaviness/fbo-sim** ("README: run `pytest`, then
`sh run_all.sh`"). Small print: "Flight data: OpenSky Network (Schäfer et al., 2014)" and the photo
credits (see below). Team photo **[TEAM SUPPLIES]** if not used on slide 1.

**Narration:**
> Every number in this video can be regenerated from our repository with fixed seeds; the README has
> the commands. Thanks for watching.

---

## Photos and figures

### Supplied by us

| Slide | Photo |
|---|---|
| 1 (title) and 15 (close) | Photos of Luca and Patrick |
| 2 | Luca's plane; Luca in the cockpit |

### Sourced (all freely licensed; checked by eye: no prominent company logo, no identifiable face)

Credit every photo, at least on the closing slide; CC BY and CC BY-SA ask for the author, the
licence and a link. Download the full-size file from the page link.

| ID | Use | What it shows | File page | Licence | Credit line |
|---|---|---|---|---|---|
| S1 | Slide 4 | Aerial of Oakland airport from an airliner window: North Field's two parallel runways in the middle, South Field's long runway on the right | [Aerial_view_of_KOAK_airport_on_Bay_Farm_Island.jpg](https://commons.wikimedia.org/wiki/File:Aerial_view_of_KOAK_airport_on_Bay_Farm_Island.jpg) | CC BY-SA 4.0 | Mliu92, CC BY-SA 4.0, via Wikimedia Commons. Crop off the engine cowling at the bottom. |
| S2 | Slide 3, arrivals | Marshaller with paddles guiding a Cessna Citation business jet; seen from behind | [Aircraft_marshaller_TN_01.jpg](https://commons.wikimedia.org/wiki/File:Aircraft_marshaller_TN_01.jpg) | CC BY-SA 4.0 | Monaam Ben Fredj, CC BY-SA 4.0, via Wikimedia Commons |
| S3 | Slide 3, fueling | Single-engine Cessna (P210 with turbine conversion) fueled by hose from a fuel truck; the fueler stands on a ladder, far away. Small Air BP sticker on the truck. | [Cessna_P210N_Refueling.JPG](https://commons.wikimedia.org/wiki/File:Cessna_P210N_Refueling.JPG) | CC BY-SA 4.0 | TeWeBs, CC BY-SA 4.0, via Wikimedia Commons |
| S4 | Optional, slide 3 or 5 | Jet-A truck (marked "JET A1") parked next to business jets | [St._Gallen-Altenrhein_Airport_M-ECJI_(16804170401).jpg](https://commons.wikimedia.org/wiki/File:St._Gallen-Altenrhein_Airport_M-ECJI_(16804170401).jpg) | CC BY 2.0 | Kecko, CC BY 2.0, via Wikimedia Commons |
| S5 | Slide 3, departures/tow | Cessna 172 being towed by a 4x4 with a tow bar; one ground crew member walking alongside | [F-GIRQ_CESSNA_172_R_towed_(2).jpg](https://commons.wikimedia.org/wiki/File:F-GIRQ_CESSNA_172_R_towed_(2).jpg) | CC BY-SA 4.0 | Kakoula10, CC BY-SA 4.0, via Wikimedia Commons |

Rejected: `Shell_Refueller.JPG` (the whole photo is a Shell logo) and `Berkeley-Airport_Fuel.jpg`
(identifiable face, Shell cap, and a self-serve pump, not a truck). No freely licensed photo of
North Field from the ground turned up; if one of us takes one, it could replace S1.

### Figures from the repository

`fig_timelines.png` and `fig_schedules.png` are on Luca's `final-report` branch. Everything marked
`[RERUN]` must be taken from `results/` after `sh run_all.sh`.

| Slide | Figure |
|---|---|
| 5 | `results/fig_timelines.png` |
| 8 | `results/exp1_staffing_vs_load.png` `[RERUN]` |
| 9 | `results/exp5_dispatch.csv` (table), `results/exp2a_sipp_vs_sim.png` `[RERUN]` |
| 10 | `results/exp3_cost_vs_ontime.png`, `results/fig_schedules.png` `[RERUN]` |
| 11 | Experiment 6 figure `[RERUN]` |
| 12 | `results/exp4_on_time.png`, Experiment 7 table `[RERUN]` |

Luca's branch now also makes 300-dpi PNGs and vector PDFs. Use the PNGs in PowerPoint.

## Slide design (Berkeley styling)

- **Template:** use the official UC Berkeley PowerPoint template from brand.berkeley.edu if one is
  available to students, together with its fonts. Otherwise use a plain white template with the
  colors below. Don't add the university seal or logo unless the template already has it.
- **Colors** (brand.berkeley.edu): Berkeley Blue `#002676` for title bars and headings, California
  Gold `#FDB515` for one highlight per slide (the number or row that matters), white backgrounds,
  dark gray body text. Gold text on white is hard to read: use gold as a fill or underline, not for
  text.
- **Charts:** Luca's figures use a restrained palette and can stay as they are. Don't recolor them.
- **Text:** at most about 15 words of text per slide besides chart labels. The narration carries the
  detail.
- **Webcam space:** leave the bottom-right corner (about 22% of the width, 25% of the height) empty on
  every slide.

## Recording

- **Tool:** PowerPoint → Record → "Record from start" with the camera on. PowerPoint records voice,
  webcam and timing per slide, which makes it easy to re-record one segment. Export with
  File → Export → Create a Video (1080p).
- **Two speakers:** each person records their own segments with their own webcam (PowerPoint keeps
  each slide's recording separately), or both sit at one machine and the speaker moves into the
  camera.
- **Test clip:** record the terminal separately (macOS: Cmd-Shift-5 → record a portion of the
  screen), large font, then insert it on the segment 7 slide as a video that plays automatically.
- **Hard cap:** after export, check that the length is under 10:00. If it runs long, cut in this
  order: the SIPP sentences in segment 9, the second `[RERUN]` sentence of segment 11, the
  "rebuilt the model" opening sentence of segment 5.

## Before filming

- [ ] Luca: confirm or rewrite segment 2, and decide whether to name the two FBOs.
- [ ] Luca: finish `sh run_all.sh`; then fill every `[RERUN]` from `results/` and the final report.
- [ ] Both: reword segment 14 in our own words and agree to it.
- [ ] Supply photos for slides 1, 2 and 15.
- [ ] Download S1–S5 at full size and put the credits on the closing slide.
- [ ] Recreate `.venv` and rehearse the `pytest` clip.
- [ ] Time a full read-through (spoken parts must stay under about 9:15).
