"""Shared helpers for experiment scripts. Run scripts from the repo root:
    .venv/bin/python -m scripts.exp1_baseline
"""
import json
import os

import pandas as pd

from src.analysis import mean_ci
from src.config import load_config
from src.schedules import staffing_from_starts

ROOT = os.path.join(os.path.dirname(__file__), "..")
RESULTS = os.path.join(ROOT, "results")
os.makedirs(RESULTS, exist_ok=True)
FRESH = 100_000          # first replication id of the hold-out set (never used for searching)
REPORT_COLS = ["on_time", "n_late", "mean_wait", "p90_wait", "p90_wait_called", "p90_wait_unannounced",
               "deferred_in_window", "quick_turn_minutes", "tech_util", "util_JetA", "util_100LL",
               "labor_cost", "truck_cost", "penalty_cost", "wait_cost", "total_cost"]


def out(name):
    return os.path.join(RESULTS, name)


def ci_row(label, df, cols=REPORT_COLS):
    """One row: 'mean ± half-width' numbers for each metric (95% CI across replications)."""
    row = {"case": label, "n_reps": len(df)}
    for c in cols:
        if c in df:
            m, hw, _ = mean_ci(df[c])
            row[c], row[c + "_hw"] = m, hw
    return row


def staff_of(cfg, starts):
    return staffing_from_starts({int(k): v for k, v in starts.items()}, cfg.shifts.shift_hours)


def save_json(name, obj):
    with open(out(name), "w") as f:
        json.dump(obj, f, indent=2)


def load_json(name):
    with open(out(name)) as f:
        return json.load(f)
