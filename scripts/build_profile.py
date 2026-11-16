"""Build model inputs from an arrivals CSV (columns: arrival_time_utc, callsign, typecode).
Run:  .venv/bin/python -m scripts.build_profile data/koak_arrivals.csv      (or data/koak_departures.csv,
      which writes results/departure_profile*.json; keys keep the "arrivals" names)
Writes results/data_profile.json (all GA/business arrivals) and
results/data_profile_excluding_local_flights.json (drops flights that also took off from KOAK). Copy the values into config.yaml and change their source tag to
DATA (the script does not edit the config for you, so every change is deliberate)."""
import sys

import pandas as pd

from scripts.common import save_json
from src.flight_data import build_profile

if __name__ == "__main__":
    df = pd.read_csv(sys.argv[1], dtype=str)
    dep = "departure_time_utc" in df.columns                     # departures file -> separate outputs
    tcol, tag = ("departure_time_utc", "departure_profile") if dep else ("arrival_time_utc", "data_profile")
    save_json(f"{tag}_excluding_local_flights.json", build_profile(df, exclude_local=True, time_col=tcol))
    prof = build_profile(df, time_col=tcol)                       # printed summary below: all GA flights
    save_json(f"{tag}.json", prof)
    d = prof["weekday_daily_dispersion"]
    print(f"kept {prof['n_arrivals_kept']} flights, dropped {prof['n_dropped_as_airline_or_cargo']} airline/cargo/other, "
          f"{100 * prof['share_unknown_type']:.1f}% unknown type")
    print(f"weekday flights/day {prof['field_arrivals_weekday']:.1f}; daily VMR {d['vmr']:.2f} "
          f"(p={d['p_value_overdispersed']:.4f}); implied daily_cv {d['implied_daily_cv']:.2f}")
    print("OVERDISPERSED: set demand.daily_cv to the implied value" if d["p_value_overdispersed"] < 0.05
          else "No evidence of overdispersion: plain Poisson (daily_cv = 0) is adequate")
