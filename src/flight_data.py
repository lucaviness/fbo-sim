"""Turn a table of observed KOAK arrivals into model inputs (drop-in replacement for the ASSUMPTION
profile). Input columns: arrival_time_utc, callsign, typecode. Source can be OpenSky (see
scripts/pull_opensky.py) or anything else with those three columns.

Steps: UTC -> America/Los_Angeles; drop airline/cargo (South Field) by callsign prefix and type;
map type codes to the four classes; hourly counts per day -> lambda(t), class mix, overdispersion.
The exclusion and class lists below are editable starting points, not complete (tag: ASSUMPTION).
"""
import numpy as np
import pandas as pd

from .data_checks import daily_dispersion, overdispersion_by_hour

AIRLINE_PREFIXES = ["SWA", "UAL", "DAL", "AAL", "ASA", "SKW", "NKS", "JBU", "HAL", "VOI", "AAY", "FFT",
                    "QXE", "ENY", "FDX", "UPS", "GTI", "ABX", "ATN", "CKS", "AJT", "SCX"]
AIRLINER_TYPES = ["B737", "B738", "B739", "B38M", "B39M", "B752", "B753", "B763", "B77L", "B744", "B748",
                  "A319", "A320", "A321", "A20N", "A21N", "A306", "MD11", "E75L", "E75S", "CRJ7", "CRJ9"]
CLASS_OF_TYPE = {
    "piston": ["C172", "C182", "C152", "C206", "C210", "P28A", "P28B", "PA32", "PA34", "PA46", "SR20",
               "SR22", "S22T", "BE36", "BE35", "BE58", "M20P", "DA40", "DA42", "C310", "C340", "C414"],
    "turboprop": ["PC12", "BE20", "BE9L", "B350", "C208", "TBM7", "TBM8", "TBM9", "P46T"],
    "light_mid_jet": ["C25A", "C25B", "C25C", "C510", "C525", "C560", "C56X", "C680", "C68A", "E50P", "E55P",
                      "E545", "E550", "LJ35", "LJ45", "LJ60", "LJ75", "PC24", "H25B", "BE40", "CL30", "CL35",
                      "G150", "G280", "C700", "C750", "FA50", "SF50", "HDJT"],
    "large_jet": ["GLF4", "GLF5", "GLF6", "GLEX", "GL5T", "GL7T", "G550", "G650", "CL60", "F900", "F2TH",
                  "FA7X", "FA8X", "E135", "E35L", "GALX"],
}
TYPE_TO_CLASS = {t: c for c, ts in CLASS_OF_TYPE.items() for t in ts}


def prepare(df):
    """Returns the filtered GA/business arrivals with local time, hour, date, weekend flag, class."""
    d = df.copy()
    d["local"] = pd.to_datetime(d["arrival_time_utc"], utc=True).dt.tz_convert("America/Los_Angeles")
    cs = d["callsign"].fillna("").str.strip().str.upper()
    tc = d["typecode"].fillna("").str.strip().str.upper()
    keep = ~cs.str[:3].isin(AIRLINE_PREFIXES) & ~tc.isin(AIRLINER_TYPES)
    d = d[keep].copy()
    d["class"] = tc[keep].map(TYPE_TO_CLASS).fillna("unknown")
    d["hour"] = d["local"].dt.hour
    d["date"] = d["local"].dt.date
    d["weekend"] = d["local"].dt.day_of_week >= 5
    return d


def daily_hour_counts(d, weekend):
    """Array (n_days, 24) of counts; days with zero observed arrivals are included as zero rows."""
    all_days = pd.date_range(min(d["date"]), max(d["date"]), freq="D")
    days = [x.date() for x in all_days if (x.day_of_week >= 5) == weekend]
    sub = d[d["weekend"] == weekend]
    tab = sub.groupby(["date", "hour"]).size().unstack(fill_value=0).reindex(index=days, columns=range(24), fill_value=0)
    return tab.to_numpy()


def build_profile(df):
    """Dict of DATA-ready values for config.yaml plus the overdispersion report."""
    d = prepare(df)
    wd, we = daily_hour_counts(d, False), daily_hour_counts(d, True)
    known = d[d["class"] != "unknown"]
    mix = known["class"].value_counts(normalize=True)
    return {
        "n_arrivals_kept": int(len(d)), "n_dropped_as_airline_or_cargo": int(len(df) - len(d)),
        "share_unknown_type": float((d["class"] == "unknown").mean()),
        "field_arrivals_weekday": float(wd.sum(axis=1).mean()),
        "field_arrivals_weekend": float(we.sum(axis=1).mean()) if len(we) else None,
        "hourly_shape": [float(x) for x in wd.mean(axis=0) / wd.mean(axis=0).sum()],
        "class_probs": [float(mix.get(c, 0.0)) for c in ["piston", "turboprop", "light_mid_jet", "large_jet"]],
        "weekday_daily_dispersion": daily_dispersion(wd),
        "weekday_hourly_dispersion": overdispersion_by_hour(wd).round(4).to_dict(orient="records"),
    }
