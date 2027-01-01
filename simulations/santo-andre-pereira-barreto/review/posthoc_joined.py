#!/usr/bin/env python3
"""Post hoc, NOT in rule.md: the pull request's seeds 42-61 joined with my seeds 62-81 (40 seeds).

Written after seeing the results of `check.py analyze`. Treat its output as a hint.
Run from the simulation folder: python review/posthoc_joined.py
"""
import csv
import os
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("VA_SIM_ROOT", HERE.parent))
T39 = 2.0226909200367595  # Student's t, 95%, 39 degrees of freedom

new = {(r["row_id"], int(r["seed"])): r for r in csv.DictReader((HERE / "test_rows.csv").open(encoding="utf-8"))}
old = {(r["scenario_id"], int(r["seed"])): r
       for r in csv.DictReader((ROOT / "results" / "bus_priority_threshold_runs.csv").open(encoding="utf-8"))}


def bus(r):
    return (float(r["loss_sec_abd_nb"]) + float(r["loss_sec_abd_sb"]) + float(r["loss_sec_mixed_bus"])) / 60


def conf(r):
    return (float(r["loss_sec_cross"]) * 1.3 + float(r["loss_sec_ped"])) / 60


def ci(v):
    return T39 * st.stdev(v) / len(v) ** 0.5


for sc in ("1.0", "1.25"):
    sv = [bus(old[(f"{sc}x_EXP02", s)]) - bus(old[(f"{sc}x_EXP04", s)]) for s in range(42, 62)]
    sv += [bus(new[(f"both_{sc}|EXP02", s)]) - bus(new[(f"both_{sc}|EXP04", s)]) for s in range(62, 82)]
    cf = [conf(old[(f"{sc}x_EXP04", s)]) - conf(old[(f"{sc}x_EXP02", s)]) for s in range(42, 62)]
    cf += [conf(new[(f"both_{sc}|EXP04", s)]) - conf(new[(f"both_{sc}|EXP02", s)]) for s in range(62, 82)]
    low = None
    for load in range(1, 201):
        net = [c - load * s for c, s in zip(cf, sv)]
        low = (low or load) if st.mean(net) + ci(net) < 0 else None
    be = f"{st.mean(cf) / st.mean(sv):.1f}" if st.mean(sv) > 0 else "none"
    print(f"both_{sc}, 40 seeds: bus-minutes saved {st.mean(sv):+.2f} ± {ci(sv):.2f}; "
          f"cost {st.mean(cf):+.1f} ± {ci(cf):.1f}; break-even {be}; lowest clear load {low or 'none to 200'}")
