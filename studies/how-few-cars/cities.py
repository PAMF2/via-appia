"""Load every city into the shape that jam.py expects."""
import datetime as dt
import gzip
import json
import os

import numpy as np

import england
import minnesota

BASE = ("2019-03a", "2019-03b", "2019-03c")
MILE = 1.609344


def dates(first, last):
    a, b = (dt.datetime.strptime(x, "%d%m%Y").date() for x in (first, last))
    return [str(a + dt.timedelta(n)) for n in range((b - a).days + 1)]


def english(names=BASE):
    """{city: data} for the days of the named periods."""
    out, sites = {}, england.load("sites")
    rows, days = {}, []
    for n in names:
        days += dates(*england.PERIODS[n])
        for site, r in england.load(n).items():
            rows.setdefault(site, {}).update(r)
    for city, chosen in sites.items():
        chosen = [dict(s, sign=1 if s["side"] == "A" else -1) for s in chosen]
        flow = np.full((len(chosen), len(days), 96), np.nan)
        speed = flow.copy()
        for i, s in enumerate(chosen):
            for key, (count, mph) in rows.get(s["name"], {}).items():
                day, q = key.split()
                if day in days:
                    flow[i, days.index(day), int(q)] = count * 4
                    speed[i, days.index(day), int(q)] = mph * MILE
        out[city] = dict(sites=chosen, flow=flow, speed=speed, days=days)
    return out


def twin_cities(names=BASE):
    sites = [dict(s, sign=1) for s in minnesota.load("sites")]        # nodes are listed in the direction of travel
    days = [d for n in names for d in minnesota.PERIODS.get(n, []) if os.path.exists(os.path.join(minnesota.CACHE, d + ".json.gz"))]
    flow = np.full((len(sites), len(days), 96), np.nan)
    speed = flow.copy()
    for j, day in enumerate(days):
        got = minnesota.load(day)
        for i, s in enumerate(sites):
            count, density = np.zeros(96), np.zeros(96)
            for lane, field in s["lanes"]:
                v = got.get(lane)
                if v is None:                                          # a missing lane would hide cars: drop the station that day
                    count[:] = np.nan
                    break
                c, o = (np.array([np.nan if x is None else x for x in row], float) for row in v)
                count += c * 4
                density += o / 100 * 5280 / field / MILE              # vehicles per km
            flow[i, j] = count
            with np.errstate(divide="ignore", invalid="ignore"):
                speed[i, j] = np.where(density > 0, count / density, np.nan)
    return {"Minneapolis-Saint Paul": dict(sites=sites, flow=flow, speed=speed, days=days)}


def load(names=BASE):
    out = {k: v for k, v in english(names).items() if len(v["sites"]) >= 20}
    out.update({k: v for k, v in twin_cities(names).items() if v["days"]})
    return out
