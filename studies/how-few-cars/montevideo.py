"""Streets of Montevideo: does an empty week empty the jams?  March 2026, camera counts and speeds every five minutes.

    python montevideo.py download
    python montevideo.py check       writes montevideo.csv

Source: Intendencia de Montevideo, open data catalog of Uruguay.
"""
import csv
import io
import os
import sys
import urllib.request
import zipfile

import numpy as np

SETS = "https://ckan-data.montevideo.gub.uy/dataset/"
FILES = {"conteo.zip": SETS + "a2b2243b-358f-4f03-b7bc-0a32c25ed10c/resource/cbb52079-9827-459d-888c-961297d96885/download/conteo_marzo_2026.zip",
         "vel.zip": SETS + "d1f03efc-cf65-40cb-9426-9f5f63798648/resource/e45319ce-84bf-4d3f-9b00-183c4384c3a9/download/velocidad_promedio_marzo_2026.zip"}
CACHE = os.path.join(os.environ.get("HOW_FEW_CACHE", "cache"), "montevideo")
RUSH = list(range(7 * 4, 10 * 4)) + list(range(16 * 4, 20 * 4))
# Tourism Week 2026 starts on Monday 30 March. Each of its two days in the file is compared with the same weekday in the three weeks before.
PAIRS = {"2026-03-30": ("2026-03-09", "2026-03-16", "2026-03-23"), "2026-03-31": ("2026-03-10", "2026-03-17", "2026-03-24")}
PLACEBO = {"2026-03-23": ("2026-03-09", "2026-03-16"), "2026-03-24": ("2026-03-10", "2026-03-17")}


def download():
    os.makedirs(CACHE, exist_ok=True)
    for name, url in FILES.items():
        path = os.path.join(CACHE, name)
        if not os.path.exists(path):
            urllib.request.urlretrieve(url, path)


def read(name):
    """{(detector, lane): array[day of March, quarter]}, mean of the five-minute values."""
    total, count = {}, {}
    with zipfile.ZipFile(os.path.join(CACHE, name)) as z, z.open(z.namelist()[0]) as f:
        rows = csv.reader(io.TextIOWrapper(f, "utf-8-sig"))
        next(rows)
        for r in rows:
            key = r[0], r[1]
            if key not in total:
                total[key], count[key] = np.zeros((32, 96)), np.zeros((32, 96))
            day, q = int(r[2][8:10]), int(r[3][:2]) * 4 + int(r[3][3:5]) // 15
            total[key][day, q] += float(r[-1] or 0)
            count[key][day, q] += 1
    return {k: np.where(count[k] > 0, total[k] / np.maximum(count[k], 1), np.nan) for k in total}


def quarters():
    path = os.path.join(CACHE, "quarters.npz")
    if not os.path.exists(path):
        flow, speed = read("conteo.zip"), read("vel.zip")
        keys = sorted(set(flow) & set(speed))
        np.savez_compressed(path, flow=np.array([flow[k] for k in keys]), speed=np.array([speed[k] for k in keys]))
    with np.load(path) as z:
        return z["flow"], z["speed"]


def compare(flow, speed, free, pairs, limit):
    """Traffic change and delay left, pooled over lanes with complete rush hours on every day used.

    The unit of the counts does not matter: only ratios are used.
    """
    late = np.where(speed < limit * free[:, None, None], flow * (1 / np.maximum(speed, 3) - 1 / free[:, None, None]), 0.0)
    parts = []
    for day, usual in pairs.items():
        d, u = int(day[-2:]), [int(k[-2:]) for k in usual]
        ok = np.isfinite(flow[:, [d] + u][:, :, RUSH] + speed[:, [d] + u][:, :, RUSH]).mean(2).min(1) > 0.9
        ok &= free > 20
        usual_flow, usual_late = (np.nanmean(z[ok][:, u][:, :, RUSH], (1, 2)) for z in (flow, late))
        parts.append(np.column_stack([usual_flow, np.nanmean(flow[ok][:, d][:, RUSH], 1), usual_late, np.nanmean(late[ok][:, d][:, RUSH], 1)]))
    rng, boot = np.random.default_rng(1), []
    for _ in range(2000):                                          # draw lanes again
        a, b, x, y = sum(p[rng.integers(len(p), size=len(p))].sum(0) for p in parts)
        boot.append(y / x)
    a, b, x, y = sum(p.sum(0) for p in parts)
    return dict(lanes=min(len(p) for p in parts), traffic_change=round(b / a - 1, 4), delay_left=round(y / x, 4),
                low=round(np.percentile(boot, 2.5), 4), high=round(np.percentile(boot, 97.5), 4))


def check():
    flow, speed = quarters()
    speed = np.where((flow > 0) & (speed > 0), speed, np.nan)
    flow = np.where(np.isfinite(speed), flow, np.nan)
    with np.errstate(all="ignore"):
        free = np.nanpercentile(speed[:, :, 24:88].reshape(len(speed), -1), 85, axis=1)
    rows = []
    single = [(f"Tourism Week, {k}", {k: v}) for k, v in PAIRS.items()]
    for label, pairs in [("placebo week", PLACEBO), ("Tourism Week", PAIRS)] + single:
        for limit in (0.5, 0.6, 0.7):
            rows.append(dict(week=label, limit=limit) | compare(flow, speed, free, pairs, limit))
            print(*rows[-1].values())
    with open("montevideo.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    {"download": download, "check": check}[sys.argv[1]]()
