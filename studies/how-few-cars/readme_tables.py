"""Fill the tables of README.md from the result files, between the marker comments."""
import csv
import re


def table(name):
    with open(name) as f:
        return list(csv.DictReader(f))


def fill(text, key, lines):
    return re.sub(rf"(<!-- {key} -->\n).*?(<!-- end -->)", lambda m: m[1] + "\n".join(lines) + "\n" + m[2], text, flags=re.S)


def main():
    pct = lambda x, sign=False: f"{100 * float(x):{'+' if sign else ''}.0f}%".replace("-", "−")
    cities = ["| City region (motorways and main roads) | Hours lost in a day | Minutes lost per driver | The queue itself, % of drivers [95% range] |", "| --- | --- | --- | --- |"]
    for r in table("cities.csv"):
        name = "London, west" if r["city"] == "London" else r["city"]
        cities.append(f"| {name} | {float(f"{float(r['delay_hours_per_day']):.2g}"):,.0f} | {r['minutes_lost']} | {float(r['right']):.1f} [{float(r['right_low']):.1f} to {float(r['right_high']):.1f}] |")
    life = ["| Period, against March 2019 | Rush traffic, English regions | Jam delay left [95% range] |", "| --- | --- | --- |"]
    label = {"2019-05 break": "May 2019, school break", "2019-08": "August 2019", "2019-06": "June 2019", "2019-10": "October 2019"}
    months = {"03": "March", "05": "May", "07": "July", "09": "September", "10": "October"}
    for r in sorted(table("halve.csv"), key=lambda r: r["period"]):
        name = label.get(r["period"]) or f"{months[r['period'][5:7]]} {r['period'][:4]}"
        life.append(f"| {name} | {pct(r['traffic_change'], True)} | {pct(r['delay_left'])} [{pct(r['low'])} to {pct(r['high'])}] |")
    keys = ["left_15min", "left_30min", "left_60min", "left_90min", "left_if_not_by_car"]
    rows = table("shifts.csv")
    spread = [sorted(float(r[k]) for r in rows) for k in keys]
    shifts = ["| Moved by | 15 min | 30 min | 60 min | 90 min | Not by car |", "| --- | --- | --- | --- | --- | --- |",
              "| Middle city | " + " | ".join(pct(s[len(s) // 2]) for s in spread) + " |",
              "| Lowest to highest | " + " | ".join(f"{pct(s[0])} to {pct(s[-1])}" for s in spread) + " |"]
    with open("README.md") as f:
        text = f.read()
    for key, lines in (("cities", cities), ("life", life), ("shifts", shifts)):
        text = fill(text, key, lines)
    with open("README.md", "w") as f:
        f.write(text)


if __name__ == "__main__":
    main()
