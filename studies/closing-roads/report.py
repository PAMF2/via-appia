"""Print the tables of the README from the files that closures.py wrote, and draw closing-roads.svg.

Usage: python report.py > closing-roads.out
"""
import csv
import json
from statistics import median

from closures import HELPS, LEVELS
from networks import DATA, HERE, NETWORKS, load


def read(stage):
    return json.loads((DATA / f"{stage}.json").read_text())


check, demand, levels, optimum, street = map(read, ["check", "demand", "levels", "optimum", "street"])
capacity, many, loose, idle, audit, cold = map(read, ["capacity", "many", "loose", "idle", "audit", "cold"])
order = [n for n in NETWORKS if n in demand]
nets = {n: load(n) for n in order}
# Protocol: a fall counts when it is above 0.0001% and above 10 times the solver error of that network.
error = {n: 100 * max(max(map(abs, cold[n])), abs(check[n]["total"] / check[n]["published_total"] - 1)) for n in order}
limit = {n: max(HELPS, 10 * error[n]) for n in order}


def fell(n, change):
    return change is not None and change < -limit[n]


def helps(n, row):
    return bool(row) and fell(n, row[0])


def wilson(k, n):
    """95% interval for a share seen in a random sample, in percent."""
    z, p = 1.96, k / n
    middle, half = p + z * z / 2 / n, z * (p * (1 - p) / n + z * z / 4 / n / n) ** 0.5
    return [100 * (middle + s * half) / (1 + z * z / n) for s in (-1, 1)]


def label(name, i):
    return "{}-{}".format(*nets[name].links[i][:2])


print("1. VALIDATION")
print(f"textbook Braess network: {check['Braess'][0]:.6f} per driver with the middle link, {check['Braess'][1]:.6f} without it (expected 92 and 83)")
for n in order:
    c = check[n]
    known = f"{c['objective'] / c['published_objective'] - 1:+.1e}" if c["published_objective"] else "none published"
    print(f"{n}: {c['links']} links, {c['pairs']} pairs, {c['trips']:.0f} trips; total time {c['total']:.1f};",
          f"against published flows {c['total'] / c['published_total'] - 1:+.1e}; objective against published {known}; gap {c['gap']:.0e}")

print("\n2. CLOSE ONE LINK, demand of the trip table")
best = {}
for n in order:
    rows = [(i, r) for i, r, _ in demand[n] if r]
    good = sorted((r[0], i, r) for i, r in rows if helps(n, r))
    room = 100 * (1 - check[n]["optimum"] / check[n]["total"])
    best[n] = (-good[0][0] if good else 0, room)
    print(f"{n}: {len(demand[n])} tested, {len(demand[n]) - len(rows)} cut a trip off, {len(rows)} solved;",
          f"{len(good)} help ({100 * len(good) / len(rows):.1f}%), {sum(r[0] <= -0.1 for _, r in rows)} by 0.1% or more, {sum(r[0] <= -1 for _, r in rows)} by 1% or more")
    print(f"   coordinated routing would save {room:.2f}%; smallest change {min(r[0] for _, r in rows):+.4f}%, median {median(r[0] for _, r in rows):+.4f}%, largest {max(r[0] for _, r in rows):+.2f}%;",
          f"{sum(-limit[n] <= r[0] < 0 for _, r in rows)} fall by less than the threshold")
    print(f"   {sum(r[0] > limit[n] for _, r in rows)} closures add time ({100 * sum(r[0] > limit[n] for _, r in rows) / len(rows):.1f}%)")
    if len(demand[n]) < check[n]["closable"]:
        print("   random sample of {} closable links: 95% interval for the share that helps {:.1f}% to {:.1f}%".format(check[n]["closable"], *wilson(len(good), len(rows))))
    if good:
        # Closing any link of a chain with no junction between has the same effect, so links overstate the number of roads.
        print(f"   {len({round(g[0], 6) for g in good})} different effects among the {len(good)} links that help")
        print(f"   best closure {label(n, good[0][1])} saves {-good[0][0]:.4f}%, or {100 * -good[0][0] / room:.1f}% of what coordination would save")

