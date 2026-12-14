# Video script: Staffing the Ramp (10 minutes, hard cap)

INDENG 174 final video, due Wed Dec 16, 2026, 11:00 PM PT. Luca Caviness and Patrick Yeh.
PowerPoint slides in Berkeley colors, recorded with a webcam inset, plus one short terminal clip.

## Status (13 Dec 2026)

| Part | State |
|---|---|
| Structure, timing, slide plan, photos, design | Done (this file) |
| Model, data, methods, validation narration | Done; follows Luca's model changes D-31 to D-38 |
| Challenges, takeaways, class fit (segment 14) | **Drafted by Claude at Patrick's request. Both of us must read it, reword it in our own voice and agree to it.** Now budgeted 0:55 to make room for the animation (segment 10b): about 130 words, so trim roughly 15 when rewording. CLAUDE.md rule 7 says these sections are ours; this draft only uses facts already recorded in `DECISIONS.md`, the commit history and the lecture slides. |
| Luca's waiting story (segment 2) | Matches the final report's wording ("I've waited 30 minutes"). Luca to say it in his own words. |
| Results narration (segments 8–13) | **Filled from the final rerun (13 Dec).** Numbers match `report/final_report.md` and `results/`. One sentence in segment 12 (event day) to confirm when Experiment 4 finishes. New segment 10b plays the same-day animation. |
| Naming the FBOs | Resolved: the final report names Kaiser Air and Signature. The script still doesn't need to. |

## Production decisions

- **Slides:** PowerPoint, 16:9, Berkeley styling (see "Slide design").
- **Speakers:** alternate, as marked on each segment.
- **Webcam:** whoever is speaking appears in a webcam inset in the bottom-right corner (see "Recording").
- **Test clip:** yes, in segment 7.
- **Closing slide:** shows the repository link.
- **AI-use note:** not needed in the video (it is in the report).
- **Length:** hard cap 10:00. The spoken parts are budgeted at about **9:15**, which leaves about
  45 seconds for slide changes and pauses. Narration is written for about 140 words per minute. Time
  a full read-through.

## Timing

| # | Segment | Speaker | Time | Ends at |
|---|---|---|---|---|
| 1 | Title and hook | Patrick | 0:20 | 0:20 |
| 2 | Why this problem | Luca | 0:40 | 1:00 |
| 3 | The system and the decision | Patrick | 0:50 | 1:50 |
| 4 | Data | Luca | 0:45 | 2:35 |
| 5 | What the ramp taught the model | Patrick | 0:45 | 3:20 |
| 6 | Course methods | Luca | 0:45 | 4:05 |
| 7 | Validation (with test clip) | Patrick | 0:30 | 4:35 |
| 8 | Baseline | Luca | 0:30 | 5:05 |
| 9 | Dispatch rule and SIPP | Patrick | 0:30 | 5:35 |
| 10 | Cheapest schedule that meets the targets | Luca | 0:50 | 6:25 |
| 10b | Same afternoon, two schedules (animation) | Patrick | 0:30 | 6:55 |
| 11 | The price of service | Patrick | 0:30 | 7:25 |
| 12 | Sensitivity and a robust schedule | Luca | 0:45 | 8:10 |
| 13 | Recommendation and limits | Patrick | 0:35 | 8:45 |
| 14 | Challenges, takeaways, class fit | both | 0:55 | 9:40 |
| 15 | Close | Luca | 0:15 | 9:55 |

The budgets add up to 9:55, which includes the pauses; at 140 words per minute the narration itself
takes about 9:15.

---

## Segments

### 1. Title and hook (0:00–0:20) · Patrick

**Slide:** title "Staffing the Ramp", subtitle "A simulation of FBO line service at Oakland Airport". "INDENG 174 · Luca Caviness and Patrick Yeh · December 2026". Background or right half:
**team photo [TEAM SUPPLIES]**.

**Narration:**
> Hi, we're Patrick and Luca. Luca has waited half an hour on the ramp at Oakland for a fuel
> truck. Our project asks how a fixed-base operator, or FBO, should schedule its line technicians and
> fuel trucks so that happens less, and we answer it with a simulation built on six months of real
> flight data.

### 2. Why this problem (0:20–1:00) · Luca

**Slide:** **Luca's plane and Luca in the cockpit [TEAM SUPPLIES]**. One line: "Users: FBO line
managers. Felt by: pilots on the ramp."

**Narration:** `[LUCA: replace with your own story. Placeholder drafted from your paragraph in final_report.md:]`
> I've been flying for five years and recently earned my instrument rating. I fly small four-seat
> planes out of North Field, the general-aviation side of Oakland Airport. There's no self-serve
> fuel there: a truck from one of the FBOs brings it. I've waited 30 minutes for that truck, around
> 6 PM, when fewer technicians were on duty. The people who would use our answer are FBO line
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

