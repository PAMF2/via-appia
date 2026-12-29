#!/usr/bin/env python3
"""
Demand sweep for the Paulo Piedade Campos x Nilo Antonio Gazire roundabout, Belo Horizonte.

Only the road layout is observed (OpenStreetMap). No count or signal plan was found, so every volume,
turning share and signal timing below is an UNCALIBRATED ASSUMPTION. The sweep asks at which demand
the roundabout jams and whether the avenue's signal queue reaches it. It cannot say what happens there.

  uv run python -m src.run            # all runs, writes results/
  uv run python -m src.run --smoke    # one short check, writes nothing
"""
from __future__ import annotations

import csv
import json
import math
import os
import random
import statistics
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import traci

ROOT = Path(__file__).resolve().parent.parent
NET = ROOT / "net" / "intersection.net.xml"
RESULTS = ROOT / "results"

SEEDS = list(range(42, 52))
LEVELS = [400, 600, 800, 1000, 1200, 1400]  # vehicles entering the roundabout in the measured hour
WARMUP_S, HOUR_S, END_S = 600, 3600, 14400
AVENUE_VPH = 1000  # per direction
PEAK_SHARE = 0.5   # share of the hour's trips inside its middle 20 minutes

# Entry shares by arm, then destination shares by entry arm. N/S = Paulo Piedade Campos, W/E = Nilo Gazire.
PATTERNS = {
    "toward_avenue": {
        "entry": {"N": 0.30, "W": 0.20, "S": 0.40, "E": 0.10},
        "dest": {"N": {"E": .65, "S": .25, "W": .10}, "W": {"E": .65, "S": .20, "N": .15},
                 "S": {"E": .65, "N": .20, "W": .15}, "E": {"S": .50, "N": .30, "W": .20}},
    },
    "from_avenue": {
        "entry": {"N": 0.15, "W": 0.10, "S": 0.25, "E": 0.50},
        "dest": {"N": {"E": .50, "S": .35, "W": .15}, "W": {"E": .50, "S": .30, "N": .20},
                 "S": {"E": .50, "N": .30, "W": .20}, "E": {"S": .50, "N": .30, "W": .20}},
    },
}
SOURCES = {
    "N": [("-701578451", 1.0)], "W": [("221985787", 1.0)],
    # Rua Jose Claudio Resende also feeds the south arm. Its share is unknown, so S is one source.
    "S": [("-701319859", 1.0)], "E": [("1210657898", 1.0)],
}
SINKS = {
    "N": [("221985792", 1.0)], "W": [("-221985787", 1.0)], "S": [("701319859", 1.0)],
    # Avenue southbound (turn lane that bypasses the signal), Ocelo Cirino, avenue northbound.
    "E": [("964670319", 0.4), ("221668605", 0.3), ("1204966641", 0.3)],
}
AVENUE = {"av_sb": ("1210657898", "964670319"), "av_nb": ("701077046", "1204966641")}
EXIT_TO_AVENUE = "221985791"
ENTRY_EDGES = {"N": ["-701578451"], "W": ["221985787"], "S": ["-221985786", "-701319859"],
               "E": ["-221985791", "540818562"]}

# Side-street green in a 100 s cycle, and whether arrivals keep their 20-minute peak.
SCENARIOS = {
    "reference": {"side_green": 30, "peaked": True},
    "side_green_plus_10s": {"side_green": 40, "peaked": True},
    "flat_arrivals": {"side_green": 30, "peaked": False},
}


def signal_plan(side_green: int) -> dict[str, list[tuple[int, str]]]:
    """One 100 s cycle for both carriageways. Link order is fixed by the network (see tests)."""
    avenue = 86 - side_green
    return {
        "29601623": [(avenue, "rGG"), (4, "ryy"), (2, "rrr"), (side_green, "Grr"), (4, "yrr"), (4, "rrr")],
        # The second carriageway stays green 4 s longer so nobody stops between the two.
        "34060151": [(avenue, "GGrr"), (4, "yyrr"), (2, "rrrr"), (side_green + 4, "rrGG"), (3, "rryy"), (1, "rrrr")],
    }


