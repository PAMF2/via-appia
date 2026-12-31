"""Download National Highways WebTRIS counts and speeds around ten English cities.

    python england.py sites      choose the detectors (one probe day)
    python england.py days       download the base days and the test days

Everything goes to $HOW_FEW_CACHE (default: ./cache). Open Government Licence v3.0.
"""
import concurrent.futures as cf
import gzip
import json
import math
import os
import re
import sys
import time
import urllib.request

API = "https://webtris.nationalhighways.co.uk/api/v1.0"
CACHE = os.path.join(os.environ.get("HOW_FEW_CACHE", "cache"), "england")
CITIES = {  # center, and the largest radius in km
    "London": (51.50, -0.45, 32), "Birmingham": (52.50, -1.85, 22), "Manchester": (53.48, -2.28, 18),
    "Leeds": (53.75, -1.60, 18), "Sheffield": (53.42, -1.35, 16), "Bristol": (51.52, -2.56, 16),
    "Southampton-Portsmouth": (50.90, -1.30, 22), "Nottingham-Derby": (52.93, -1.30, 18),
    "Reading": (51.44, -0.95, 15), "Luton-Milton Keynes": (51.95, -0.55, 18)}
MOST = 46          # detectors per city: the circle shrinks until this many are left
SPACING = 1.0      # km between detectors on one carriageway
PROBE = "12032019"
PERIODS = {        # name: (first day, last day), always Tuesday to Thursday
    "2019-03a": ("05032019", "07032019"), "2019-03b": ("12032019", "14032019"), "2019-03c": ("19032019", "21032019"),
    "2019-05 break": ("28052019", "30052019"), "2019-08": ("13082019", "15082019"),
    "2020-10": ("06102020", "08102020"), "2021-03": ("02032021", "04032021"), "2022-03": ("15032022", "17032022"),
    "2023-03": ("14032023", "16032023"), "2024-03": ("12032024", "14032024"), "2025-03": ("11032025", "13032025"),
    "2026-03": ("10032026", "12032026"),
    # second test
    "2019-06": ("11062019", "13062019"), "2019-10": ("08102019", "10102019"), "2020-07": ("07072020", "09072020"),
    "2020-09": ("15092020", "17092020"), "2021-05": ("18052021", "20052021"), "2021-10": ("05102021", "07102021")}


def get(url):
    for wait in (2, 5, 15, 0):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                body = r.read()
            return json.loads(body) if body.strip() else None
        except Exception:
            time.sleep(wait)
    return None


def fetch(ids, first, last):
    """{site id order: rows} as {name: {(day, quarter): [count, mph]}}."""
    size = 96 * 4 * len(ids)
    d = get(f"{API}/reports/daily?sites={','.join(ids)}&start_date={first}&end_date={last}&page=1&page_size={size}")
    out = {}
    for r in (d or {}).get("Rows", []):
        if r["Avg mph"] and r["Total Volume"]:
            out.setdefault(r["Site Name"], {})[f'{r["Report Date"][:10]} {r["Time Interval"]}'] = \
                [int(r["Total Volume"]), int(r["Avg mph"])]
    return out


def save(name, thing):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name + ".json.gz")
    with gzip.open(path + ".part", "wt") as f:
        json.dump(thing, f)
    os.replace(path + ".part", path)


def load(name):
    with gzip.open(os.path.join(CACHE, name + ".json.gz"), "rt") as f:
        return json.load(f)


def candidates():
    path = os.path.join(CACHE, "all.json.gz")
    if not os.path.exists(path):
        save("all", get(API + "/sites"))
    rows = {c: {} for c in CITIES}
    for s in load("all")["sites"]:
        m = re.match(r"([AM]\d+(?:\(M\))?)/(\d+)([AB])$", s["Name"])
        if not m or s["Status"] != "Active":
            continue
        for c, (la, lo, most) in CITIES.items():
            km = math.hypot((s["Latitude"] - la) * 111.2, (s["Longitude"] - lo) * 111.2 * math.cos(math.radians(la)))
            if km < most:
                pos = int(m.group(2)) / 10
                key = (m.group(1), m.group(3), int(pos / 0.5))      # one candidate per half kilometer
                rows[c].setdefault(key, dict(id=s["Id"], name=s["Name"], road=m.group(1), side=m.group(3), pos=pos,
                                             lat=s["Latitude"], lon=s["Longitude"], far=km))
    return {c: list(v.values()) for c, v in rows.items()}


def many(jobs, work, threads=5):
    with cf.ThreadPoolExecutor(threads) as pool:
        yield from pool.map(work, jobs)


def choose():
    cand = candidates()
    ids = sorted({s["id"] for v in cand.values() for s in v})
    print(len(ids), "candidates")
    groups = [ids[i:i + 10] for i in range(0, len(ids), 10)]
    good = set()
    for got in many(groups, lambda g: fetch(g, PROBE, PROBE)):
        good |= {n for n, r in got.items() if len(r) >= 90}
    print(len(good), "with a full day")
    final = {}
    for c, sites in cand.items():
        sites = [s for s in sites if s["name"] in good]
        radius = CITIES[c][2]
        while True:
            keep = []
            for road, side in sorted({(s["road"], s["side"]) for s in sites}):
                last = None
                for s in sorted((s for s in sites if (s["road"], s["side"]) == (road, side) and s["far"] < radius),
                                key=lambda s: s["pos"]):
                    if last is None or s["pos"] - last >= SPACING:
                        keep.append(s)
                        last = s["pos"]
            if len(keep) <= MOST:
                break
            radius -= 0.5
        final[c] = keep
        print(c, len(keep), "detectors, radius", radius, "km")
    save("sites", final)


def days():
    ids = sorted({s["id"] for v in load("sites").values() for s in v})
    groups = [ids[i:i + 8] for i in range(0, len(ids), 8)]
    for name, (a, b) in PERIODS.items():
        if os.path.exists(os.path.join(CACHE, name + ".json.gz")):
            continue
        out, t = {}, time.time()
        for got in many(groups, lambda g: fetch(g, a, b)):
            out.update(got)
        save(name, out)
        print(name, len(out), "of", len(ids), "detectors", round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    {"sites": choose, "days": days}[sys.argv[1]]()
