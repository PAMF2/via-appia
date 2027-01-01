#!/usr/bin/env python3
"""Independent check of pull request #20 (bus occupancy threshold, Santo André).

It imports the pull request's own `scripts/bus_priority_threshold.py` and changes
nothing in it. The rule for the new runs is in `rule.md`, written before them.

  python review/check.py rerun     # part 1: rerun a subset of the committed rows
  python review/check.py compare   # part 1: compare them with the committed CSV
  python review/check.py test      # part 2: new seeds, split car volumes
  python review/check.py analyze   # part 2: tables and the verdict of the rule

Each simulation gets a free TCP port (the pull request uses fixed ports) and runs
at below-normal priority, two at a time. Finished rows are kept, so a stopped
sweep resumes.
"""
from __future__ import annotations

import csv
import ctypes
import dataclasses
import json
import math
import os
import socket
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("VA_SIM_ROOT", HERE.parent)).resolve()
sys.path.insert(0, str(ROOT))

WORKERS = 2
CAR_OCC = 1.3
T_CRIT_95_DF19 = 2.093024054408263

# ---- Part 1: subset of the committed sweep ---------------------------------
RERUN_SEEDS_BASE = [42, 47, 49, 54, 61]         # first, the two seeds with a teleport, middle, last
RERUN_BASE = ["1.0x_EXP02", "1.0x_EXP04", "1.25x_EXP02", "1.25x_EXP04"]
RERUN_SEEDS_PTSP = [42, 49]                     # first seed and the seed with a teleport

# ---- Part 2: new seeds and split car volumes --------------------------------
NEW_SEEDS = list(range(62, 82))
# (avenue car scale, side-street car scale)
VARIANTS = {
    "both_1.0": (1.0, 1.0),       # the pull request's 1.0x, new seeds
    "both_1.25": (1.25, 1.25),    # the pull request's 1.25x, new seeds
    "avenue_1.25": (1.25, 1.0),   # only the avenue grows
    "side_1.25": (1.0, 1.25),     # only the side streets grow
}
RULES = {"EXP02": "1.0x_EXP02", "EXP04": "1.0x_EXP04"}

RERUN_CSV = HERE / "rerun_rows.csv"
RERUN_TRIGGERS = HERE / "rerun_trigger_counts.json"
TEST_CSV = HERE / "test_rows.csv"


def _low_priority() -> None:
    if os.name == "nt":
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    else:
        os.nice(10)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _work(task: tuple) -> tuple[dict, int]:
    """Run one simulation. task = (row_id, base_scenario_id, seed, avenue_scale, side_scale)."""
    row_id, base_id, seed, av, side = task
    _low_priority()
    import src.demand as demand
    import scripts.bus_priority_threshold as study

    if (av, side) != (None, None):
        # The generator multiplies these constants by demand_scale (kept at 1.0 here).
        demand.BASE_NB_CARS = int(round(640 * av))
        demand.BASE_SB_CARS = int(round(540 * av))
        demand.BASE_CROSS_CARS = int(round(760 * side))
    sc = study.SCENARIO_BY_ID[base_id]
    t0 = time.time()
    row, trigs = study.run_priority_simulation(sc, seed, _free_port(), record_triggers=sc.rule == "always")
    out = {k: row[k] for k in study.CSV_FIELDS}
    out["row_id"] = row_id
    out["wall_s"] = round(time.time() - t0, 1)
    return out, len(trigs)


