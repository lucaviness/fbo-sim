#!/bin/sh
# Regenerate every result, figure and report table from scratch, in dependency order.
# Run from the repo root:  sh run_all.sh      (about 1-1.5 h on 10 cores; Experiment 4 is most of it)
set -e
PY=.venv/bin/python
$PY -m pytest -q                       # validation first (CLAUDE.md rule 4)
$PY -m scripts.exp1_baseline      > results/exp1_log.txt
$PY -m scripts.exp2_sipp          > results/exp2_log.txt
$PY -m scripts.exp3_shift_opt     > results/exp3_log.txt
$PY -m scripts.exp5_dispatch      > results/exp5_log.txt
$PY -m scripts.exp6_service_price > results/exp6_log.txt
$PY -m scripts.exp7_robust        > results/exp7_log.txt   # needs exp3 and exp6
$PY -m scripts.exp8_feeders       > results/exp8_log.txt   # needs exp3, exp6, exp7
$PY -m scripts.exp4_sensitivity   > results/exp4_log.txt   # needs exp3
$PY -m scripts.fig_schedules
$PY -m scripts.fig_service_price
$PY -m scripts.fig_cost_vs_ontime
$PY -m scripts.fig_hourly
command -v ffmpeg >/dev/null && $PY -m scripts.anim_same_day   # video clip; needs ffmpeg
$PY -m scripts.fig_diagrams
$PY -m scripts.make_report_tables
sh report/build.sh                     # report/Staffing_the_Ramp_final.pdf
echo "done: results/ and the report PDF regenerated"
