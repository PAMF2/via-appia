"""
Tests for the page that draws every vehicle as a line (scripts/export_trajectories.py, web/lines.html).

The committed file covers a whole hour. Its trip times are compared with results/runs.csv and its
counts are worked out again from those trips. The first 15 minutes are also simulated again and
compared with what SUMO itself wrote: positions, trip summary and signal states. The expected values
come from those files and from the road network, not from the functions of the script.

Run via: uv run pytest -q
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from math import floor
from pathlib import Path

import pytest

from scripts.export_trajectories import WEB_DATA_JS, build_directions, simulate
from src.demand import MEASURE_START_S

ROOT = Path(__file__).resolve().parent.parent
NET_FILE = ROOT / "net" / "pereira_barreto.net.xml"
TOPO = json.loads((ROOT / "data" / "processed" / "corridor_topology.json").read_text(encoding="utf-8"))
DATA = json.loads(WEB_DATA_JS.read_text(encoding="utf-8").split("window.LINES_DATA = ")[1].rstrip(";\n"))
PLANS = {"together": "EXP-00", "wave": "EXP-02"}
SPINES = {"nb": ("nb_spine_edges", "abd_nb_spine_edges"), "sb": ("sb_spine_edges", "abd_sb_spine_edges")}
SIMULATED_S = 900  # The tests simulate again from the warm-up to 07:15
# SUMO reports a stop at a station only when it ends, and a car only counts after 60 m on the avenue,
# so what is seen in the last two minutes of a run that is cut short is not final.
FINAL_S = SIMULATED_S - 120
LINKS = [dict(c.attrib) for c in ET.parse(NET_FILE).getroot().iter("connection") if c.get("tl")]
DIGITS = {c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")}


def decode(line: str, direction: str) -> list[tuple[int, int, int]]:
    """[(second, metre, state from here on)], read as the script's docstring describes it."""
    numbers, marks, value, shift, state = [], [], 0, 0, 0
    for c in line:
        if c in ".,":
            state = ".,".index(c) + 1
            continue
        value |= (DIGITS[c] & 31) << shift
        shift += 5
        if DIGITS[c] < 32:
            numbers.append(value)
            marks.append(state)
            value, shift, state = 0, 0, 0
    t, y, sign = numbers[0], numbers[1], 1 if direction == "nb" else -1
    points = [(t, y)]
    for dt, dy in zip(numbers[2::2], numbers[3::2]):
        t, y = t + dt, y + sign * dy
        points.append((t, y))
    return [(*p, s) for p, s in zip(points, [*marks[2::2], 0])]


def vehicles(direction: str) -> dict[str, dict]:
    out = {}
    for kind, rows in DATA["directions"][direction]["vehicles"].items():
        for row in rows:
            vid, together, wave, *trip = row.split(" ")
            assert vid not in out
            out[vid] = {
                "kind": kind,
                "lines": {p: decode(s, direction) for p, s in (("together", together), ("wave", wave)) if s != "*"},
                "trip_s": dict(zip(PLANS, map(int, trip[:2]))),
                "standing_s": dict(zip(PLANS, map(int, trip[2:]))),
            }
    return out


VEHICLES = {d: vehicles(d) for d in SPINES}


def place(line: list[tuple[int, int, int]], t: float) -> float | None:
    """Where the drawn line is at second t."""
    for (t0, y0, _), (t1, y1, _) in zip(line, line[1:]):
        if t0 <= t <= t1:
            return y0 + (y1 - y0) * (t - t0) / max(t1 - t0, 1)
    return None


def standing_at(line: list[tuple[int, int, int]], t: int) -> bool:
    return any(t0 <= t < t1 and state == 1 for (t0, _, state), (t1, _, _) in zip(line, line[1:]))


@pytest.fixture(scope="module")
def sumo(tmp_path_factory) -> dict:
    """What SUMO writes when both plans run again up to 07:15."""
    raw = tmp_path_factory.mktemp("trajectories")
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(simulate, PLANS, [raw] * 2, [MEASURE_START_S + SIMULATED_S] * 2))
    out = {"raw": raw}
    for plan, exp_id in PLANS.items():
        run = raw / f"{exp_id}_seed42"
        with (run / "positions.csv").open(encoding="utf-8") as f:
            seen = [r for r in csv.DictReader(f, delimiter=";") if r["vehicle_lane"]]
        out[plan] = {
            "trips": {t.get("id"): t for t in ET.parse(run / "tripinfo.xml").getroot().iter("tripinfo")},
            "stations": [dict(s.attrib) for s in ET.parse(run / "stations.xml").getroot().iter("stopinfo")],
            "positions": seen,
            "program": run / "tls.add.xml",
        }
    return out


