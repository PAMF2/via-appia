"""The numbers for every city.

    python report.py          writes cities.csv and prints the table of time shifts
"""
import csv
import json

import numpy as np

import cities
import hongkong
import jam

with open("fit.json") as f:                  # written by halve.py, all English periods from 2020 to 2026
    DAMPING = json.load(f)["2020 to 2026"]["damping"]

DRAWS = 2000


def everything():
    out = cities.load()
    out.update(hongkong.load())
    return out


def measured(city, limit=0.7, reach=1.0):
    return [dict(q, **jam.measure(q)) for q in jam.queues(city, limit, reach)]


def pooled(found):
    """right share, upper right share, cut for half, cut for 90%, minutes lost per driver, minutes moved per mover"""
    curve = sum(q["curve"] for q in found)
    drivers, most, rises, hours = (sum(q[k] for q in found) for k in ("drivers", "most", "rises", "hours"))
    return np.array([most / drivers, rises / drivers, jam.share_for(curve, 0.5), jam.share_for(curve, 0.1),
                     60 * hours / drivers, 60 * hours / most])


def spread(found, rng):
    """95% range from drawing days and carriageways again, both with replacement."""
    days = sorted({q["day"] for q in found})
    roads = sorted({(q["road"], q["side"]) for q in found})
    box = {}
    for q in found:
        box.setdefault((q["day"], (q["road"], q["side"])), []).append(q)
    keys = ("drivers", "most", "rises", "hours", "curve")
    cell = {k: [sum(q[n] for q in v) for n in keys] for k, v in box.items()}
    got = []
    for _ in range(DRAWS):
        d, r = rng.choice(len(days), len(days)), rng.choice(len(roads), len(roads))
        part = [dict(zip(keys, cell[days[a], roads[b]])) for a in d for b in r if (days[a], roads[b]) in cell]
        if part:
            got.append(pooled(part))
    return np.nanpercentile(got, [2.5, 97.5], axis=0)


def main():
    rng = np.random.default_rng(2026)
    rows, moves = [], []
    for name, city in everything().items():
        found = measured(city)
        big = [q for q in found if q["big"]]
        free = jam.free_speed(city["speed"])
        p, (lo, hi) = pooled(big), spread(big, rng)
        by_day = [pooled([q for q in big if q["day"] == d]) for d in sorted({q["day"] for q in big})]
        jammed = (city["speed"] < 0.7 * free[:, None, None])[:, :, jam.DAY]
        seen = np.isfinite(city["speed"][:, :, jam.DAY])
        alt = {k: pooled([q for q in measured(city, *v) if q["big"]]) for k, v in
               {"60": (0.6, 1.0), "80": (0.8, 1.0), "short": (0.7, 0.5)}.items()}
        pct = lambda x: round(100 * float(x), 2)
        rows.append(dict(
            city=name, days=len(city["days"]), detectors=len(city["sites"]), queues=len(big),
            jammed_hours=round(float((jammed.sum((1, 2)) / np.maximum(seen.sum((1, 2)), 1) * 16)[seen.any((1, 2))].mean()), 2),
            capacity_speed=round(float(np.nanmedian(jam.capacity_speed(city["flow"], city["speed"], free))), 2),
            delay_hours_per_day=round(sum(q["hours"] for q in found) / len(city["days"])),
            minutes_lost=round(p[4], 1), right=pct(p[0]), right_low=pct(lo[0]), right_high=pct(hi[0]), right_every_rise=pct(p[1]),
            half=pct(p[2]), half_low=pct(lo[2]), half_high=pct(hi[2]), ninety=pct(p[3]), ninety_low=pct(lo[3]), ninety_high=pct(hi[3]),
            half_damped=pct(p[2] / DAMPING), ninety_damped=pct(p[3] / DAMPING),
            worst_day_half=pct(np.nanpercentile([d[2] for d in by_day], 90)), worst_day_right=pct(np.nanpercentile([d[0] for d in by_day], 90)),
            minutes_moved=round(p[5]), right_60=pct(alt["60"][0]), right_80=pct(alt["80"][0]), right_short=pct(alt["short"][0]),
            half_60=pct(alt["60"][2]), half_80=pct(alt["80"][2])))
        print(name, rows[-1]["right"], rows[-1]["half"], rows[-1]["half_damped"], flush=True)
        before = sum(q["hours"] for q in big)
        moves.append([name] + [round(sum(jam.shift_left(q, city["flow"], DAMPING * 0.10, m) for q in big) / before, 2) for m in (15, 30, 60, 90, 120)]
                     + [round(sum(np.interp(DAMPING * 0.10, jam.CUTS, q["curve"]) for q in big) / before, 2)])
    with open("cities.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open("shifts.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["city", "left_15min", "left_30min", "left_60min", "left_90min", "left_120min", "left_if_not_by_car"])
        w.writerows(moves)
    for m in moves:
        print(*m)


if __name__ == "__main__":
    main()
