"""Unit tests verifying zero-duplication static assembly of the Via Appia Web Hub."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

WEB_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WEB_DIR.parent
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

import build  # noqa: E402


class TestWebHubBuild(unittest.TestCase):
    def test_build_site_outputs_valid_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "dist"
            summary = build.build_site(REPO_ROOT, out_dir)
            self.assertEqual(summary["studies"], 6)
            self.assertEqual(summary["corridors_with_streets"], 3)

            for rel in (
                "index.html",
                "style.css",
                "app.js",
                "studies.json",
                "data/streets.json",
                "data/bh_summary.json",
                "assets/via-appia-icon.png",
                "assets/br-116.svg",
                "assets/closing-roads.svg",
                "sims/av-dos-estados/index.html",
                "sims/pereira-barreto/index.html",
                "sims/pereira-barreto/crossing.html",
                "sims/pereira-barreto/crossing-data.js",
                "studies/how-few-cars/index.html",
                "studies/how-few-cars/app.js",
                "studies/how-few-cars/data.js",
            ):
                target = out_dir / rel
                self.assertTrue(target.exists(), f"Missing built file: {rel}")
                self.assertGreater(target.stat().st_size, 0, f"Empty built file: {rel}")

            manifest = json.loads((out_dir / "studies.json").read_text(encoding="utf-8"))
            streets = json.loads((out_dir / "data" / "streets.json").read_text(encoding="utf-8"))

            for study in manifest["studies"]:
                if study["viewerType"] == "iframe":
                    self.assertTrue((out_dir / study["viewerUrl"]).exists())
                elif study["viewerType"] == "bh_explorer":
                    self.assertTrue((out_dir / study["dataUrl"]).exists())
                elif study["viewerType"] in ("road_deaths", "closing_roads"):
                    self.assertTrue((out_dir / study["svgUrl"]).exists())
                if "secondaryViewer" in study:
                    self.assertTrue((out_dir / study["secondaryViewer"]["viewerUrl"]).exists())

            for cid in ("santo-andre-av-dos-estados", "santo-andre-pereira-barreto", "belo-horizonte-roundabout"):
                self.assertIn(cid, streets)
                corridor = streets[cid]
                self.assertGreater(len(corridor["segments"]), 5)
                self.assertIn(corridor["defaultScenario"], corridor["scenarios"])
                min_lat, min_lon = corridor["bounds"][0]
                max_lat, max_lon = corridor["bounds"][1]
                self.assertLess(-35.0, min_lat)
                self.assertLess(max_lat, 5.0)
                self.assertLess(-75.0, min_lon)
                self.assertLess(max_lon, -30.0)

            # Verify Pereira Barreto overlay metrics stay synced to canonical v0.6 summary.json.
            pb_summary = json.loads(
                (REPO_ROOT / "simulations" / "santo-andre-pereira-barreto" / "results" / "summary.json").read_text(
                    encoding="utf-8"
                )
            )
            exp02 = next(e for e in pb_summary["experiments"] if e["exp_id"] == "EXP-02")
            wave_kpis = streets["santo-andre-pereira-barreto"]["scenarios"]["wave"]["kpis"]["en"]
            ph_kpi = next(k["v"] for k in wave_kpis if "Person-Hours" in k["l"])
            self.assertEqual(ph_kpi, f"{exp02['delta_pct_person_hours_lost']:+.1f}%")


if __name__ == "__main__":
    unittest.main()