def links_at(signal: dict, direction: str) -> tuple[str, list[int]]:
    """The signal links of the movement that a red bar stands for, from the road network."""
    named = re.fullmatch(r"S(\d\d)", signal["id"])
    tls_id = TOPO["corridor_tls"][int(named[1]) - 1]["tls_id"] if named else signal["id"]
    route = TOPO[SPINES[direction][signal["for"] == "bus"]]
    following = route[route.index(signal["edge"]) + 1]
    return tls_id, [
        int(c["linkIndex"]) for c in LINKS
        if (c["tl"], c["from"], c["to"]) == (tls_id, signal["edge"], following)
    ]


def is_red(signal: dict, plan: str, step: float) -> bool:
    """Is the bar red in this step? SUMO moves in steps of 1 s and applies a change at the start of the step it falls in."""
    start, end = signal["red_s"][plan]
    return (step + 0.99 - start) % signal["cycle_s"] < end - start


# --- The whole hour, from the committed file -------------------------------------------------------

@pytest.mark.parametrize("plan", PLANS)
def test_exported_trips_are_the_published_run(plan):
    with (ROOT / "results" / "runs.csv").open(encoding="utf-8") as f:
        published = next(r for r in csv.DictReader(f) if (r["exp_id"], r["seed"]) == (PLANS[plan], "42"))

    def times(direction: str, *kinds: str) -> list[int]:
        return [v["trip_s"][plan] for v in VEHICLES[direction].values() if v["trip_s"] and v["kind"] in kinds]

    for direction in SPINES:
        cars = times(direction, "car", "turn")
        assert round(statistics.mean(cars), 2) == float(published[f"car_{direction}_mean_time_s"])
    everywhere = [times(d, "car", "turn") for d in SPINES], [times(d, "trunk") for d in SPINES], [times(d, "bus") for d in SPINES]
    cars, trunk, bus = (a + b for a, b in everywhere)
    assert len(cars) == int(published["completed_main_cars"])
    assert len(trunk) == int(published["completed_trolleys"])
    assert len(bus) == int(published["completed_mixed_buses"])
    assert round(statistics.mean(trunk), 2) == float(published["trolley_mean_time_s"])


@pytest.mark.parametrize("direction", SPINES)
def test_counts_are_a_recount_of_the_trips(direction):
    shown = DATA["directions"][direction]["trips"]
    for group, kinds in (("car", ("car", "turn")), ("bus", ("trunk", "bus"))):
        trips = [v for v in VEHICLES[direction].values() if v["trip_s"] and v["kind"] in kinds]
        change = [v["trip_s"]["wave"] - v["trip_s"]["together"] for v in trips]
        assert shown[group]["count"] == len(trips)
        assert shown[group]["sooner"] == len([c for c in change if c < 0])
        assert shown[group]["later"] == len([c for c in change if c > 0])
        assert shown[group]["same"] == len([c for c in change if c == 0])
        for plan in PLANS:
            assert shown[group]["median_trip_s"][plan] == statistics.median(v["trip_s"][plan] for v in trips)
            assert shown[group]["median_standing_s"][plan] == statistics.median(v["standing_s"][plan] for v in trips)


@pytest.mark.parametrize("direction", SPINES)
def test_followed_car_has_the_most_ordinary_change(direction):
    """A car that drives the whole avenue, enters from 07:20 to 07:30 and changes as the median car does."""
    cars = {i: v for i, v in VEHICLES[direction].items() if v["trip_s"] and v["kind"] in ("car", "turn")}
    change = {i: v["trip_s"]["wave"] - v["trip_s"]["together"] for i, v in cars.items()}
    middle = statistics.median(change.values())
    choice = [i for i, v in cars.items() if v["kind"] == "car" and 1200 <= v["lines"]["together"][0][0] < 1800]
    followed = DATA["directions"][direction]["follow"]
    assert followed in choice
    assert abs(change[followed] - middle) == min(abs(change[i] - middle) for i in choice)


def test_comparison_with_the_other_runs():
    with (ROOT / "results" / "runs.csv").open(encoding="utf-8") as f:
        rows = {(r["exp_id"], int(r["seed"])): r for r in csv.DictReader(f)}
    seeds = sorted(s for e, s in rows if e == "EXP-02")
    assert DATA["seed"] == 42 and DATA["all_runs"]["seeds"] == seeds and len(seeds) == 20
    for direction in SPINES:
        for group, field in (("car", f"car_{direction}_mean_delay_s"), ("bus", f"trolley_{direction}_mean_delay_s")):
            change = [float(rows["EXP-02", s][field]) - float(rows["EXP-00", s][field]) for s in seeds]
            assert DATA["all_runs"]["change_s"][direction][group] == pytest.approx(change, abs=0.051)