def pick(u: float, options) -> str:
    total = 0.0
    for value, share in options:
        total += share
        if u < total:
            return value
    return options[-1][0]


def arrival(u: float, peaked: bool) -> float:
    """Map one uniform draw to a time in the hour, so scenarios share the same vehicles."""
    if not peaked:
        return u * HOUR_S
    side = (1 - PEAK_SHARE) / 2
    if u < side:
        return u / side * 1200
    if u < side + PEAK_SHARE:
        return 1200 + (u - side) / PEAK_SHARE * 1200
    return 2400 + (u - side - PEAK_SHARE) / side * 1200


def make_trips(level: int, pattern: str, seed: int, peaked: bool) -> list[tuple[float, str, str, str]]:
    rng = random.Random(f"{seed}-{level}-{pattern}")
    spec = PATTERNS[pattern]
    trips = []
    warmup = round(level * WARMUP_S / HOUR_S * 0.75)
    for i in range(warmup + level):
        u = [rng.random() for _ in range(5)]
        arm = pick(u[0], list(spec["entry"].items()))
        dest = pick(u[1], list(spec["dest"][arm].items()))
        depart = u[4] * WARMUP_S if i < warmup else WARMUP_S + arrival(u[4], peaked)
        prefix = "wu" if i < warmup else "rb"
        trips.append((depart, f"{prefix}_{arm}_{i}", pick(u[2], SOURCES[arm]), pick(u[3], SINKS[dest])))
    for name, (src, dst) in AVENUE.items():
        for i in range(round(AVENUE_VPH * (WARMUP_S + HOUR_S) / HOUR_S)):
            depart = rng.random() * (WARMUP_S + HOUR_S)
            trips.append((depart, f"{'' if depart >= WARMUP_S else 'wu_'}{name}_{i}", src, dst))
    return sorted(trips)


def write_inputs(folder: Path, trips, side_green: int) -> None:
    root = ET.Element("routes")
    ET.SubElement(root, "vType", id="car", length="4.5", minGap="2.2", accel="2.4", decel="4.5", sigma="0.5",
                  lcKeepRight="0", lcSpeedGain="0")
    for depart, vid, src, dst in trips:
        # Avenue through traffic alternates between both lanes. Everyone else starts in the right lane.
        # Free lane changes made SUMO report side collisions inside the slip-road junction.
        lane = str(int(vid.rsplit("_", 1)[1]) % 2) if "av_" in vid else "0"
        ET.SubElement(root, "trip", {"id": vid, "type": "car", "depart": f"{depart:.1f}", "from": src, "to": dst,
                                     "departLane": lane, "departSpeed": "max"})
    ET.ElementTree(root).write(folder / "trips.xml")
    add = ET.Element("additional")
    for tls, phases in signal_plan(side_green).items():
        logic = ET.SubElement(add, "tlLogic", id=tls, type="static", programID="study", offset="0")
        for duration, state in phases:
            ET.SubElement(logic, "phase", duration=str(duration), state=state)
    ET.ElementTree(add).write(folder / "signals.xml")


