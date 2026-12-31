"""Close every road in turn and measure total travel time for everybody. See PROTOCOL.md.

Usage: python closures.py STAGE    where STAGE is check, demand, levels, optimum, street, capacity, many, loose, idle, audit or cold
Each stage writes data/STAGE.json. Then `python report.py` prints the tables.
"""
import heapq
import json
import math
import random
import sys
import time

from networks import DATA, NETWORKS, braess, load, published

CITIES = [n for n in NETWORKS if n != "Chicago Sketch"]
SEED = 20261230
TOL = 1e-9                # relative gap of each closure; the error it leaves is measured in the `cold` stage
LEVELS = [0.8, 0.9, 1.1, 1.2]
HELPS = 1e-4              # percent of total travel time
LOSES = 0.001             # a trip loses when its time rises by more than 0.1%


def compare(net, before, after):
    """Change in total time and the share of trips that lose and gain, in percent."""
    if after is None:
        return None
    lose = gain = 0.0
    worst = 0.0
    for trips, old, new in zip(net.trips, before.cost, after.cost):
        change = new / old - 1
        if change > LOSES:
            lose += trips
        elif change < -LOSES:
            gain += trips
        worst = max(worst, change)
    everyone = sum(net.trips)
    return [100 * (after.total / before.total - 1), 100 * lose / everyone, 100 * gain / everyone, 100 * worst, after.gap]


def scan(net, before, closures):
    return [compare(net, before, net.close(c, tol=TOL)) for c in closures]


def save(stage, out):
    (DATA / f"{stage}.json").write_text(json.dumps(out))
    print(stage, time.strftime("%H:%M:%S"), flush=True)


def helpers(limit=None):
    """Links whose closure helps at the demand of the trip table, best first."""
    out = {}
    for name, rows in json.loads((DATA / "demand.json").read_text()).items():
        good = [(row[0], i) for i, row, _ in rows if row and row[0] < -HELPS]
        out[name] = [i for _, i in sorted(good)][:limit]
    return out


def check():
    out = {}
    net = braess()
    out["Braess"] = [net.base().total / 6, net.close([3]).total / 6]
    for name in NETWORKS:
        net = load(name)
        ours = net.base(tol=1e-12)
        flows, objective = published(name)
        theirs = [flows[r[0], r[1]] for r in net.links]
        total = sum(v * (a + k * v ** p) for v, a, k, p in zip(theirs, net.a, net.k, net.p) if v > 0)
        best = net.base(optimum=True, tol=1e-12)
        out[name] = {"pairs": len(net.pairs), "trips": sum(net.trips), "links": len(net.links), "closable": len(net.closable()),
                     "total": ours.total, "published_total": total, "gap": ours.gap, "objective": net.objective(ours.flow),
                     "published_objective": objective, "optimum": best.total, "optimum_gap": best.gap,
                     "flow_difference": max(abs(x - y) for x, y in zip(theirs, ours.flow)),
                     "unused": sum(1 for i in net.closable() if ours.flow[i] <= 0)}
        for demand in LEVELS:
            out[name][str(demand)] = [net.base(demand).total, net.base(demand, optimum=True).total]
    save("check", out)


def sample(links, number=300):
    return sorted(random.Random(SEED).sample(links, number)) if len(links) > number else links


def demand():
    """Every closable link at the demand of the trip table. A random 300 in Chicago Sketch."""
    out = {}
    for name in NETWORKS:
        net = load(name)
        before = net.base()
        links = sample(net.closable()) if name == "Chicago Sketch" else net.closable()
        out[name] = [[i, row, before.flow[i] > 0] for i, row in zip(links, scan(net, before, [[i] for i in links]))]
        save("demand", out)


def levels():
    """Other levels of demand: every closure that helped, plus a random 300 links in the larger networks."""
    out = {}
    best = helpers()
    for name in NETWORKS:
        net = load(name)
        links = net.closable() if len(net.closable()) < 1000 else sample(net.closable()) if name != "Chicago Sketch" else []
        links = sorted(set(links) | set(best[name]))
        out[name] = {}
        for level in LEVELS:
            before = net.base(level)
            out[name][level] = [[i, row] for i, row in zip(links, scan(net, before, [[i] for i in links]))]
            save("levels", out)


def optimum():
    """Placebo: with perfect coordination no closure can help."""
    out = {}
    for name in CITIES:
        net = load(name)
        before = net.base(optimum=True)
        links = net.closable()
        if len(links) > 1000:
            links = sample(links)
        out[name] = [[i, a and 100 * (a.total / before.total - 1)] for i in links for a in [net.close([i], tol=TOL)]]
        save("optimum", out)