saved = best["Anaheim"][0] / 100 * check["Anaheim"]["total"] / check["Anaheim"]["trips"]
print(f"Anaheim, best closure: {60 * saved:.2f} seconds per trip of {check['Anaheim']['total'] / check['Anaheim']['trips']:.1f} minutes")
lists = {n: [r for _, r, _ in demand[n] if helps(n, r)] for n in order}
print(f"all networks: {sum(len(demand[n]) for n in order)} tested, {sum(r is None for n in order for _, r, _ in demand[n])} cut a trip off, {sum(map(len, lists.values()))} help")

print("\n3. WHO LOSES when a closure helps (share of all trips, change above 0.1%)")
for n in order:
    good = sorted((r for _, r, _ in demand[n] if helps(n, r)), key=lambda r: r[0])
    if good:
        print(f"{n}: median {median(r[1] for r in good):.2f}% lose and {median(r[2] for r in good):.2f}% gain; nobody loses in {sum(r[1] == 0 for r in good)} of {len(good)}; more lose than gain in {sum(r[1] > r[2] for r in good)}")
        print("   best closure: {1:.1f}% lose, {2:.1f}% gain, worst trip {3:+.1f}%".format(*good[0]))

print("\n4. OTHER LEVELS OF DEMAND")
robust = {}
for n in order:
    known = {i: r for i, r, _ in demand[n]}
    start = {i for i, r in known.items() if helps(n, r)}
    by = {float(level): {i: r for i, r in rows} for level, rows in levels[n].items()}
    survive = {i for i in start if all(helps(n, by[level][i]) for level in LEVELS)}
    robust[n] = survive
    print(f"{n}: {len(survive)} of {len(start)} closures that help at 1.0 help at all five levels;",
          "still help at " + ", ".join(f"{level}: {sum(helps(n, by[level][i]) for i in start)}" for level in LEVELS))
    drawn = [i for i in by[0.8]]
    if n != "Chicago Sketch":
        if len(nets[n].closable()) > 1000:
            from closures import sample
            drawn = sample(nets[n].closable())
        for level in LEVELS:
            rows = [by[level][i] for i in drawn if by[level][i]]
            total, ideal = check[n][str(level)]
            print(f"   {level}: {sum(helps(n, r) for r in rows)} of {len(rows)} help{' in a random sample' if len(drawn) == 300 else ''}, best {min(r[0] for r in rows):+.3f}%, coordination would save {100 * (1 - ideal / total):.2f}%")

print("\n5. WRONG CAPACITIES (20 draws, 10%)")
for n in order:
    if capacity.get(n):
        solid = {int(i) for i, x in capacity[n].items() if sum(fell(n, v) for v in x) >= 18}
        first = list(map(int, capacity[n]))[:25]
        print(f"{n}: {len(solid & set(first))} of the best {len(first)} help in 18 or more draws")
        both = sorted((r[0], label(n, i)) for i, r, _ in demand[n] if i in solid & robust[n])
        print(f"   robust by the protocol, draws and every level of demand: {len(both)}" + "".join(f"; {name} {change:+.4f}%" for change, name in both))
        i, x = next(iter(capacity[n].items()))
        print(f"   best closure {label(n, int(i))}: helps in {sum(fell(n, v) for v in x)} of 20, from {min(x):+.3f}% to {max(x):+.3f}%")

print("\n6. PLACEBOS AND SOLVER ERROR")
for n in order:
    if n in optimum:
        rows = [r for _, r in optimum[n] if r is not None]
        print(f"{n}, coordinated routing: {sum(fell(n, r) for r in rows)} of {len(rows)} closures help; smallest change {min(rows):+.1e}%")
    if n in idle:
        print(f"{n}, links without traffic: largest change {max(map(abs, idle[n])):.1e}% in {len(idle[n])} closures")
    if audit[n]:
        print(f"{n}, best {len(audit[n])} closures checked without the C code: imbalance at a junction at most {max(x[1] for x in audit[n]):.0e} trips, gap at most {max(x[2] for x in audit[n]):.0e}")
    print(f"{n}, largest difference between two starting points: {100 * max(map(abs, cold[n])):.1e}% in {len(cold[n])} closures; fall needed to count {limit[n]:.1e}%; worst gap {max(r[4] for _, r, _ in demand[n] if r):.0e}")

