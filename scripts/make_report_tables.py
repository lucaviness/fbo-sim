"""Turn the results CSVs into the markdown tables used in report/final_report.md.
Run after the experiments:  .venv/bin/python -m scripts.make_report_tables
Writes results/report_tables.md (paste/refresh the tables in the report from this file) and
results/report_appendix.md (Appendix A parameter table from config.yaml, Appendix B dispatch-allowance sweep)."""
import os

import yaml

import pandas as pd

from scripts.common import out


def pm(df, col, scale=1.0, nd=1):
    return [f"{scale * m:.{nd}f} ± {scale * h:.{nd}f}" for m, h in zip(df[col], df[col + "_hw"])]


def service_table(df, first_cols):
    t = df[first_cols].copy()
    t["on time %"] = pm(df, "on_time", 100, 1)
    t["late deps/day"] = pm(df, "n_late", 1, 2)
    t["arrival wait, mean min"] = pm(df, "mean_wait", 1, 2)
    t["arrival wait, P90 min"] = pm(df, "p90_wait", 1, 1)
    t["tech util %"] = pm(df, "tech_util", 100, 1)
    t["total cost $/day"] = pm(df, "total_cost", 1, 0)
    return t


def md(title, t):
    return f"### {title}\n\n{t.to_markdown(index=False)}\n"


def main():
    parts = []
    e1 = pd.read_csv(out("exp1_baseline_metrics.csv"))
    parts.append(md("T1. Baseline schedule (200 replications, mean ± 95% CI half-width)", service_table(e1, ["case"])))
    c = e1.iloc[[0]]
    cost = pd.DataFrame({"component": ["labor", "trucks", "late-departure penalties", "arrival waiting", "total"],
                         "$/day": [pm(c, k, 1, 0)[0] for k in ["labor_cost", "truck_cost", "penalty_cost", "wait_cost", "total_cost"]]})
    parts.append(md("T2. Baseline cost breakdown (weekday, EDF)", cost))
    u = pd.DataFrame({"resource": ["techs", "Jet-A trucks", "100LL truck"],
                      "utilisation %": [pm(c, k, 100, 1)[0] for k in ["tech_util", "util_JetA", "util_100LL"]]})
    parts.append(md("T3. Baseline utilisation (weekday, EDF)", u))
    parts.append(md("T4. Dispatch rules, paired differences on common random numbers", pd.read_csv(out("exp1_rule_differences.csv")).round(4)))
    sw = pd.read_csv(out("exp1_edf_slack_sweep.csv"))
    t = sw[["case"]].copy()
    t["on time %"] = pm(sw, "on_time", 100, 1); t["arrival wait, mean min"] = pm(sw, "mean_wait", 1, 2)
    t["total cost $/day"] = pm(sw, "total_cost", 1, 0)
    parts.append(md("T5. EDF arrival-slack sweep (baseline schedule)", t))
    parts.append(md("T6. Replications needed for a target CI half-width", pd.read_csv(out("exp1_sample_size.csv")).round(4)))
    parts.append(md("T7. Common random numbers vs independent sampling (baseline vs baseline + 1 tech at 10:00)", pd.read_csv(out("exp1_crn_demo.csv")).round(4)))

    r = pd.read_csv(out("exp2_requirements.csv"))
    parts.append(md("T8. SIPP inputs and hourly requirements", r[["hour", "jobs_per_hour", "jobs_per_hour_lagged", "sipp_techs", "lagged_sipp_techs", "sipp_shift_cover", "baseline"]].round(2)))
    e2 = pd.read_csv(out("exp2a_metrics.csv"))
    t = service_table(e2, ["case"]); t.insert(1, "tech-hours/day", (e2.labor_cost / 45).round(0).astype(int))
    parts.append(md("T9. SIPP schedules simulated in the full model", t))
    b = pd.read_csv(out("exp2b_metrics.csv"))
    t = b[["case", "tech_hours"]].copy(); t["arrival wait, mean min"] = pm(b, "mean_wait", 1, 2); t["arrival wait, P90 min"] = pm(b, "p90_wait", 1, 1)
    parts.append(md("T10. What-if with 4x longer jobs: SIPP vs lagged SIPP", t))
    h = pd.read_csv(out("exp2b_hourly.csv"))
    hp = h.pivot(index="hour", columns="plan", values=["staff", "p_arrival_wait_gt_tau"])
    hp.columns = [f"{a}: {b}" for a, b in hp.columns]
    parts.append(md("T11. What-if by hour (share of arrivals waiting > 15 min; SIPP target 0.05)", hp.round(3).reset_index()))

    e3 = pd.read_csv(out("exp3_top10_holdout.csv"))
    t = service_table(e3, ["case", "n_techs", "jeta_trucks", "avgas_trucks"])
    t["cost vs baseline $/day"] = [f"{m:.0f} ± {h:.0f}" if pd.notna(m) else "" for m, h in zip(e3.cost_minus_baseline, e3.cost_minus_baseline_hw)]
    parts.append(md("T12. Ten cheapest feasible schedules, re-run on 200 hold-out days", t))
    parts.append(md("T13. Best shift pattern for each truck fleet (search replications)", pd.read_csv(out("exp3_best_by_fleet.csv")).round(3)))
    if os.path.exists(out("exp3_rule_comparison.csv")):
        parts.append(md("T14. Optimum under each dispatch rule (hold-out days)", service_table(pd.read_csv(out("exp3_rule_comparison.csv")), ["case", "jeta_trucks", "avgas_trucks"])))

    if os.path.exists(out("exp4_sensitivity.csv")):
        e4 = pd.read_csv(out("exp4_sensitivity.csv"))
        parts.append(md("T15. Sensitivity (200 hold-out days per scenario)", service_table(e4, ["scenario", "case", "schedule", "jeta_trucks"])))
    e5 = pd.read_csv(out("exp5_dispatch.csv"))
    e5 = e5[e5.pick == "optimum"]
    t = e5[["case", "schedule", "n_techs", "jeta_trucks"]].copy()
    t["on time %"] = pm(e5, "on_time", 100, 1); t["pistons P90 wait min"] = pm(e5, "p90_wait_unannounced", 1, 1)
    t["total cost $/day"] = pm(e5, "total_cost", 1, 0)
    t["vs EDF 15"] = [f"{m:.0f} ± {h:.0f}" for m, h in zip(e5.cost_minus_edf15_opt, e5.cost_minus_edf15_opt_hw)]
    parts.append(md("T16. Each dispatch rule with its own optimal schedule (Experiment 5, hold-out days)", t))
    e6 = pd.read_csv(out("exp6_service_price.csv"))
    parts.append(md("T17. Price of service (Experiment 6, hold-out days)", e6[["grid", "on_time_target", "wait_target", "penalty", "schedule", "n_techs", "jeta_trucks", "on_time", "p90_wait_called", "p90_wait_unannounced", "total_cost", "total_cost_hw"]].round(3)))
    e7 = pd.read_csv(out("exp7_robust.csv"))
    t = e7[["scenario", "case", "schedule"]].copy()
    t["on time %"] = pm(e7, "on_time", 100, 1); t["jets P90 min"] = e7.p90_wait_called.round(1)
    t["pistons P90 min"] = e7.p90_wait_unannounced.round(1); t["total cost $/day"] = pm(e7, "total_cost", 1, 0)
    parts.append(md("T18. Fixed schedules across scenarios (Experiment 7, hold-out days)", t))
    with open(out("report_tables.md"), "w") as f:
        f.write("\n".join(parts))
    print("wrote", out("report_tables.md"))
    write_appendix(sw)


