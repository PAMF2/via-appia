"""Deaths on Brazilian federal highways against the traffic they carry, 2017 to 2025.

Sources:
- Federal Highway Police (PRF) open data, crashes grouped by occurrence, one file per year.
  https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf
- DNIT, National Traffic Count Plan (PNCT): estimated annual average daily traffic (VMDa) per road segment.
  https://servicos.dnit.gov.br/dadospnct  (Downloads, Volume Médio Diário Anual)

Rules:
- A stretch is ten kilometers of one highway in one state, by the kilometer mark of the crash. Another length
  can be given on the command line, to test whether the results depend on it.
- The traffic of a stretch in a year is the sum, over the DNIT segments inside it, of vehicles a day in both
  directions x kilometers x 365. A stretch counts only when DNIT segments cover 8 to 12 of its 10 km: less is
  a gap, and more means two segments describe the same kilometers.
- Segments that DNIT marks as planned are left out. They are not federal road yet, and the police record
  almost no crash on them.
- The DNIT files of 2017 and 2021 have another layout. Those years use the files of 2018 and 2020.
- This is a retrospective comparison on a fixed set of stretches with coverage through 2025.
  Rankings use past crash records. The upper bound uses the actual deaths in the year scored.

Usage: python road_traffic.py [KILOMETERS, 10 if not given]   (needs openpyxl to read the DNIT files)
"""
from collections import Counter, defaultdict
import csv
import io
import json
import math
import sys
import zipfile

import openpyxl

from common import DATA, fetch

DRIVE = "https://drive.usercontent.google.com/download?export=download&confirm=t&id="
CRASHES = {2017: "1HPLWt5f_l4RIX3tKjI4tUXyZOev52W0N", 2018: "1cM4IgGMIiR-u4gBIH5IEe3DcvBvUzedi", 2019: "1pN3fn2wY34GH6cY-gKfbxRJJBFE0lb_l",
           2020: "1esu6IiH5TVTxFoedv6DBGDd01Gvi8785", 2021: "12xH8LX9aN2gObR766YN3cMcuycwyCJDz", 2022: "1PRQjuV5gOn_nn6UNvaJyVURDIfbSAK4-",
           2023: "1-WO3SfNrwwZ5_l7fRTiwBKRw7mi1-HUq", 2024: "14lB0vqMFkaZj8HZ44b0njYgxs9nAN8KO", 2025: "1-G3MdmHBt6CprDwcW99xxC4BZ2DU5ryR"}
TRAFFIC = "https://servicos.dnit.gov.br/dadospnct-api/api/v1/downloads/file?path=Volume+M%C3%A9dio+Di%C3%A1rio+Anual+(VMDa)%2F{0}%2FVMDa+{0}.xlsx"
TRAFFIC_YEARS = (2018, 2019, 2020, 2022, 2023, 2024, 2025)
NEAREST = {2017: 2018, 2021: 2020}
YEARS = range(2017, 2026)
SHARE = 0.10
LENGTH = int(sys.argv[1]) if len(sys.argv) > 1 else 10