print("\n7. BOTH DIRECTIONS OF A STREET")
for n in order:
    if n in street:
        rows = [r for _, r in street[n] if r]
        print(f"{n}: {sum(helps(n, r) for r in rows)} of {len(rows)} streets help ({100 * sum(helps(n, r) for r in rows) / len(rows):.1f}%), best {min(r[0] for r in rows):+.4f}%; {len(street[n]) - len(rows)} cut a trip off")

print("\n8. MANY CLOSURES AT ONCE (added after the protocol)")
for n in order:
    if many.get(n, {}).get("closed"):
        m = many[n]
        print(f"{n}: {len(m['closed'])} links closed together: {m['1.0'][0]:+.3f}%; {m['1.0'][1]:.1f}% of trips lose, {m['1.0'][2]:.1f}% gain, worst trip {m['1.0'][3]:+.1f}%;",
              "at other demand " + ", ".join(f"{level}: {m[str(level)][0]:+.3f}%" for level in LEVELS))

print("\n9. STOPPING THE SOLVER EARLY (added after the protocol): closures that seem to lower total time by any amount")
for n in order:
    if n in loose:
        truth = {i: r for i, r, _ in demand[n]}
        real = {i for i, r in next(iter(loose[n].values())) if helps(n, truth[i])}
        print(f"{n}: {len(real)} of {len(next(iter(loose[n].values())))} truly help; " + "; ".join(
            f"gap {tol}: {sum(r is not None and r < 0 for _, r in rows)} seem to, {sum(r is not None and r < 0 and i in real for i, r in rows)} of them right" for tol, rows in loose[n].items()))

with (HERE / "closures.csv").open("w", newline="") as out:
    sheet = csv.writer(out, lineterminator="\n")
    sheet.writerow(["network", "from", "to", "change_percent", "trips_losing_percent", "trips_gaining_percent", "worst_trip_percent"])
    for n in order:
        for i, r, _ in demand[n]:
            sheet.writerow([n, *nets[n].links[i][:2], *(["cuts a trip off", "", "", ""] if r is None else [f"{r[0]:.6f}", f"{r[1]:.3f}", f"{r[2]:.3f}", f"{r[3]:.3f}"])])

# Figure: what perfect coordination would save next to what the best closure saves.
ROW, LEFT, WIDE, top = 62, 170, 480, 92
scale = WIDE / 5
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {top + ROW * len(order) + 40}" font-family="Inter, Helvetica, Arial, sans-serif" role="img">',
       '<title>Total travel time saved by perfect coordination and by the best single road closure</title>',
       f'<rect width="760" height="{top + ROW * len(order) + 40}" fill="#ffffff"/>',
       '<text x="20" y="32" font-size="20" font-weight="600" fill="#1a1a1a">Closing one road captures little of what coordination could save</text>',
       '<text x="20" y="56" font-size="14" fill="#555555">Share of total travel time saved, same trips</text>']
for n, y in zip(order, range(top, 9999, ROW)):
    one, room = best[n]
    svg += [f'<text x="{LEFT - 14}" y="{y + 26}" font-size="15" text-anchor="end" fill="#1a1a1a">{n.replace("Sketch", "(sample)")}</text>',
            f'<rect x="{LEFT}" y="{y}" width="{room * scale:.1f}" height="17" fill="#9db4c8"/>',
            f'<text x="{LEFT + room * scale + 8:.1f}" y="{y + 14}" font-size="14" fill="#555555">{room:.2f}% perfect coordination</text>',
            f'<rect x="{LEFT}" y="{y + 21}" width="{max(one * scale, 1.5 if one else 0):.1f}" height="17" fill="#c0392b"/>',
            f'<text x="{LEFT + one * scale + 8:.1f}" y="{y + 35}" font-size="14" font-weight="600" fill="#c0392b">{f"{one:.2f}% best closure" if one else "no closure helps"}</text>']
svg += [f'<line x1="{LEFT}" y1="{top - 6}" x2="{LEFT}" y2="{top + ROW * len(order) - 14}" stroke="#1a1a1a"/>',
        f'<text x="20" y="{top + ROW * len(order) + 18}" font-size="13" fill="#555555">Static equilibrium model. Networks and trips from TransportationNetworks.</text>', "</svg>"]
(HERE / "closing-roads.svg").write_text("\n".join(svg) + "\n")
