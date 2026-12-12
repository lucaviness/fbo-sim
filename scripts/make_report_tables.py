"""Turn the results CSVs into the markdown tables used in report/final_report.md.
Run after the experiments:  .venv/bin/python -m scripts.make_report_tables
Writes results/report_tables.md (paste/refresh the tables in the report from this file)."""
import os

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
    parts.append(md("T14. Optimum under each dispatch rule (hold-out days)", service_table(pd.read_csv(out("exp3_rule_comparison.csv")), ["case", "jeta_trucks", "avgas_trucks"])))

    if os.path.exists(out("exp4_sensitivity.csv")):
        e4 = pd.read_csv(out("exp4_sensitivity.csv"))
        parts.append(md("T15. Sensitivity (200 hold-out days per scenario)", service_table(e4, ["scenario", "case", "schedule", "jeta_trucks"])))
    if os.path.exists(out("exp4b_robust.csv")):
        e = pd.read_csv(out("exp4b_robust.csv"))
        parts.append(md("T16. Fixed schedules across scenarios (200 hold-out days)", service_table(e, ["scenario", "case", "schedule", "jeta_trucks"])))
    with open(out("report_tables.md"), "w") as f:
        f.write("\n".join(parts))
    print("wrote", out("report_tables.md"))


if __name__ == "__main__":
    main()
