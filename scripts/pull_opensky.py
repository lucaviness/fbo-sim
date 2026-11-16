"""Pull KOAK arrivals from the OpenSky Trino database with pyopensky.

*** UNTESTED: written without credentials. Expect to adjust column names on first run. ***
Needs: pip install pyopensky, and an OpenSky account with Trino access configured.
Run:  .venv/bin/python -m scripts.pull_opensky 2026-05-01 2026-10-31
Writes data/koak_arrivals.csv with columns arrival_time_utc, callsign, typecode, icao24,
which scripts/build_profile.py then consumes.
Known limits: only ADS-B-equipped aircraft that OpenSky receivers saw land; this undercounts
piston traffic, so treat counts as a lower bound.
"""
import os
import sys

if __name__ == "__main__":
    from pyopensky.trino import Trino
    start, stop = sys.argv[1], sys.argv[2]
    trino = Trino()
    flights = trino.flightlist(start, stop, arrival_airport="KOAK")
    aircraft = trino.query("select icao24, typecode from aircraft_database")   # table name may differ
    df = flights.merge(aircraft, on="icao24", how="left")
    df = df.rename(columns={"lastseen": "arrival_time_utc"})[["arrival_time_utc", "callsign", "typecode", "icao24"]]
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/koak_arrivals.csv", index=False)
    print(len(df), "arrivals written to data/koak_arrivals.csv")
