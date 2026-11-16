"""Join the raw OpenSky arrivals with the OpenSky aircraft database to add the ICAO type code.
Run:  .venv/bin/python -m scripts.join_aircraft_types
In:   data/koak_flights_raw.csv (scripts/pull_opensky_api.py)
      data/aircraft_db/aircraft-database-complete-2025-08.csv
      (download: https://s3.opensky-network.org/data-samples/metadata/aircraft-database-complete-2025-08.csv)
Out:  data/koak_arrivals.csv with arrival_time_utc, callsign, typecode, icao_class, dep_airport, icao24
"""
import pandas as pd

RAW = "data/koak_flights_raw.csv"
DB = "data/aircraft_db/aircraft-database-complete-2025-08.csv"
OUT = "data/koak_arrivals.csv"


def main():
    fl = pd.read_csv(RAW, dtype=str).dropna(subset=["icao24"])
    fl = fl.drop_duplicates(subset=["icao24", "firstSeen"])
    db = pd.read_csv(DB, quotechar="'", dtype=str, usecols=["icao24", "typecode", "icaoAircraftClass"],
                     on_bad_lines="skip").drop_duplicates("icao24")
    d = fl.merge(db, on="icao24", how="left")
    d["arrival_time_utc"] = pd.to_datetime(d["lastSeen"].astype("int64"), unit="s", utc=True)
    d = d.rename(columns={"icaoAircraftClass": "icao_class", "estDepartureAirport": "dep_airport"})
    d["callsign"] = d["callsign"].fillna("").str.strip()
    d[["arrival_time_utc", "callsign", "typecode", "icao_class", "dep_airport", "icao24"]].to_csv(OUT, index=False)
    print(len(d), "arrivals;", f"{100 * d.typecode.notna().mean():.1f}% with a type code;",
          f"{100 * d.icao_class.notna().mean():.1f}% with an ICAO class")


if __name__ == "__main__":
    main()