### 6. Course methods (3:20–4:05) · Luca

**Slide:** four boxes, each labelled with its file and lecture:
- "Thinning: time-varying arrivals" (`src/arrivals.py`, Lectures 9–10)
- "Inversion: exponential, uniform, lead times" (`src/variates.py`, Lectures 4–5)
- "Acceptance–rejection: gallons from a truncated gamma" (`src/variates.py`, Lectures 8–9)
- "Event-list simulation" (`src/simulator.py`, Lecture 12)

Footer: "Implemented from scratch: no simulation library. NumPy supplies only Uniform(0,1) numbers."

**Narration:**
> Every course method is implemented from scratch, with no simulation library. Arrivals come from thinning: draw candidates at the peak
> rate and keep each one with probability lambda of t over lambda max. Service and lead times use
> inversion. Fuel quantities follow a truncated gamma with no closed-form inverse, so we use
> acceptance–rejection. The simulator is an event list, and a dispatcher hands the most urgent job to
> the next free technician; a fuel job starts only if a matching truck is free. All of a day's
> randomness is drawn before staffing is known, so every schedule faces exactly the same days:
> common random numbers.

### 7. Validation (4:05–4:35) · Patrick

**Slide:** checklist: "Thinning matches ∫λ(t) in all 24 hours" · "K-S and chi-square tests on every
generator" · "M/M/k matches Erlang C" · "Little's law" · "Call-ahead and reservation logic" ·
"35 tests pass".

**Screen clip (about 8 seconds):** cut to the terminal in the repo running
`.venv/bin/python -m pytest -q`, ending on "35 passed" (about 25 seconds; speed it up in the edit). Recreate `.venv` first (README → Setup).

**Narration:**
> Before trusting any result, we test the model against things we can compute exactly. Thinning
> reproduces the expected count in every hour, every generator passes a goodness-of-fit test, and
> reduced to a plain M/M/k queue, the simulator matches the Erlang C formulas. The whole suite runs
> before every experiment.

### 8. Baseline (4:35–5:05) · Luca

**Slide:** `results/fig_hourly.png` (late departures and long arrival waits by hour; the light bars
are the baseline). Three numbers beside it: "96.1% on time · techs busy 41% · $2,471/day"
(`results/exp1_baseline_metrics.csv`).

**Narration:**
> We start from a plausible current schedule: two technicians at 6 AM, two at 2 PM, one overnight.
> On 200 simulated weekdays it gets 96 percent of departures out on time, and jets are met at the
> spot. But in the afternoon, a third to half of the small planes that arrive unannounced wait more
> than ten minutes.

### 9. Dispatch rule and SIPP (5:05–5:35) · Patrick

**Slide:** left, the dispatch table (`results/exp5_dispatch.csv`; hold-out days). Right, the SIPP
table (`results/exp2_*`, report Table 5).

| Rule | On time | Cost/day |
|---|---|---|
| Deadline first, arrivals due 15 min after landing | 98.2% | $2,522 |
| **Deadline first, arrivals due 60 min after landing** | **98.9%** | **$2,483** |
| First come, first served | 98.4% | $2,517 |

| Method | Tech-hours/day | Cost/day |
|---|---|---|
| SIPP, hourly headcount | 53 | $2,831 |
| SIPP, covered by 8-hour shifts | 56 | $2,961 |
| **Our optimum** | **48** | **$2,483** |

**Narration:**
> Which job should a free technician take first? Deadline order works best if an unannounced
> arrival counts as due an hour after landing; otherwise every arriving Cessna jumps ahead of
> departures about to run late. That choice is free. The textbook shortcut, SIPP, staffs each hour as
> its own queue: it meets the targets but costs 350 to 480 dollars a day more than our optimum.

### 10. Cheapest schedule that meets the targets (5:35–6:25) · Luca

**Slide A:** `results/exp3_cost_vs_ontime.png` (every schedule and truck fleet: cost against on-time
share, with the close-up of the target region).
**Slide B:** `results/fig_schedules.png` (baseline, recommended and robust: shifts, technicians on
duty, and the dashed busy-moments line). Highlight "06, 07, 10, 13, 14, 22 · 1 + 1 trucks ·
98.9% on time · $2,483/day".

