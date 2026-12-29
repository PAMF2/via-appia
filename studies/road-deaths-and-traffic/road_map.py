"""Two maps of BR-116: where most people died, and where most people died for the traffic carried, 2021 to 2025.

Reads data/road-traffic.json, written by road_traffic.py, and two more files:
- DNIT, the 2024 traffic layer with the outline of each road segment (180 MB).
  https://servicos.dnit.gov.br/dadospnct  (Downloads, Volume Médio Diário Anual, 2024, Camada VGeo)
- IBGE, state boundaries at the lowest detail. https://servicodados.ibge.gov.br/api/docs/malhas

Usage: python road_map.py br-116.svg
"""
from collections import Counter, defaultdict
import json
import math
import struct
import sys
import zipfile

from common import DATA, fetch

LAYER = "https://servicos.dnit.gov.br/dadospnct-api/api/v1/downloads/file?path=Volume+M%C3%A9dio+Di%C3%A1rio+Anual+(VMDa)%2F2024%2F(Camada+VGeo)+VMDa+-+Modelagem+2024.zip"
STATES = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=UF&formato=application/vnd.geo%2Bjson&qualidade=minima"
ROAD, YEARS = 116, range(2021, 2026)
NEAREST = {2021: 2020}
COLORS = ["#d9d9d9", "#fdcc8a", "#fc8d59", "#d7301f"]

