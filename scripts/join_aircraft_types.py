"""Join the raw OpenSky arrivals with the OpenSky aircraft database to add the ICAO type code.
Run:  .venv/bin/python -m scripts.join_aircraft_types [arrivals|departures]
In:   data/koak_flights_raw.csv (scripts/pull_opensky_api.py) or data/koak_departures_raw.csv
      (scripts/pull_opensky.py departures ...)
      data/aircraft_db/aircraft-database-complete-2025-08.csv
      (download: https://s3.opensky-network.org/data-samples/metadata/aircraft-database-complete-2025-08.csv)
Out:  data/koak_arrivals.csv / data/koak_departures.csv with the event time (UTC), callsign,
      typecode, icao_class, other_airport (the other end of the flight), icao24
"""
import sys

import pandas as pd

DB = "data/aircraft_db/aircraft-database-complete-2025-08.csv"


def main(direction="arrivals"):
    """arrivals: REST pull (camelCase columns), event time = lastSeen, other end = departure airport.
    departures: Trino pull (lowercase columns), event time = firstseen, other end = arrival airport."""
    if direction == "arrivals":
        raw, out, tcol, other, name = "data/koak_flights_raw.csv", "data/koak_arrivals.csv", "lastSeen", "estDepartureAirport", "arrival_time_utc"
        first = "firstSeen"
    else:
        raw, out, tcol, other, name = "data/koak_departures_raw.csv", "data/koak_departures.csv", "firstseen", "estarrivalairport", "departure_time_utc"
        first = "firstseen"
    fl = pd.read_csv(raw, dtype=str).dropna(subset=["icao24"])
    fl = fl.drop_duplicates(subset=["icao24", first])
    db = pd.read_csv(DB, quotechar="'", dtype=str, usecols=["icao24", "typecode", "icaoAircraftClass"],
                     on_bad_lines="skip").drop_duplicates("icao24")
    d = fl.merge(db, on="icao24", how="left")
    d[name] = pd.to_datetime(d[tcol].astype("int64"), unit="s", utc=True)
    d = d.rename(columns={"icaoAircraftClass": "icao_class", other: "other_airport"})
    d["callsign"] = d["callsign"].fillna("").str.strip()
    d[[name, "callsign", "typecode", "icao_class", "other_airport", "icao24"]].to_csv(out, index=False)
    print(len(d), direction + ";", f"{100 * d.typecode.notna().mean():.1f}% with a type code;",
          f"{100 * d.icao_class.notna().mean():.1f}% with an ICAO class")


if __name__ == "__main__":
    main(*sys.argv[1:2])
