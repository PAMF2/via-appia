#!/usr/bin/env python3
"""Reconcile corridor_geometry.json with exact WGS84 -> UTM Zone 23 coordinates and unscaled polyline length.

Fixes two v2 geometry errors caught by adversarial review:
  1. `total_km` previously summed OSM edge lengths excluding internal junction gaps (12.946 km),
     while `polyline_xy` spanned 13.5225 km center-to-center, causing a +4.4% SUMO length distortion.
  2. `stations[].xy` had an erroneous y-scaling (~0.83x), shifting Tamanduatei 750 m early.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

GEOM_PATH = Path(__file__).resolve().parent / "corridor_geometry.json"


def wgs84_to_utm23(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    """Exact transverse Mercator WGS84 -> UTM Zone 23 (matching SUMO +proj=utm +zone=23 without +south)."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = 2.0 * f - f * f
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lon0 = math.radians(-45.0)

    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    n_val = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    t_val = math.tan(lat) ** 2
    c_val = ep2 * math.cos(lat) ** 2
    a_val = math.cos(lat) * (lon - lon0)
    m_val = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2 ** 2 / 64.0 - 5.0 * e2 ** 3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2 ** 2 / 32.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2 ** 2 / 256.0 + 45.0 * e2 ** 3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2 ** 3 / 3072.0) * math.sin(6.0 * lat)
    )
    x = 500000.0 + k0 * n_val * (
        a_val
        + (1.0 - t_val + c_val) * a_val ** 3 / 6.0
        + (5.0 - 18.0 * t_val + t_val ** 2 + 72.0 * c_val - 58.0 * ep2) * a_val ** 5 / 120.0
    )
    y = k0 * (
        m_val
        + n_val * math.tan(lat) * (
            a_val ** 2 / 2.0
            + (5.0 - t_val + 9.0 * c_val + 4.0 * c_val ** 2) * a_val ** 4 / 24.0
            + (61.0 - 58.0 * t_val + t_val ** 2 + 600.0 * c_val - 330.0 * ep2) * a_val ** 6 / 720.0
        )
    )
    return x, y


def main() -> None:
    geom = json.loads(GEOM_PATH.read_text())
    pts = geom["polyline_xy"]
    # Recompute exact cumulative Euclidean distance in meters along polyline_xy
    cum_m = [0.0]
    for i in range(1, len(pts)):
        d = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        cum_m.append(round(cum_m[-1] + d, 1))
    geom["polyline_cum_m"] = cum_m
    geom["total_km"] = round(cum_m[-1] / 1000.0, 3)

    ox, oy = [float(v) for v in geom["location"]["netOffset"].split(",")]
    for st in geom["stations"]:
        ux, uy = wgs84_to_utm23(st["lon"], st["lat"])
        sx, sy = round(ux + ox, 1), round(uy + oy, 1)
        best_i = min(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - sx, pts[i][1] - sy))
        st["xy"] = [sx, sy]
        st["corridor_km"] = round(cum_m[best_i] / 1000.0, 2)

    GEOM_PATH.write_text(json.dumps(geom, indent=2, ensure_ascii=False) + "\n")
    print(f"Updated {GEOM_PATH}: total_km={geom['total_km']} ({cum_m[-1]} m)")
    for st in geom["stations"]:
        print(f"  {st['name']:26s} xy={st['xy']} corridor_km={st['corridor_km']:.2f}")


if __name__ == "__main__":
    main()
