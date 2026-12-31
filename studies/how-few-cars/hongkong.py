"""Hong Kong Transport Department detectors on main roads, from the public archive of data.gov.hk.

    python hongkong.py            download three days, one snapshot (two 30-second periods) every five minutes
"""
import concurrent.futures as cf
import csv
import gzip
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np

SOURCE = "https://resource.data.one.gov.hk/td/traffic-detectors/rawSpeedVol-all.xml"
PLACES = "https://static.data.gov.hk/td/traffic-data-strategic-major-roads/info/traffic_speed_volume_occ_info.csv"
ARCHIVE = "https://api.data.gov.hk/v1/historical-archive/"
DAYS = ("20240312", "20240313", "20240314")
CACHE = os.path.join(os.environ.get("HOW_FEW_CACHE", "cache"), "hongkong")
FAST = 65          # km/h: slower roads have traffic lights and are left out
COMPASS = {"North": (0, 1), "South": (0, -1), "East": (1, 0), "West": (-1, 0)}


def get(url):
    for wait in (2, 6, 15, 0):
        try:
            req = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read()
            return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
        except Exception:
            time.sleep(wait)
    return None


def one(stamp):
    path = os.path.join(CACHE, stamp + ".xml.gz")
    if not os.path.exists(path):
        b = get(ARCHIVE + "get-file?url=" + urllib.parse.quote(SOURCE, safe="") + "&time=" + stamp)
        if b and b.startswith(b"<?xml"):
            with open(path, "wb") as f:
                f.write(gzip.compress(b))


def download():
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, "places.csv"), "wb") as f:
        f.write(get(PLACES))
    for day in DAYS:
        listing = json.loads(get(ARCHIVE + "list-file-versions?url=" + urllib.parse.quote(SOURCE, safe="") + f"&start={day}&end={day}"))
        pick = {}
        for t in listing["timestamps"]:
            minute = int(t[9:11]) * 60 + int(t[11:13])
            if 360 <= minute < 1320:
                pick.setdefault(minute // 5, t)
        with cf.ThreadPoolExecutor(5) as pool:
            list(pool.map(one, pick.values()))
        print(day, len(pick), "snapshots", flush=True)


def places():
    """Detectors in order along each road. Position is the length of the line through the detectors."""
    groups = {}
    with open(os.path.join(CACHE, "places.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            m = re.match(r"(.*?)\s+-\s+(North|South|East|West)bound", r["Road_EN"])
            if not m:
                continue
            road = re.split(r"\s+(?:near|between|at|after|before|outside|opposite)\s+|\s*\(|\s+-\s+", m.group(1))[0].strip()
            groups.setdefault((road, m.group(2)), []).append(r)
    out = []
    for (road, side), rows in groups.items():
        if len(rows) < 4:
            continue
        xy = np.array([(float(r["Easting"]), float(r["Northing"])) for r in rows]) / 1000
        axis = np.linalg.svd(xy - xy.mean(0))[2][0]
        way = np.array(COMPASS[side])
        if axis @ way < 0:
            axis = -axis
        order, pos = np.argsort(xy @ axis), 0.0
        for n, k in enumerate(order):
            if n:
                pos += float(np.hypot(*(xy[k] - xy[order[n - 1]])))
            out.append(dict(name=rows[k]["AID_ID_Number"], road=road, side=side, pos=round(pos, 3), sign=1,
                            lat=float(rows[k]["Latitude"]), lon=float(rows[k]["Longitude"])))
    return out


def load():
    sites = places()
    index = {s["name"]: i for i, s in enumerate(sites)}
    shape = (len(sites), len(DAYS), 96)
    cars, density, seen = np.zeros(shape), np.zeros(shape), np.zeros(shape)
    kept = os.path.join(CACHE, "quarters.npz")
    if os.path.exists(kept):
        with np.load(kept) as z:
            cars, density, seen = z["cars"], z["density"], z["seen"]
    for d, day in enumerate(DAYS if not os.path.exists(kept) else ()):
        for name in sorted(n for n in os.listdir(CACHE) if n.startswith(day)):
            q = int(name[9:11]) * 4 + int(name[11:13]) // 15
            with gzip.open(os.path.join(CACHE, name)) as f:
                root = ET.parse(f).getroot()
            for det in root.iter("detector"):
                i = index.get(det.findtext("detector_id"))
                if i is None:
                    continue
                c = k = 0.0
                for lane in det.iter("lane"):
                    v, u = float(lane.findtext("volume") or 0), float(lane.findtext("speed") or 0)
                    if lane.findtext("valid") != "Y":
                        c = math.nan
                    elif v and u:
                        c, k = c + v * 120, k + v * 120 / u          # 30 seconds to one hour
                if c == c:
                    cars[i, d, q] += c
                    density[i, d, q] += k
                    seen[i, d, q] += 1
    np.savez_compressed(kept, cars=cars, density=density, seen=seen)
    for x in (cars, density, seen):                                  # three minutes of data per quarter is noisy: use 45-minute means
        pad = np.pad(x, ((0, 0), (0, 0), (1, 1)))
        x[:] = pad[:, :, :-2] + pad[:, :, 1:-1] + pad[:, :, 2:]
    with np.errstate(divide="ignore", invalid="ignore"):
        flow = np.where(seen >= 6, cars / seen, np.nan)
        speed = np.where((seen >= 6) & (density > 0), cars / density, np.nan)
    fast = np.nonzero(np.nan_to_num(np.nanpercentile(speed.reshape(len(sites), -1), 85, axis=1)) >= FAST)[0]
    return {"Hong Kong": dict(sites=[sites[i] for i in fast], flow=flow[fast], speed=speed[fast], days=list(DAYS))}


if __name__ == "__main__":
    download()
