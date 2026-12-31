"""Does the curve measured in March 2019 predict what happened when traffic really changed?

    python life.py predict     reads only the traffic of later periods, writes predictions.csv
    python life.py check       measures the delay of those periods and writes life.csv
    python life.py predict2    second test, on places and periods not used before: predictions2.csv
    python life.py check2      life2.csv
"""
import csv
import statistics as st
import sys

import numpy as np

import cities
import jam

PERIODS = ("2019-05 break", "2019-08", "2020-10", "2021-03", "2022-03", "2023-03", "2024-03", "2025-03", "2026-03")
WIDE = slice(20, 84)       # 05:00 to 21:00
RUSH = (slice(24, 40), slice(60, 76))      # 06:00 to 10:00 and 15:00 to 19:00
DAMPING, POWER = 0.35, 8.5                 # fitted on 2020-10, 2021-03 and 2022-03 in England (calibrate.py)
PLACEBO = ("2019-06", "2019-10")
ENGLAND2 = PLACEBO + ("2020-07", "2020-09", "2021-05", "2021-10")


def whole(city):
    """Site-days with at least 90% of the quarters from 05:00 to 21:00."""
    return np.isfinite(city["speed"][:, :, WIDE]).mean(2) >= 0.9


def pair(base, later):
    """Sites with at least 6 good base days (or two thirds of them) and 2 good later days."""
    a, b = whole(base).sum(1), whole(later).sum(1)
    return np.nonzero((a >= 2 * base["flow"].shape[1] / 3) & (b >= 2))[0]


def traffic(city, sites, km):
    """Vehicle-kilometers per day, 05:00 to 21:00, using each site's good days."""
    ok = whole(city)
    f = np.where(ok[:, :, None], city["flow"], np.nan)[sites][:, :, WIDE]
    return float((np.nanmean(np.nanmean(f, 2), 1) * km[sites]).sum() * 16)


def rush_traffic(city, sites, km):
    """Vehicle-kilometers per hour in the two rush periods."""
    ok = whole(city)
    f = np.where(ok[:, :, None], city["flow"], np.nan)[sites]
    return float(sum((np.nansum(np.nanmean(f[:, :, w], 1), 1) * km[sites]).sum() for w in RUSH) / 32)


def delay(city, sites, km, free, limit=0.7):
    """Vehicle-hours per day in the queue, 06:00 to 22:00, using each site's good days."""
    ok = whole(city)
    held, _ = jam.excess(city["flow"], city["speed"], free, km, limit)
    h = np.where(ok, held[:, :, jam.DAY].sum(2) * jam.DT, np.nan)[sites]
    return float(np.nansum(np.nanmean(h, 1)))


def keep(city, sites):
    return dict(city, sites=[city["sites"][i] for i in sites], flow=city["flow"][sites], speed=city["speed"][sites])


def curve(base, sites, km, free, limit=0.7):
    """Pooled curve of the base days on these sites, as a share of the delay without a cut."""
    part = keep(base, sites)
    held_km = jam.lengths
    try:
        jam.lengths = lambda *_: km[sites]                 # same road length per detector as in the full network
        found = jam.queues(part, limit, free=free[sites])
    finally:
        jam.lengths = held_km
    total = sum(jam.cut_curve(q["served"], q["queue"]) for q in found)
    return total / total[np.argmin(np.abs(jam.CUTS))]


def by_rush(base, later, sites, km, free):
    """Second version: each carriageway and each rush gets its own change in traffic (05-11 h and 14-20 h)."""
    ok = {id(c): whole(c) for c in (base, later)}

    def mean(c, rows, window):
        f = np.where(ok[id(c)][:, :, None], c["flow"], np.nan)[rows][:, :, window]
        return float((np.nanmean(np.nanmean(f, 2), 1) * km[rows]).sum())

    here = [base["sites"][i] for i in sites]
    before = after = 0.0
    change = {}
    for (road, side), order in jam.lanes_of_road(here).items():
        rows = sites[order]
        for half, window in enumerate((slice(20, 44), slice(56, 80))):
            change[road, side, half] = mean(later, rows, window) / mean(base, rows, window) - 1
    part = keep(base, sites)
    held_km = jam.lengths
    try:
        jam.lengths = lambda *_: km[sites]
        found = jam.queues(part, free=free[sites])
    finally:
        jam.lengths = held_km
    for q in found:
        c = jam.cut_curve(q["served"], q["queue"])
        half = int(q["start"] + len(q["served"]) / 2 >= 50)
        before += c[np.argmin(np.abs(jam.CUTS))]
        after += float(np.interp(-change[q["road"], q["side"], half], jam.CUTS, c))
    return after / before


