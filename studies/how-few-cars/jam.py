"""Measure queues from detectors, then ask how many drivers must move before they do not form.

A city is a dict: sites (road, side, pos in km, sign of travel), flow[site, day, quarter] in vehicles per hour,
speed[site, day, quarter] in km/h. Quarters run from 0 to 95. Missing values are NaN.
"""
import numpy as np

DT = 0.25                      # hours
DAY = slice(24, 88)            # 06:00 to 22:00, where queues are looked for
CUTS = np.round(np.arange(-0.10, 0.4001, 0.005), 3)
MIN_HOURS, MIN_QUEUE = 0.5, 20
TOP_SPEED = 113.0              # km/h, 70 mph


def free_speed(speed, day=DAY):
    v = speed[:, :, day].reshape(len(speed), -1)
    out = np.full(len(v), np.nan)
    ok = np.isfinite(v).sum(1) > 20
    out[ok] = np.nanpercentile(v[ok], 85, axis=1)
    return np.minimum(out, TOP_SPEED)


def lanes_of_road(sites):
    """Indices of the sites of each carriageway, in the direction of travel."""
    groups = {}
    for i, s in enumerate(sites):
        groups.setdefault((s["road"], s["side"]), []).append(i)
    return {k: sorted(v, key=lambda i: sites[i]["pos"] * sites[i]["sign"]) for k, v in groups.items()}


def lengths(sites, reach=1.0):
    """Kilometers of road each detector stands for: half way to each neighbor, at most `reach` km each way."""
    out = np.zeros(len(sites))
    for order in lanes_of_road(sites).values():
        p = [sites[i]["pos"] * sites[i]["sign"] for i in order]
        for n, i in enumerate(order):
            up = (p[n] - p[n - 1]) / 2 if n else 0.5
            down = (p[n + 1] - p[n]) / 2 if n + 1 < len(p) else 0.5
            out[i] = min(up, reach) + min(down, reach)
    return out


def excess(flow, speed, free, km, limit):
    """Vehicles held in the queue at each site, and where it is jammed."""
    jam = speed < limit * free[:, None, None]
    held = np.where(jam, flow * (1 / np.maximum(speed, 3) - 1 / free[:, None, None]) * km[:, None, None], 0.0)
    return np.nan_to_num(held), jam


def cut_curve(served, queue, cuts=CUTS):
    """Vehicle-hours left in the queue when arrivals fall by each share. served in veh/h, queue in vehicles."""
    served, queue = np.asarray(served, float), np.asarray(queue, float)
    arrive = served + np.diff(queue, prepend=0.0) / DT
    left = np.zeros(len(cuts))
    q = np.zeros(len(cuts))
    for a, d in zip(arrive, served):
        q = np.maximum(0.0, q + ((1 - cuts) * a - d) * DT)
        left += q * DT
    return left


def queues(city, limit=0.7, reach=1.0, free=None):
    """Every queue on every carriageway and day."""
    sites, flow, speed = city["sites"], city["flow"], city["speed"]
    free = free_speed(speed) if free is None else free
    km = lengths(sites, reach)
    held, jam = excess(flow, speed, free, km, limit)
    out = []
    for (road, side), order in lanes_of_road(sites).items():
        pos = [sites[i]["pos"] * sites[i]["sign"] for i in order]
        for d in range(flow.shape[1]):
            j = jam[order, d, DAY]
            gone = ~np.isfinite(speed[order, d][:, DAY])
            link = j.copy()                                    # a silent detector between two jammed ones does not cut a queue
            link[1:-1] |= gone[1:-1] & j[:-2] & j[2:]
            seen = np.zeros_like(link)
            for a, b in zip(*np.nonzero(link)):
                if seen[a, b]:
                    continue
                stack, cells = [(a, b)], []
                seen[a, b] = True
                while stack:
                    x, t = stack.pop()
                    cells.append((x, t))
                    for y, u in ((x - 1, t), (x + 1, t), (x, t - 1), (x, t + 1)):
                        if 0 <= y < link.shape[0] and 0 <= u < link.shape[1] and link[y, u] and not seen[y, u] \
                                and (y == x or abs(pos[y] - pos[x]) <= 3.0):
                            seen[y, u] = True
                            stack.append((y, u))
                t0, t1 = min(t for _, t in cells), max(t for _, t in cells)
                q, served = np.zeros(t1 - t0 + 1), np.full(t1 - t0 + 1, np.nan)
                front = {}
                for x, t in cells:
                    q[t - t0] += held[order[x], d, t + DAY.start]
                    f = flow[order[x], d, t + DAY.start]
                    if np.isfinite(f) and x >= front.get(t, -1):
                        front[t] = x
                        served[t - t0] = f
                bad = ~np.isfinite(served)
                if bad.all():
                    continue
                if bad.any():
                    served[bad] = np.interp(np.nonzero(bad)[0], np.nonzero(~bad)[0], served[~bad])
                places = list(front.values())
                head = order[max(set(places), key=places.count)]
                out.append(dict(road=road, side=side, head=head, day=d, start=t0 + DAY.start, served=served, queue=q,
                                sites=sorted({order[x] for x, _ in cells}),
                                big=len(q) * DT >= MIN_HOURS and q.max() >= MIN_QUEUE))
    return out