def run_one(job: tuple[str, str, int, int]) -> dict:
    pattern, scenario, level, seed = job
    cfg = SCENARIOS[scenario]
    trips = make_trips(level, pattern, seed, cfg["peaked"])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write_inputs(folder, trips, cfg["side_green"])
        # Let TraCI choose a free port and retry if another worker takes it.
        traci.start([
            "sumo", "--net-file", str(NET), "--route-files", str(folder / "trips.xml"),
            "--additional-files", str(folder / "signals.xml"), "--seed", str(seed), "--end", str(END_S),
            "--time-to-teleport", "300", "--collision.check-junctions", "true",
            "--tripinfo-output", str(folder / "trips.out.xml"), "--tripinfo-output.write-unfinished", "true",
            "--statistic-output", str(folder / "stats.xml"), "--no-step-log", "true", "--no-warnings", "true",
        ])
        blocked = 0
        queue = dict.fromkeys(ENTRY_EDGES, 0)
        try:
            exit_lane = f"{EXIT_TO_AVENUE}_0"
            step = 0
            while step < END_S and traci.simulation.getMinExpectedNumber() > 0:
                traci.simulationStep()
                step += 1
                if not WARMUP_S <= step < WARMUP_S + HOUR_S:
                    continue
                # Spillback: a stopped car whose rear bumper is within one car space of the roundabout.
                blocked += any(
                    traci.vehicle.getSpeed(v) < 0.5 and traci.vehicle.getLanePosition(v) - 4.5 < 6.7
                    for v in traci.lane.getLastStepVehicleIDs(exit_lane)
                )
                for arm, edges in ENTRY_EDGES.items():
                    queue[arm] = max(queue[arm], sum(map(traci.edge.getLastStepHaltingNumber, edges)))
        finally:
            traci.close()
        delay: dict[str, list[float]] = {"rb": [], "av": []}
        by_arm: dict[str, list[float]] = {a: [] for a in ENTRY_EDGES}
        unfinished = 0
        for t in ET.parse(folder / "trips.out.xml").getroot().iter("tripinfo"):
            group = t.attrib["id"][:2]
            if group == "wu":
                continue
            lost = float(t.attrib["timeLoss"]) + float(t.attrib["departDelay"])
            delay[group].append(lost)
            if group == "rb":
                by_arm[t.attrib["id"].split("_")[1]].append(lost)
            unfinished += float(t.attrib["arrival"]) < 0
        stats = ET.parse(folder / "stats.xml").getroot()
    measured = sum(not vid.startswith("wu") for _, vid, _, _ in trips)
    return {
        "pattern": pattern, "scenario": scenario, "level": level, "seed": seed, "trips": measured,
        "roundabout_delay_s": round(statistics.mean(delay["rb"]), 2),
        "avenue_delay_s": round(statistics.mean(delay["av"]), 2),
        "total_vehicle_hours_lost": round(sum(map(sum, delay.values())) / 3600, 3),
        "spillback_pct_of_hour": round(blocked / HOUR_S * 100, 2),
        **{f"delay_{a}_s": round(statistics.mean(v), 2) for a, v in by_arm.items()},
        **{f"max_queue_{a}": v for a, v in queue.items()},
        "missing_or_unfinished": unfinished + measured - sum(map(len, delay.values())),
        "teleports": int(stats.find("teleports").attrib["total"]),
        "collisions": int(stats.find("safety").attrib["collisions"]),
    }


T95 = {4: 2.776, 9: 2.262}


def ci95(values: list[float]) -> float:
    return round(T95[len(values) - 1] * statistics.stdev(values) / math.sqrt(len(values)), 2)


def summarize(rows: list[dict]) -> list[dict]:
    cells: dict[tuple, dict[int, dict]] = {}
    for r in rows:
        cells.setdefault((r["pattern"], int(r["level"]), r["scenario"]), {})[int(r["seed"])] = r
    out = []
    for (pattern, level, scenario), runs in cells.items():
        ref = cells[pattern, level, "reference"]
        entry = {"pattern": pattern, "level": level, "scenario": scenario, "runs": len(runs)}
        for m in ("roundabout_delay_s", "avenue_delay_s", "total_vehicle_hours_lost", "spillback_pct_of_hour"):
            values = [float(r[m]) for r in runs.values()]
            diffs = [float(r[m]) - float(ref[s][m]) for s, r in runs.items()]
            entry[m] = {"mean": round(statistics.mean(values), 2), "ci95": ci95(values),
                        "vs_reference": round(statistics.mean(diffs), 2), "vs_reference_ci95": ci95(diffs)}
        for m in ("teleports", "collisions", "missing_or_unfinished"):
            entry[m] = sum(int(r[m]) for r in runs.values())
        out.append(entry)
    return out


def main() -> None:
    if "--smoke" in sys.argv[1:]:
        print(json.dumps(run_one(("toward_avenue", "reference", 1200, 42)), indent=2))
        return
    jobs = [(p, s, lv, sd) for p in PATTERNS for lv in LEVELS for s in SCENARIOS for sd in SEEDS]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as pool:
        rows = list(pool.map(run_one, jobs))
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / "runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (RESULTS / "summary.json").write_text(json.dumps(summarize(rows), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