def load():
    cache = DATA / "road-traffic.json"
    if cache.exists():
        return json.loads(cache.read_text())
    crashes, skipped = [], Counter()
    for year, key in CRASHES.items():
        archive = zipfile.ZipFile(fetch(f"datatran{year}.zip", DRIVE + key))
        text = archive.read(archive.namelist()[0]).decode("latin-1")
        for row in csv.DictReader(io.StringIO(text), delimiter=";"):
            assert row["data_inversa"][:4] == str(year)
            try:
                road, mark = int(float(row["br"])), float(row["km"].replace(",", "."))
            except ValueError:
                skipped[year] += 1
                continue
            if not road:
                skipped[year] += 1
                continue
            crashes.append((year, row["uf"], road, mark, int(row["mortos"]), int(row["feridos_graves"])))
    segments, planned = [], Counter()
    for year in TRAFFIC_YEARS:
        book = openpyxl.load_workbook(fetch(f"vmda-{year}.xlsx", TRAFFIC.format(year)), read_only=True, data_only=True)
        sheet = next(s for s in book.worksheets if "SNV" in s.title)
        rows = sheet.iter_rows(values_only=True)
        head = [str(c) for c in next(rows)]
        col = {name: head.index(name) for name in ("vl_br", "sg_uf", "vl_codigo", "sg_legenda", "ds_sup_fed", "VMDa_C", "VMDa_D")}
        col["from"] = head.index("vl_km_i_estim" if "vl_km_i_estim" in head else "km_i_estim")
        col["to"] = head.index("vl_km_f_estim" if "vl_km_f_estim" in head else "km_f_estim")
        col["class"] = head.index("classificação" if "classificação" in head else "classifica")
        for row in rows:
            volume = [row[col["VMDa_C"]], row[col["VMDa_D"]]]
            if row[col["vl_br"]] is None or not all(isinstance(v, (int, float)) for v in volume) or sum(volume) <= 0:
                continue
            if row[col["ds_sup_fed"]] == "PLA":
                planned[year] += 1
                continue
            start, end = sorted((float(row[col["from"]]), float(row[col["to"]])))
            segments.append((year, row[col["sg_uf"]], int(row[col["vl_br"]]), start, end, sum(volume), row[col["sg_legenda"]], row[col["class"]], row[col["vl_codigo"]]))
    data = {"crashes": crashes, "skipped": skipped, "segments": segments, "planned": planned}
    cache.write_text(json.dumps(data))
    return json.loads(cache.read_text())


data = load()
print("crashes read:", len(data["crashes"]), "| left out for no highway or kilometer:", sum(data["skipped"].values()))
print("DNIT segments used:", len(data["segments"]), "| planned segments left out, by year:", data["planned"])

