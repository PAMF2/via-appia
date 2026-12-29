#!/usr/bin/env python3
"""
Does the green-wave result (EXP-02) depend on the offset=0 reference (EXP-00)?

EXP-00 starts Stage 0 at all nine signals at the same instant. That is one arbitrary offset plan,
not a sample of uncoordinated ones. This script draws random offset plans, keeps every split, trip
and seed fixed, and compares EXP-02 with the whole set.

Design fixed before the runs: 40 plans (offsets uniform on 0..149 s, RNG seed 20261229) x traffic
seeds 42..46. The offset plan is the sampling unit: seeds are averaged within a plan first.
EXP-00 and EXP-02 rows are read from results/runs.csv. This script never writes that file.

Usage:
  uv run python scripts/offset_sensitivity.py            # simulate, then summarize
  uv run python scripts/offset_sensitivity.py --summary  # recompute the summary from the CSV
"""
from __future__ import annotations

import csv
import json
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.run_experiments import (  # noqa: E402
    GTFS_FILE, RESULTS_DIR, TOPO_FILE, ExperimentSpec, _ci95, percentile, run_single,
)
from src.signals import CYCLE_S  # noqa: E402

N_PLANS = 40
PLAN_RNG_SEED = 20261229
SEEDS = list(range(42, 47))
RUNS_CSV = RESULTS_DIR / "offset_sensitivity_runs.csv"
SUMMARY_JSON = RESULTS_DIR / "offset_sensitivity_summary.json"
METRICS = (
    "veh_hours_total", "person_hours_lost", "trolley_nb_speed_kmh",
    "cross_max_queue_veh", "ped_mean_wait_s",
)
SAFETY = ("unfinished_measured", "uninserted_vehicles", "teleports", "collisions")


def draw_plans(topo: dict) -> list[dict[str, float]]:
    """Return N_PLANS offset plans, each mapping every active TLS id to whole seconds."""
    rng = random.Random(PLAN_RNG_SEED)
    ids = [t["tls_id"] for t in topo["corridor_tls"] if t["is_active_signal"]]
    return [{tid: float(rng.randrange(int(CYCLE_S))) for tid in ids} for _ in range(N_PLANS)]


def _job(args: tuple[int, dict[str, float], int, int]) -> dict:
    plan_idx, offsets, seed, port = args
    topo = json.loads(TOPO_FILE.read_text(encoding="utf-8"))
    gtfs = json.loads(GTFS_FILE.read_text(encoding="utf-8"))
    plan_id = f"RND-{plan_idx:02d}"
    spec = ExperimentSpec(plan_id, "Random offsets", plan_id, "offset_sensitivity", offsets_s=offsets)
    m = run_single(spec, seed, topo, gtfs, port=port)
    return {
        "plan_id": plan_id, "seed": seed, "total_trips": m["total_trips"],
        **{k: m[k] for k in METRICS + SAFETY},
        "offsets_s": " ".join(f"{v:.0f}" for v in offsets.values()),
    }


def simulate() -> None:
    topo = json.loads(TOPO_FILE.read_text(encoding="utf-8"))
    jobs = [(i, plan, seed) for i, plan in enumerate(draw_plans(topo)) for seed in SEEDS]
    jobs = [(*job, 33100 + n) for n, job in enumerate(jobs)]
    rows = []
    with ProcessPoolExecutor(max_workers=min(10, os.cpu_count() or 1)) as pool:
        for row in pool.map(_job, jobs):
            rows.append(row)
            print(f"{len(rows)}/{len(jobs)} {row['plan_id']} seed={row['seed']} veh_h={row['veh_hours_total']}", flush=True)
    with RUNS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize() -> dict:
    rows = list(csv.DictReader(RUNS_CSV.open(encoding="utf-8")))
    committed = {
        (r["exp_id"], int(r["seed"])): r
        for r in csv.DictReader((RESULTS_DIR / "runs.csv").open(encoding="utf-8"))
    }
    plans: dict[str, list[dict]] = {}
    for r in rows:
        plans.setdefault(r["plan_id"], []).append(r)

    out: dict = {
        "epistemic_label": "Demonstrated (Uncalibrated Simulation)",
        "plans": len(plans), "seeds": SEEDS, "plan_rng_seed": PLAN_RNG_SEED,
        "runs": len(rows),
        "runs_with_teleport": sum(int(r["teleports"]) > 0 for r in rows),
        "runs_with_collision": sum(int(r["collisions"]) > 0 for r in rows),
        "runs_with_unfinished_or_uninserted": sum(
            int(r["unfinished_measured"]) + int(r["uninserted_vehicles"]) > 0 for r in rows
        ),
        "metrics": {},
    }
    for m in METRICS:
        exp00 = statistics.mean(float(committed["EXP-00", s][m]) for s in SEEDS)
        exp02 = statistics.mean(float(committed["EXP-02", s][m]) for s in SEEDS)
        means = [statistics.mean(float(r[m]) for r in rs) for rs in plans.values()]
        pct = [(exp02 - v) / v * 100.0 for v in means]
        out["metrics"][m] = {
            "exp00": round(exp00, 2),
            "exp02": round(exp02, 2),
            "random_mean": round(statistics.mean(means), 2),
            "random_mean_ci95": _ci95(means),
            "random_min": round(min(means), 2),
            "random_p10": round(percentile(means, 10), 2),
            "random_median": round(statistics.median(means), 2),
            "random_p90": round(percentile(means, 90), 2),
            "random_max": round(max(means), 2),
            "plans_below_exp00": sum(v < exp00 for v in means),
            "plans_below_exp02": sum(v < exp02 for v in means),
            "exp02_vs_exp00_pct": round((exp02 - exp00) / exp00 * 100.0, 1),
            "exp02_vs_random_mean_pct": round((exp02 / statistics.mean(means) - 1.0) * 100.0, 1),
            "exp02_vs_plan_pct_min_median_max": [
                round(min(pct), 1), round(statistics.median(pct), 1), round(max(pct), 1)
            ],
        }
    SUMMARY_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    if "--summary" not in sys.argv[1:]:
        simulate()
    print(json.dumps(summarize(), indent=2))
