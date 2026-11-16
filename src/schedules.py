"""Shift patterns -> hourly staffing arrays."""
import numpy as np


def staffing_from_starts(starts, shift_hours=8):
    """starts: dict {start_hour: n_techs}. Returns list of 24 hourly on-shift counts (daily periodic,
    shifts that start late wrap past midnight)."""
    staff = np.zeros(24, dtype=int)
    for s, n in starts.items():
        for k in range(shift_hours):
            staff[(s + k) % 24] += n
    return [int(x) for x in staff]
