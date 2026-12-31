#!/usr/bin/env python3
"""
Which v0.6 results depend on how the two-way busway was imported?

Three choices made by hand shape the v0.6 signal plans. This script undoes them, repeats EXP-00, EXP-01,
EXP-02, EXP-04 and EXP-06 on seeds 42..51 and writes one row per run to results/import_sensitivity.csv.

  no_s05_exception  the two busway lanes may not share a green at S05, as SUMO's own conflict list says
  s05_turns_only    net/import/busway.con.xml removes only its 7 turns at S05; the other 23 stay
  neither           both of the above
  busway_not_main   southbound busway links do not count as main road when the green is shared out
  buses_with_cars   published network and signals, but southbound trunk buses drive in the car lanes

With no turn removed, the S05 plan does not fit in the 150 s cycle, so that case cannot run.
The published case is read from results/runs.csv. This script never writes that file.

Usage:
  uv run python scripts/import_sensitivity.py            # simulate, then print the tables
  uv run python scripts/import_sensitivity.py --summary  # print the tables from the CSV
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import build_network

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import run_experiments as rx  # noqa: E402

VARIANTS = ("no_s05_exception", "s05_turns_only", "neither", "busway_not_main", "buses_with_cars")
EXPS = ("EXP-00", "EXP-01", "EXP-02", "EXP-04", "EXP-06")
PAIRS = (
    ("EXP-01", "EXP-00"), ("EXP-02", "EXP-00"), ("EXP-06", "EXP-00"),
    ("EXP-01", "EXP-02"), ("EXP-06", "EXP-01"), ("EXP-04", "EXP-02"),
)
SEEDS = range(42, 52)
T_95 = 2.262  # Student-t for the 10 seeds
WORKERS = 4
RUNS_CSV = rx.RESULTS_DIR / "import_sensitivity.csv"
METRICS = (
    "veh_hours_total", "person_hours_low_occ", "person_hours_lost", "person_hours_high_occ",
    "trolley_nb_speed_kmh", "trolley_sb_speed_kmh", "cross_max_queue_veh", "ped_mean_wait_s",
)
SAFETY = ("unfinished_measured", "uninserted_vehicles", "teleports", "collisions")
# Paraíso, Gilda, Estela and Pilar on the southbound car lanes, where v0.5 had them
CAR_LANE_STOPS = (("730913829#3_0", 62.0), ("936927917#0_0", 40.5), ("115676223#11_0", 38.6), ("942588285#1_0", 34.0))


def build_variant(name: str) -> tuple[str, Path, dict]:
    net_file = rx.NET_FILE
    topo = json.loads(rx.TOPO_FILE.read_text(encoding="utf-8"))
    if name in ("s05_turns_only", "neither"):
        work = rx.RAW_RUNS_DIR / f"import_{name}"
        work.mkdir(parents=True, exist_ok=True)
        for src in build_network.IMPORT_DIR.glob("busway.*.xml"):
            text = src.read_text(encoding="utf-8")
            if src.name == "busway.con.xml":
                s05 = re.search(r"<!-- S05 -->.*?(?=<!-- S06 -->)", text, re.S).group()
                text = f"<connections>{s05}</connections>"
            (work / src.name).write_text(text, encoding="utf-8")
        published = build_network.IMPORT_DIR, build_network.NET_FILE, build_network.TOPO_FILE
        net_file = work / "net.xml"
        build_network.IMPORT_DIR, build_network.NET_FILE, build_network.TOPO_FILE = work, net_file, work / "topology.json"
        build_network.build_net(force=True)
        topo = build_network.extract_topology()
        build_network.IMPORT_DIR, build_network.NET_FILE, build_network.TOPO_FILE = published
    if name in ("no_s05_exception", "neither"):
        s05 = topo["corridor_tls"][4]
        s05["foe_pairs"].append(s05["abd_nb_links"] + s05["abd_sb_links"])
    if name == "busway_not_main":
        for tls in topo["corridor_tls"]:
            tls["abd_sb_links"] = []
    if name == "buses_with_cars":
        topo["abd_sb_spine_edges"] = topo["sb_spine_edges"]
        topo["gtfs_stops_snapped"]["abd_sb"] = [{"lane_id": lane, "end_pos_m": pos} for lane, pos in CAR_LANE_STOPS]
    return name, net_file, topo


def _job(args: tuple) -> dict:
    (variant, net_file, topo), exp_id, seed = args
    rx.NET_FILE, rx.RAW_RUNS_DIR = net_file, rx.RESULTS_DIR / "raw_runs" / f"import_{variant}"
    gtfs = json.loads(rx.GTFS_FILE.read_text(encoding="utf-8"))
    spec = next(e for e in rx.EXPERIMENTS if e.exp_id == exp_id)
    m = rx.run_single(spec, seed, topo, gtfs)
    return {"variant": variant, "exp_id": exp_id, "seed": seed, **{k: m[k] for k in METRICS + SAFETY}}


def simulate() -> None:
    built = [build_variant(v) for v in VARIANTS]
    jobs = [(b, e, s) for b in built for e in EXPS for s in SEEDS]
    rows = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for row in pool.map(_job, jobs):
            rows.append(row)
            print(f"{len(rows)}/{len(jobs)} " + " ".join(f"{k}={v}" for k, v in row.items()), flush=True)
    with RUNS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize() -> None:
    runs: dict[tuple[str, str, int], dict] = {}
    for r in csv.DictReader((rx.RESULTS_DIR / "runs.csv").open(encoding="utf-8")):
        runs["published", r["exp_id"], int(r["seed"])] = r
    for r in csv.DictReader(RUNS_CSV.open(encoding="utf-8")):
        runs[r["variant"], r["exp_id"], int(r["seed"])] = r

    def mean(variant: str, exp: str, metric: str) -> str:
        return f"`{statistics.mean(float(runs[variant, exp, s][metric]) for s in SEEDS):.1f}`"

    def diff(variant: str, exp: str, ref: str, metric: str) -> str:
        d = [float(runs[variant, exp, s][metric]) - float(runs[variant, ref, s][metric]) for s in SEEDS]
        return f"`{statistics.mean(d):+.1f} ± {T_95 * statistics.stdev(d) / len(d) ** 0.5:.1f}`"

    for metric, title in (("veh_hours_total", "Vehicle-hours lost"), ("person_hours_lost", "Person-hours lost (mid)")):
        print(f"\n{title}, seeds {SEEDS[0]}..{SEEDS[-1]}: mean of EXP-00, then paired differences ± 95% CI\n")
        print("| Variant | `EXP-00` | " + " | ".join(f"`{a[-2:]}` vs `{b[-2:]}`" for a, b in PAIRS) + " |")
        print("|---|---:|" + "---:|" * len(PAIRS))
        for v in ("published", *VARIANTS):
            print(f"| `{v}` | {mean(v, 'EXP-00', metric)} | " + " | ".join(diff(v, a, b, metric) for a, b in PAIRS) + " |")
    print()
    for v in VARIANTS:
        rows = [r for k, r in runs.items() if k[0] == v]
        print(f"{v}: {len(rows)} runs; with " + ", ".join(f"{k}: {sum(int(r[k]) > 0 for r in rows)}" for k in SAFETY))


if __name__ == "__main__":
    if "--summary" not in sys.argv[1:]:
        simulate()
    summarize()