def _load(path: Path) -> dict[tuple[str, int], dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return {(r["row_id"], int(r["seed"])): r for r in csv.DictReader(f)}


def _save(path: Path, rows: dict) -> None:
    import scripts.bus_priority_threshold as study
    fields = ["row_id"] + study.CSV_FIELDS + ["wall_s"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for key in sorted(rows):
            w.writerow({k: rows[key][k] for k in fields})


def _sweep(tasks: list[tuple], path: Path, trig_path: Path | None = None) -> None:
    rows = _load(path)
    trig = json.loads(trig_path.read_text()) if trig_path and trig_path.exists() else {}
    todo = [t for t in tasks if (t[0], t[2]) not in rows]
    print(f"{len(tasks)} runs wanted, {len(rows)} kept, {len(todo)} to run", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(_work, t) for t in todo]
        for n, fut in enumerate(as_completed(futs), 1):
            row, ntrig = fut.result()
            rows[(row["row_id"], int(row["seed"]))] = row
            if trig_path is not None and ntrig:
                trig[f"{row['row_id']}|{row['seed']}"] = ntrig
            if n % 4 == 0 or n == len(todo):
                _save(path, rows)
                if trig_path is not None:
                    trig_path.write_text(json.dumps(trig, indent=0, sort_keys=True) + "\n")
                print(f"  {n}/{len(todo)} done, {time.time() - t0:.0f} s", flush=True)


def rerun() -> None:
    import scripts.bus_priority_threshold as study
    tasks = [(sid, sid, seed, None, None) for sid in RERUN_BASE for seed in RERUN_SEEDS_BASE]
    ptsp = [s.scenario_id for s in study.SCENARIOS if s.rule == "person_weighted"]
    tasks += [(sid, sid, seed, None, None) for sid in ptsp for seed in RERUN_SEEDS_PTSP]
    _sweep(tasks, RERUN_CSV, RERUN_TRIGGERS)


def compare() -> None:
    import scripts.bus_priority_threshold as study
    with study.RUNS_CSV.open(encoding="utf-8") as f:
        committed = {(r["scenario_id"], int(r["seed"])): r for r in csv.DictReader(f)}
    mine = _load(RERUN_CSV)
    bad = []
    for key in sorted(mine):
        diff = [k for k in study.CSV_FIELDS if str(mine[key][k]) != str(committed[key][k])]
        if diff:
            bad.append((key, diff))
    print(f"rows rerun: {len(mine)} of {len(committed)} committed")
    print(f"rows equal in all {len(study.CSV_FIELDS)} columns: {len(mine) - len(bad)}")
    for key, diff in bad:
        print(f"  DIFF {key}: " + "; ".join(f"{k}: mine {mine[key][k]} / committed {committed[key][k]}" for k in diff[:6])
              + (f" (+{len(diff) - 6} more columns)" if len(diff) > 6 else ""))
    # triggers: committed file holds one record per measured-hour EXP-04 trigger
    if RERUN_TRIGGERS.exists():
        trig = json.loads(RERUN_TRIGGERS.read_text())
        ref: dict[str, int] = {}
        for t in json.loads(study.TRIGGERS_JSON.read_text(encoding="utf-8")):
            k = f"{t['scenario_id']}|{t['seed']}"
            ref[k] = ref.get(k, 0) + 1
        same = sum(1 for k in trig if trig[k] == ref.get(k))
        print(f"trigger counts equal in {same} of the {len(trig)} EXP-04 runs I reran; "
              f"triggers in those runs: mine {sum(trig.values())}, committed {sum(ref[k] for k in trig if k in ref)}")
    print(f"wall time per run: median {statistics.median(float(r['wall_s']) for r in mine.values()):.0f} s")


def test() -> None:
    tasks = [
        (f"{variant}|{rule}", base_id, seed, av, side)
        for variant, (av, side) in VARIANTS.items()
        for rule, base_id in RULES.items()
        for seed in NEW_SEEDS
    ]
    _sweep(tasks, TEST_CSV)


def _ci(vals: list[float]) -> float:
    assert len(vals) == 20
    return T_CRIT_95_DF19 * statistics.stdev(vals) / math.sqrt(len(vals))


def _paired(rows: dict, variant: str, seeds: list[int], col) -> list[float]:
    return [col(rows[(f"{variant}|EXP04", s)]) - col(rows[(f"{variant}|EXP02", s)]) for s in seeds]


def _bus_min(r: dict) -> float:
    return (float(r["loss_sec_abd_nb"]) + float(r["loss_sec_abd_sb"]) + float(r["loss_sec_mixed_bus"])) / 60.0


def _conflict_pmin(r: dict) -> float:
    return (float(r["loss_sec_cross"]) * CAR_OCC + float(r["loss_sec_ped"])) / 60.0


def _lowest_significant_load(saved: list[float], conflict: list[float]) -> int | None:
    """Lowest whole load L (1..200) where the 95% range of conflict - L * saved is below zero,
    and stays below zero for every larger L up to 200."""
    ok_from = None
    for load in range(1, 201):
        net = [c - load * s for c, s in zip(conflict, saved)]
        if statistics.mean(net) + _ci(net) < 0:
            ok_from = load if ok_from is None else ok_from
        else:
            ok_from = None
    return ok_from


def _line(rows: dict, variant: str, seeds: list[int]) -> dict:
    saved = [-v for v in _paired(rows, variant, seeds, _bus_min)]
    conflict = _paired(rows, variant, seeds, _conflict_pmin)
    ms, mc = statistics.mean(saved), statistics.mean(conflict)
    bad = sum(int(rows[(f"{variant}|{rule}", s)][k]) for rule in RULES for s in seeds
              for k in ("teleports", "collisions", "unfinished_measured", "uninserted_vehicles"))
    return {
        "variant": variant, "seeds": f"{seeds[0]}-{seeds[-1]}",
        "bus_min_saved": ms, "bus_min_saved_ci": _ci(saved),
        "conflict_pmin": mc, "conflict_pmin_ci": _ci(conflict),
        "break_even": (mc / ms) if ms > 0 else None,
        "saved_excludes_zero": ms - _ci(saved) > 0,
        "lowest_significant_load": _lowest_significant_load(saved, conflict),
        "teleports_collisions_unfinished": bad,
    }


def analyze() -> None:
    import scripts.bus_priority_threshold as study
    new = _load(TEST_CSV)
    with study.RUNS_CSV.open(encoding="utf-8") as f:
        old = {}
        for r in csv.DictReader(f):
            sid = r["scenario_id"]
            if sid in ("1.0x_EXP02", "1.0x_EXP04", "1.25x_EXP02", "1.25x_EXP04"):
                scale, rule = sid.split("x_")
                old[(f"both_{scale}|{rule}", int(r["seed"]))] = r
    lines = [_line(old, "both_1.0", list(range(42, 62))), _line(old, "both_1.25", list(range(42, 62)))]
    lines += [_line(new, v, NEW_SEEDS) for v in VARIANTS]

    def fmt(x, d=2):
        return "none" if x is None else f"{x:.{d}f}"

    print("| Cars | Seeds | Bus-minutes saved | Cost to side streets and people on foot, person-min | Break-even, passengers per bus | Lowest load with a clear gain |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for ln in lines:
        print(f"| {ln['variant']} | {ln['seeds']} | {ln['bus_min_saved']:+.2f} ± {ln['bus_min_saved_ci']:.2f} | "
              f"{ln['conflict_pmin']:+.1f} ± {ln['conflict_pmin_ci']:.1f} | {fmt(ln['break_even'], 1)} | "
              f"{ln['lowest_significant_load'] if ln['lowest_significant_load'] else 'none to 200'} |")
    by = {(ln["variant"], ln["seeds"]): ln for ln in lines}
    n = by[("both_1.0", "62-81")]; h = by[("both_1.25", "62-81")]
    a = by[("avenue_1.25", "62-81")]; s = by[("side_1.25", "62-81")]
    r1 = not n["saved_excludes_zero"]
    r2 = h["saved_excludes_zero"] and h["lowest_significant_load"] is not None and h["lowest_significant_load"] <= 24
    r3a = a["saved_excludes_zero"]
    r3s = s["saved_excludes_zero"]
    print()
    print(f"R1 normal rush, saving not separable from zero: {'HOLDS' if r1 else 'FAILS'}")
    print(f"R2 heavy rush, saving above zero and clear gain at 24 passengers or fewer: {'HOLDS' if r2 else 'FAILS'}")
    print(f"R3 saving above zero with only the avenue at 1.25: {r3a}; with only the side streets at 1.25: {r3s}")
    print("   reading: " + {
        (True, False): "the heavy-rush saving comes from the avenue cars",
        (False, True): "the heavy-rush saving comes from the side-street cars",
        (True, True): "either volume alone is enough",
        (False, False): "neither volume alone is enough; the heavy-rush result needs both to grow together",
    }[(r3a, r3s)])
    print("runs with a teleport, collision or unfinished trip, per line: "
          + ", ".join(f"{ln['variant']} {ln['seeds']}: {ln['teleports_collisions_unfinished']}" for ln in lines))
    (HERE / "test_summary.json").write_text(json.dumps(lines, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"rerun": rerun, "compare": compare, "test": test, "analyze": analyze}[sys.argv[1]]()