def each(names):
    base = cities.load()
    for name in names:
        later = cities.load((name,))
        for city, b in base.items():
            if city in later and later[city]["flow"].shape[1]:
                yield city, name, b, later[city]


def predict():
    rows = []
    for city, name, b, l in each(PERIODS):
        km, free, sites = jam.lengths(b["sites"]), jam.free_speed(b["speed"]), pair(b, l)
        if len(sites) < 10:
            continue
        change = traffic(l, sites, km) / traffic(b, sites, km) - 1
        left = float(np.interp(-change, jam.CUTS, curve(b, sites, km, free)))
        rows.append(dict(city=city, period=name, detectors=len(sites), traffic_change=round(change, 4), predicted_left=round(left, 4),
                         predicted_by_rush=round(by_rush(b, l, sites, km, free), 4)))
        print(*rows[-1].values())
    with open("predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check():
    with open("predictions.csv") as f:
        told = {(r["city"], r["period"]): r for r in csv.DictReader(f)}
    rows = []
    for city, name, b, l in each(PERIODS):
        r = told.get((city, name))
        if not r:
            continue
        km, free, sites = jam.lengths(b["sites"]), jam.free_speed(b["speed"]), pair(b, l)
        before, after = delay(b, sites, km, free), delay(l, sites, km, free)
        rows.append(dict(r, hours_before=round(before), hours_after=round(after), measured_left=round(after / before, 4)))
        print(*rows[-1].values())
    with open("life.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    verdict(rows)


def second():
    twin = "Minneapolis-Saint Paul"
    for city, name, b, l in each(PERIODS + ENGLAND2):
        if city == twin or name in ENGLAND2:
            sites = pair(b, l)
            if len(sites) >= 10:
                yield city, name, b, l, jam.lengths(b["sites"]), jam.free_speed(b["speed"]), sites


def predict2():
    rows = []
    for city, name, b, l, km, free, sites in second():
        change = rush_traffic(l, sites, km) / rush_traffic(b, sites, km) - 1
        c = curve(b, sites, km, free)
        rows.append(dict(city=city, period=name, detectors=len(sites), traffic_change=round(change, 4),
                         predicted_left=round(float(np.interp(-change * DAMPING, jam.CUTS, c)), 4),
                         predicted_undamped=round(float(np.interp(-change, jam.CUTS, c)), 4),
                         predicted_power=round((1 + change) ** POWER, 4)))
        print(*rows[-1].values())
    with open("predictions2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check2():
    with open("predictions2.csv") as f:
        told = {(r["city"], r["period"]): r for r in csv.DictReader(f)}
    rows = []
    for city, name, b, l, km, free, sites in second():
        r = told.get((city, name))
        if r:
            before, after = delay(b, sites, km, free), delay(l, sites, km, free)
            rows.append(dict(r, hours_before=round(before), hours_after=round(after), measured_left=round(after / before, 4)))
            print(*rows[-1].values())
    with open("life2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("placebo periods")
    verdict([r for r in rows if r["period"] in PLACEBO])
    print("new places and periods")
    verdict([r for r in rows if r["period"] not in PLACEBO])


def verdict(rows):
    m = [float(r["measured_left"]) for r in rows]
    size = [float(r["hours_before"]) for r in rows]
    names = {"predicted_by_rush": "by rush", "predicted_left": "main", "predicted_undamped": "undamped", "predicted_power": "power law"}
    guesses = {label: [float(r[key]) for r in rows] for key, label in names.items() if key in rows[0]}
    guesses |= {"same percentage": [1 + float(r["traffic_change"]) for r in rows], "no change": [1.0] * len(rows)}
    for k, g in guesses.items():
        e = [a - b for a, b in zip(g, m)]
        print(f"{k:16s} median error {st.median(map(abs, e)):.3f}  mean {st.mean(map(abs, e)):.3f}  too high in {sum(x > 0 for x in e)} of {len(e)}  "
              f"pooled {sum(a * b for a, b in zip(g, size)) / sum(size):.3f} against {sum(a * b for a, b in zip(m, size)) / sum(size):.3f}")


if __name__ == "__main__":
    {"predict": predict, "check": check, "predict2": predict2, "check2": check2}[sys.argv[1]]()
