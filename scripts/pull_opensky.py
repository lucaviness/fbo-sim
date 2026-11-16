"""Pull KOAK departures (or arrivals) from the OpenSky Trino historical database.

Needs Trino access on the OpenSky account and `username = <opensky username>` in pyopensky's
settings file (macOS: ~/Library/Application Support/pyopensky/settings.conf). Leave the password
empty: a browser window opens for login. The username on the query must match the browser login.

Efficient-use rules we follow (https://openskynetwork.github.io/opensky-api/trino.html):
every query filters on the partition column `day`, covers one month, selects only the columns we
need (never `track`), and queries run one after another on a single connection.

Run:  .venv/bin/python -m scripts.pull_opensky departures 2026-05-01 2026-10-31
Writes data/koak_departures_raw.csv (or data/koak_arrivals_trino_raw.csv for `arrivals`).
"""
import datetime as dt
import os
import sys

import pandas as pd

COLS = "icao24, callsign, firstseen, lastseen, estdepartureairport, estarrivalairport"


def ts(d):
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())


def month_chunks(start, stop):
    a = start
    while a <= stop:
        b = min((a.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1), stop)
        yield a, b
        a = b + dt.timedelta(days=1)


def main(direction, start, stop, airport="KOAK"):
    from pyopensky.trino import Trino
    col, tcol = (("estdepartureairport", "firstseen") if direction == "departures"
                 else ("estarrivalairport", "lastseen"))
    start, stop = dt.date.fromisoformat(start), dt.date.fromisoformat(stop)
    frames = []
    with Trino().engine().connect() as conn:                 # one login, one connection
        for a, b in month_chunks(start, stop):
            # `day` is the UTC day of lastseen; a flight that departs late on day b can land on b+1
            q = (f"select {COLS} from flights_data4 where day >= {ts(a)} and day <= {ts(b + dt.timedelta(days=1))} "
                 f"and {col} = '{airport}' and {tcol} >= {ts(a)} and {tcol} < {ts(b + dt.timedelta(days=1))}")
            df = pd.read_sql(q, conn)
            print(a, "to", b, len(df), direction, flush=True)
            frames.append(df)
    out = pd.concat(frames).drop_duplicates(subset=["icao24", "firstseen"])
    os.makedirs("data", exist_ok=True)
    path = "data/koak_departures_raw.csv" if direction == "departures" else "data/koak_arrivals_trino_raw.csv"
    out.to_csv(path, index=False)
    print(len(out), direction, "written to", path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
