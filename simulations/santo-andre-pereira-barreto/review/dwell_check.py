#!/usr/bin/env python3
"""
Independent check of pull request #19 (bus-stop crossing at Parada Paraíso).

One assumption is changed: how long the ABD trunk buses stay at each station (dwell).
The pull request draws every dwell from uniform(16, 28) s. Here every trunk-bus stop
duration is moved by a fixed number of seconds (DWELL_DELTAS_S), with seeds the pull
request did not use. Everything else is the pull request's own code, imported unchanged:
its demand generator, signal plans, SUMO options, stop logger and boarding evaluator.

The pass rule is in rule.md, written and hashed before these runs.

Usage (from anywhere; SUMO 1.29 on PATH):
  python review/dwell_check.py --sim-root simulations/santo-andre-pereira-barreto --simulate
  python review/dwell_check.py --sim-root simulations/santo-andre-pereira-barreto --evaluate
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"

# ---- fixed before the runs (see rule.md) -------------------------------------------------
SEEDS = tuple(range(62, 72))            # 10 seeds; the pull request used 42..61
DWELL_DELTAS_S = (-8, 0, 15)            # added to every ABD trunk-bus stop duration
EXP_IDS = ("EXP-00", "EXP-02")
SHIFTS_S = (0, -30, -45, -75)
PR_BEST_SHIFT = {"EXP-00": -45, "EXP-02": -75}
WORKERS = 2
# -----------------------------------------------------------------------------------------

RUNS_CSV = OUT / "dwell_runs.csv"
STOPS_CSV = OUT / "dwell_stops.csv"
RESULT_JSON = OUT / "dwell_result.json"
RESULT_TXT = OUT / "dwell_result.txt"


def load_pr(sim_root: Path):
    sys.path.insert(0, str(sim_root))
    import scripts.bus_stop_crossing as bsc  # noqa: PLC0415
    return bsc


def _job(args: tuple[str, int, str, int, int]) -> tuple[dict, list[dict]]:
    sim_root, delta, exp_id, shift, seed = args
    bsc = load_pr(Path(sim_root))
    # A pool worker runs many jobs in one process: always wrap the pull request's own
    # function, never an earlier wrapper (that would add the delta more than once).
    original = getattr(bsc, "_review_original_generate", bsc.generate_routes_file)
    bsc._review_original_generate = original

    def with_dwell(*a, **kw):
        meta = original(*a, **kw)
        if delta:
            path = kw["out_rou"]
            tree = ET.parse(path)
            for veh in tree.getroot().iter("vehicle"):
                if veh.get("type") == "trolleybus":
                    for st in veh.iter("stop"):
                        st.set("duration", f"{float(st.get('duration')) + delta:.1f}")
            tree.write(path, encoding="utf-8", xml_declaration=True)
        return meta

    bsc.generate_routes_file = with_dwell
    # One raw-run folder per dwell level, so two workers never write the same files.
    bsc.RAW_RUNS_DIR = Path(sim_root) / "results" / "raw_runs" / f"review_dwell_{delta:+d}"
    # port=None lets TraCI pick a free port (the pull request passes fixed ports 35200+i).
    run_row, stop_rows = bsc.run_sumo_with_stop_log(exp_id, shift, seed, None)
    return (
        {"dwell_delta_s": delta, **run_row},
        [{"dwell_delta_s": delta, **r} for r in stop_rows],
    )


def simulate(sim_root: Path, seeds: tuple[int, ...], deltas: tuple[int, ...], tag: str) -> None:
    jobs = [(str(sim_root), d, e, sh, s) for d in deltas for e in EXP_IDS for sh in SHIFTS_S for s in seeds]
    runs: list[dict] = []
    stops: list[dict] = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for rrow, srows in pool.map(_job, jobs):
            runs.append(rrow)
            stops.extend(srows)
            print(
                f"{len(runs)}/{len(jobs)} dwell{rrow['dwell_delta_s']:+d} {rrow['exp_id']} "
                f"shift={rrow['s04_shift_s']:+d} seed={rrow['seed']} veh_h={rrow['veh_hours_total']} "
                f"tele={rrow['teleports']} coll={rrow['collisions']} stops={len(srows)}",
                flush=True,
            )
    OUT.mkdir(parents=True, exist_ok=True)
    for path, rows in ((OUT / f"{tag}_runs.csv", runs), (OUT / f"{tag}_stops.csv", stops)):
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def evaluate(sim_root: Path) -> dict:
    bsc = load_pr(sim_root)
    topo = json.loads(bsc.TOPO_FILE.read_text(encoding="utf-8"))
    gtfs = json.loads(bsc.GTFS_FILE.read_text(encoding="utf-8"))
    geom = bsc.measure_paraiso_geometry(topo, gtfs)
    s03_id = bsc._find_tls(topo, bsc.S03_TLS_ID)["tls_id"]
    s04_id = bsc._find_tls(topo, bsc.S04_TLS_ID)["tls_id"]
    ci = bsc._ci95

    with RUNS_CSV.open(encoding="utf-8") as f:
        runs = list(csv.DictReader(f))
    stops_idx: dict[tuple, list[dict]] = {}
    with STOPS_CSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k = (int(r["dwell_delta_s"]), r["exp_id"], int(r["s04_shift_s"]), int(r["seed"]), r["direction"])
            stops_idx.setdefault(k, []).append(
                {"vehicle_id": r["vehicle_id"], "route": r["route"], "arr_s": float(r["arr_s"]), "dep_s": float(r["dep_s"])}
            )
    veh_h = {
        (int(r["dwell_delta_s"]), r["exp_id"], int(r["s04_shift_s"]), int(r["seed"])): float(r["veh_hours_total"])
        for r in runs
    }
    routes = ("nb_east_curb", "nb_east_opposite", "nb_west_curb", "nb_west_curb_s03_only", "sb_east_curb")

    def md(vals: list[float]) -> dict:
        return {"mean": round(statistics.mean(vals), 2), "ci95": ci(vals), "per_seed": [round(v, 2) for v in vals]}

    result: dict = {
        "seeds": list(SEEDS), "dwell_deltas_s": list(DWELL_DELTAS_S), "runs": len(runs),
        "runs_with_teleport": sum(int(r["teleports"]) > 0 for r in runs),
        "runs_with_collision": sum(int(r["collisions"]) > 0 for r in runs),
        "runs_with_unfinished_or_uninserted": sum(
            int(r["unfinished_measured"]) > 0 or int(r["uninserted_vehicles"]) > 0 for r in runs
        ),
        "levels": {},
    }
    for delta in DWELL_DELTAS_S:
        level: dict = {"plans": {}}
        for exp_id in EXP_IDS:
            missed: dict[tuple[int, str], list[float]] = {}
            same: dict[tuple[int, str], list[float]] = {}
            for sh in SHIFTS_S:
                offs = bsc.shifted_offsets(topo, exp_id, sh)
                specs = {
                    "S03": {**geom["signals"]["S03"], "offset_s": offs[s03_id]},
                    "S04": {**geom["signals"]["S04"], "offset_s": offs[s04_id]},
                    "ABD_6848385285": geom["signals"]["ABD_6848385285"],
                }
                for rk in routes:
                    direction = geom["routes"][rk]["direction"]
                    per_seed = [
                        bsc.evaluate_boarding_for_seed(
                            stops_idx[(delta, exp_id, 0, seed, direction)],
                            stops_idx[(delta, exp_id, sh, seed, direction)],
                            geom["routes"][rk]["segments"], specs, lateness_mode="corridor",
                        )["overall"]
                        for seed in SEEDS
                    ]
                    missed[(sh, rk)] = [x["missed_pct"] for x in per_seed]
                    same[(sh, rk)] = [x["mean_min_same"] for x in per_seed]

            nb_stops = [b for seed in SEEDS for b in stops_idx[(delta, exp_id, 0, seed, "NB")]]
            prof = bsc._circular_bus_profile(
                nb_stops, bsc.base_offsets(topo, exp_id)[s04_id], geom["signals"]["S04"]["walk_start_s"]
            )
            plan: dict = {
                "nb_bus_profile": {k: prof[k] for k in ("n_bus_stops", "median_dwell_s", "min_dwell_s", "max_dwell_s", "arr_bins_10s")},
                "shift0_missed_pct": {rk: md(missed[(0, rk)]) for rk in routes},
                "shift0_min_same": {rk: md(same[(0, rk)]) for rk in routes},
            }
            # C1: the shorter West walk misses more buses than the East-opposite detour.
            d_w = [a - b for a, b in zip(missed[(0, "nb_west_curb")], missed[(0, "nb_east_opposite")])]
            d_w_s = [60.0 * (a - b) for a, b in zip(same[(0, "nb_west_curb")], same[(0, "nb_east_opposite")])]
            d_w_syn = [a - b for a, b in zip(missed[(0, "nb_west_curb_s03_only")], missed[(0, "nb_east_opposite")])]
            plan["west_minus_east_opposite_missed_pp"] = md(d_w)
            plan["west_minus_east_opposite_same_line_s"] = md(d_w_s)
            plan["west_s03_only_minus_east_opposite_missed_pp"] = md(d_w_syn)
            c1 = statistics.mean(d_w) - ci(d_w) > 0.0
            plan["C1_west_worse"] = c1

            # C2 / C3: the S04 shifts.
            shifts_out = {}
            free_lunch = []
            for sh in SHIFTS_S[1:]:
                d_nb = [a - b for a, b in zip(missed[(sh, "nb_east_curb")], missed[(0, "nb_east_curb")])]
                d_sb = [a - b for a, b in zip(missed[(sh, "sb_east_curb")], missed[(0, "sb_east_curb")])]
                d_vh = [veh_h[(delta, exp_id, sh, s)] - veh_h[(delta, exp_id, 0, s)] for s in SEEDS]
                nb_helped = statistics.mean(d_nb) + ci(d_nb) < 0.0
                sb_hurt = statistics.mean(d_sb) - ci(d_sb) > 0.0
                cars_hurt = statistics.mean(d_vh) - ci(d_vh) > 0.0
                is_free = nb_helped and not sb_hurt and not cars_hurt
                if is_free:
                    free_lunch.append(sh)
                shifts_out[str(sh)] = {
                    "nb_east_missed_pp": md(d_nb), "sb_east_missed_pp": md(d_sb), "veh_hours": md(d_vh),
                    "nb_helped": nb_helped, "sb_hurt": sb_hurt, "cars_hurt": cars_hurt, "free_lunch": is_free,
                }
            best = min(SHIFTS_S[1:], key=lambda sh: shifts_out[str(sh)]["nb_east_missed_pp"]["mean"])
            plan["shifts"] = shifts_out
            plan["free_lunch_shifts"] = free_lunch
            plan["C2_no_free_lunch"] = not free_lunch
            plan["best_shift_for_nb_east"] = best
            plan["C3_same_best_shift_as_pr"] = best == PR_BEST_SHIFT[exp_id]
            level["plans"][exp_id] = plan
        for c in ("C1_west_worse", "C2_no_free_lunch", "C3_same_best_shift_as_pr"):
            level[c] = all(level["plans"][e][c] for e in EXP_IDS)
        level["holds"] = level["C1_west_worse"] and level["C2_no_free_lunch"] and level["C3_same_best_shift_as_pr"]
        result["levels"][str(delta)] = level
    return result


def render(res: dict) -> str:
    def pm(x: dict, unit: str = "") -> str:
        return f"{x['mean']:+.2f} ± {x['ci95']:.2f}{unit}"

    L = [
        f"seeds {res['seeds'][0]}-{res['seeds'][-1]}, {res['runs']} runs, "
        f"teleport runs {res['runs_with_teleport']}, collision runs {res['runs_with_collision']}, "
        f"unfinished/uninserted runs {res['runs_with_unfinished_or_uninserted']}",
        "",
    ]
    for delta, level in res["levels"].items():
        L.append(f"=== dwell delta {int(delta):+d} s  ->  C1 {level['C1_west_worse']}  C2 {level['C2_no_free_lunch']}  "
                 f"C3 {level['C3_same_best_shift_as_pr']}  HOLDS {level['holds']}")
        for exp_id, p in level["plans"].items():
            prof = p["nb_bus_profile"]
            L.append(f"  {exp_id}: NB dwell median {prof['median_dwell_s']} s ({prof['min_dwell_s']}-{prof['max_dwell_s']}), "
                     f"NB arrivals per 10 s of S04 cycle {prof['arr_bins_10s']}")
            for rk, v in p["shift0_missed_pct"].items():
                L.append(f"    shift 0 {rk:<22} missed {v['mean']:6.2f} ± {v['ci95']:.2f} %   same line "
                         f"{p['shift0_min_same'][rk]['mean']:.2f} min")
            L.append(f"    C1 West - East opposite: missed {pm(p['west_minus_east_opposite_missed_pp'], ' pp')}, "
                     f"same line {pm(p['west_minus_east_opposite_same_line_s'], ' s')}  -> {p['C1_west_worse']}")
            L.append(f"       West (S03 only) - East opposite: missed {pm(p['west_s03_only_minus_east_opposite_missed_pp'], ' pp')}")
            for sh, s in p["shifts"].items():
                L.append(f"    shift {sh:>3}: NB East {pm(s['nb_east_missed_pp'], ' pp')} | SB East {pm(s['sb_east_missed_pp'], ' pp')} | "
                         f"veh-h {pm(s['veh_hours'])} | free lunch {s['free_lunch']}")
            L.append(f"    C2 no free lunch: {p['C2_no_free_lunch']} (free: {p['free_lunch_shifts']})   "
                     f"C3 best shift {p['best_shift_for_nb_east']} (PR {PR_BEST_SHIFT[exp_id]}): {p['C3_same_best_shift_as_pr']}")
        L.append("")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim-root", type=Path, default=HERE.parent)
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--evaluate", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="plumbing test only: seed 1, dwell +15, not part of the check")
    a = ap.parse_args()
    sim_root = a.sim_root.resolve()
    if a.smoke:
        print(_job((str(sim_root), 15, "EXP-02", -30, 1))[0])
        return
    if a.simulate:
        simulate(sim_root, SEEDS, DWELL_DELTAS_S, "dwell")
    if a.evaluate:
        res = evaluate(sim_root)
        RESULT_JSON.write_text(json.dumps(res, indent=1), encoding="utf-8")
        txt = render(res)
        RESULT_TXT.write_text(txt, encoding="utf-8")
        print(txt)


if __name__ == "__main__":
    main()
