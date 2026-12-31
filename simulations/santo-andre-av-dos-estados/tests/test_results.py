"""Standalone verification tests for the Av. dos Estados SUMO v3 study (no SUMO required)."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

SIM_DIR = Path(__file__).resolve().parent.parent


class TestAvDosEstadosStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.geom = json.loads((SIM_DIR / "corridor_geometry.json").read_text(encoding="utf-8"))
        cls.exp = json.loads((SIM_DIR / "experiment_results.json").read_text(encoding="utf-8"))
        cls.html = (SIM_DIR / "web" / "index.html").read_text(encoding="utf-8")

    def test_geometry_length_and_stations(self) -> None:
        self.assertAlmostEqual(self.geom["total_km"], 13.522, places=2)
        names = [st["name"] for st in self.geom["stations"]]
        self.assertEqual(len(names), 6)
        kms = [st["corridor_km"] for st in self.geom["stations"]]
        self.assertEqual(kms, sorted(kms))
        self.assertAlmostEqual(kms[0], 1.19, places=1)
        self.assertAlmostEqual(kms[-1], 13.52, places=1)

    def test_safety_verification_all_150_runs(self) -> None:
        sv = self.exp["safety_verification"]
        self.assertEqual(sv["total_runs"], 150)
        self.assertEqual(sv["total_collisions"], 0)
        self.assertEqual(sv["total_teleports"], 0)
        self.assertEqual(sv["unsafe_green_warnings"], 0)
        self.assertEqual(len(self.exp["results"]), 30)

    def test_cohort_conservation_and_no_static_warnings(self) -> None:
        by_load = {}
        for r in self.exp["results"]:
            self.assertFalse(r["static_assignment_warning"], f"Static warning on {r['scenario_id']} L={r['load_scale']}")
            self.assertLessEqual(r["max_dep_delay_min"], 0.5)
            by_load.setdefault(r["load_scale"], []).append(r)

        for load, rows in by_load.items():
            self.assertEqual(len(rows), 10)
            cohorts = {r["fixed_cohort_persons"] for r in rows}
            self.assertEqual(len(cohorts), 1, f"Cohort drift at load {load}: {cohorts}")

    def test_policy_sanity_invariants(self) -> None:
        by_id = {(r["load_scale"], r["scenario_id"]): r for r in self.exp["results"]}
        for load in (0.72, 0.80, 0.88):
            s0 = by_id[(load, "S0_baseline")]
            s1b = by_id[(load, "S1b_widen_pinch_elastic")]
            s1c = by_id[(load, "S1c_signal_opt_tsp")]
            s3 = by_id[(load, "S3_tokyo_cashout_rail15")]
            s5 = by_id[(load, "S5_combined_package")]
            self.assertEqual(s0["saved_person_hours_am"], 0.0)
            self.assertGreater(s1b["saved_person_hours_am"], 200.0)
            self.assertGreater(s1b["elastic_frac_pct"], 0.0)
            self.assertGreater(s1c["saved_person_hours_am"], 200.0)
            self.assertGreater(s3["saved_person_hours_am"], 100.0)
            self.assertGreater(s5["saved_person_hours_am"], 100.0)
            self.assertLess(s5["max_contig_cong_km"], s0["max_contig_cong_km"])

    def test_html_payload_parity_and_fcd_frames(self) -> None:
        m = re.search(r"const P = (\{.*?\});\n", self.html, re.S)
        self.assertIsNotNone(m, "Missing embedded payload P in web/index.html")
        payload = json.loads(m.group(1).replace("<\\/", "</"))
        self.assertEqual(len(payload["scenarios"]), 10)
        self.assertEqual(payload["loads"], ["0.72", "0.80", "0.88"])
        for r in self.exp["results"]:
            lk = f"{r['load_scale']:.2f}"
            ui = payload["data"][lk][r["scenario_id"]]
            self.assertEqual(ui["savedPh"], r["saved_person_hours_am"])
            self.assertEqual(ui["ci95"], r["saved_person_hours_ci95"])
            self.assertEqual(ui["q"], r["max_contig_cong_km"])
        for sc in payload["scenarios"]:
            frames = payload["fcd"].get(sc["id"])
            self.assertIsNotNone(frames, f"Missing FCD frames for {sc['id']}")
            self.assertEqual(len(frames), 48)

    def test_no_hardcoded_personal_paths(self) -> None:
        for fn in ("prepare_geometry.py", "run_experiment.py", "build_replay_html.py", "README.md"):
            txt = (SIM_DIR / fn).read_text(encoding="utf-8")
            self.assertNotIn("/home/", txt, f"Found hardcoded /home/ path in {fn}")
            self.assertNotIn("/Users/", txt, f"Found hardcoded /Users/ path in {fn}")


if __name__ == "__main__":
    unittest.main()
