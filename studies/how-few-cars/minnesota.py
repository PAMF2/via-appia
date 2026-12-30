"""Download Minnesota DOT detector data for the freeways of Minneapolis and Saint Paul.

    python minnesota.py sites
    python minnesota.py days

The archive serves one detector, one day, one quantity per request, every 30 seconds. We keep 15-minute sums.
"""
import datetime as dt
import gzip
import json
import math
import os
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

import england

BASE = "https://data.dot.state.mn.us"
CACHE = os.path.join(os.environ.get("HOW_FEW_CACHE", "cache"), "minnesota")
CENTER, RADIUS, SPACING = (44.95, -93.25), 14, 1.0
ROADS = ("I-94", "I-35W", "I-394", "I-494")
PERIODS = {
    "2019-03b": ["20190312", "20190313", "20190314"], "2019-03c": ["20190319", "20190320", "20190321"],
    "2020-10": ["20201006", "20201007", "20201008"], "2021-03": ["20210302", "20210303", "20210304"],
    "2019-03a": ["20190305", "20190306", "20190307"],
    "2023-03": ["20230314", "20230315", "20230316"], "2025-03": ["20250311", "20250312", "20250313"],
    "2026-03": ["20260310", "20260311", "20260312"], "2022-03": ["20220315", "20220316", "20220317"],
    "2024-03": ["20240312", "20240313", "20240314"]}


def get(url):
    for wait in (1, 4, 0):
        try:
            req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(wait)
        except Exception:
            time.sleep(wait)
    return None


def save(name, thing):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name + ".json.gz")
    with gzip.open(path + ".part", "wt") as f:
        json.dump(thing, f)
    os.replace(path + ".part", path)


def load(name):
    with gzip.open(os.path.join(CACHE, name + ".json.gz"), "rt") as f:
        return json.load(f)


def sites():
    root = ET.fromstring(get(BASE + "/iris_xml/metro_config.xml.gz"))
    out = []
    for c in root.findall("corridor"):
        if c.get("route") not in ROADS:
            continue
        pos, last, kept = 0.0, None, None
        for n in c.findall("r_node"):
            here = float(n.get("lat")), float(n.get("lon"))
            if last:
                pos += math.hypot((here[0] - last[0]) * 111.2, (here[1] - last[1]) * 111.2 * math.cos(math.radians(45)))
            last = here
            far = math.hypot((here[0] - CENTER[0]) * 111.2, (here[1] - CENTER[1]) * 78.7)
            lanes = [(d.get("name"), float(d.get("field", 22))) for d in n.findall("detector")
                     if d.get("category", "") == "" and d.get("abandoned", "f") == "f"]
            if n.get("n_type", "Station") != "Station" or not n.get("station_id") or n.get("active") == "f" \
                    or not lanes or far > RADIUS or (kept is not None and pos - kept < SPACING):
                continue
            kept = pos
            out.append(dict(id=n.get("station_id"), name=n.get("station_id"), road=c.get("route"), side=c.get("dir"),
                            pos=round(pos, 3), lat=here[0], lon=here[1], lanes=lanes, limit=int(n.get("s_limit", 55))))
    save("sites", out)
    print(len(out), "stations", sum(len(s["lanes"]) for s in out), "lanes")


def quarter(job):
    day, det = job
    out = []
    for what in ("counts", "occupancy"):
        b = get(f"{BASE}/mayfly/{what}?date={day}&detector={det}&district=metro")
        v = json.loads(b) if b else []
        if len(v) != 2880:
            return None
        rows = []
        for q in range(96):
            part = [x for x in v[q * 30:q * 30 + 30] if x is not None]
            rows.append(None if len(part) < 20 else round(sum(part) * (30 / len(part) if what == "counts" else 1 / len(part)), 3))
        out.append(rows)
    return out


def days():
    lanes = [d for s in load("sites") for d, _ in s["lanes"]]
    for name, dates in PERIODS.items():
        for day in dates:
            if os.path.exists(os.path.join(CACHE, day + ".json.gz")):
                continue
            t = time.time()
            got = dict(zip(lanes, england.many([(day, d) for d in lanes], quarter, 10)))
            save(day, got)
            print(name, day, sum(v is not None for v in got.values()), "of", len(lanes), "lanes", round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    {"sites": sites, "days": days}[sys.argv[1]]()
