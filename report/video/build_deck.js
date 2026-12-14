// Builds slides/Staffing_the_Ramp_video.pptx for the INDENG 174 video.
// Numbers come from report/Staffing_the_Ramp_final.pdf (13 Dec 2026); speaker notes are read from
// report/video_script.md, so edit the narration there and rebuild.
// Run from the repo root:  NODE_PATH=<dir>/node_modules node report/video/build_deck.js
// (needs pptxgenjs: `npm install pptxgenjs` in any folder, then point NODE_PATH at its node_modules)

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const ASSETS = path.join(HERE, "assets");
const OUT = path.join(HERE, "..", "..", "slides", "Staffing_the_Ramp_video.pptx");
const SCRIPT = path.join(HERE, "..", "video_script.md");

// ---------- Berkeley palette (brand.berkeley.edu) ----------
const BLUE = "002676";      // Berkeley Blue
const GOLD = "FDB515";      // California Gold
const INK = "1F2430";       // body text
const MUTED = "5B6577";     // captions
const TINT = "EEF2F9";      // light blue card background
const RULE = "D5DCE8";      // table borders
const GOLD_TINT = "FEF1D2"; // highlighted row or card
const MISS_TINT = "F6DEDA"; // cell that misses a standard
const MISS_INK = "8A1C12";
const BAR_GREY = "B7C1D3";
const ON_BLUE = "C9D3EA";   // secondary text on blue

const HEAD = "Georgia";
const BODY = "Arial";

// ---------- narration from video_script.md ----------
function readNotes() {
  const md = fs.readFileSync(SCRIPT, "utf8").split("\n");
  const raw = {};
  let cur = null;
  for (const line of md) {
    const h = line.match(/^### (\d+)\. .*· (.+)$/);
    if (h) { cur = Number(h[1]); raw[cur] = { speaker: h[2].trim(), lines: [] }; continue; }
    if (line.startsWith("## ")) cur = null;
    if (cur && line.startsWith(">")) raw[cur].lines.push(line.replace(/^>\s?/, ""));
  }
  const out = {};
  for (const k of Object.keys(raw)) {
    const paras = raw[k].lines.join("\n").split(/\n\s*\n/).map(p => p.replace(/\n/g, " ").trim()).filter(Boolean);
    out[k] = `${raw[k].speaker.toUpperCase()}\n\n${paras.join("\n\n")}`;
  }
  return out;
}
const NOTES = readNotes();

// ---------- deck and layouts ----------
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.author = "Luca Caviness and Patrick Yeh";
pres.title = "Staffing the Ramp";
pres.subject = "INDENG 174 final video";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

// The bottom-right corner (x > 10.2 in, y > 5.5 in) stays empty on every slide: the webcam goes there.
const W = 13.333, M = 0.6;
const RCOL = 10.35, RW = 2.35;   // right column, above the webcam corner (ends by y = 5.35)
const TITLE = { x: M, y: 0.38, w: W - 2 * M, h: 0.85 };
const titlePh = { placeholder: { options: { name: "title", type: "title", ...TITLE, fontFace: HEAD, fontSize: 30, color: BLUE, align: "left", valign: "middle", margin: 0 }, text: "" } };
const footer = { text: { text: "Staffing the Ramp", options: { x: M, y: 7.0, w: 2.4, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED, margin: 0 } } };
const slideNum = { x: 3.0, y: 7.0, w: 0.6, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED };

pres.defineSlideMaster({ title: "Content", background: { color: "FFFFFF" }, objects: [footer, titlePh], slideNumber: slideNum });
pres.defineSlideMaster({
  title: "Opening", background: { color: BLUE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.9, w: 6.4, h: 1.3, fontFace: HEAD, fontSize: 48, color: "FFFFFF", align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "teamPhoto", type: "pic", x: 7.55, y: 0.75, w: 5.2, h: 4.45 }, text: "Team photo" } },
  ],
});
pres.defineSlideMaster({
  title: "Story", background: { color: "FFFFFF" }, slideNumber: slideNum,
  objects: [
    footer, titlePh,
    { placeholder: { options: { name: "planePhoto", type: "pic", x: M, y: 1.55, w: 4.1, h: 4.85 }, text: "Luca's plane" } },
    { placeholder: { options: { name: "cockpitPhoto", type: "pic", x: 4.95, y: 1.55, w: 4.1, h: 4.85 }, text: "Luca in the cockpit" } },
  ],
});
pres.defineSlideMaster({
  title: "Validation", background: { color: "FFFFFF" }, slideNumber: slideNum,
  objects: [
    footer, titlePh,
    { placeholder: { options: { name: "clip", type: "pic", x: M, y: 1.4, w: 8.6, h: 5.24 }, text: "Simulation clip: Insert > Video" } },
  ],
});
pres.defineSlideMaster({
  title: "Closing", background: { color: BLUE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.9, w: 7.2, h: 1.1, fontFace: HEAD, fontSize: 44, color: "FFFFFF", align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "teamPhoto", type: "pic", x: 8.3, y: 0.75, w: 4.4, h: 4.4 }, text: "Team photo" } },
  ],
});

