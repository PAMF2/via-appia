"""Write web/data.js: every queue of the base days, the city table and the measured changes."""
import csv
import json

import cities
import hongkong
import jam

DATE = lambda d: d if "-" in d else f"{d[:4]}-{d[4:6]}-{d[6:]}"


def table(name):
    with open(name) as f:
        return list(csv.DictReader(f))


def number(x):
    try:
        return float(x)
    except ValueError:
        return x


def main():
    numbers = {r["city"]: {k: number(v) for k, v in r.items()} for r in table("cities.csv")}
    shifts = {r["city"]: [float(v) for k, v in r.items() if k != "city"] for r in table("shifts.csv")}
    data = cities.load()
    data.update(hongkong.load())
    out = {}
    for name, city in data.items():
        out[name] = dict(days=[DATE(d) for d in city["days"]], facts=numbers[name], shifts=shifts[name],
                         queues=[[int(q["day"]), int(q["start"]), [round(x) for x in q["served"]], [round(x) for x in q["queue"]]]
                                 for q in jam.queues(city) if q["big"]])
    with open("fit.json") as f:
        fit = json.load(f)
    points = [[r["city"], r["period"], float(r["traffic_change"]), float(r["delay_left"]), float(r["hours_before"])] for r in table("points.csv")]
    pooled = [[r["period"], float(r["traffic_change"]), float(r["delay_left"]), float(r["low"]), float(r["high"])] for r in table("halve.csv")]
    with open("web/data.js", "w") as f:
        f.write("// Made by export_web.py. Contains public sector information licensed under the Open Government Licence v3.0.\n")
        f.write("window.JAMS = " + json.dumps(dict(cities=out, fit=fit, points=points, pooled=pooled), separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main()