**Narration:**
> [Slide A] We searched every shift pattern and truck fleet exactly, almost eleven thousand
> combinations, and a cost bound proves nothing bigger can win. Headcount alone decides little: four
> technicians range from 51 to 92 percent on time depending only on when they start.
>
> [Slide B] The cheapest schedule that meets all three targets has six technicians, starting at 6,
> 7, 10, 1, 2 and 10 at night, with one truck of each fuel. Its shape follows the dashed line, the
> arrivals needing someone at once on a busy day. On 200 fresh days: 98.9 percent on time, 61 dollars
> a day more than the baseline.

### 10b. Same afternoon, two schedules (6:25–6:55) · Patrick

**Slide:** full-screen video `results/anim_same_day.mp4` (31 s; made by
`scripts/anim_same_day.py`). Set it to play automatically. If time is tight, start it at 0:02.

**Narration:**
> Here's one busy afternoon, with the same aircraft in both panels; only the staffing differs. Watch
> the left side around three o'clock: with two technicians, planes stack up, six small planes wait
> more than ten minutes and one departure leaves late. On the right, the 1 and 2 PM starts overlap,
> and nobody waits more than ten.

(The day is picked by rule, not by eye: the 90th-percentile afternoon for the baseline among the 200
hold-out days.)

### 11. The price of service (6:55–7:25) · Patrick

**Slide:** `results/fig_service_price.png` (cheapest schedule for each arrival standard).

**Narration:**
> The targets are a business choice, so we priced them by re-scoring every schedule under other
> targets. The departure target and the late penalty barely matter. What sets the headcount is how
> fast unannounced small planes must be met. With no arrival target, five technicians do it for 2,225
> dollars a day. A ten-minute target needs a sixth, about 260 more. Holding them to the jets' five
> minutes needs a seventh.

### 12. Sensitivity and a robust schedule (7:25–8:10) · Luca

**Slide:** the Experiment 7 table (`results/exp7_robust.csv`, report Table 6): baseline,
recommended and robust schedules across the scenarios, on-time % and piston p90.

**Narration:** `[CHECK when Experiment 4 finishes: the event-day sentence]`
> Then we stress-tested it. With 20 percent less traffic the same shape still works. With 20 percent
> more, the cheapest schedule needs a seventh technician. Slower jet fueling needs a second jet
> truck, and on a busy event day no schedule we searched meets every target. So we searched for the
> one schedule that meets all three targets in every scenario except the event day: seven technicians
> and two jet trucks, 459 dollars a day more than our recommendation.

### 13. Recommendation and limits (8:10–8:45) · Patrick

**Slide:** two columns. Left, "What we'd tell an FBO": "6 techs: 06, 07, 10, 13, 14, 22" ·
"1 Jet-A + 1 100LL truck" · "+$61/day; slowest piston waits 23 → 7 min". Right, "What could change
it": "50% market share assumed" · "Service times, fuel amounts, costs assumed" · "OpenSky undercounts
aircraft without ADS-B" · "Extra tasks left out (ground power, lavs, crew cars)".

**Narration:**
> So what would we tell a line manager? Spread six technicians over the day instead of stacking five
> into two shifts, and run one jet truck instead of two. That's about 60 dollars a day for small-plane
> waits two-thirds shorter. The limits: traffic comes from data, but market share, service times and
> costs are assumptions. With real FBO numbers, the same code gives a firmer answer.

### 14. Challenges, takeaways, class fit (8:45–9:40) · both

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

**Narration, Luca (takeaways and class fit):**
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

All from `results/` on the `final-report` branch (300-dpi PNGs; use these in PowerPoint).

| Slide | Figure |
|---|---|
| 5 | `results/fig_timelines.png` |
| 8 | `results/fig_hourly.png` |
| 9 | dispatch and SIPP tables (in segment 9) |
| 10 | `results/exp3_cost_vs_ontime.png`, `results/fig_schedules.png` |
| 10b | `results/anim_same_day.mp4` (video) |
| 11 | `results/fig_service_price.png` |
| 12 | Experiment 7 table (`results/exp7_robust.csv`) |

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
  order: the SIPP sentences in segment 9, the last sentence of segment 11, the
  "rebuilt the model" opening sentence of segment 5.

## Before filming

- [ ] Luca: confirm or rewrite segment 2, and decide whether to name the two FBOs.
- [x] Fill the results segments from `results/` and the final report (done 13 Dec; confirm the event-day sentence in segment 12 after Experiment 4).
- [ ] Both: reword segment 14 in our own words and agree to it.
- [ ] Supply photos for slides 1, 2 and 15.
- [ ] Download S1–S5 at full size and put the credits on the closing slide.
- [ ] Recreate `.venv` and rehearse the `pytest` clip.
- [ ] Time a full read-through (spoken parts must stay under about 9:15).