def street():
    """Close both directions at once."""
    out = {}
    for name in CITIES:
        net = load(name)
        before = net.base()
        where = {net.links[i][:2]: i for i in net.closable()}
        both = [[i, where[b, a]] for (a, b), i in where.items() if a < b and (b, a) in where]
        out[name] = [[c, row] for c, row in zip(both, scan(net, before, both))]
        save("street", out)


def capacity():
    """Would a closure still help if every capacity were wrong by about 10%? The best 25 and all that help at every level of demand."""
    out = {}
    levels = json.loads((DATA / "levels.json").read_text())
    for name, links in helpers().items():
        steady = set(links)
        for rows in levels[name].values():
            steady &= {i for i, row in rows if row and row[0] < -HELPS}
        links = links[:25] + [i for i in links[25:] if i in steady]
        net = load(name)
        rng = random.Random(SEED)
        out[name] = {i: [] for i in links}
        for _ in range(20):
            before = net.base(capacity=[math.exp(rng.gauss(0, 0.1)) for _ in net.links])
            for i in links:
                after = net.close([i], tol=TOL)
                out[name][i].append(100 * (after.total / before.total - 1))
        save("capacity", out)


def many():
    """Added after the protocol: close roads together. Go down the list once, best first, and keep each closure that still helps."""
    out = {}
    for name, links in helpers().items():
        net = load(name)
        before = net.base()
        shut, total = [], before.total
        for i in links:
            after = net.close(shut + [i], tol=TOL)
            if after and after.total < total - HELPS / 100 * before.total:
                shut, total = shut + [i], after.total
        out[name] = {"closed": shut, "1.0": compare(net, before, net.close(shut))}
        for level in LEVELS:
            before = net.base(level)
            out[name][level] = compare(net, before, net.close(shut))
        save("many", out)


def loose():
    """Added after the protocol: how many closures seem to help when the solver stops early? Every case starts from an empty network."""
    out = {}
    for name in CITIES:
        net = load(name)
        net.base()
        links = sample(net.closable())
        out[name] = {}
        for tol in (1e-3, 1e-4, 1e-5, 1e-6):
            start = net.close([], cold=True, tol=tol).total
            out[name][tol] = [[i, a and 100 * (a.total / start - 1)] for i in links for a in [net.close([i], cold=True, tol=tol)]]
        save("loose", out)


def idle():
    """Placebo: closing a link without traffic must change nothing, even when the case is solved from an empty network."""
    out = {}
    for name in CITIES[1:]:
        net = load(name)
        before = net.base()
        links = sample([i for i in net.closable() if before.flow[i] <= 0], 25)
        out[name] = [100 * (after.total / before.total - 1) for i in links for after in [net.close([i], cold=True)] if after]
        save("idle", out)


def audit():
    """Check the best five closures without the C code: flows balance at every junction and no driver has a faster route."""
    out = {}
    for name, links in helpers(5).items():
        net = load(name)
        net.base()
        out[name] = []
        for i in links:
            result = net.close([i], tol=TOL)
            leave, balance = {}, {}
            for j, (a, b) in enumerate(r[:2] for r in net.links):
                balance[a] = balance.get(a, 0) + result.flow[j]
                balance[b] = balance.get(b, 0) - result.flow[j]
                if j != i:
                    leave.setdefault(a, []).append((b, net.a[j] + net.k[j] * max(result.flow[j], 0) ** net.p[j]))
            total = sum(v * (net.a[j] + net.k[j] * v ** net.p[j]) for j, v in enumerate(result.flow) if v > 0)
            least, times, last = 0.0, {}, None
            for (a, b), trips in zip(net.pairs, net.trips):
                balance[a] -= trips
                balance[b] += trips
                if a != last:
                    times, last, queue = {}, a, [(0.0, a)]
                    while queue:
                        time_, node = heapq.heappop(queue)
                        if node in times:
                            continue
                        times[node] = time_
                        if node >= net.first_thru or node == a:
                            for other, cost in leave.get(node, []):
                                if other not in times:
                                    heapq.heappush(queue, (time_ + cost, other))
                least += trips * times[b]
            out[name].append([abs(result.flow[i]), max(map(abs, balance.values())), 1 - least / total, total / result.total - 1])
        save("audit", out)


def cold():
    """Solver error: solve the best closures and 25 random ones again from an empty network, ten times tighter."""
    out = {}
    best = helpers(25)
    for name in NETWORKS:
        net = load(name)
        net.base()
        links = best[name] + random.Random(SEED).sample(net.closable(), 25)
        out[name] = []
        for i in links:
            warm = net.close([i], tol=TOL)
            if warm:
                out[name].append(warm.total / net.close([i], cold=True).total - 1)
        save("cold", out)


if __name__ == "__main__":
    for stage in sys.argv[1:]:
        {"check": check, "demand": demand, "levels": levels, "optimum": optimum, "street": street, "capacity": capacity, "many": many, "loose": loose, "idle": idle, "audit": audit, "cold": cold}[stage]()