def test_a_line_lasts_as_long_as_its_trip():
    """For everything that uses the whole avenue and nothing else. SUMO writes a position at the end
    of each step of 1 s, so a trip of n seconds has n positions, n - 1 seconds apart."""
    whole = [v for d in SPINES for v in VEHICLES[d].values() if v["trip_s"] and v["kind"] in ("car", "bus")]
    assert len(whole) > 900
    for v in whole:
        for plan, line in v["lines"].items():
            assert v["trip_s"][plan] == line[-1][0] - line[0][0] + 1


@pytest.mark.parametrize("plan", PLANS)
@pytest.mark.parametrize("direction", SPINES)
def test_strip_counts_the_vehicles_drawn_as_standing(direction, plan):
    """From 07:00 until the last trip of the hour is over. Buses toward São Bernardo go on for a while below the drawing."""
    strip, step = DATA["directions"][direction]["standing"][plan], DATA["standing_step_s"]
    lines = [v["lines"][plan] for v in VEHICLES[direction].values() if plan in v["lines"]]
    assert strip == [sum(standing_at(line, k * step) for line in lines) for k in range(len(strip))]
    trips = [(d, line, v["trip_s"][p]) for d in SPINES for v in VEHICLES[d].values() if v["trip_s"] for p, line in v["lines"].items()]
    over = max(line[-1][0] if d == "nb" else line[0][0] + trip_s - 1 for d, line, trip_s in trips)
    assert over <= (len(strip) - 1) * step < over + step

def test_no_drawn_line_passes_through_a_red_bar():
    def passes(shift_s: float) -> tuple[int, int]:
        on_red = in_all = 0
        for direction, sign in (("nb", 1), ("sb", -1)):
            for v in VEHICLES[direction].values():
                user = "bus" if v["kind"] == "trunk" else "car"
                for signal in DATA["directions"][direction]["signals"]:
                    if signal["for"] != user:
                        continue
                    for plan, line in v["lines"].items():
                        start, end = signal["red_s"][plan]
                        side = [sign * (y - signal["at_m"]) for _, y, _ in line]
                        in_all += min(side) < -4 and max(side) > 4
                        red = start + shift_s - signal["cycle_s"]
                        while red < line[-1][0]:
                            # From the last step before the red to its last step. Lines are within
                            # 3 m of SUMO's positions, and two roundings add up to 1 m.
                            before = place(line, floor(red + 1e-6) - 1)
                            after = place(line, floor(red + end - start + 1e-6) - 1)
                            if before is not None and after is not None:
                                on_red += sign * (before - signal["at_m"]) < -4 and sign * (after - signal["at_m"]) > 4
                            red += signal["cycle_s"]
        return on_red, in_all

    on_red, in_all = passes(0)
    assert in_all > 10_000
    assert on_red == 0
    # The same count notices bars that are 20 s off.
    assert passes(20)[0] > 1_000


# --- The first 15 minutes, against SUMO's own files ------------------------------------------------

@pytest.mark.parametrize("plan", PLANS)
def test_trip_times_equal_the_trip_summary(sumo, plan):
    checked = Counter()
    for direction in SPINES:
        for vid, t in sumo[plan]["trips"].items():
            if re.match(rf"(car|trolley|bus)_{direction}_", vid) and float(t.get("arrival")) > 0:
                v = VEHICLES[direction][vid]
                assert v["trip_s"][plan] == float(t.get("duration")), vid
                assert v["standing_s"][plan] == float(t.get("waitingTime")), vid
                checked[direction, vid.split("_")[0]] += 1
    assert all(checked[d, "car"] >= 30 and checked[d, "trolley"] >= 2 for d in SPINES), checked


