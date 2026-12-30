"""How much less rush traffic went with half the jam? All periods from July 2020 to March 2022, from real changes only.

    python halve.py        writes halve.csv (all cities together), points.csv (each city and period) and fit.json
    python halve.py robust
"""
import csv
import json
import sys

import numpy as np

import cities
import jam
import life

PANDEMIC = ("2020-07", "2020-09", "2020-10", "2021-03", "2021-05", "2021-10", "2022-03")
LATER = ("2023-03", "2024-03", "2025-03", "2026-03")


def rows(periods, limit=0.7):
    out = []
    for city, name, b, l in life.each(periods):
        km, free, sites = jam.lengths(b["sites"]), jam.free_speed(b["speed"]), life.pair(b, l)
        if len(sites) >= 10:
            out.append(dict(city=city, period=name, change=life.rush_traffic(l, sites, km) / life.rush_traffic(b, sites, km) - 1,
                            before=life.delay(b, sites, km, free, limit), after=life.delay(l, sites, km, free, limit),
                            curve=life.curve(b, sites, km, free, limit)))
    return out


def fit(some):
    """Power and damping with the smallest total error in vehicle-hours."""
    x, a, b = (np.array([r[k] for r in some]) for k in ("change", "before", "after"))
    powers = np.arange(1, 30, 0.25)
    power = powers[np.argmin([np.abs((1 + x) ** p * a - b).sum() for p in powers])]
    damps = np.arange(0, 1.51, 0.02)
    damp = damps[np.argmin([sum(abs(np.interp(-r["change"] * d, jam.CUTS, r["curve"]) * r["before"] - r["after"]) for r in some) for d in damps])]
    return power, damp


def main():
    rng = np.random.default_rng(7)
    data = rows(PANDEMIC + LATER + life.PLACEBO + ("2019-05 break", "2019-08"))
    with open("points.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["city", "period", "traffic_change", "hours_before", "hours_after", "delay_left"])
        for r in data:
            w.writerow([r["city"], r["period"], round(r["change"], 4), round(r["before"]), round(r["after"]), round(r["after"] / r["before"], 4)])
    out = []
    for name in dict.fromkeys(r["period"] for r in data):
        part = [r for r in data if r["period"] == name]
        w = [r["before"] for r in part]
        out.append(dict(period=name, cities=len(part), traffic_change=round(float(np.average([r["change"] for r in part], weights=w)), 4),
                        delay_left=round(sum(r["after"] for r in part) / sum(w), 4)))
        boot = []
        for _ in range(4000):
            pick = [part[i] for i in rng.choice(len(part), len(part))]
            boot.append(sum(r["after"] for r in pick) / sum(r["before"] for r in pick))
        out[-1] |= dict(low=round(float(np.percentile(boot, 2.5)), 3), high=round(float(np.percentile(boot, 97.5)), 3))
        print(*out[-1].values())
    with open("halve.csv", "w", newline="") as f:
        w = csv.DictWriter(f, out[0])
        w.writeheader()
        w.writerows(out)
    facts = {}
    for label, periods in (("2020 to 2022", PANDEMIC), ("2020 to 2026", PANDEMIC + LATER)):
        part = [r for r in data if r["period"] in periods]
        power, damp = fit(part)
        names, spots, boot = sorted({r["period"] for r in part}), sorted({r["city"] for r in part}), []
        for _ in range(400):                                    # draw periods and cities again, both with replacement
            p, c = rng.choice(names, len(names)), rng.choice(spots, len(spots))
            boot.append(fit([r for q in p for s in c for r in part if r["period"] == q and r["city"] == s]))
        lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
        cut = lambda k, left=0.5: 100 * (1 - left ** (1 / k))
        print(f"{label}: power {power} ({lo[0]:.1f} to {hi[0]:.1f}); half the delay gone at {cut(power):.1f}% less traffic "
              f"({cut(hi[0]):.1f} to {cut(lo[0]):.1f}); 90% gone at {cut(power, .1):.0f}% ({cut(hi[0], .1):.0f} to {cut(lo[0], .1):.0f}); "
              f"damping {damp:.2f} ({lo[1]:.2f} to {hi[1]:.2f})")
        facts[label] = dict(power=float(power), damping=round(float(damp), 2), damping_low=round(float(lo[1]), 2), damping_high=round(float(hi[1]), 2),
                            half=[round(float(x), 1) for x in (cut(power), cut(hi[0]), cut(lo[0]))],
                            ninety=[round(float(x)) for x in (cut(power, .1), cut(hi[0], .1), cut(lo[0], .1))])
    with open("fit.json", "w") as f:
        json.dump(facts, f, indent=1)


def robust():
    """The cut that goes with half the delay, under other choices."""
    cut = lambda some: round(100 * (1 - 0.5 ** (1 / fit(some)[0])), 1)
    for label, periods in (("2020 to 2026", PANDEMIC + LATER), ("2020 to 2022", PANDEMIC)):
        data = rows(periods)
        print(label, cut(data))
        for limit in (0.6, 0.8):
            print("  jam below", limit, "of free speed", cut(rows(periods, limit)))
        for key in ("period", "city"):
            print("  leaving out one", key, *(f"{name} {cut([r for r in data if r[key] != name])}" for name in dict.fromkeys(r[key] for r in data)), sep="; ")


if __name__ == "__main__":
    robust() if sys.argv[1:] == ["robust"] else main()