# Deaths, crashes and serious injuries of each stretch and year.
deaths, crashes, hurt = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
for year, state, road, mark, dead, serious in data["crashes"]:
    stretch = (state, road, int(mark // LENGTH))
    deaths[year][stretch] += dead
    crashes[year][stretch] += 1
    hurt[year][stretch] += serious

# Traffic of each stretch and year, in vehicle-kilometers, and the kilometers that DNIT segments cover.
travel, covered, dual = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
for year, state, road, start, end, volume, legend, kind, code in data["segments"]:
    first, last = int(start // LENGTH), int(math.ceil(end / LENGTH))
    for part in range(first, last):
        length = min(end, LENGTH * part + LENGTH) - max(start, LENGTH * part)
        if length <= 0:
            continue
        stretch = (state, road, part)
        travel[year][stretch] += volume * length * 365
        covered[year][stretch] += length
        dual[year][stretch] += length * (legend == "DUP")


def traffic(year):
    return NEAREST.get(year, year)


# Two segments of different versions can describe the same kilometers, so a stretch can show more than 10 km.
usable = {y: {s for s, km in covered[y].items() if 0.8 * LENGTH <= km <= 1.2 * LENGTH} for y in TRAFFIC_YEARS}
units = sorted(set.intersection(*usable.values()))
print("stretches with a crash in any year:", len(set().union(*(set(c) for c in crashes.values()))))
print("stretches with traffic for every year:", len(units), f"| covered in 2024 by more than {1.2 * LENGTH:g} km, left out:", sum(km > 1.2 * LENGTH for km in covered[2024].values()))
inside = set(units)
for year in YEARS:
    total, kept = sum(deaths[year].values()), sum(n for s, n in deaths[year].items() if s in inside)
    billion = sum(travel[traffic(year)][s] for s in units) / 1e9
    print(f"  {year}: {total} deaths, {kept} ({100 * kept / total:.0f}%) on those stretches, {billion:.0f} billion vehicle-km, {kept / billion / 10:.2f} deaths per 100 million vehicle-km")

# Rates differ by how much traffic a stretch has.
print("\n1. Deaths per 100 million vehicle-km, 2022 to 2025, by the traffic of the stretch")
recent = range(2022, 2026)
by_volume = sorted(units, key=lambda s: travel[2024][s])
for i in range(5):
    group = by_volume[i * len(units) // 5:(i + 1) * len(units) // 5]
    dead = sum(deaths[y][s] for y in recent for s in group)
    moved = sum(travel[traffic(y)][s] for y in recent for s in group)
    daily = [travel[2024][s] / 365 / LENGTH for s in group]
    print(f"  fifth {i + 1}: {daily[0]:,.0f} to {daily[-1]:,.0f} vehicles a day; {dead} deaths ({100 * dead / sum(deaths[y][s] for y in recent for s in units):.0f}%); {dead / moved * 1e8:.2f} per 100 million vehicle-km")
for label, flag in (("mostly dual carriageway", True), ("mostly single carriageway", False)):
    group = [s for s in units if (dual[2024][s] > covered[2024][s] / 2) == flag]
    dead = sum(deaths[y][s] for y in recent for s in group)
    moved = sum(travel[traffic(y)][s] for y in recent for s in group)
    print(f"  {label}: {len(group)} stretches, {dead} deaths, {dead / moved * 1e8:.2f} per 100 million vehicle-km")


def solve(matrix, vector):
    n = len(vector)
    rows = [matrix[i][:] + [vector[i]] for i in range(n)]
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for r in range(n):
            if r != i:
                factor = rows[r][i] / rows[i][i]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[i])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def fit(features, counts):
    """Poisson regression with a log link, by Newton steps."""
    width = len(features[0])
    weights = [0.0] * width
    weights[0] = math.log(sum(counts) / len(counts))
    for _ in range(40):
        gradient, curve = [0.0] * width, [[0.0] * width for _ in range(width)]
        for x, y in zip(features, counts):
            mu = math.exp(sum(w * v for w, v in zip(weights, x)))
            for i in range(width):
                gradient[i] += (y - mu) * x[i]
                for j in range(i, width):
                    curve[i][j] += mu * x[i] * x[j]
        for i in range(width):
            curve[i][i] += 1e-6
            for j in range(i):
                curve[i][j] = curve[j][i]
        step = solve(curve, gradient)
        weights = [w + s for w, s in zip(weights, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    return weights


def history(year, source, span=3):
    past = [y for y in range(year - span, year) if y in YEARS]
    return {s: sum(source[y][s] for y in past) / len(past) for s in units}


def describe(year):
    """Past crash history and lagged traffic, with the file substitutions in NEAREST."""
    moved = {s: travel[traffic(year - 1)][s] for s in units}
    d3, c3, h3 = history(year, deaths), history(year, crashes), history(year, hurt)
    return {s: [1.0, math.log(moved[s] / 1e8), math.log1p(c3[s]), math.log1p(d3[s]), math.log1p(h3[s]),
                float(dual[traffic(year - 1)][s] > covered[traffic(year - 1)][s] / 2)] for s in units}


def shrunk(year):
    """Deaths of all earlier years, pulled toward what the traffic alone would give (gamma-Poisson)."""
    past = [y for y in YEARS if y < year]
    dead = {s: sum(deaths[y][s] for y in past) for s in units}
    moved = {s: sum(travel[traffic(y)][s] for y in past) for s in units}
    rate = sum(dead.values()) / sum(moved.values())
    # Method of moments: the spread of the counts beyond what chance gives sets how strongly to pull.
    extra = sum((dead[s] - rate * moved[s]) ** 2 - rate * moved[s] for s in units) / sum((rate * moved[s]) ** 2 for s in units)
    shape = 1 / max(extra, 1e-6)
    return {s: (shape + dead[s]) / (shape / rate + moved[s]) for s in units}, shape


def deviance(expected, seen):
    total = 0.0
    for s in units:
        y, mu = seen[s], max(expected[s], 1e-9)
        total += 2 * ((y * math.log(y / mu) if y else 0.0) - (y - mu))
    return total / len(units)


print(f"\n2. Which list of the {round(SHARE * len(units))} worst stretches ({SHARE:.0%}) holds most of the next year's deaths")
names = ["deaths, last year", "crashes, last year", "deaths, last 3 years", "crashes, last 3 years", "traffic alone",
         "deaths and traffic, all earlier years", "regression on traffic, crashes, deaths, injuries, lanes", "the year itself (upper limit)"]
captured, fit_quality, pull = defaultdict(list), defaultdict(list), []
top = round(SHARE * len(units))
for year in range(2019, 2026):
    seen = {s: deaths[year][s] for s in units}
    moved = {s: travel[traffic(year - 1)][s] for s in units}
    rates, shape = shrunk(year)
    pull.append(shape)
    # The first training year pairs 2017 crash history with the 2018 traffic proxy.
    train_x, train_y = [], []
    for earlier in range(2018, year):
        look = describe(earlier)
        train_x += [look[s] for s in units]
        train_y += [deaths[earlier][s] for s in units]
    weights = fit(train_x, train_y)
    look = describe(year)
    scores = {
        names[0]: {s: deaths[year - 1][s] for s in units},
        names[1]: {s: crashes[year - 1][s] for s in units},
        names[2]: history(year, deaths),
        names[3]: history(year, crashes),
        names[4]: moved,
        names[5]: {s: rates[s] * moved[s] for s in units},
        names[6]: {s: math.exp(sum(w * v for w, v in zip(weights, look[s]))) for s in units},
        names[7]: seen,
    }
    total = sum(seen.values())
    for name, score in scores.items():
        # Ties go to the stretch with more traffic, so that no list depends on the order of the file.
        chosen = sorted(units, key=lambda s: (-score[s], -moved[s]))[:top]
        captured[name].append(100 * sum(seen[s] for s in chosen) / total)
    level = total / len(units)
    past_year = sum(deaths[year - 1][s] for s in units)
    fit_quality["every stretch the same"].append(deviance({s: level for s in units}, seen))
    fit_quality[names[4]].append(deviance({s: moved[s] * past_year / sum(moved.values()) for s in units}, seen))
    fit_quality[names[5]].append(deviance(scores[names[5]], seen))
    fit_quality[names[6]].append(deviance(scores[names[6]], seen))
print("  " + " " * 58 + "  ".join(str(y) for y in range(2019, 2026)) + "  mean")
for name in names:
    print(f"  {name:56}" + "".join(f"{v:6.1f}" for v in captured[name]) + f"{sum(captured[name]) / len(captured[name]):7.1f}")
print(f"  the regression, last fit (constant, log traffic, log crashes, log deaths, log serious injuries, dual): {[round(w, 3) for w in weights]}")
print(f"  pull toward the traffic figure, as a count of deaths: {min(pull):.2f} to {max(pull):.2f}")
print("  how far the forecast is from the deaths that came (Poisson deviance per stretch, lower is better):")
for name, values in fit_quality.items():
    print(f"    {name:56}{sum(values) / len(values):.3f}")

print("\n3. The same question for the death rate: which list holds the stretches with most deaths per vehicle-km next year")
rate_names = ["deaths per vehicle-km, last year", "deaths per vehicle-km, last 3 years", "crashes per vehicle-km, last 3 years",
              "deaths and traffic, all earlier years", "regression, divided by traffic"]
ratio = defaultdict(list)
for year in range(2019, 2026):
    seen = {s: deaths[year][s] for s in units}
    moved = {s: travel[traffic(year - 1)][s] for s in units}
    now = {s: travel[traffic(year)][s] for s in units}
    rates, _ = shrunk(year)
    d3, c3 = history(year, deaths), history(year, crashes)
    train_x, train_y = [], []
    for earlier in range(2018, year):
        look = describe(earlier)
        train_x += [look[s] for s in units]
        train_y += [deaths[earlier][s] for s in units]
    weights = fit(train_x, train_y)
    look = describe(year)
    # Normalize historical annual averages by the last available proxy for prior-year traffic.
    scores = {
        rate_names[0]: {s: deaths[year - 1][s] / moved[s] for s in units},
        rate_names[1]: {s: d3[s] / moved[s] for s in units},
        rate_names[2]: {s: c3[s] / moved[s] for s in units},
        rate_names[3]: rates,
        rate_names[4]: {s: math.exp(sum(w * v for w, v in zip(weights, look[s]))) / moved[s] for s in units},
    }
    overall = sum(seen.values()) / sum(now.values())
    for name, score in scores.items():
        chosen = sorted(units, key=lambda s: (-score[s], -moved[s]))[:top]
        ratio[name].append(sum(seen[s] for s in chosen) / sum(now[s] for s in chosen) / overall)
print("  next year's deaths per vehicle-km on the listed stretches, as a multiple of all stretches together")
for name in rate_names:
    print(f"  {name:56}" + "".join(f"{v:6.2f}" for v in ratio[name]) + f"{sum(ratio[name]) / len(ratio[name]):7.2f}")
