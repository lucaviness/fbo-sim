"""Pull KOAK arrivals from the regular OpenSky REST API (no Trino access needed).

Auth: OAuth2 client credentials from the JSON file downloaded on the OpenSky account page
(keys clientId, clientSecret). Path from $OPENSKY_CREDENTIALS, default ~/Downloads/credentials.json.
The file stays outside the repo; never commit it.

Run:  .venv/bin/python -m scripts.pull_opensky_api 2026-05-01 2026-10-31
Writes data/koak_flights_raw.csv (one row per arrival; resumable: days already in the file are skipped).
The API only allows windows of at most 2 days per request, and a 2-day window costs the same
credits (30) as a 1-day one, so we ask for two UTC days at a time. To resume a partial pull, use
the same start date.
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
API = "https://opensky-network.org/api/flights/arrival"
FIELDS = ["icao24", "callsign", "firstSeen", "lastSeen", "estDepartureAirport", "estArrivalAirport"]
OUT = os.path.join("data", "koak_flights_raw.csv")


def get_token():
    path = os.path.expanduser(os.environ.get("OPENSKY_CREDENTIALS", "~/Downloads/credentials.json"))
    c = json.load(open(path))
    body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": c["clientId"],
                                   "client_secret": c["clientSecret"]}).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=30) as r:
        return json.load(r)["access_token"]


def fetch_window(token, day, airport="KOAK", days=2):
    """Returns (list of flights, remaining credits header). 404 means 'no flights found'."""
    begin = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    url = f"{API}?airport={airport}&begin={begin}&end={begin + days * 86400}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r), r.headers.get("X-Rate-Limit-Remaining")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return [], e.headers.get("X-Rate-Limit-Remaining")
        raise


def main(start, stop):
    os.makedirs("data", exist_ok=True)
    done = set()
    if os.path.exists(OUT):
        with open(OUT) as f:
            done = {row["query_day"] for row in csv.DictReader(f)}
    new_file = not os.path.exists(OUT)
    token, t_token = get_token(), time.time()
    day, last = dt.date.fromisoformat(start), dt.date.fromisoformat(stop)
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["query_day"] + FIELDS)
        if new_file:
            w.writeheader()
        while day <= last:
            if day.isoformat() not in done:
                if time.time() - t_token > 1200:                 # tokens expire after ~30 min
                    token, t_token = get_token(), time.time()
                flights, remaining = fetch_window(token, day, days=min(2, (last - day).days + 1))
                for fl in flights:
                    w.writerow({"query_day": day.isoformat(), **{k: (fl.get(k) or "") for k in FIELDS}})
                if not flights:                                  # keep a marker so the day is not re-queried
                    w.writerow({"query_day": day.isoformat()})
                f.flush()
                print(day, len(flights), "arrivals | credits left:", remaining, flush=True)
                time.sleep(1.0)
            day += dt.timedelta(days=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