// ---------- helpers ----------
const title = (s, t) => s.addText(t, { placeholder: "title" });
const notes = (s, n) => { if (NOTES[n]) s.addNotes(NOTES[n]); };
const txt = (s, text, o) => s.addText(text, { isTextBox: true, fontFace: BODY, fontSize: 14, color: INK, margin: 0, valign: "top", ...o });
const box = (s, x, y, w, h, fill = TINT) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 } });
const caption = (s, x, y, w, t) => txt(s, t, { x, y, w, h: 0.3, fontSize: 10, color: MUTED });
// A big number with a short label under it.
function stat(s, x, y, w, big, label, o = {}) {
  txt(s, big, { x, y, w, h: 0.62, fontFace: HEAD, fontSize: o.size || 34, color: o.color || BLUE, valign: "bottom" });
  txt(s, label, { x, y: y + 0.68, w, h: o.lh || 0.5, fontSize: o.lsize || 13, color: o.lcolor || MUTED });
}
// Gold-dot list (the slide 7 motif): items placed at fixed heights so nothing overlaps.
function dotList(s, x, y, w, items, o = {}) {
  let yy = y;
  items.forEach(([t, h]) => {
    s.addShape(pres.shapes.OVAL, { x, y: yy + 0.07, w: 0.14, h: 0.14, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
    txt(s, t, { x: x + 0.3, y: yy, w: w - 0.3, h, fontSize: o.size || 13, color: o.color || INK });
    yy += h + (o.gap || 0.18);
  });
}
// Small gold tag with blue text.
function pill(s, x, y, w, t) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.3, rectRadius: 0.15, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  txt(s, t, { x, y, w, h: 0.3, fontSize: 11, bold: true, color: BLUE, align: "center", valign: "middle" });
}
// Number in a gold circle.
function badge(s, x, y, n) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  txt(s, String(n), { x, y, w: 0.5, h: 0.5, fontFace: HEAD, fontSize: 20, color: BLUE, align: "center", valign: "middle" });
}
const hdr = (t, o = {}) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: BLUE }, ...o } });
const cell = (t, o = {}) => ({ text: t, options: { color: INK, ...o } });
const tableOpts = (x, y, colW, rowH) => ({ x, y, w: colW.reduce((a, b) => a + b, 0), colW, rowH, fontFace: BODY, fontSize: 14, valign: "middle", border: { type: "solid", color: RULE, pt: 0.75 }, margin: [0, 0.08, 0, 0.08] });

// ============ 1. Title ============
pres.addSection({ title: "Opening" });
{
  const s = pres.addSlide({ masterName: "Opening", sectionTitle: "Opening" });
  s.addText("Staffing the Ramp", { placeholder: "title" });
  txt(s, "A simulation of FBO line service at Oakland North Field", { x: M, y: 3.35, w: 6.4, h: 0.95, fontFace: HEAD, fontSize: 22, color: GOLD });
  txt(s, "Luca Caviness and Patrick Yeh", { x: M, y: 4.7, w: 6.4, h: 0.4, fontSize: 16, color: "FFFFFF" });
  txt(s, "INDENG 174, Simulation for Enterprise-Scale Systems · December 2026", { x: M, y: 5.1, w: 6.4, h: 0.4, fontSize: 13, color: ON_BLUE });
  notes(s, 1);
}

// ============ 2. Story ============
{
  const s = pres.addSlide({ masterName: "Story", sectionTitle: "Opening" });
  title(s, "Luca waited 30 minutes for a fuel truck");
  const x = 9.45, w = 3.25;
  txt(s, "North Field has no self-serve fuel. Every gallon comes by truck.", { x, y: 1.6, w, h: 0.95, fontSize: 16 });
  stat(s, x, 2.6, w, "30 min", "for fuel around 18:00, when fewer technicians were on duty", { size: 40, lh: 0.7 });
  txt(s, [
    { text: "Who would use the answer", options: { bold: true, breakLine: true } },
    { text: "FBO line managers, who set shifts and trucks" },
  ], { x, y: 4.2, w, h: 1.0 });
  notes(s, 2);
}

// ============ 3. Two kinds of work ============
pres.addSection({ title: "Problem and model" });
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Problem and model" });
  title(s, "Two kinds of work share the same people and trucks");
  const cards = [
    ["photo_marshaller.jpg", "Arrivals", "Land at random; a tech meets and parks them"],
    ["photo_fueling.jpg", "Fueling", "Needs a tech and a truck of the right fuel"],
    ["photo_tow.jpg", "Departures", "Fuel or a tow, finished before take-off"],
  ];
  const cw = 3.75, gap = 0.25, py = 1.45, ph = 2.35;
  cards.forEach(([img, head, body], i) => {
    const x = M + i * (cw + gap);
    s.addImage({ path: path.join(ASSETS, img), x, y: py, w: cw, h: ph, altText: head });
    txt(s, head, { x, y: py + ph + 0.15, w: cw, h: 0.35, fontSize: 16, bold: true, color: BLUE });
    txt(s, body, { x, y: py + ph + 0.52, w: cw, h: 0.5 });
  });
  box(s, M, 5.05, 9.35, 1.6);
  txt(s, "Every schedule must meet", { x: M + 0.3, y: 5.18, w: 4, h: 0.3, fontSize: 12, color: MUTED });
  [["95%", "of departures on time"], ["5 min", "for 90% of arrivals that called ahead"], ["10 min", "for 90% of unannounced arrivals"]]
    .forEach(([b, l], i) => {
      const x = M + 0.3 + i * 3.05;
      txt(s, b, { x, y: 5.45, w: 2.85, h: 0.55, fontFace: HEAD, fontSize: 28, color: BLUE, valign: "bottom" });
      txt(s, l, { x, y: 6.05, w: 2.85, h: 0.45, fontSize: 12 });
    });
  notes(s, 3);
}