@pytest.mark.parametrize("plan", PLANS)
def test_red_bars_equal_the_signal_states(sumo, tmp_path, plan):
    """Every light on the four paths has its bar, and every bar is red when its light is."""
    met = {
        (d, user, c["tl"]) for d, names in SPINES.items() for user, name in zip(("car", "bus"), names)
        for c in LINKS if (c["from"], c["to"]) in zip(TOPO[name], TOPO[name][1:])
    }
    bars = [(d, s) for d in SPINES for s in DATA["directions"][d]["signals"]]
    assert {(d, s["for"], links_at(s, d)[0]) for d, s in bars} == met
    active = {tls_id for _, _, tls_id in met}
    assert active >= {t["tls_id"] for t in TOPO["corridor_tls"] if t["is_active_signal"]}

    recorder = tmp_path / "record.add.xml"
    recorder.write_text("<additional>" + "".join(
        f'<timedEvent type="SaveTLSStates" source="{i}" dest="{tmp_path}/states.xml"/>' for i in active
    ) + "</additional>", encoding="utf-8")
    until = MEASURE_START_S + 2 * int(max(s["cycle_s"] for _, s in bars))
    subprocess.run([
        "sumo", "--net-file", str(NET_FILE), "--additional-files", f"{sumo[plan]['program']},{recorder}",
        "--begin", "0", "--end", str(until), "--no-step-log", "true", "--no-warnings", "true",
    ], check=True)
    states = defaultdict(dict)
    for s in ET.parse(tmp_path / "states.xml").getroot().iter("tlsState"):
        states[s.get("id")][int(float(s.get("time"))) - MEASURE_START_S] = s.get("state")

    for direction, signal in bars:
        tls_id, links = links_at(signal, direction)
        assert links
        for second in range(0, until - MEASURE_START_S):
            recorded = all(states[tls_id][second][k] in "rR" for k in links)
            assert recorded == is_red(signal, plan, second), (direction, signal["id"], signal["for"], second)


@pytest.mark.parametrize("plan", PLANS)
def test_no_vehicle_leaves_a_stop_line_on_red(sumo, plan):
    path = defaultdict(list)
    for r in sumo[plan]["positions"]:
        edge = r["vehicle_lane"].rsplit("_", 1)[0]
        if not edge.startswith(":") and (not path[r["vehicle_id"]] or path[r["vehicle_id"]][-1][0] != edge):
            path[r["vehicle_id"]].append([edge, 0.0])
        if not edge.startswith(":"):
            path[r["vehicle_id"]][-1][1] = float(r["timestep_time"]) - MEASURE_START_S
    crossings = 0
    for direction in SPINES:
        for signal in DATA["directions"][direction]["signals"]:
            route = TOPO[SPINES[direction][signal["for"] == "bus"]]
            following = route[route.index(signal["edge"]) + 1]
            for vid, steps in path.items():
                for (edge, last_seen), (after, _) in zip(steps, steps[1:]):
                    if edge == signal["edge"] and after == following and last_seen >= 0:
                        crossings += 1
                        # It went over the line in the step after the one that last saw it before
                        assert not is_red(signal, plan, last_seen + 1), (vid, signal["id"], last_seen)
    assert crossings > 1_000


@pytest.mark.parametrize("plan", PLANS)
def test_standing_vehicles_are_the_ones_in_sumo(sumo, plan):
    """The strip under the diagrams, against speeds and positions."""
    at_station = defaultdict(list)
    for s in sumo[plan]["stations"]:
        at_station[s["id"]].append((float(s["started"]), float(s["ended"])))
    road = {e: d for d, names in SPINES.items() for n in names for e in TOPO[n]}
    last, still = {}, {d: Counter() for d in SPINES}
    for r in sumo[plan]["positions"]:
        vid, edge, t = r["vehicle_id"], r["vehicle_lane"].rsplit("_", 1)[0], float(r["timestep_time"])
        if not edge.startswith(":"):
            last[vid] = road.get(edge)      # inside a junction it still belongs to the road it came from
        second = t - MEASURE_START_S
        if second < 0 or second % 10 or float(r["vehicle_speed"]) >= 0.1 or not last.get(vid):
            continue
        if not any(a <= t < b for a, b in at_station.get(vid, ())):
            still[last[vid]][int(second)] += 1
    for direction in SPINES:
        moments = range(0, FINAL_S, 10)
        recount = [still[direction][t] for t in moments]
        assert max(recount) >= 10
        assert DATA["directions"][direction]["standing"][plan][: len(recount)] == recount


def test_committed_file_is_what_the_script_writes(sumo):
    """Signals, strip and every vehicle that has left the avenue by 07:15, exactly as committed."""
    hint = "Run scripts/export_trajectories.py again: the network, the plans, the trips or the script changed"
    again = json.loads(json.dumps(build_directions(sumo["raw"])))
    for direction, new in again.items():
        old = DATA["directions"][direction]
        assert new["signals"] == old["signals"], hint
        for plan in PLANS:
            steps = FINAL_S // 10
            assert new["standing"][plan][:steps] == old["standing"][plan][:steps], hint
        gone = {
            vid for plan in PLANS for vid, t in sumo[plan]["trips"].items() if float(t.get("arrival")) < 0
        }
        rows = {k: {r for r in new["vehicles"][k] if r.split(" ")[0] not in gone} for k in new["vehicles"]}
        assert sum(map(len, rows.values())) > 100
        for kind, lines in rows.items():
            assert lines <= set(old["vehicles"][kind]), hint