def shift_left(q, flow, share, minutes):
    """Delay left, in vehicle-hours, when `share` of the drivers in this rush travels `minutes` further from its middle.

    Those before the middle of the jam go earlier, those after it go later. Outside the jam, arrivals are the measured
    flow at the front of the queue, and the road can carry the 95th percentile of all flows measured there.
    """
    n, a = len(q["served"]), q["start"]
    here = np.nan_to_num(flow[q["head"]])
    arrive = here[q["day"]].copy()
    room = np.maximum(arrive, np.percentile(here[:, DAY], 95))
    arrive[a:a + n] = np.maximum(q["served"] + np.diff(q["queue"], prepend=0.0) / DT, 0)
    room[a:a + n] = q["served"]
    k, middle = round(minutes / 15), a + n // 2
    near = np.arange(96)
    near = (near >= a - 8) & (near < a + n + 8)                    # the rush: the jam and two hours on each side
    leave = np.where(near, share * arrive, 0.0)
    new = arrive - leave
    for t in np.nonzero(near)[0]:
        new[min(95, max(0, t - k if t < middle else t + k))] += leave[t]
    left = total = 0.0
    for x, c in zip(new[DAY], room[DAY]):
        left = max(0.0, left + (x - c) * DT)
        total += left * DT
    return total


def capacity_speed(flow, speed, free):
    """Speed over free speed when each site carries its heaviest 2% of traffic: where the critical point lies."""
    out = np.full(len(flow), np.nan)
    for i, (f, v) in enumerate(zip(flow.reshape(len(flow), -1), speed.reshape(len(speed), -1))):
        ok = np.isfinite(f) & np.isfinite(v)
        if ok.sum() > 100 and free[i] > 0:
            top = f[ok] >= np.percentile(f[ok], 98)
            out[i] = np.median(v[ok][top]) / free[i]
    return out


def measure(q):
    """The numbers for one queue."""
    drivers = q["served"].sum() * DT
    most = q["queue"].max()
    rises = np.maximum(np.diff(q["queue"], prepend=0.0), 0).sum()
    hours = q["queue"].sum() * DT
    return dict(drivers=drivers, most=most, rises=rises, hours=hours, length=len(q["queue"]) * DT,
                curve=cut_curve(q["served"], q["queue"]))


def share_for(curve, left):
    """Smallest cut that leaves at most `left` of the delay (straight line between grid points)."""
    start = int(np.argmin(np.abs(CUTS)))
    ratio = curve[start:] / curve[start]
    below = np.nonzero(ratio <= left)[0]
    if not len(below):
        return np.nan
    k = below[0]
    if k == 0:
        return 0.0
    a, b = ratio[k - 1], ratio[k]
    return float(CUTS[start + k - 1] + (a - left) / (a - b) * (CUTS[1] - CUTS[0]))


def summary(measured, days):
    """Pool the queues of the given days."""
    m = [x for x in measured if x["big"] and x["day"] in days]
    if not m:
        return None
    total = {k: sum(x[k] for x in m) for k in ("drivers", "most", "rises", "hours")}
    curve = sum(x["curve"] for x in m)
    return dict(right=total["most"] / total["drivers"], right_high=total["rises"] / total["drivers"],
                half=share_for(curve, 0.5), most=share_for(curve, 0.1), hours=total["hours"], drivers=total["drivers"],
                wait=60 * total["hours"] / total["drivers"], shift=60 * total["hours"] / total["most"], n=len(m), curve=curve)