// ============ 4. Data ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Problem and model" });
  title(s, "Six months of flight data set the traffic");
  const iw = 6.4, ih = iw * 630 / 1280;
  s.addImage({ path: path.join(ASSETS, "photo_koak_aerial.jpg"), x: M, y: 1.45, w: iw, h: ih, altText: "Aerial view of Oakland airport" });
  const lab = (t, x, y, w) => s.addText(t, { isTextBox: true, x, y, w, h: 0.32, fontFace: BODY, fontSize: 12, bold: true, color: BLUE, fill: { color: "FFFFFF" }, align: "center", valign: "middle", margin: 0 });
  lab("North Field: private and business", M + 1.75, 2.2, 2.8);
  lab("South Field: airlines", M + 4.6, 2.45, 1.75);
  caption(s, M, 1.45 + ih + 0.08, iw, "Oakland airport from the west. Photo: Mliu92, CC BY-SA 4.0");
  const x = 7.45, w = 5.25;
  [["70,965", "flights at Oakland, May to October 2026 (OpenSky Network)"],
   ["10,738", "private and business arrivals after dropping airlines, cargo, helicopters and JSX"],
   ["≈ 29", "arrivals a weekday for one FBO (50% share, assumed)"]]
    .forEach(([b, l], i) => {
      const y = 1.45 + i * 1.12;
      txt(s, b, { x, y, w: 1.8, h: 0.55, fontFace: HEAD, fontSize: 26, color: BLUE, valign: "bottom" });
      txt(s, l, { x: x + 1.95, y: y + 0.08, w: w - 1.95, h: 0.95 });
    });
  box(s, M, 5.35, 9.35, 1.3);
  txt(s, "1.59", { x: M + 0.3, y: 5.45, w: 1.5, h: 1.1, fontFace: HEAD, fontSize: 36, color: BLUE, valign: "middle" });
  txt(s, "Variance-to-mean ratio of daily arrivals. A Poisson process gives 1, so each simulated day gets its own random rate factor (mean 1, CV 0.10).", { x: M + 1.9, y: 5.5, w: 7.2, h: 1.0, valign: "middle" });
  notes(s, 4);
}

// ============ 5. Model ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Problem and model" });
  title(s, "The model follows how the ramp really works");
  const fw = 9.45, fh = fw * 930 / 2281;
  s.addImage({ path: path.join(ASSETS, "fig_timelines.png"), x: M, y: 1.75, w: fw, h: fh, altText: "Timelines of a scheduled departure, a jet that called ahead and an unannounced piston" });
  caption(s, M, 1.75 + fh + 0.1, fw, "Three kinds of work on the ramp (report Figure 2)");
  [["Jets call ahead", "A tech is waiting at the spot"],
   ["Piston fuel", "Quick turn, or any time within 2 h"],
   ["Old T-hangars", "10-minute drive each way"],
   ["Waiting cost", "Weighted by the fuel margin at stake"]]
    .forEach(([h, b], i) => {
      const y = 1.5 + i * 0.95;
      txt(s, h, { x: RCOL, y, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
      txt(s, b, { x: RCOL, y: y + 0.34, w: RW, h: 0.5, fontSize: 13 });
    });
  notes(s, 5);
}

// ============ 6. Methods ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Problem and model" });
  title(s, "Every course method is written by hand");
  const cards = [
    ["Thinning", "Time-varying arrivals: draw at the peak rate, keep each with probability λ(t)/λmax", "src/arrivals.py · Lectures 9, 10"],
    ["Inversion", "Exponential gaps, uniform service times, truncated-exponential lead times", "src/variates.py · Lectures 4, 5"],
    ["Acceptance–rejection", "Gallons from a truncated gamma, which has no closed-form inverse", "src/variates.py · Lectures 8, 9"],
    ["Event list", "A time-ordered heap; a dispatcher gives each free tech the most urgent job", "src/simulator.py · Lecture 12"],
  ];
  const cw = 4.55, ch = 2.3, gap = 0.25;
  cards.forEach(([h, b, f], i) => {
    const x = M + (i % 2) * (cw + gap), y = 1.45 + Math.floor(i / 2) * (ch + gap);
    box(s, x, y, cw, ch);
    txt(s, h, { x: x + 0.3, y: y + 0.25, w: cw - 0.6, h: 0.45, fontFace: HEAD, fontSize: 20, color: BLUE });
    txt(s, b, { x: x + 0.3, y: y + 0.8, w: cw - 0.6, h: 0.85 });
    txt(s, f, { x: x + 0.3, y: y + ch - 0.5, w: cw - 0.6, h: 0.3, fontSize: 12, color: MUTED });
  });
  txt(s, "Common random numbers", { x: RCOL, y: 1.5, w: RW, h: 0.6, bold: true, color: BLUE, fontSize: 15 });
  txt(s, "Each day's randomness is drawn before staffing is known, so every schedule faces the same days.", { x: RCOL, y: 2.15, w: RW, h: 1.5, fontSize: 13 });
  txt(s, "NumPy supplies only Uniform(0, 1) numbers.", { x: RCOL, y: 3.85, w: RW, h: 0.8, fontSize: 13, color: MUTED });
  notes(s, 6);
}

