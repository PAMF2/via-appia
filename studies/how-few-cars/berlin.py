"""Does the same power law hold on city streets? Berlin, about 250 counting points, hourly counts and speeds.

    python berlin.py download
    python berlin.py check       writes berlin.csv

Source: Digitale Plattform Stadtverkehr Berlin / Verkehrsdetektion Berlin, data licence Germany attribution 2.0.
"""
import csv
import datetime as dt
import gzip
import os
import statistics as st
import sys
import urllib.request

import numpy as np

from life import POWER

URL = "https://mdhopendata.blob.core.windows.net/verkehrsdetektion/{0}/alte_qualitaetssicherung/Messquerschnitte/mq_hr_{0}_{1:02d}.csv.gz"
CACHE = os.path.join(os.environ.get("HOW_FEW_CACHE", "cache"), "berlin")
BASE = (2019, 3)
LATER = [(2019, 5), (2019, 9), (2019, 10), (2020, 4), (2020, 6), (2020, 9), (2020, 10), (2021, 3), (2021, 5), (2021, 10),
         (2022, 3), (2023, 3), (2024, 3)]
RUSH = list(range(7, 10)) + list(range(15, 19))
HOLIDAYS = {"2019-05-01", "2019-05-30", "2020-04-10", "2020-04-13", "2020-06-01", "2021-03-08", "2021-05-13", "2022-03-08", "2023-03-08", "2024-03-08"}


def path(month):
    return os.path.join(CACHE, "{}_{:02d}.csv.gz".format(*month))


def download():
    os.makedirs(CACHE, exist_ok=True)
    for month in [BASE] + LATER:
        if not os.path.exists(path(month)):
            with urllib.request.urlopen(URL.format(*month), timeout=120) as r, open(path(month), "wb") as f:
                f.write(r.read())


def month_of(month):
    """{point: {(day, hour): (vehicles, km/h)}} for Tuesdays to Thursdays that are not public holidays."""
    out = {}
    with gzip.open(path(month), "rt") as f:
        for r in csv.DictReader(f, delimiter=";"):
            d = dt.datetime.strptime(r["tag"], "%d.%m.%Y").date()
            q, v = int(r["q_kfz_mq_hr"]), int(r["v_kfz_mq_hr"])
            if d.weekday() in (1, 2, 3) and str(d) not in HOLIDAYS and q > 0 and v > 0:
                out.setdefault(r["mq_name"], {})[str(d), int(r["stunde"])] = (q, v)
    return out


def rush(point, free, limit=0.7):
    """Mean rush traffic per hour, mean delay (vehicle-hours per km and hour) while jammed, share of rush hours jammed."""
    rows = [x for (_, h), x in point.items() if h in RUSH]
    late = [q * (1 / v - 1 / free) if v < limit * free else 0.0 for q, v in rows]
    return st.mean(q for q, _ in rows), st.mean(late), st.mean(x > 0 for x in late)


def check():
    base = month_of(BASE)
    free = {k: min(113, float(np.percentile([v for (_, h), (_, v) in p.items() if 6 <= h < 22], 85))) for k, p in base.items() if len(p) > 150}
    rows = []
    for month in LATER:
        later = month_of(month)
        both = [k for k in free if len(later.get(k, ())) > 150]
        a = [rush(base[k], free[k]) for k in both]
        b = [rush(later[k], free[k]) for k in both]
        change = sum(x[0] for x in b) / sum(x[0] for x in a) - 1
        rows.append(dict(period="{}-{:02d}".format(*month), points=len(both), traffic_change=round(change, 4),
                         predicted_left=round((1 + change) ** POWER, 4), measured_left=round(sum(x[1] for x in b) / sum(x[1] for x in a), 4),
                         jammed_before=round(st.mean(x[2] for x in a), 4), jammed_after=round(st.mean(x[2] for x in b), 4)))
        print(*rows[-1].values())
    with open("berlin.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1]]()