data = json.loads((DATA / "road-traffic.json").read_text())
deaths, travel, covered, where = Counter(), Counter(), defaultdict(Counter), {}
for year, state, road, mark, dead, _ in data["crashes"]:
    if road == ROAD and year in YEARS:
        deaths[state, int(mark // 10)] += dead
all_dead, all_travel = 0, 0.0
for year, state, road, start, end, volume, legend, kind, code in data["segments"]:
    for wanted in YEARS:
        if NEAREST.get(wanted, wanted) != year:
            continue
        for part in range(int(start // 10), int(math.ceil(end / 10))):
            length = min(end, 10 * part + 10) - max(start, 10 * part)
            if length > 0:
                if road == ROAD:
                    travel[state, part] += volume * length * 365
                    covered[wanted][state, part] += length
                all_travel += volume * length * 365
    if road == ROAD and year == 2024:
        where[code] = (state, start, end) if code not in where else (state, min(start, where[code][1]), max(end, where[code][2]))
for year, state, road, mark, dead, _ in data["crashes"]:
    all_dead += dead if year in YEARS else 0
stretches = sorted(s for s in travel if all(8 <= covered[y][s] <= 12 for y in YEARS))
# Deaths per vehicle-km, pulled toward the rate of the whole highway so that a quiet stretch with one crash does not lead the list.
rate = sum(deaths[s] for s in stretches) / sum(travel[s] for s in stretches)
extra = sum((deaths[s] - rate * travel[s]) ** 2 - rate * travel[s] for s in stretches) / sum((rate * travel[s]) ** 2 for s in stretches)
shape = 1 / max(extra, 1e-6)
pulled = {s: (shape + deaths[s]) / (shape / rate + travel[s]) * 1e8 for s in stretches}
raw = {s: deaths[s] / travel[s] * 1e8 for s in stretches}
print(f"BR-{ROAD}, {YEARS[0]} to {YEARS[-1]}: {len(stretches)} stretches of 10 km with traffic, {sum(deaths[s] for s in stretches)} deaths,",
      f"{rate * 1e8:.2f} deaths per 100 million vehicle-km; deaths on stretches without a traffic figure: {sum(n for s, n in deaths.items() if s not in set(stretches))}")
print(f"the pull equals {shape:.1f} deaths at the rate of the whole highway")
top = round(len(stretches) / 10)
by_deaths = sorted(stretches, key=lambda s: (-deaths[s], -travel[s]))
by_rate = sorted(stretches, key=lambda s: -pulled[s])
both = set(by_deaths[:top]) & set(by_rate[:top])
print(f"the {top} stretches with most deaths hold {100 * sum(deaths[s] for s in by_deaths[:top]) / sum(deaths[s] for s in stretches):.0f}% of the deaths and {100 * sum(travel[s] for s in by_deaths[:top]) / sum(travel[s] for s in stretches):.0f}% of the traffic")
print(f"the {top} stretches with the highest rate hold {100 * sum(deaths[s] for s in by_rate[:top]) / sum(deaths[s] for s in stretches):.0f}% of the deaths and {100 * sum(travel[s] for s in by_rate[:top]) / sum(travel[s] for s in stretches):.0f}% of the traffic")
print(f"stretches on both lists: {len(both)} of {top}")
for title, ranked in (("most deaths", by_deaths), ("highest rate", by_rate)):
    print(f"ten stretches with the {title}:")
    for s in ranked[:10]:
        print(f"  {s[0]} km {10 * s[1]} to {10 * s[1] + 10}: {deaths[s]} deaths, {travel[s] / 5 / 3650:,.0f} vehicles a day, {raw[s]:.1f} per 100 million vehicle-km ({pulled[s]:.1f} after the pull),",
              f"place {by_deaths.index(s) + 1} by deaths, {by_rate.index(s) + 1} by rate")


def classes(ranked):
    """Worst tenth, next two tenths, the rest; stretches with no death in the period are grey on both maps."""
    return {s: 0 if not deaths[s] else 3 if i < top else 2 if i < 3 * top else 1 for i, s in enumerate(ranked)}


# The outline of each segment of the highway, from the DNIT layer.
archive = zipfile.ZipFile(fetch("vmda-vgeo-2024.zip", LAYER))
base = next(n for n in archive.namelist() if n.lower().endswith(".shp"))[:-4]
table = archive.read(base + ".dbf")
count, head, size = struct.unpack("<IHH", table[4:12])
fields, at = [], 32
while table[at] != 0x0D:
    fields.append((table[at:at + 11].split(b"\0")[0].decode(), table[at + 16]))
    at += 32
starts, position = {}, 1
for name, width in fields:
    starts[name] = (position, width)
    position += width
wanted = {}
for i in range(count):
    record = table[head + i * size:head + (i + 1) * size]
    code = record[starts["codigo_snv"][0]:sum(starts["codigo_snv"])].decode("latin-1").strip()
    if code in where:
        wanted[i] = code
index = archive.read(base + ".shx")
lines = {}
with archive.open(base + ".shp") as shapes:
    blob = shapes.read()
for i, code in wanted.items():
    offset = struct.unpack(">i", index[100 + 8 * i:104 + 8 * i])[0] * 2
    kind, = struct.unpack("<i", blob[offset + 8:offset + 12])
    parts, points = struct.unpack("<2i", blob[offset + 44:offset + 52])
    cuts = list(struct.unpack(f"<{parts}i", blob[offset + 52:offset + 52 + 4 * parts])) + [points]
    xy = struct.unpack(f"<{2 * points}d", blob[offset + 52 + 4 * parts:offset + 52 + 4 * parts + 16 * points])
    # A segment drawn in several parts keeps the longest one.
    best = max(range(parts), key=lambda p: cuts[p + 1] - cuts[p])
    line = [(xy[2 * k], xy[2 * k + 1]) for k in range(cuts[best], cuts[best + 1])]
    if code not in lines or len(line) > len(lines[code]):
        lines[code] = line
del blob
print(f"segments of BR-{ROAD} with kilometer marks: {len(where)}; with an outline: {len(lines)}")

# Put each piece of outline in its 10 km stretch. The kilometer grows along the line or against it, so the
# direction comes from the neighbour: the end of a segment is the tip nearest to the next segment of the state.
ordered = defaultdict(list)
for code, (state, start, end) in where.items():
    if code in lines:
        ordered[state].append((start, end, code))
pieces = defaultdict(list)
gap = lambda a, b: (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
for state, group in ordered.items():
    group.sort()
    for n, (start, end, code) in enumerate(group):
        line = lines[code]
        other = lines[group[n + 1][2]] if n + 1 < len(group) else lines[group[n - 1][2]] if n else None
        if other:
            near_last = min(gap(line[-1], other[0]), gap(line[-1], other[-1]))
            near_first = min(gap(line[0], other[0]), gap(line[0], other[-1]))
            forward = near_last <= near_first if n + 1 < len(group) else near_first <= near_last
            if not forward:
                line = line[::-1]
        steps = [math.dist(a, b) for a, b in zip(line, line[1:])]
        total, walked = sum(steps) or 1, 0.0
        # Keep a piece of line only every 0.02 degree, about 2 km, or where the stretch changes.
        anchor, current = line[0], None
        for n_step, ((a, b), step) in enumerate(zip(zip(line, line[1:]), steps)):
            mark = start + (walked + step / 2) / total * (end - start)
            part = int(mark // 10)
            if current is not None and part != current and a != anchor:
                pieces[state, current].append((anchor, a))
                anchor = a
            current = part
            if math.dist(anchor, b) >= 0.02 or n_step == len(steps) - 1:
                pieces[state, current].append((anchor, b))
                anchor = b
            walked += step

states = json.loads(fetch("ibge-malha-estados.json", STATES).read_text(encoding="utf-8"))
xs = [p[0] for group in pieces.values() for a, b in group for p in (a, b)]
ys = [p[1] for group in pieces.values() for a, b in group for p in (a, b)]
west, east, south, north = min(xs) - 3.5, max(xs) + 2.5, min(ys) - 1, max(ys) + 1
scale = 620 / (north - south)
squeeze = math.cos(math.radians((north + south) / 2))
width = (east - west) * scale * squeeze


def spot(point, shift):
    return f"{shift + (point[0] - west) * scale * squeeze:.1f},{60 + (north - point[1]) * scale:.1f}"


out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {2 * width + 60:.0f} 760" font-family="Helvetica, Arial, sans-serif">',
       f'<rect width="{2 * width + 60:.0f}" height="760" fill="#ffffff"/>',
       f'<text x="20" y="28" font-size="18" font-weight="bold" fill="#222222">BR-{ROAD}, {YEARS[0]} to {YEARS[-1]}: the same road ranked two ways</text>']
panels = (("Where most people died", classes(by_deaths), 20), ("Where most people died for the traffic carried", classes(by_rate), width + 40))
for title, level, shift in panels:
    out.append(f'<text x="{shift:.0f}" y="52" font-size="14" fill="#222222">{title}</text>')
    out.append(f'<clipPath id="c{int(shift)}"><rect x="{shift:.0f}" y="60" width="{width:.0f}" height="620"/></clipPath><g clip-path="url(#c{int(shift)})">')
    for feature in states["features"]:
        shapes_ = feature["geometry"]["coordinates"] if feature["geometry"]["type"] == "MultiPolygon" else [feature["geometry"]["coordinates"]]
        for shape_ in shapes_:
            ring = shape_[0]
            if max(p[0] for p in ring) < west or min(p[0] for p in ring) > east or max(p[1] for p in ring) < south or min(p[1] for p in ring) > north:
                continue
            out.append(f'<polygon points="{" ".join(spot(p, shift) for p in ring)}" fill="#f7f7f7" stroke="#bbbbbb" stroke-width="0.7"/>')
    for n in (0, 1, 2, 3):
        for stretch, group in pieces.items():
            if level.get(stretch, -1) == n:
                path = " ".join(f"M{spot(a, shift)} L{spot(b, shift)}" for a, b in group)
                out.append(f'<path d="{path}" stroke="{COLORS[n]}" stroke-width="{2.2 if n < 3 else 4.5}" stroke-linecap="round" fill="none"/>')
    missing = " ".join(f"M{spot(a, shift)} L{spot(b, shift)}" for stretch, group in pieces.items() if stretch not in level for a, b in group)
    out.append(f'<path d="{missing}" stroke="#4292c6" stroke-width="2" stroke-dasharray="3 3" fill="none"/></g>')
legend = [("Worst tenth", COLORS[3]), ("Next two tenths", COLORS[2]), ("The rest with a death", COLORS[1]), ("No death recorded", COLORS[0]), ("No traffic figure", "#4292c6")]
for n, (label, color) in enumerate(legend):
    out.append(f'<line x1="{20 + 168 * n}" y1="705" x2="{44 + 168 * n}" y2="705" stroke="{color}" stroke-width="5"/><text x="{49 + 168 * n}" y="710" font-size="12" fill="#222222">{label}</text>')
out.append('<text x="20" y="738" font-size="11" fill="#555555">Each stretch is 10 km. Deaths: Federal Highway Police. Traffic: DNIT estimate of vehicles a day (VMDa), a model fed by counters. Boundaries: IBGE.</text>')
out.append('<text x="20" y="752" font-size="11" fill="#555555">The right map divides deaths by vehicle-kilometers and pulls stretches with little traffic toward the rate of the whole highway.</text></svg>')
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("drawn:", sum(len(g) for g in pieces.values()), "pieces of line; stretches drawn without a traffic figure:", sum(s not in set(stretches) for s in pieces))