// ============ 7. One simulated afternoon (clip from report/video/make_sim_clip.py) and validation ============
{
  const s = pres.addSlide({ masterName: "Validation", sectionTitle: "Problem and model" });
  title(s, "The simulator plays out every job, and 31 tests check it");
  txt(s, "31 tests pass", { x: 9.55, y: 1.45, w: 3.15, h: 0.4, fontFace: HEAD, fontSize: 22, color: BLUE });
  txt(s, "before any experiment runs", { x: 9.55, y: 1.85, w: 3.15, h: 0.3, fontSize: 13, color: MUTED });
  dotList(s, 9.55, 2.35, 3.15, [
    ["Thinning gives the expected count in all 24 hours", 0.46],
    ["Every generator passes a fit test", 0.24],
    ["Reduced to M/M/k, it matches Erlang C", 0.46],
    ["Little's law holds", 0.24],
    ["Jets that call ahead are met at the spot", 0.46],
    ["Every schedule sees the same days", 0.46],
  ], { gap: 0.14 });
  caption(s, M, 6.68, 8.6, "One hold-out weekday, 13:00 to 15:00, on the recommended schedule; every start and finish from the simulator");
  notes(s, 7);
}

// ============ 8. Baseline ============
pres.addSection({ title: "Results" });
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "Today's schedule leaves pistons waiting in the afternoon");
  // Report Figure 3, drawn from results/exp1_hourly.csv (baseline, weekday, 200 days)
  const rows = fs.readFileSync(path.join(HERE, "..", "..", "results", "exp1_hourly.csv"), "utf8").trim().split("\n");
  const head = rows[0].split(","), col = n => head.indexOf(n);
  const hrs = rows.slice(1).map(r => r.split(","));
  const hours = hrs.map(r => String(r[col("hour")]).padStart(2, "0"));
  const late = hrs.map(r => Math.round((1 - Number(r[col("on_time_share")])) * 1000) / 10);
  const wait = hrs.map(r => Math.round(Number(r[col("mean_arrival_wait_min")]) * 10) / 10);
  const hourChart = (y, name, values, fmt, label) => {
    txt(s, label, { x: M, y, w: 6.9, h: 0.3, bold: true, color: BLUE, fontSize: 13 });
    s.addChart(pres.charts.BAR, [{ name, labels: hours, values }], {
      x: M, y: y + 0.3, w: 6.9, h: 2.05, barDir: "col", barGapWidthPct: 35, chartColors: [BLUE],
      valAxisLabelFormatCode: fmt, valAxisLabelFontSize: 10, valAxisLabelColor: MUTED, valAxisLabelFontFace: "+mn-lt",
      catAxisLabelFontSize: 10, catAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", catAxisLabelFrequency: 3,
      valGridLine: { color: "E3E7EE", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    });
  };
  hourChart(1.4, "Late departures", late, "0", "Departures late, % by hour (target: at most 5%)");
  hourChart(3.85, "Arrival wait", wait, "0", "Mean wait to be parked, minutes, by arrival hour");
  caption(s, M, 6.3, 6.9, "Baseline, weekday, 200 simulated days (report Figure 3, from results/exp1_hourly.csv)");
  const x = 7.85, w = 4.85;
  txt(s, "Assumed baseline: 2 techs at 06:00, 2 at 14:00, 1 at 22:00; 2 Jet-A trucks and 1 100LL truck", { x, y: 1.45, w, h: 0.75, fontSize: 13, color: MUTED });
  stat(s, x, 2.25, w, "96.1%", "of departures on time");
  stat(s, x, 3.4, w, "24.6 min", "one piston in ten waits longer than this to be parked");
  stat(s, x, 4.55, 2.2, "41%", "of tech time busy");
  notes(s, 8);
}

