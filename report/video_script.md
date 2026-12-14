# Video script: Staffing the Ramp (10 minutes, hard cap)

INDENG 174 final video, due Wed Dec 16, 2026, 11:00 PM PT. Luca Caviness and Patrick Yeh.

- **Slides:** `slides/Staffing_the_Ramp_video.pptx` (17 slides, Berkeley colors). The narration
  below is also in each slide's speaker notes, so you can read it from Presenter View while recording.
- **Rebuild the deck** after editing this file:
  `NODE_PATH=<folder with pptxgenjs installed>/node_modules node report/video/build_deck.js`, then
  `zip -dq slides/Staffing_the_Ramp_video.pptx '*/'` (removes empty folder entries that cloud
  drives dislike). The build reads the narration from this file, slide 8's data from
  `results/exp1_hourly.csv`, and the photos and figures from `report/video/assets/`. Rebuilding
  replaces the deck, so add the photos and the simulation clip after the last rebuild.
- **Source of truth:** `report/Staffing_the_Ramp_final.pdf` as of 13 Dec 2026, 17:42. Every number
  below comes from it. If Luca rebuilds the PDF, check the numbers again.

## Status

| Part | State |
|---|---|
| Segments 1–14 | Match the final PDF. |
| Segment 2 (Luca's story) | Taken from the PDF's motivation paragraph. **Luca: say it in your own words.** It names Kaiser Air and Signature, as the PDF does. |
| Segments 15–16 (challenges, takeaways, class fit) | **Drafted by Claude at Patrick's request; CLAUDE.md rule 7 says these are ours.** Built only from facts in `DECISIONS.md`, the commit history and the lecture slides. Both of us must reword and agree before filming. The PDF's Section 9 now covers the same ground and can be used as a guide. |
| PDF issues flagged earlier | **Resolved (13 Dec, evening):** Figures 3–5 are in the PDF, Section 6.6 and Section 9 are written, and the executive summary now says five technicians need a 20-minute piston standard (a 15-minute standard needs six), as Section 6.4 does. |
| Newer figures | The PDF now has `results/fig_hourly.png` (Figure 3, full axis) and the current `results/fig_schedules.png` (Figure 5). Slides 8 and 11 can keep their native charts or use these. |
| Slide text to fix by hand | The deck was built before two changes, so edit these in PowerPoint (rebuilding would drop the inserted photos and clip): slide 6 title "written by hand" → "built from scratch, no simulation library" (matches the AI disclosure); slide 7 title and narration "35 tests" → "35 tests". |
| Optional extra clip | `results/anim_same_day.mp4` (31 s, `scripts/anim_same_day.py`): the baseline and recommended schedules side by side on the same busy afternoon. Could follow slide 11 if time allows. |

## Production decisions

PowerPoint with Berkeley styling · alternating speakers · webcam inset of whoever is speaking, bottom
right · simulation clip on slide 7 (one simulated afternoon; it replaced the terminal recording of `pytest`) · repository link on the closing slide · no AI-use note in the video ·
**hard cap 10:00**.

## Timing

Narration is about 1,260 words: roughly 9:00 at 140 words per minute. The budgets below add up to
9:22, which leaves about 20 seconds for slide changes and pauses; the last 38 seconds are the margin
to the cap. If your rehearsal runs over 9:15, cut before recording (see step 1.3 below).

| # | Slide | Speaker | Time | Ends at |
|---|---|---|---|---|
| 1 | Title | Patrick | 0:20 | 0:20 |
| 2 | Luca waited 30 minutes for a fuel truck | Luca | 0:35 | 0:55 |
| 3 | Two kinds of work share the same people and trucks | Patrick | 0:40 | 1:35 |
| 4 | Six months of flight data set the traffic | Luca | 0:35 | 2:10 |
| 5 | The model follows how the ramp really works | Patrick | 0:35 | 2:45 |
| 6 | Every course method is built from scratch | Luca | 0:40 | 3:25 |
| 7 | The simulator plays out every job, and 35 tests check it | Patrick | 0:30 | 3:55 |
| 8 | Today's schedule leaves pistons waiting in the afternoon | Luca | 0:35 | 4:30 |
| 9 | The dispatch rule is a free lever | Patrick | 0:30 | 5:00 |
| 10 | When shifts start matters more than how many | Luca | 0:35 | 5:35 |
| 11 | Six technicians, never more than four at once | Patrick | 0:40 | 6:15 |
| 12 | How fast pistons must be met sets the headcount | Luca | 0:45 | 7:00 |
| 13 | It holds in most bad weeks, not on event days | Patrick | 0:35 | 7:35 |
| 14 | What we would tell a line manager | Luca | 0:35 | 8:10 |
| 15 | Three things were hard | Patrick | 0:25 | 8:35 |
| 16 | What we learned, and where it came from | Luca | 0:35 | 9:10 |
| 17 | Thank you | Luca | 0:12 | 9:22 |

---

## Segments

### 1. Title (0:00–0:20) · Patrick

**Slide:** title, names, course. Team photo on the right (we supply it).

> Hi, I'm Patrick, and this is Luca. Our project asks how a fixed-base operator, or FBO, at Oakland
> Airport should schedule its line technicians and fuel trucks. We answer it with a simulation
> built on six months of real flight data.

### 2. Luca waited 30 minutes for a fuel truck (0:20–0:55) · Luca

**Slide:** two photos (we supply them): Luca's plane, Luca in the cockpit. Right: who uses the answer
(FBO line managers) and who feels it (pilots on the ramp).

> I fly small four-seat planes out of Oakland, and depending on the plane I call either Kaiser
> Air or Signature for fuel. There's no self-serve fuel at Oakland, so a truck has to come to you.
> One evening around 6 PM, when fewer technicians were on duty, I waited 30 minutes for one. The
> people who would use our answer are FBO line managers, who decide when technicians work and how
> many trucks to run.

### 3. Two kinds of work share the same people and trucks (0:55–1:35) · Patrick

**Slide:** three photos with captions (meet and park; fuel needs a tech and a truck; fuel or tow
before departure), and the three standards along the bottom.

> An FBO's line technicians do two kinds of work. Arriving aircraft land at random and need someone
> to meet and park them. Departing aircraft ask ahead for fuel or a tow, and that work has a hard
> deadline: the departure time. Fueling also needs a truck with the right fuel at the same moment as
> a technician. We choose when each 8-hour shift starts and how many trucks to run, at the lowest
> cost that meets three standards: 95 percent of departures on time, and arriving aircraft met
> quickly.

### 4. Six months of flight data set the traffic (1:35–2:10) · Luca

**Slide:** aerial photo of the airport with North Field and South Field labelled; the filtering steps
(about 71,000 flights → 10,738 GA and business arrivals → about 29 a weekday for our FBO); the
variance-to-mean ratio 1.59.

> The traffic comes from the OpenSky Network, which records the signals aircraft broadcast. We
> pulled six months of flights at Oakland and dropped the airline and cargo traffic, which uses South
> Field. That leaves about 59 private and business arrivals a weekday, and we assume
> our FBO gets half. Daily counts vary more than a Poisson process allows, so each simulated day gets
> its own random busyness factor.

### 5. The model follows how the ramp really works (2:10–2:45) · Patrick

**Slide:** PDF Figure 2 (job timelines) with four short notes beside it.

> Then we built in how the ramp actually works, from Luca's experience there. Jets call ahead, so a
> technician is already waiting at the spot when they land. Small planes arrive unannounced. Their
> pilots can ask for a quick turn or let the fuel come within two hours, and some are parked at the
> old T-hangars, a ten-minute drive away. And a jet's waiting minute costs more than a Cessna's,
> because far more fuel profit is at stake.

### 6. Every course method is built from scratch (2:45–3:25) · Luca

**Slide:** four cards (thinning, inversion, acceptance–rejection, event list), each with its file and
lecture; common random numbers on the side.

> Every course method is built from scratch, with no simulation library. Arrivals come from thinning: draw candidates at the peak
> rate and keep each with probability lambda of t over lambda max. Lead times and service times use
> inversion. Fuel amounts follow a truncated gamma, which has no closed-form inverse, so we use
> acceptance-rejection. An event list drives the simulation, and a dispatcher gives each free
> technician the job with the earliest deadline. Each day's randomness is drawn before staffing is
> known, so every schedule faces the same days.

### 7. The simulator plays out every job, and 35 tests check it (3:25–3:55) · Patrick

**Slide:** the simulation clip fills the left (`report/video/slide07_sim_clip.mp4`, 30 seconds; see
"How to film it", step 2); the six kinds of check are listed on the right. The clip replays 13:00 to
15:00 of one hold-out weekday on the recommended schedule, from the simulator's own start and finish
times: aircraft landing, techs and trucks going out, a ring filling as each job runs, the dispatcher's
waiting list in deadline order, and a running tally (3 of 3 departures on time, 3 of 3 called-ahead
aircraft met at the spot, longest unannounced wait 8 minutes).

> Here's one simulated afternoon on our recommended schedule. Aircraft land at random, jets call ahead
> so a tech is already waiting, and departures need fuel or a tow by a deadline. A free tech always
> takes the waiting job that's due soonest. Before trusting days like this, we check the model against
> exact answers: reduced to an M/M/k queue, it matches Erlang C, and all 35 tests pass.

### 8. Today's schedule leaves pistons waiting in the afternoon (3:55–4:30) · Luca

**Slide:** PDF Figure 3 (baseline by hour) and three numbers: 96.1% on time, one piston in ten waits
more than 24.6 minutes, technicians busy 41% of the time.

> We don't know the FBO's real schedule, so our baseline is a plausible one: two technicians at 6 AM,
> two at 2 PM and one overnight, with two Jet-A trucks. It gets 96 percent of departures out on time
> and meets jets at the spot. But one piston in ten waits more than 24 minutes to be parked. The
> trouble is all in the afternoon, when the same two people face the peak.

### 9. The dispatch rule is a free lever (4:30–5:00) · Patrick

**Slide:** PDF Table 2 (each dispatch rule with its own best schedule) and the saving, $39 ± 15 a day;
below it, PDF Appendix B as two small charts (on today's schedule a longer allowance cuts late
departures and lengthens piston waits; 15 to 60 minutes saves $152 a day); why it works on the right.

> Which job should a free technician take first? We ran the full schedule search once for each rule.
> The best one treats a newly landed piston as due an hour after landing, so departure work can go
> first. It gets the most departures out on time, saves 39 dollars a day, plus or minus 15, and
> pistons still meet their standard. It costs nothing to change.

### 10. When shifts start matters more than how many (5:00–5:35) · Luca

**Slide:** PDF Figure 4 (every evaluated schedule, cost against on-time share) and three facts:
four technicians range from 51% to 92% on time; 10,875 combinations searched; six is the fewest that
meets all three standards.

> Next we searched every shift pattern with up to six technicians and up to three Jet-A trucks, almost
> eleven thousand combinations, all on the same 200 days. A cost bound proves seven can't win, so this
> is the exact optimum for those days. Headcount alone decides little: four technicians get anywhere
> from 51 to 92 percent on time, depending only on when they start. Six is the fewest that meets every
> standard.

### 11. Six technicians, never more than four at once (5:35–6:15) · Patrick

**Slide:** the baseline and recommended shifts drawn as bars over the day, and the hold-out numbers
(PDF Table 3): 98.9% on time against 96.6%, piston wait 7.3 minutes against 22.9, $61 ± 41 a day more.

> The cheapest schedule starts six technicians at 6, 7, 10, 1 PM, 2 PM and 10 PM, with one truck of
> each fuel. The overlapping 1 and 2 PM starts put four people on the afternoon peak, and there are
> never more than four on duty. Because a search winner looks better on the days it was picked from,
> we re-ran it on 200 fresh days: 98.9 percent on time, and the long piston wait drops from 23 minutes
> to 7. That costs about 60 dollars a day more than the baseline.

### 12. How fast pistons must be met sets the headcount (6:15–7:00) · Luca

**Slide:** PDF Figure 6 redrawn as a native chart (minimum daily cost for each arrival standard),
plus two notes: the late penalty does not change the answer; SIPP costs $350 to $480 a day more.

> The service standards are a business choice, so we priced them. The late-departure penalty, the
> input we were least sure of, doesn't change the answer anywhere from 100 to 2,000 dollars. What sets
> the headcount is how fast pistons must be met. If one in ten can wait 20 minutes, five retimed
> technicians cost about 200 dollars a day less than today. Our 10-minute standard needs a sixth, and
> the jet standard of 5 minutes a seventh. And the textbook shortcut, SIPP, meets the standards but
> costs 350 to 480 dollars a day more.

### 13. It holds in most bad weeks, not on event days (7:00–7:35) · Patrick

**Slide:** PDF Table 5 (three schedules across eight scenarios; shaded cells miss a standard) and the
robust schedule: seven technicians, two Jet-A trucks, $459 a day more.

> Then we stress-tested the recommendation. It keeps departures above 95 percent with 20 percent more
> or less traffic, more variable days, weekends and the JSX charter flights, though pistons wait longer
> when traffic grows. It fails with slower jet fueling and on a big event day. The cheapest schedule
> that survives everything except the event day has seven technicians and two Jet-A trucks, about 460
> dollars a day more.

### 14. What we would tell a line manager (7:35–8:10) · Luca

**Slide:** the recommendation with its hold-out results (98.9%, 7.3 min, +$61), the two alternatives
with their cost and results (five retimed technicians; seven for bad weeks), and four limits.

> So what would we tell a line manager? Run six technicians at those start times, with one truck of
> each fuel and deadline-first dispatch, and plan event days separately. When shifts start matters more
> than how many people you hire. The limits: the traffic is real, but market share, service times and
> costs are assumptions, and technicians do other work we left out, so these headcounts are a floor.

### 15. Three things were hard (8:10–8:35) · Patrick

`[DRAFT BY CLAUDE: reword in your own words and agree before filming]`

**Slide:** three cards, each with a number and what we did: separating private flights from airlines
(70,965 flights to 10,738 arrivals); a validation false alarm (reruns 0.645, 0.642, 0.641 against
0.643); making the model match the ramp (four techs in the draft, six now). Below: next steps with
an FBO's data (PDF Section 8).

> Three things were hard. OpenSky doesn't label airlines, so we filtered by callsign and aircraft
> type. One of our eight M/M/k checks failed at first; it was a multiple-comparisons effect, which
> Bonferroni intervals and more replications cleared up. And holding every arrival to five minutes
> pushed staffing way up, so we split the standard by whether the pilot called ahead.

### 16. What we learned, and where it came from (8:35–9:10) · Luca

`[DRAFT BY CLAUDE: reword in your own words and agree before filming]`

**Slide:** the class-fit table, with where each method is used in our model (lecture numbers from
the files in `174 Lectures/`), the methods beyond the course, and three lessons.

> Our biggest lesson: the input model drove the answer more than any statistic did. Building in how
> the ramp really works moved the optimum from four technicians in our draft to six. We also learned to
> judge a search winner on fresh days, the sample average approximation idea from Lecture 17. The slide
> shows where every other method came from.

| Method | Lecture |
|---|---|
| Inversion, Poisson process | 4, 5 |
| Queueing models (M/M/k) as a check | 6, 7 |
| Simulating a multi-server queue | 8 |
| Acceptance–rejection | 8, 9 |
| Thinning | 9, 10 |
| Confidence intervals, number of replications | 5–7, 10, 11 |
| Input modeling, goodness-of-fit tests | 11, 12 |
| Discrete-event simulation | 12 |
| Comparing systems, optimization via simulation | 13–15 |
| Common random numbers | 15, 17 |
| Sample average approximation, fresh-day validation | 17 |
| Beyond the course: SIPP and lagged SIPP, Erlang C, jobs with deadlines that need two resources, call-ahead reservations | none |

### 17. Thank you (9:10–9:22) · Luca

**Slide:** team photo (placeholder on the right), repository link, how to rerun, the three headline
numbers, data and photo credits.

> Every number here can be regenerated from our repository with fixed seeds; the README has the
> commands. Thanks for watching.

---

## Photos and figures

| Slide | Item | Source and credit |
|---|---|---|
| 1, 17 | Team photo | We supply it (click the picture placeholder on each slide) |
| 2 | Luca's plane, Luca in the cockpit | We supply them (two picture placeholders) |
| 3 | Marshaller guiding a business jet | [Aircraft_marshaller_TN_01.jpg](https://commons.wikimedia.org/wiki/File:Aircraft_marshaller_TN_01.jpg), Monaam Ben Fredj, CC BY-SA 4.0 |
| 3 | Cessna fueled from a truck | [Cessna_P210N_Refueling.JPG](https://commons.wikimedia.org/wiki/File:Cessna_P210N_Refueling.JPG), TeWeBs, CC BY-SA 4.0 |
| 3 | Cessna 172 under tow | [F-GIRQ_CESSNA_172_R_towed_(2).jpg](https://commons.wikimedia.org/wiki/File:F-GIRQ_CESSNA_172_R_towed_(2).jpg), Kakoula10, CC BY-SA 4.0 |
| 4 | Aerial of Oakland airport (cropped) | [Aerial_view_of_KOAK_airport_on_Bay_Farm_Island.jpg](https://commons.wikimedia.org/wiki/File:Aerial_view_of_KOAK_airport_on_Bay_Farm_Island.jpg), Mliu92, CC BY-SA 4.0 |
| 5 | Job timelines | PDF Figure 2 (`results/fig_timelines.pdf`, rendered at 300 dpi) |
| 7 | One simulated afternoon (video) | `report/video/make_sim_clip.py`: hold-out replication 100074, recommended schedule, 13:00–15:00 |
| 8 | Baseline by hour | PDF Figure 3, drawn natively from `results/exp1_hourly.csv` |
| 10 | Every evaluated schedule | PDF Figure 4 (`results/exp3_cost_vs_ontime.png`) |
| 9, 11, 12, 13 | Tables and charts | Drawn natively from PDF Tables 2, 3, 5 and Figure 6 |

All photo credits are on slide 17. The photos were checked by eye: no prominent company logo and no
identifiable face.

## Slide design

- Berkeley Blue `#002676` for titles, headers and the opening and closing slides; California Gold
  `#FDB515` for one highlight per slide (the number or row that matters); white content slides.
  Colors from brand.berkeley.edu. No university seal or logo.
- Titles are short claims in Georgia; body text is Arial. Both come with every Mac and Windows copy
  of Office.
- Every slide keeps the **bottom-right corner (about 3 by 2 inches) empty** for the webcam.
- Footer: "Staffing the Ramp" and the slide number, bottom left.

---

## How to film it

Plan on about two hours: 30 minutes to set up, about an hour to record (most slides take two tries),
and 20 minutes to export and check.

### 1. The day before

1. **Finish the deck.** Open `slides/Staffing_the_Ramp_video.pptx`. Click the picture icon in
   each empty placeholder to add the team photo (slides 1 and 17) and Luca's two photos (slide 2). Empty
   placeholders don't appear in the video, so a forgotten one won't show, but the slide will look bare.
2. **Agree on segments 15 and 16.** Reword them, update the speaker notes to match, and save.
3. **Rehearse once with a timer.** Read every slide's notes aloud at a normal pace. If the total is
   over 9:15, cut words before recording: the SIPP sentence on slide 12 and the second sentence on
   slide 13 are the first to go.

### 2. Insert the simulation clip (5 minutes)

The clip is ready: `report/video/slide07_sim_clip.mp4` (30 seconds, the length of segment 7;
1640 × 1000 H.264 MP4, the same shape as the box on slide 7). What happens in it:

| Clip time | What the viewer sees |
|---|---|
| 0–2.6 s | Title card: one simulated afternoon, 13:00 to 15:00, recommended schedule |
| 3 s | A jet calls ahead; its spot is marked "Held" |
| 6 s | A piston lands unannounced; a free tech walks out |
| 9 s | The jet lands with the tech already at its spot |
| 11 s | A turboprop lands while every tech is busy; its "Waiting" tag counts up |
| 16 s | Another turboprop waits 8 minutes because the free tech is kept for a jet about to land |
| 18 s | A truck drives to the old T-hangars and back (10 minutes each way) |
| 22 s | The Jet-A truck comes back; of three fuel jobs, the one due soonest takes it |
| 26.4–30 s | Summary: 3 of 3 departures on time, 3 of 3 called-ahead aircraft met, longest wait 8 min |

1. On slide 7, Insert → Video → **Movie from File**, and pick the clip.
2. With the video selected, open Format Video → Size & Position and set width **8.6"**, height
   **5.24"**, horizontal position **0.6"**, vertical position **1.4"** (both from the top left).
   This puts it exactly over the empty clip placeholder; delete the placeholder if you like.
3. **Playback** tab → Start: **Automatically**. Leave "Loop until stopped" off.
4. Play the slideshow from slide 7 once to check it starts on its own.

To remake it: `.venv/bin/python report/video/make_sim_clip.py` (about 90 seconds). It reruns the
simulator, so the clip changes only if the model or `config.yaml` changes. It needs ffmpeg: either
`pip install imageio-ffmpeg` or `FFMPEG=/path/to/ffmpeg`. Add `--frames 5,15,25` to save still
previews instead. Which tech or truck did a job is not recorded by the simulator, so the script hands
each job to a free on-duty tech; this never moves a start or finish time. Movement on the ramp
(landing roll, taxiing, walking) is drawn for the eye and takes no simulated time, except the drive
to the old T-hangars, which is part of the job in the model.

### 3. Set up the room

- **One laptop, both of you in the same room.** Each slide has one speaker, so the speaker sits in
  front of the camera and the other person waits off camera. Swap seats between slides. This keeps
  everything in one file; recording on two computers means merging two decks later.
- **Camera:** at eye level (put the laptop on books), about an arm's length away, head and shoulders
  in frame.
- **Light:** face a window or a lamp. Don't sit with a window behind you.
- **Sound:** a quiet room with soft furnishings. Earbuds with a microphone beat the laptop microphone.
  Close the door and silence phones.
- **Screen:** turn on Do Not Disturb (Control Center → Focus) and quit Slack, Messages and Mail.

### 4. Record in PowerPoint

1. Open the deck. **Record** tab → **Record** (or Slide Show → Record Slide Show) → **From Beginning**.
2. In the recording window, turn on the camera and microphone. PowerPoint shows the webcam in the
   bottom-right corner, which is the space every slide keeps empty.
3. Read from the speaker notes. PowerPoint shows them in the recording window; if your version
   doesn't, print the notes (File → Print → Notes) or put this file on a second screen. Look at the
   camera at the start and end of each slide.
4. Recording works **one slide at a time**: PowerPoint keeps each slide's audio and video separately.
   At the end of a slide, stop (Pause or Stop), swap seats if the speaker changes, then press Record
   again to continue from the current slide.
5. **Redo a slide** that went badly: go to that slide, choose Clear → Clear Recording on Current
   Slide, then record from the current slide again. Nothing else changes.
6. **Leave a one-second pause** at the start and end of each slide, so speech doesn't get cut at the
   slide change.
7. On slide 7, start talking as the clip starts: "Here's one simulated afternoon" goes with its
   title card. The summary card comes up at 26 seconds, as you reach "all 35 tests pass".

### 5. Export and check

1. File → Export → File Format: **MP4**, quality **1080p**, and tick **Use Recorded Timings and
   Narrations**. Export to `report/video/` (don't commit the MP4; it's large).
2. Open the MP4 in QuickTime and check:
   - **Length is under 10:00** (Window → Show Movie Inspector). If it's over, re-record the longest
     slides faster or cut sentences; don't speed up the video.
   - Every slide has sound, and none is cut off mid-sentence.
   - The webcam doesn't cover any text.
   - The simulation clip plays on slide 7.
3. Watch it once all the way through together.

## Before filming

- [ ] Photos placed on slides 1, 2 and 17.
- [ ] Luca has said segment 2 in his own words.
- [ ] Segments 15–16 reworded and agreed; speaker notes updated.
- [ ] Numbers checked against the final PDF if Luca rebuilt it.
- [ ] Simulation clip inserted on slide 7 and set to start automatically.
- [ ] Timed rehearsal under 9:15.
