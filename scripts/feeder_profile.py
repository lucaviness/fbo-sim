"""FedEx feeder traffic at KOAK (West Air, callsign PCM; Baron Aviation, BXR; all Cessna 208 Caravans).

These are dropped from the base-case profile by the airline/cargo callsign filter (src/flight_data.py),
but the feeders park at Signature and are served by it, so the "FedEx feeders" scenario adds them
back (D-39). This script measures their weekday volume and hourly shape from the raw OpenSky files.
Run:  .venv/bin/python -m scripts.feeder_profile      (needs data/koak_arrivals.csv, data/koak_departures.csv)
Writes results/feeder_profile.json; the values are copied into config.yaml with a DATA tag.
"""
import pandas as pd

from scripts.common import save_json

FEEDERS = ["PCM", "BXR"]
START, END = "2026-05-01", "2026-10-31"


def profile(path, tcol):
    d = pd.read_csv(path)
    d = d[d.callsign.astype(str).str.strip().str[:3].isin(FEEDERS)]
    t = pd.to_datetime(d[tcol], utc=True).dt.tz_convert("America/Los_Angeles")
    wd = t.dt.day_of_week < 5
    n_wd = pd.bdate_range(START, END).size
    n_we = (pd.Timestamp(END) - pd.Timestamp(START)).days + 1 - n_wd
    shape = t[wd].dt.hour.value_counts(normalize=True).reindex(range(24), fill_value=0.0)
    return {"n": int(len(d)), "per_weekday": round(wd.sum() / n_wd, 2), "per_weekend_day": round((~wd).sum() / n_we, 2),
            "aircraft": int(d.icao24.nunique()), "types": d.typecode.value_counts().to_dict(),
            "weekday_hourly_shape": [round(float(x), 4) for x in shape]}


def main():
    res = {"operators": FEEDERS, "window": [START, END],
           "arrivals": profile("data/koak_arrivals.csv", "arrival_time_utc"),
           "departures": profile("data/koak_departures.csv", "departure_time_utc")}
    save_json("feeder_profile.json", res)
    for k in ("arrivals", "departures"):
        r = res[k]
        print(k, r["n"], "per weekday", r["per_weekday"], "weekend", r["per_weekend_day"], r["types"])
        print("  shape", r["weekday_hourly_shape"])


if __name__ == "__main__":
    main()