def _fmt(v):
    if isinstance(v, dict):
        return ", ".join(f"{k}: {_fmt(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "[" + ", ".join(_fmt(x) for x in v) + "]" if len(v) <= 6 else f"{len(v)} values (hourly profile)"
    return str(v)


def write_appendix(sw):
    cfg = yaml.safe_load(open("config.yaml"))
    rows = []
    for sec, params in cfg.items():
        for name, p in params.items():
            if not isinstance(p, dict) or "value" not in p:
                continue
            src = str(p.get("source", ""))
            tag = src.split(":")[0].split(" ")[0]
            rows.append(f"| {sec}.{name.replace('_', '\\_')} | {_fmt(p['value'])} | {p.get('units', '')} | {tag} |")
    a = ["## Appendix A. Parameters {.unnumbered}", "",
         "Every parameter in `config.yaml`, with its source tag. The full source notes (data files, citations and",
         "the `DECISIONS.md` entry behind each assumption) are in the file itself.", "",
         "| Parameter | Value | Units | Source |", "|:----------------------------------|:-----------------|:------------------------------------|:-----------|", *rows, "",
         "Table: Model parameters (`config.yaml`).", "",
         "## Appendix B. Dispatch allowance on the baseline schedule {.unnumbered}", "",
         "| Rule | On time % | Arrival wait, mean (min) | Arrival wait, P90 (min) | Total cost $/day |", "|:------------------------------|:-----------|:-----------|:-----------|:-----------|"]
    for _, r in sw.iterrows():
        name = r.case.replace("edf_fcfs, arrival slack", "EDF, arrivals due").replace(" min", " min after landing") if r.case != "fcfs" else "First come, first served"
        a.append(f"| {name} | {100 * r.on_time:.1f} ± {100 * r.on_time_hw:.1f} | {r.mean_wait:.2f} | {r.p90_wait:.1f} | {r.total_cost:,.0f} ± {r.total_cost_hw:.0f} |")
    a += ["", "Table: EDF with different allowances for unannounced arrivals, and first come first served, on the baseline schedule (200 days, `results/exp1_edf_slack_sweep.csv`).", ""]
    with open(out("report_appendix.md"), "w") as f:
        f.write("\n".join(a).replace("|  |", "| |"))
    print("wrote", out("report_appendix.md"))


if __name__ == "__main__":
    main()