// ============ 9. Dispatch (report Table 2 and Appendix B) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "The dispatch rule is a free lever");
  const chosen = { fill: { color: GOLD_TINT }, bold: true };
  const R = { align: "right" };
  const rows = [
    [hdr("Dispatch rule"), hdr("Best schedule"), hdr("On time", R), hdr("Pistons p90", R), hdr("Cost a day", R)],
    [cell("Deadline first, piston due 15 min after landing"), cell("06, 07, 10, 13, 14, 22"), cell("98.2%", R), cell("6.4 min", R), cell("$2,522", R)],
    [cell("Deadline first, due 30 min after"), cell("same"), cell("98.3%", R), cell("6.5 min", R), cell("$2,518", R)],
    [cell("Deadline first, due 60 min after", chosen), cell("same", chosen), cell("98.9%", { ...R, ...chosen }), cell("7.3 min", { ...R, ...chosen }), cell("$2,483", { ...R, ...chosen })],
    [cell("First come, first served"), cell("06 ×2, 09, 13, 14, 22"), cell("98.4%", R), cell("9.0 min", R), cell("$2,517", R)],
  ];
  s.addTable(rows, tableOpts(M, 1.4, [3.45, 2.35, 1.15, 1.25, 1.15], [0.48, 0.62, 0.48, 0.48, 0.48]));
  caption(s, M, 4.02, 9.35, "Each rule with its own cheapest schedule, one truck of each fuel, 200 hold-out days (report Table 2)");

  // Appendix B: the same trade-off on today's schedule
  txt(s, "On today's schedule, moving from 15 to 60 minutes saves $152 a day", { x: M, y: 4.5, w: 9.35, h: 0.32, bold: true, color: BLUE, fontSize: 14 });
  const allow = ["5", "15", "30", "45", "60", "90", "120"];
  const colors = allow.map(a => (a === "60" ? BLUE : BAR_GREY));
  const mini = (x, label, values, fmt) => {
    txt(s, label, { x, y: 4.88, w: 4.55, h: 0.28, fontSize: 12, color: INK });
    s.addChart(pres.charts.BAR, [{ name: label, labels: allow, values }], {
      x, y: 5.12, w: 4.55, h: 1.5, barDir: "col", barGapWidthPct: 45, chartColors: colors,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: fmt, dataLabelFontSize: 10, dataLabelColor: INK, dataLabelFontFace: "+mn-lt",
      valAxisHidden: true, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" },
      catAxisLabelFontSize: 10, catAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", showLegend: false,
    });
  };
  mini(M, "Departures late, %", [6.4, 6.4, 5.9, 4.9, 3.9, 2.9, 2.5], "0.0");
  mini(5.4, "One-in-ten arrival wait, minutes", [11.0, 11.4, 12.2, 13.6, 15.1, 17.8, 19.9], "0.0");
  caption(s, M, 6.64, 9.35, "Bars: how long an unannounced arrival may wait for its turn, in minutes after landing. Baseline schedule, 200 days (report Appendix B)");

  stat(s, RCOL, 1.4, RW, "−$39", "a day at 60 minutes against 15 (±15, same days)", { lh: 0.75 });
  txt(s, "Why it works", { x: RCOL, y: 3.15, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
  txt(s, "With a short allowance, every piston that lands jumps ahead of departure work due in 40 minutes. In the afternoon peak, departures keep slipping. Jets that called ahead aren't affected.",
    { x: RCOL, y: 3.52, w: RW, h: 1.8, fontSize: 13 });
  notes(s, 9);
}

// ============ 10. Search ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "When shifts start matters more than how many");
  const fw = 7.8, fh = fw * 630 / 1050;
  s.addImage({ path: path.join(ASSETS, "fig_cost_vs_ontime.png"), x: M, y: 1.4, w: fw, h: fh, altText: "Cost against on-time share for every evaluated schedule" });
  caption(s, M, 1.4 + fh + 0.06, fw, "Every evaluated schedule, 200 search days (report Figure 4)");
  const x = 8.85, w = 3.85;
  stat(s, x, 1.45, w, "51–92%", "on time with the same four techs, depending only on start times");
  stat(s, x, 2.75, w, "10,875", "schedules and truck fleets simulated on the same 200 days");
  stat(s, x, 4.05, w, "6", "the fewest techs that meet all three standards");
  notes(s, 10);
}

// ============ 11. Recommended schedule (drawn from report Table 3) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "Six technicians, never more than four at once");
  const x0 = 0.95, x1 = 9.85, pxh = (x1 - x0) / 24;
  const X = h => x0 + h * pxh;
  const pitch = 0.33, bh = 0.25;
  // busiest hours, 11:00 to 18:00
  s.addShape(pres.shapes.RECTANGLE, { x: X(11), y: 1.85, w: 7 * pxh, h: 4.25, fill: { color: TINT }, line: { color: TINT, width: 0 } });
  function group(y, head, starts, color, labelColor) {
    txt(s, head, { x: x0, y, w: 8.5, h: 0.3, bold: true, color: BLUE, fontSize: 14 });
    starts.forEach((h, i) => {
      const y1 = y + 0.42 + i * pitch;
      const seg = (a, b, label) => {
        s.addShape(pres.shapes.RECTANGLE, { x: X(a), y: y1, w: (b - a) * pxh, h: bh, fill: { color }, line: { color, width: 0 } });
        if (label) txt(s, label, { x: X(a) + 0.06, y: y1, w: 1.6, h: bh, fontSize: 11, color: labelColor, valign: "middle" });
      };
      if (h + 8 <= 24) seg(h, h + 8, `${String(h).padStart(2, "0")}:00`);
      else { seg(h, 24, null); seg(0, h + 8 - 24, `${h}:00 overnight`); }
    });
    return y + 0.42 + starts.length * pitch;
  }
  let y = group(1.5, "Today (assumed): 5 techs, 2 Jet-A trucks", [6, 6, 14, 14, 22], BAR_GREY, INK);
  y = group(y + 0.12, "Recommended: 6 techs, 1 Jet-A truck", [6, 7, 10, 13, 14, 22], BLUE, "FFFFFF");
  [0, 6, 12, 18, 24].forEach(h => txt(s, `${String(h).padStart(2, "0")}:00`, { x: X(h) - 0.35, y: y + 0.08, w: 0.7, h: 0.28, fontSize: 11, color: MUTED, align: "center" }));
  caption(s, x0, y + 0.42, 8.9, "Each bar is one 8-hour shift. Shaded: 11:00 to 18:00, the busiest hours.");
  stat(s, RCOL, 1.5, RW, "98.9%", "on time (today: 96.6%)");
  stat(s, RCOL, 2.75, RW, "7.3 min", "one-in-ten piston wait (today: 22.9)");
  stat(s, RCOL, 4.0, RW, "+$61", "a day against today (±41), on 200 fresh days", { lh: 0.75 });
  notes(s, 11);
}

// ============ 12. Price of service (report Figure 6, drawn natively) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "How fast pistons must be met sets the headcount");
  const labels = ["No arrival standard\n5 techs", "Pistons 20 min, jets 10\n5 techs", "Pistons 15 min\n6 techs", "Pistons 10 min (ours)\n6 techs", "Pistons 5 min\n7 techs"];
  s.addChart(pres.charts.BAR, [{ name: "Minimum cost", labels, values: [2225, 2225, 2483, 2483, 2811] }], {
    x: M, y: 1.75, w: 9.35, h: 4.65, barDir: "col", barGapWidthPct: 60,
    chartColors: [BAR_GREY, BAR_GREY, BAR_GREY, BLUE, BAR_GREY],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "$#,##0", dataLabelFontSize: 14, dataLabelColor: INK, dataLabelFontFace: "+mn-lt",
    valAxisMinVal: 1800, valAxisMaxVal: 3000, valAxisMajorUnit: 200, valAxisLabelFormatCode: "$#,##0",
    valAxisLabelFontSize: 12, valAxisLabelColor: MUTED, valAxisLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 12, catAxisLabelColor: INK, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { color: "E3E7EE", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
  });
  caption(s, M, 1.42, 9.35, "Cheapest schedule meeting each arrival standard, with 95% of departures on time; 200 hold-out days (report Figure 6)");
  [["Late penalty", "Same schedule for any penalty from $100 to $2,000"],
   ["SIPP", "Meets the standards, but costs $350 to $480 a day more"],
   ["Today", "$2,422 a day, and misses the piston standard"]]
    .forEach(([h, b], i) => {
      const y = 1.5 + i * 1.25;
      txt(s, h, { x: RCOL, y, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
      txt(s, b, { x: RCOL, y: y + 0.36, w: RW, h: 0.75, fontSize: 13 });
    });
  notes(s, 12);
}

// ============ 13. Sensitivity and robust schedule (report Table 5) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
  title(s, "It holds in most bad weeks, not on event days");
  // [scenario, [on time %, piston p90 min] for today, recommended, robust]
  const data = [
    ["Base weekday", [96.6, 22.9], [98.9, 7.3], [99.7, 3.6]],
    ["Demand −20%", [98.4, 14.3], [99.6, 4.5], [99.8, 1.9]],
    ["Demand +20%", [90.6, 41.5], [98.3, 12.1], [99.3, 6.9]],
    ["More variable days", [92.8, 36.6], [98.4, 8.3], [99.5, 4.6]],
    ["JSX handled by our FBO", [84.0, 64.1], [96.2, 17.2], [98.9, 9.4]],
    ["Longer jet fueling", [82.2, 50.8], [88.0, 14.7], [97.2, 7.0]],
    ["Weekend", [97.2, 20.1], [99.1, 5.1], [99.7, 2.1]],
    ["Busy event day", [52.8, 210], [69.6, 51.4], [95.2, 26.4]],
  ];
  const fmt = ([p, w]) => {
    const miss = p < 95 || w > 10;
    const o = miss ? { fill: { color: MISS_TINT }, color: MISS_INK } : {};
    return cell(`${p.toFixed(1)}% · ${w >= 100 ? w.toFixed(0) : w.toFixed(1)} min`, { align: "center", ...o });
  };
  const rows = [[hdr("Scenario"), hdr("Today (5)", { align: "center" }), hdr("Recommended (6)", { align: "center" }), hdr("Robust (7)", { align: "center" })]];
  data.forEach(([n, a, b, c]) => rows.push([cell(n), fmt(a), fmt(b), fmt(c)]));
  s.addTable(rows, tableOpts(M, 1.45, [2.95, 2.1, 2.2, 2.1], 0.48));
  caption(s, M, 1.45 + 9 * 0.48 + 0.08, 9.35, "Each cell: departures on time · one-in-ten piston wait. Shaded: misses a standard. 200 hold-out days (report Table 5)");
  txt(s, "Robust schedule", { x: RCOL, y: 1.5, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
  txt(s, "7 techs (06 ×2, 08, 11, 14 ×2, 22) and 2 Jet-A trucks", { x: RCOL, y: 1.86, w: RW, h: 0.75, fontSize: 13 });
  stat(s, RCOL, 2.75, RW, "+$459", "a day over the recommendation");
  stat(s, RCOL, 4.0, RW, "95.2%", "on time on the event day, the best of the three", { lh: 0.75 });
  notes(s, 13);
}

// ============ 14. Recommendation (report Section 7) ============
pres.addSection({ title: "Wrap-up" });
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Wrap-up" });
  title(s, "What we would tell a line manager");
  // the recommendation, with its hold-out results in white tiles
  box(s, M, 1.45, 4.55, 4.95, GOLD_TINT);
  txt(s, "Recommendation", { x: M + 0.3, y: 1.62, w: 4.0, h: 0.45, fontFace: HEAD, fontSize: 20, color: BLUE });
  txt(s, [
    { text: "Six techs starting at 06, 07, 10, 13, 14 and 22, never more than four on duty", options: { bullet: true, breakLine: true } },
    { text: "One Jet-A truck and one 100LL truck", options: { bullet: true, breakLine: true } },
    { text: "Deadline-first dispatch, pistons due an hour after landing", options: { bullet: true, breakLine: true } },
    { text: "A tech held free for any jet that called ahead", options: { bullet: true, breakLine: true } },
    { text: "A separate plan for event days", options: { bullet: true } },
  ], { x: M + 0.3, y: 2.15, w: 4.0, h: 2.6, fontSize: 14, paraSpaceAfter: 6 });
  const tw = 1.22, tg = 0.15;
  [["98.9%", "departures on time"], ["7.3 min", "one-in-ten piston wait"], ["+$61", "a day over today"]].forEach(([big, lab], i) => {
    const x = M + 0.3 + i * (tw + tg);
    box(s, x, 4.9, tw, 1.25, "FFFFFF");
    txt(s, big, { x: x + 0.1, y: 5.0, w: tw - 0.2, h: 0.45, fontFace: HEAD, fontSize: 20, color: BLUE, align: "center", valign: "bottom" });
    txt(s, lab, { x: x + 0.1, y: 5.5, w: tw - 0.2, h: 0.55, fontSize: 11, color: MUTED, align: "center" });
  });

  // two alternatives
  const alt = (y, tag, tagW, h1, body, kpi) => {
    box(s, 5.4, y, 4.55, 2.35);
    pill(s, 5.7, y + 0.25, tagW, tag);
    txt(s, h1, { x: 5.7, y: y + 0.68, w: 4.0, h: 0.4, fontFace: HEAD, fontSize: 18, color: BLUE });
    txt(s, body, { x: 5.7, y: y + 1.12, w: 4.0, h: 0.7, fontSize: 13 });
    txt(s, kpi, { x: 5.7, y: y + 1.85, w: 4.1, h: 0.3, fontSize: 12, bold: true, color: BLUE });
  };
  alt(1.45, "About $200 a day less than today", 2.75, "If pistons can wait 20 minutes",
    "Five techs at 06, 09, 13, 14 and 22 with one Jet-A truck: the same five people, retimed, and one truck fewer.",
    "$2,225 a day · 97.4% on time · pistons 15.5 min");
  alt(4.05, "About $460 a day more", 2.0, "For bad weeks",
    "Seven techs (06 ×2, 08, 11, 14 ×2, 22) and two Jet-A trucks meet every standard except on event days.",
    "$2,942 a day · 99.7% on time · pistons 3.6 min");

  txt(s, "Limits", { x: RCOL, y: 1.5, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
  dotList(s, RCOL, 1.92, RW, [
    ["The 50% market share, service times and costs are assumed", 0.68],
    ["OpenSky misses aircraft without ADS-B", 0.46],
    ["Lavatory, ground power, catering and crew cars are left out, so headcounts are a floor", 0.9],
    ["Trucks never refill, and departures don't depend on arrivals", 0.68],
  ]);
  caption(s, M, 6.5, 9.35, "Results on 200 hold-out days (report Tables 3 and 5, Figure 6)");
  notes(s, 14);
}

// ============ 15. Challenges (DRAFT: team to reword) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Wrap-up" });
  title(s, "Three things were hard");
  const cards = [
    ["Separating private flights from airlines", "70,965 → 10,738", "flights at Oakland → private and business arrivals",
      "OpenSky doesn't label airlines or say which FBO an aircraft used. We dropped airline and cargo callsigns (FedEx and UPS feeders too), airliner types and helicopters, assumed a 50% share, and kept JSX's 1,317 arrivals as a scenario."],
    ["A validation false alarm", "0.645 · 0.642 · 0.641", "reruns on new seeds; the exact Erlang C value is 0.643",
      "One of eight M/M/k intervals missed the exact answer by 1.5 half-widths. 300 more replications showed no bias: with eight intervals at once, one miss is chance. We now use Bonferroni intervals."],
    ["Making the model match the ramp", "4 → 6 techs", "our draft's answer, then the final model's",
      "Holding every arrival to 5 minutes pushed staffing up, but the FBO meets jets at once and pistons wait when it's busy. We added call-ahead, quick turns and the old T-hangars, and split the standard: 5 minutes if called ahead, 10 if not."],
  ];
  const cw = 3.85, gap = 0.25;
  cards.forEach(([h, big, lab, body], i) => {
    const x = M + i * (cw + gap);
    box(s, x, 1.45, cw, 3.9);
    badge(s, x + 0.3, 1.68, i + 1);
    txt(s, h, { x: x + 0.95, y: 1.6, w: cw - 1.2, h: 0.66, fontSize: 15, bold: true, color: BLUE, valign: "middle" });
    txt(s, big, { x: x + 0.3, y: 2.42, w: cw - 0.6, h: 0.45, fontFace: HEAD, fontSize: 22, color: BLUE, valign: "bottom" });
    txt(s, lab, { x: x + 0.3, y: 2.9, w: cw - 0.6, h: 0.42, fontSize: 11, color: MUTED });
    txt(s, body, { x: x + 0.3, y: 3.42, w: cw - 0.6, h: 1.8, fontSize: 13 });
  });
  // what we would do next (report Section 8), in the space left of the webcam
  box(s, M, 5.65, 9.35, 1.05, GOLD_TINT);
  txt(s, "Next, with an FBO's data", { x: M + 0.3, y: 5.78, w: 3.0, h: 0.3, bold: true, color: BLUE, fontSize: 14 });
  txt(s, "Real volumes, staffing and service times would replace our assumptions. Bootstrapping the arrival days would show how much input uncertainty widens the intervals, and linking departures to arrivals would follow each aircraft's stay.",
    { x: M + 0.3, y: 6.08, w: 8.75, h: 0.55, fontSize: 12 });
  notes(s, 15);
}

// ============ 16. Lessons and class fit (DRAFT: team to reword) ============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Wrap-up" });
  title(s, "What we learned, and where it came from");
  const rows = [
    ["Inversion", "Aircraft class, job mix and job lead times", "4, 5"],
    ["Acceptance–rejection", "Fuel gallons by class; each day's random rate factor", "8, 9"],
    ["Thinning", "Arrivals and departures from the hourly OpenSky profile", "9, 10"],
    ["Input modeling, fit tests", "Hourly profile, variance ratio 1.59, tests on every generator", "11, 12"],
    ["Discrete-event simulation", "Event list: landings, departures, shift changes, job ends", "12"],
    ["Queueing, multi-server models", "Simulator reduced to M/M/k matches Erlang C; Little's law", "6–8"],
    ["Confidence intervals", "200 days per estimate, reported with ± half-widths", "5–7, 10, 11"],
    ["Common random numbers", "Every schedule faces the same 200 days", "15, 17"],
    ["Optimization, SAA", "Exact search of 10,875 options, rescored on fresh days", "13–15, 17"],
  ];
  const t = [[hdr("Method"), hdr("Where we used it"), hdr("Lecture", { align: "right" })],
    ...rows.map(([m, w, l]) => [cell(m, { bold: true, color: BLUE }), cell(w), cell(l, { align: "right" })])];
  s.addTable(t, { ...tableOpts(M, 1.45, [2.75, 5.3, 1.3], 0.4), fontSize: 12 });
  box(s, M, 5.65, 9.35, 0.95);
  txt(s, [
    { text: "Beyond the course  ", options: { bold: true, color: BLUE } },
    { text: "SIPP and lagged SIPP (Green, Kolesar and Whitt, 2007), jobs with deadlines that need a tech and a truck at once, call-ahead reservations, exact search with a cost bound" },
  ], { x: M + 0.3, y: 5.65, w: 8.75, h: 0.95, fontSize: 13, valign: "middle" });

  txt(s, "What we learned", { x: RCOL, y: 1.5, w: RW, h: 0.32, bold: true, color: BLUE, fontSize: 15 });
  dotList(s, RCOL, 1.92, RW, [
    ["The input model drove the answer: four techs in our draft, six once the ramp was modeled", 1.1],
    ["When shifts start matters more than how many", 0.68],
    ["Judge a search winner on fresh days, not the days it was picked from (Lecture 17)", 0.9],
  ]);
  notes(s, 16);
}

// ============ 17. Closing ============
{
  const s = pres.addSlide({ masterName: "Closing", sectionTitle: "Wrap-up" });
  s.addText("Thank you", { placeholder: "title" });
  txt(s, "github.com/lucaviness/fbo-sim", { x: M, y: 2.25, w: 7.2, h: 0.5, fontFace: HEAD, fontSize: 24, color: GOLD });
  txt(s, [{ text: "Every number regenerates with fixed seeds:", options: { breakLine: true } }, { text: "run pytest, then sh run_all.sh" }], { x: M, y: 2.85, w: 7.2, h: 0.65, fontSize: 16, color: "FFFFFF" });
  [["6 techs", "retimed, never more than four on duty"], ["98.9%", "of departures on time"], ["+$61", "a day over today's schedule"]].forEach(([big, lab], i) => {
    const x = M + i * 2.45;
    txt(s, big, { x, y: 3.75, w: 2.2, h: 0.55, fontFace: HEAD, fontSize: 28, color: "FFFFFF", valign: "bottom" });
    txt(s, lab, { x, y: 4.35, w: 2.2, h: 0.5, fontSize: 12, color: ON_BLUE });
  });
  txt(s, [
    { text: "Flight data: OpenSky Network (Schäfer et al., 2014).", options: { breakLine: true } },
    { text: "Photos via Wikimedia Commons, CC BY-SA 4.0: Monaam Ben Fredj (marshaller),", options: { breakLine: true } },
    { text: "TeWeBs (fueling), Kakoula10 (tow), Mliu92 (aerial view of Oakland airport)." },
  ], { x: M, y: 5.45, w: 7.4, h: 0.9, fontSize: 11, color: ON_BLUE });
  notes(s, 17);
}

pres.writeFile({ fileName: OUT }).then(f => console.log("wrote " + f));
