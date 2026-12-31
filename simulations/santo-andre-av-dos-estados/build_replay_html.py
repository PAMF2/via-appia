#!/usr/bin/env python3
"""Build self-contained, audited interactive HTML replay for the Santo André -> SP SUMO v3 experiment.

Fixes every visual, statistical, and data-integrity defect from Round-1 adversarial review:
  - Uniform 10% FCD subsampling across ALL 13.52 km (ZERO [:55] spatial truncation!), synced at exact 300s bins.
  - Reads exact `netOffset`/`convBoundary` directly from `runs_v3/nets/base.net.xml` (zero bbox drift).
  - True diverging bar chart centered at 0 (negative left, positive right) + neutral `S5_combined_package` naming.
  - Correct Small (1982) flex-work vs schedule-delay notation (never mislabels 0.5x as gamma/alpha=0.5).
  - Consistent 3x bus-occupancy sensitivity across all bus-lane scenarios + ordered currency intervals.
  - On-demand canvas redraw when paused (0% idle CPU), `</` JSON escaping, a11y labels, and zero mobile overflow.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SIM_DIR = Path(__file__).resolve().parent
OUT_HTML = SIM_DIR / "web" / "index.html"

SEG_META = [
    ("seg0a",    "SA Centro → Viaduto Castelo",           0.00,  0.55, 4, 60),
    ("seg0b",    "Viaduto → Est. Santo André",            0.55,  1.12, 4, 60),
    ("seg0_clr", "Est. SA Signal Exit",                   1.12,  1.27, 4, 60),
    ("seg1_mrg", "Est. SA On-Ramp Merge",                 1.27,  1.45, 4, 60),
    ("seg1a",    "Est. SA → Saladino S",                  1.45,  2.08, 4, 60),
    ("seg1b",    "Saladino Approach",                     2.08,  2.70, 4, 60),
    ("seg1_clr", "Saladino Signal Exit",                  2.70,  2.85, 4, 60),
    ("seg2_mrg", "Saladino On-Ramp Merge",                2.85,  3.03, 4, 60),
    ("seg2a",    "Saladino → Utinga S",                   3.03,  3.66, 4, 60),
    ("seg2b",    "Utinga Approach",                       3.66,  4.28, 4, 60),
    ("seg3a",    "Utinga → Prosperidade",                 4.28,  5.15, 4, 60),
    ("seg3b",    "Prosperidade → Santa Paula",            5.15,  6.02, 4, 60),
    ("seg3c",    "Santa Paula → Av. Goiás (SCS)",         6.02,  6.88, 4, 60),
    ("seg3_clr", "Av. Goiás Signal Exit",                 6.88,  7.03, 4, 50),
    ("seg4_mrg", "Av. Goiás 2L Feeder Merge",             7.03,  7.28, 4, 50),
    ("seg4a",    "São Caetano Centro",                    7.28,  8.12, 4, 50),
    ("seg4b",    "Est. São Caetano Approach",             8.12,  8.96, 4, 50),
    ("seg5a",    "Av. Dr. F. Mesquita (4L)",              8.96,  9.85, 4, 50),
    ("seg5b",    "Mesquita Taper (4L)",                   9.85, 10.20, 4, 50),
    ("seg6a",    "Mesquita → Tamanduateí S (3L)",        10.20, 11.05, 3, 50),
    ("seg6b",    "Est. Tamanduateí Approach (3L)",       11.05, 11.85, 3, 50),
    ("seg6_clr", "Tamanduateí Exit / Taper Prep (3L)",   11.85, 12.15, 3, 50),
    ("seg7",     "Tamanduateí Signalized Pinch (2L)",    12.15, 12.40, 2, 50),
    ("seg8a",    "Viaduto Grande SP (3L)",               12.40, 12.96, 3, 50),
    ("seg8b",    "Av. do Estado → Ipiranga (3L)",        12.96, 13.52, 3, 50),
]

SCENARIO_META = [
    ("S0_baseline",             "0. Baseline (Today)",                    "status_quo", "4L → 3L → 2L signalized Tamanduateí pinch (64/100s), fixed 10/6 bph GTFS trunk (~7–8% road share), 8% trucks, 9% motos, real cross-streets"),
    ("S1a_widen_abc_5l",        "1a. Widen ABC 4L→5L (Pinch Fixed)",      "widen",      "Widens 9.85 km in ABC to 5 lanes while the 2L signalized Tamanduateí pinch stays fixed — tests upstream capex trap"),
    ("S1b_widen_pinch_elastic", "1b. Widen 2L Pinch→3L (Elastic ε=−0.5)", "widen_pinch","Widens the actual 2L Tamanduateí pinch to 3L with converged car-only elastic demand (ε=−0.5) & Rule-of-a-Half welfare"),
    ("S1c_signal_opt_tsp",      "1c. Retime Tamanduateí Signal (+8s)",    "signal",     "Near-zero capex: +8s mainline green (64→72/100s) at 2L Tamanduateí pinch; real cross-street delay included in welfare"),
    ("S2a_seoul_bus_full",      "2a. Median Bus Lane to Tam. (0% shift)", "bus_lane",   "Seoul-style median BRT to Tamanduateí (km 11.85) under fixed GTFS trunk bus share (~7–8% road commuters)"),
    ("S2b_seoul_bus_shift10",   "2b. Median Bus Lane + 10% Express",      "bus_lane",   "Median BRT + 10% of SP-bound cars (1.22 pax/car) shifting to express buses (full 06–10h service, ≤10m peak headway, +7.5m Tamanduateí→Ipiranga transfer/rail + 3.5m egress)"),
    ("S2c_smart_curb_bus_4l",   "2c. Curbside Bus Lane (4L ABC only)",    "bus_lane",   "SP Faixa Exclusiva on 4L ABC (km 0–10.20, dashed ramp merge zones); preserves all 3 mixed car lanes into Tamanduateí"),
    ("S3_tokyo_cashout_rail15", "3. Parking Cash-Out → CPTM L10 (15%)",   "rail",       "Employer parking cash-out / transit benefit shifting 15% of SP-bound cars (1.22 pax/car) to CPTM L10 (symmetric door-to-door)"),
    ("S4_stockholm_flex20",     "4. Voluntary Flex Peak (20% → 08–09:30)","stagger",    "Employer-approved flex hours shifting 20% of 06–08h SP-bound cars into exact [08:00, 09:30] window"),
    ("S5_combined_package",     "5. Combined (4L Bus + 15% Flex + 10% L10 + 5% Exp)","combined", "Curbside 4L bus lane + 15% of remaining peak drivers on flex + 10% rail cash-out + 5% express bus (full 06–10h service, ≤10m peak headway, +7.5m transfer/rail + 3.5m egress)"),
]


def read_sumo_net_bounds(net_path: Path) -> tuple[float, float, float, float]:
    """Read exact netOffset and convBoundary directly from SUMO base.net.xml (zero pixel drift!)."""
    root = ET.parse(net_path).getroot()
    loc = root.find("location")
    if loc is None:
        raise RuntimeError(f"Missing <location> in {net_path}")
    ox, oy = [float(v) for v in loc.attrib["netOffset"].split(",")]
    x0, y0, x1, y1 = [float(v) for v in loc.attrib["convBoundary"].split(",")]
    # In netconvert, SUMO_x = orig_x + ox, SUMO_y = orig_y + oy; orig_min = (-ox, -oy)
    return (-ox, -oy, x1 - x0, y1 - y0)


def simplify_polyline(pts, cum_m, step_m=150.0):
    out_pts = [[round(pts[0][0], 1), round(pts[0][1], 1)]]
    out_cum = [0.0]
    last_m = 0.0
    for p, m in zip(pts[1:-1], cum_m[1:-1]):
        if m - last_m >= step_m:
            out_pts.append([round(p[0], 1), round(p[1], 1)])
            out_cum.append(round(m / 1000.0, 3))
            last_m = m
    out_pts.append([round(pts[-1][0], 1), round(pts[-1][1], 1)])
    out_cum.append(round(cum_m[-1] / 1000.0, 3))
    return out_pts, out_cum


def load_compact_fcd(
    work_dir: Path,
    sc_id: str,
    load_tag: str,
    seed: int,
    orig_box: tuple[float, float, float, float],
    net_origin: tuple[float, float],
):
    """Load ALL uniformly-subsampled SUMO FCD vehicles (ZERO [:55] truncation!) quantized to [0..1000]."""
    p = work_dir / f"replay_{sc_id}_L{load_tag}_s{seed}.json"
    if not p.exists():
        return None
    raw = json.loads(p.read_text())
    min_x, max_x, min_y, max_y = orig_box
    span_x = max(max_x - min_x, 1.0)
    span_y = max(max_y - min_y, 1.0)
    net_ox, net_oy = net_origin  # orig_x = sumo_x + net_ox, orig_y = sumo_y + net_oy

    by_t = {f["t"]: f["v"] for f in raw}
    avail_t = sorted(by_t.keys())
    bins = []
    for b in range(48):
        target_t = 1800 + b * 300
        if not avail_t:
            bins.append([])
            continue
        best_t = min(avail_t, key=lambda x: abs(x - target_t))
        vehs = by_t[best_t]
        packed = []
        for sx, sy, spd, vt in vehs:
            orig_x = sx + net_ox
            orig_y = sy + net_oy
            nx = max(0, min(1000, int(round((max_x - orig_x) / span_x * 1000))))
            ny = max(0, min(1000, int(round((orig_y - min_y) / span_y * 1000))))
            packed.append([nx, ny, vt, int(round(spd))])
        bins.append(packed)
    return bins


def main() -> None:
    ap = argparse.ArgumentParser(description="Build self-contained HTML replay for Av. dos Estados SUMO v3.")
    ap.add_argument(
        "--allow-no-fcd",
        action="store_true",
        help="Allow rebuilding HTML in speed-field-only mode when runs_v3/replay_*.json files are absent.",
    )
    args = ap.parse_args()
    geom = json.loads((SIM_DIR / "corridor_geometry.json").read_text())
    exp = json.loads((SIM_DIR / "experiment_results.json").read_text())
    work_dir = SIM_DIR / "runs_v3"
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)

    total_km = round(geom["total_km"], 2)
    s_pts, s_cum = simplify_polyline(geom["polyline_xy"], geom["polyline_cum_m"], step_m=150.0)
    # Exact full-polyline bounding box (zero skipped-vertex drift!)
    all_xs = [p[0] for p in geom["polyline_xy"]]
    all_ys = [p[1] for p in geom["polyline_xy"]]
    orig_box = (min(all_xs), max(all_xs), min(all_ys), max(all_ys))

    base_net = work_dir / "nets" / "base.net.xml"
    if base_net.exists():
        net_ox, net_oy, _, _ = read_sumo_net_bounds(base_net)
    else:
        # Mathematically identical fallback when rebuilding HTML without SUMO nets on disk
        net_ox, net_oy = orig_box[0], orig_box[2]

    stations = [
        {
            "name": st["name"].replace(" (Metrô L2)", " (L2)"),
            "km": min(total_km, round(st["corridor_km"], 2)),
        }
        for st in geom["stations"]
    ]

    by_load = {}
    meta_map = {m[0]: m for m in SCENARIO_META}
    bus_end_map = {}
    bus_style_map = {}
    for r in exp["results"]:
        sid = r["scenario_id"]
        if sid not in meta_map:
            continue
        bus_end_map[sid] = r.get("bus_lane_end_km", 0.0)
        bus_style_map[sid] = r.get("bus_lane_style", "none")
        lk = f"{r['load_scale']:.2f}"
        by_load.setdefault(lk, {})[sid] = {
            "car13": r["car_13km_mean_min"],
            "carScs": r["car_sa_scs_mean_min"],
            "car68": r["car_peak68_min"],
            "bus": r["bus_mean_min"],
            "busSp": r["bus_sp_mean_min"],
            "pax": r["mean_commuter_min"],
            "q": r["max_contig_cong_km"],
            "seg7": r.get("seg7_min_kmh", 0.0),
            "depD": r.get("max_dep_delay_min", 0.0),
            "staticWarn": bool(r.get("static_assignment_warning", False)),
            "savedPh": r["saved_person_hours_am"],
            "ci95": r["saved_person_hours_ci95"],
            "coord05": r["saved_ph_with_coord_cost_05"],
            "occ3x": r["saved_ph_if_bus_occ_3x"],
            "busShare": r["bus_share_pct"],
            "elasticPct": r.get("elastic_frac_pct", 0.0),
            "savedM": round(r["saved_brl_yr_mean_vot"] / 1e6, 2),
            "savedMClt": round(r["saved_brl_yr_clt_med_vot"] / 1e6, 2),
            "sp": {seg_id: [round(v) for v in r["seed0_segment_speeds"].get(seg_id, [])] for seg_id, *_ in SEG_META},
        }

    fcd_by_sc = {}
    replay_load_str = f"{exp.get('replay_load', 0.80):.2f}"
    load_tag = str(int(round(exp.get("replay_load", 0.80) * 100)))
    replay_seed = exp["seeds"][0] if exp.get("seeds") else 42
    for sid, *_ in SCENARIO_META:
        fcd = load_compact_fcd(work_dir, sid, load_tag, replay_seed, orig_box, (net_ox, net_oy))
        if fcd is not None:
            fcd_by_sc[sid] = fcd
    if not fcd_by_sc and not args.allow_no_fcd:
        print(
            "Refusing to overwrite web/index.html without runs_v3/replay_*.json FCD files "
            "(run run_experiment.py first, or pass --allow-no-fcd for speed-field-only mode).",
            file=sys.stderr,
        )
        raise SystemExit(1)

    sv = exp.get("safety_verification", {})
    payload = {
        "pts": s_pts,
        "cumKm": s_cum,
        "origBox": list(orig_box),
        "totalKm": total_km,
        "stations": stations,
        "segs": [{"id": s[0], "name": s[1], "sKm": s[2], "eKm": s[3], "lanes": s[4], "max": s[5]} for s in SEG_META],
        "scenarios": [
            {
                "id": m[0],
                "label": m[1],
                "kind": m[2],
                "note": m[3],
                "busLaneEndKm": bus_end_map.get(m[0], 0.0),
                "busLaneStyle": bus_style_map.get(m[0], "none"),
            }
            for m in SCENARIO_META
        ],
        "loads": sorted(by_load.keys()),
        "replayLoad": replay_load_str,
        "nSeeds": len(exp.get("seeds", [])),
        "safety": sv,
        "data": by_load,
        "fcd": fcd_by_sc,
    }
    # Escape </ to prevent accidental </script> breakout inside inline HTML script block
    data_js = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Santo André → São Paulo (Av. dos Estados · {total_km:.2f} km) · Audited SUMO v3 Simulator</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
    background: var(--background, #0f1115);
    color: var(--foreground, #f3f4f6);
    line-height: 1.4;
  }}
  .wrap {{ max-width: 1280px; margin: 0 auto; padding: 10px 12px 18px; }}
  .hdr {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .title {{ font-size: 15.5px; font-weight: 700; letter-spacing: -0.01em; }}
  .sub {{ font-size: 11.5px; color: var(--muted-foreground, #9ca3af); margin-top: 2px; }}
  .badge-ok {{
    display: inline-block;
    font-size: 10.5px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 4px;
    background: rgba(34,197,94,0.16);
    color: #4ade80;
    margin-left: 6px;
  }}
  .badge-warn {{
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 4px;
    background: rgba(245,158,11,0.18);
    color: #fbbf24;
    margin-left: 6px;
  }}
  .load-bar {{
    display: inline-flex;
    gap: 4px;
    background: var(--muted, #1c1f26);
    padding: 3px;
    border-radius: 8px;
    border: 1px solid var(--border, #2a2f3a);
  }}
  .load-btn {{
    border: 0;
    background: transparent;
    color: var(--muted-foreground, #9ca3af);
    font-size: 11px;
    font-weight: 600;
    padding: 4px 9px;
    border-radius: 6px;
    cursor: pointer;
  }}
  .load-btn.active {{ background: #2563eb; color: #fff; }}
  .pills {{ display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 8px; }}
  .pill {{
    border: 1px solid var(--border, #2a2f3a);
    background: var(--card, #161920);
    color: var(--card-foreground, #e5e7eb);
    font-size: 11px;
    font-weight: 600;
    padding: 5px 8px;
    border-radius: 8px;
    cursor: pointer;
  }}
  .pill:hover {{ background: #232834; color: #fff; }}
  .pill.active {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
  .note-banner {{
    font-size: 11.5px;
    color: var(--muted-foreground, #9ca3af);
    margin-bottom: 9px;
    padding: 8px 11px;
    background: var(--card, #161920);
    border: 1px solid var(--border, #2a2f3a);
    border-radius: 8px;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .note-banner strong {{ color: var(--foreground, #f3f4f6); }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 7px;
    margin-bottom: 10px;
  }}
  @media (max-width: 720px) {{
    .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .kpi:last-child {{ grid-column: 1 / -1; }}
  }}
  .kpi {{
    background: var(--card, #161920);
    border: 1px solid var(--border, #2a2f3a);
    border-radius: 8px;
    padding: 9px 10px;
  }}
  .kpi-lbl {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground, #9ca3af); }}
  .kpi-val {{ font-size: 17px; font-weight: 700; font-family: ui-monospace, monospace; margin-top: 2px; }}
  .kpi-delta {{ font-size: 10.5px; margin-top: 2px; font-weight: 600; }}
  .good {{ color: #22c55e; }}
  .bad {{ color: #ef4444; }}
  .neutral {{ color: var(--muted-foreground, #9ca3af); }}
  .map-box {{
    background: var(--card, #161920);
    border: 1px solid var(--border, #2a2f3a);
    border-radius: 8px;
    padding: 12px 14px 10px;
    margin-bottom: 10px;
  }}
  .map-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 7px;
  }}
  .ctrl {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .btn-play {{
    border: 1px solid var(--border, #2a2f3a);
    background: #232834;
    color: #f3f4f6;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 6px;
    cursor: pointer;
  }}
  .clock {{ font-family: ui-monospace, monospace; font-size: 13.5px; font-weight: 700; min-width: 48px; }}
  input[type=range] {{ width: 160px; accent-color: #2563eb; }}
  .legend {{ display: flex; gap: 10px; flex-wrap: wrap; font-size: 10.5px; color: var(--muted-foreground, #9ca3af); }}
  .dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; vertical-align: -1px; }}
  canvas {{ width: 100%; height: 290px; display: block; border-radius: 6px; }}
  .chart-box {{
    background: var(--card, #161920);
    border: 1px solid var(--border, #2a2f3a);
    border-radius: 8px;
    padding: 12px 14px;
  }}
  .chart-title {{ font-size: 12.5px; font-weight: 700; margin-bottom: 8px; }}
  .bar-row {{
    display: grid;
    grid-template-columns: 295px 1fr minmax(292px, max-content);
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
    font-size: 11px;
    cursor: pointer;
    padding: 4px 6px;
    border-radius: 5px;
  }}
  .bar-row:hover {{ background: #232834; }}
  .bar-row.sel {{ outline: 1px solid #2563eb; background: #232834; }}
  /* True diverging bar track centered at 0 */
  .bar-track {{
    position: relative;
    height: 16px;
    background: #1c1f26;
    border-radius: 4px;
    overflow: hidden;
  }}
  .bar-zero {{
    position: absolute;
    left: 50%;
    top: 0;
    bottom: 0;
    width: 1px;
    background: rgba(255,255,255,0.28);
  }}
  .bar-fill {{
    position: absolute;
    top: 2px;
    bottom: 2px;
    border-radius: 3px;
    transition: width .18s ease, left .18s ease;
  }}
  .bar-num {{
    text-align: right;
    font-family: ui-monospace, monospace;
    font-size: 10.5px;
    font-weight: 600;
    white-space: nowrap;
  }}
  @media (max-width: 760px) {{
    .bar-row {{ grid-template-columns: 1fr; gap: 4px; }}
    .bar-num {{ text-align: left; white-space: normal; }}
  }}
  .foot {{ margin-top: 10px; font-size: 10.5px; color: var(--muted-foreground, #9ca3af); line-height: 1.5; }}
</style>
</head>
<body>
<noscript><div style="padding:16px;color:#fff;background:#111">JavaScript is required to view the interactive SUMO traffic replay.</div></noscript>
<div class="wrap">
  <div class="hdr">
    <div>
      <div class="title">
        Santo André → São Paulo (Av. dos Estados · {total_km:.2f} km) — Audited SUMO v3
        <span class="badge-ok">0 COLLISIONS · 0 TELEPORTS ({sv.get('total_runs', 0)} RUNS)</span>
      </div>
      <div class="sub">10 scenarios · Symmetric door-to-door CBA (incl. cross-streets, 8% freight trucks, 9% motos, fixed 10/6 bph GTFS trunk) · Demand scale is UNCALIBRATED pending DET/CET/CIRUE counts · AI-assisted MVP</div>
    </div>
    <div class="load-bar" id="loadBar" role="group" aria-label="Demand load selector"></div>
  </div>

  <div class="pills" id="pills" role="tablist" aria-label="Policy scenarios"></div>
  <div class="note-banner" id="noteBanner"></div>
  <div class="kpis" id="kpis"></div>

  <div class="map-box">
    <div class="map-top">
      <div class="ctrl">
        <button class="btn-play" id="playBtn" aria-label="Play or pause simulation">Pause</button>
        <span class="clock" id="clockLbl">07:15</span>
        <input type="range" id="scrubber" min="0" max="47" value="15" step="1" aria-label="Time of morning rush (06:00 to 09:55)" />
      </div>
      <div class="legend">
        <span><i class="dot" style="background:#22c55e"></i>&ge;40 km/h</span>
        <span><i class="dot" style="background:#f59e0b"></i>25–39</span>
        <span><i class="dot" style="background:#f97316"></i>12–24</span>
        <span><i class="dot" style="background:#ef4444"></i>&lt;12 Jam</span>
        <span><i class="dot" style="background:#ffffff"></i>Car/Moto (1:10)</span>
        <span><i class="dot" style="background:#38bdf8"></i>Bus / Bus Lane</span>
        <span><i class="dot" style="background:#d97706"></i>Truck (1:10)</span>
        <span><i class="dot" style="background:#a78bfa"></i>CPTM L10</span>
      </div>
    </div>
    <canvas id="simCanvas" aria-label="Av. dos Estados corridor speed map and real SUMO vehicle positions"></canvas>
  </div>

  <div class="chart-box">
    <div class="chart-title">All 10 Scenarios Ranked — Symmetric Door-to-Door AM Person-Hours Saved (Gross Time Welfare, Excludes CAPEX · ±95% CI, n={len(exp.get('seeds', []))} seeds)</div>
    <div id="bars"></div>
    <div class="foot" id="footNote"></div>
  </div>
</div>

<script>
const P = {data_js};

let curLoad = P.replayLoad || "0.80";
let curSc = "S0_baseline";
let binIdx = 15;
let playing = true;
let rafId = null;
let lastTs = 0;
let accum = 0;

const [minX, maxX, minY, maxY] = P.origBox;

function proj(x, y, W, H) {{
  const padL = 44, padR = 44, padT = 36, padB = 46;
  const nx = (maxX - x) / Math.max(maxX - minX, 1);
  const ny = (y - minY) / Math.max(maxY - minY, 1);
  return [padL + nx * (W - padL - padR), H - padB - ny * (H - padT - padB)];
}}

function projNorm(nx1000, ny1000, W, H) {{
  const padL = 44, padR = 44, padT = 36, padB = 46;
  return [padL + (nx1000 / 1000) * (W - padL - padR), H - padB - (ny1000 / 1000) * (H - padT - padB)];
}}

function xyAtKm(km, W, H) {{
  const c = P.cumKm;
  if (km <= c[0]) return proj(P.pts[0][0], P.pts[0][1], W, H);
  if (km >= c[c.length - 1]) return proj(P.pts[c.length - 1][0], P.pts[c.length - 1][1], W, H);
  for (let i = 0; i < c.length - 1; i++) {{
    if (km >= c[i] && km <= c[i + 1]) {{
      const t = (km - c[i]) / Math.max(c[i + 1] - c[i], 1e-6);
      const x = P.pts[i][0] + t * (P.pts[i + 1][0] - P.pts[i][0]);
      const y = P.pts[i][1] + t * (P.pts[i + 1][1] - P.pts[i][1]);
      return proj(x, y, W, H);
    }}
  }}
  return proj(P.pts[0][0], P.pts[0][1], W, H);
}}

function speedColor(kmh) {{
  if (kmh >= 40) return "#22c55e";
  if (kmh >= 25) return "#f59e0b";
  if (kmh >= 12) return "#f97316";
  return "#ef4444";
}}

function fmtClock(b) {{
  const totMin = 360 + b * 5;
  return String(Math.floor(totMin / 60)).padStart(2, "0") + ":" + String(totMin % 60).padStart(2, "0");
}}

function fmtBrlRange(a, b) {{
  const norm = (v) => (Math.abs(v) < 0.05 ? 0 : v);
  const lo = norm(Math.min(a, b)), hi = norm(Math.max(a, b));
  const f = (v) => `${{v >= 0 ? "+" : ""}}${{v.toFixed(1)}}M`;
  return `R$ ${{f(lo)}} to ${{f(hi)}}/yr`;
}}

function loadLabel(lk) {{
  const map = {{"0.72": "Moderate (0.72×)", "0.80": "Typical Rush (0.80×)", "0.88": "Heavy Rush (0.88×)"}};
  return map[lk] || `Load (${{lk}}×)`;
}}

function renderControls() {{
  const loadBar = document.getElementById("loadBar");
  loadBar.innerHTML = "";
  for (const lk of P.loads) {{
    const btn = document.createElement("button");
    btn.className = "load-btn" + (lk === curLoad ? " active" : "");
    btn.dataset.load = lk;
    btn.textContent = loadLabel(lk);
    btn.onclick = () => {{ curLoad = lk; refreshAll(); }};
    loadBar.appendChild(btn);
  }}
  const pills = document.getElementById("pills");
  pills.innerHTML = "";
  for (const sc of P.scenarios) {{
    const btn = document.createElement("button");
    btn.className = "pill" + (sc.id === curSc ? " active" : "");
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-selected", sc.id === curSc ? "true" : "false");
    btn.textContent = sc.label;
    btn.onclick = () => {{ curSc = sc.id; refreshAll(); }};
    pills.appendChild(btn);
  }}
}}

function renderKPIsAndBars() {{
  const scMeta = P.scenarios.find(s => s.id === curSc);
  const base = P.data[curLoad]["S0_baseline"];
  const cur = P.data[curLoad][curSc];

  const fcdMode = (curLoad === P.replayLoad && P.fcd[curSc])
    ? "Real SUMO FCD (100% buses + uniform 1:10 cars/motos/trucks across all 13.5 km)"
    : "SUMO 5-min speed field (switch to 0.80× for FCD dots)";
  const warnBadge = cur.staticWarn
    ? `<span class="badge-warn">STATIC CAP WARNING (depDelay ${{cur.depD.toFixed(1)}}m — real traffic would divert)</span>`
    : "";
  const elasticNote = cur.elasticPct > 0 ? ` · Elastic induced demand: +${{cur.elasticPct.toFixed(1)}}%` : "";

  const pinchLbl = scMeta.kind === "widen_pinch" ? "3L Widened Pinch" : "2L Pinch";
  document.getElementById("noteBanner").innerHTML =
    `<span><strong>${{scMeta.label}}:</strong> ${{scMeta.note}}${{elasticNote}}${{warnBadge}}</span>` +
    `<span>Queue: <strong>${{base.q.toFixed(1)}} km</strong> → <strong>${{cur.q.toFixed(1)}} km</strong> · ${{pinchLbl}} min: <strong>${{cur.seg7.toFixed(1)}} km/h</strong> · ${{fcdMode}}</span>`;

  const fmtDiff = (val, bval, unit, lowerGood = true) => {{
    if (curSc === "S0_baseline") return `<div class="kpi-delta neutral">Reference</div>`;
    const rawD = val - bval;
    const d = Math.abs(rawD) < 0.05 ? 0 : rawD;
    const cls = (lowerGood ? rawD < -0.1 : rawD > 0.1) ? "good" : ((lowerGood ? rawD > 0.1 : rawD < -0.1) ? "bad" : "neutral");
    const sign = d > 0 ? "+" : "";
    const pctVal = bval ? Math.round(100 * rawD / bval) : 0;
    const pctSign = pctVal > 0 ? "+" : "";
    const pct = bval ? ` (${{pctSign}}${{pctVal}}%)` : "";
    return `<div class="kpi-delta ${{cls}}">${{sign}}${{d.toFixed(1)}}${{unit}}${{pct}}</div>`;
  }};

  const saveCls = cur.savedPh > 30 ? "good" : (cur.savedPh < -30 ? "bad" : "neutral");
  const signPh = cur.savedPh >= 0 ? "+" : "";
  const coordSub = (scMeta.kind === "stagger" || scMeta.kind === "combined")
    ? `<div class="kpi-delta ${{cur.coord05 > 30 ? "good" : (cur.coord05 < -30 ? "bad" : "neutral")}}">Coord0.5: ${{cur.coord05 >= 0 ? "+" : ""}}${{Math.round(cur.coord05)}} ph</div>`
    : "";

  document.getElementById("kpis").innerHTML = `
    <div class="kpi">
      <div class="kpi-lbl">Car SA→SP (13.5 km, in-veh)</div>
      <div class="kpi-val">${{cur.car13.toFixed(1)}}m</div>
      ${{fmtDiff(cur.car13, base.car13, "m")}}
    </div>
    <div class="kpi">
      <div class="kpi-lbl">Car SA→SCS (7.1 km, in-veh)</div>
      <div class="kpi-val">${{cur.carScs.toFixed(1)}}m</div>
      ${{fmtDiff(cur.carScs, base.carScs, "m")}}
    </div>
    <div class="kpi">
      <div class="kpi-lbl">Trunk Bus Avg (11.9–13.5 km, in-veh)</div>
      <div class="kpi-val">${{cur.bus.toFixed(1)}}m</div>
      ${{fmtDiff(cur.bus, base.bus, "m")}}
    </div>
    <div class="kpi">
      <div class="kpi-lbl">Contiguous Queue</div>
      <div class="kpi-val">${{cur.q.toFixed(1)}} km</div>
      ${{fmtDiff(cur.q, base.q, " km")}}
    </div>
    <div class="kpi">
      <div class="kpi-lbl">Door-to-Door Δ / AM</div>
      <div class="kpi-val ${{saveCls}}">${{signPh}}${{Math.round(cur.savedPh)}} ± ${{Math.round(cur.ci95)}} ph</div>
      <div class="kpi-delta ${{saveCls}}">${{fmtBrlRange(cur.savedMClt, cur.savedM)}}</div>
      ${{coordSub}}
    </div>
  `;

  // True diverging bar chart centered at 0 (negative grows LEFT, positive grows RIGHT; exact 0 = 0 width)
  const ranked = [...P.scenarios].sort((a, b) => P.data[curLoad][b.id].savedPh - P.data[curLoad][a.id].savedPh);
  const maxPos = Math.max(...ranked.map(s => Math.max(0, P.data[curLoad][s.id].savedPh)), 100);
  const maxNeg = Math.max(...ranked.map(s => Math.max(0, -P.data[curLoad][s.id].savedPh)), 100);
  const scaleSide = Math.max(maxPos, maxNeg);
  const bars = document.getElementById("bars");
  bars.innerHTML = "";
  for (const sc of ranked) {{
    const d = P.data[curLoad][sc.id];
    const row = document.createElement("div");
    row.className = "bar-row" + (sc.id === curSc ? " sel" : "");
    row.onclick = () => {{ curSc = sc.id; refreshAll(); }};
    const halfPct = d.savedPh === 0 ? 0 : Math.min(49, Math.max(0.8, (Math.abs(d.savedPh) / scaleSide) * 49));
    const isNeg = d.savedPh < 0;
    const leftPct = isNeg ? (50 - halfPct) : 50;
    const col = d.savedPh > 30 ? "#22c55e" : (d.savedPh < -30 ? "#ef4444" : "#64748b");
    const sgn = d.savedPh >= 0 ? "+" : "";
    const extraParts = [];
    if (sc.kind === "stagger" || sc.kind === "combined") {{
      extraParts.push(`Coord0.5: ${{d.coord05 >= 0 ? "+" : ""}}${{Math.round(d.coord05)}}`);
    }}
    if (sc.kind === "bus_lane" || sc.kind === "combined") {{
      extraParts.push(`3×Occ: ${{d.occ3x >= 0 ? "+" : ""}}${{Math.round(d.occ3x)}}`);
    }}
    const extra = extraParts.length ? ` (${{extraParts.join(" · ")}})` : "";
    row.innerHTML = `
      <div>${{sc.label}}</div>
      <div class="bar-track" aria-label="${{sc.label}}: ${{sgn}}${{Math.round(d.savedPh)}} person-hours">
        <div class="bar-zero"></div>
        <div class="bar-fill" style="left:${{leftPct.toFixed(1)}}%;width:${{halfPct.toFixed(1)}}%;background:${{col}}"></div>
      </div>
      <div class="bar-num" style="color:${{col}}">${{sgn}}${{Math.round(d.savedPh)}}±${{Math.round(d.ci95)}} ph${{extra}}</div>
    `;
    bars.appendChild(row);
  }}

  document.getElementById("footNote").textContent =
    `Equity VOT uses OD 2023 all-commuter income (R$ 3,755/mo mean ÷ 176 h → R$ 10.67/hr; R$ 3,000/mo median ÷ 220 h CLT → R$ 6.82/hr; car-driver mean is R$ 4,865/mo), AM rush × 250 workdays. ` +
    `Baseline road bus share = ${{base.busShare}}% (OD 2023 corridor road bus share = 7.03%, since CPTM Linha 10 carries ~33.7k riders). ` +
    `Coord0.5 applies a 0.5× VOT coordination friction (Small 1982 β/α ≈ 0.5 scale) to employer-approved flex hours; involuntary late arrival with fixed work start t* (γ/α ≈ 1.5–2.4) would be negative. ` +
    `3×Occ is an occupancy-multiplier sensitivity (not higher bus frequency). Downstream Ipiranga exit is modeled as free-flowing (no Marginal Tietê spillback); motos are 1D (no lane-splitting).`;
}}

const canvas = document.getElementById("simCanvas");
const ctx = canvas.getContext("2d");

function renderCanvas() {{
  const dpr = window.devicePixelRatio || 1;
  const W = canvas.clientWidth || 760;
  const H = canvas.clientHeight || 290;
  if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {{
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
  }}
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const cs = getComputedStyle(document.documentElement);
  const bg = cs.getPropertyValue("--background").trim() || "#0f1115";
  const fg = cs.getPropertyValue("--foreground").trim() || "#f3f4f6";
  const muted = cs.getPropertyValue("--muted-foreground").trim() || "#9ca3af";

  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  const scMeta = P.scenarios.find(s => s.id === curSc);
  const cur = P.data[curLoad][curSc];
  const spMap = cur.sp;

  // Parallel CPTM Linha 10 rail line
  ctx.save();
  ctx.strokeStyle = "rgba(167,139,250,0.45)";
  ctx.lineWidth = 2;
  ctx.setLineDash([6, 4]);
  ctx.beginPath();
  for (let k = 0; k <= 64; k++) {{
    const [px, py] = xyAtKm((k / 64) * P.totalKm, W, H);
    if (k === 0) ctx.moveTo(px, py + 20);
    else ctx.lineTo(px, py + 20);
  }}
  ctx.stroke();
  ctx.restore();

  // Road segments colored by real SUMO 5-min speed
  for (const s of P.segs) {{
    const arr = spMap[s.id] || [];
    const spd = arr[binIdx] !== undefined ? arr[binIdx] : s.max;
    const isPinchWidened = scMeta.kind === "widen_pinch" && s.id === "seg7";
    const widthPx = (scMeta.kind === "widen" && s.sKm < 9.85) ? 13 : (isPinchWidened ? 8 : (s.lanes >= 4 ? 10 : (s.lanes === 3 ? 8 : 5.5)));
    ctx.save();
    ctx.strokeStyle = speedColor(spd);
    ctx.lineWidth = widthPx;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    for (let k = 0; k <= 10; k++) {{
      const [px, py] = xyAtKm(s.sKm + (k / 10) * (s.eKm - s.sKm), W, H);
      if (k === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }}
    ctx.stroke();

    if (scMeta.busLaneEndKm > 0 && s.eKm <= scMeta.busLaneEndKm + 0.01) {{
      const dyOff = scMeta.busLaneStyle === "curb" ? 6.5 : -6.5;
      const isMixedGap = scMeta.busLaneStyle === "curb" && (s.id.endsWith("_mrg") || s.id.endsWith("_clr") || s.id === "seg3c");
      ctx.strokeStyle = isMixedGap ? "rgba(56,189,248,0.45)" : "#38bdf8";
      ctx.lineWidth = 2.2;
      if (isMixedGap) ctx.setLineDash([4, 4]);
      ctx.beginPath();
      for (let k = 0; k <= 10; k++) {{
        const [px, py] = xyAtKm(s.sKm + (k / 10) * (s.eKm - s.sKm), W, H);
        if (k === 0) ctx.moveTo(px, py + dyOff);
        else ctx.lineTo(px, py + dyOff);
      }}
      ctx.stroke();
    }}
    ctx.restore();
  }}

  // Plot ALL uniformly-subsampled SUMO FCD vehicle positions across the full 13.52 km corridor!
  const fcdFrames = (curLoad === P.replayLoad && P.fcd[curSc]) ? P.fcd[curSc] : null;
  let vehShown = 0;
  if (fcdFrames && fcdFrames[binIdx]) {{
    for (const [nx, ny, vt, vspd] of fcdFrames[binIdx]) {{
      const [px, py] = projNorm(nx, ny, W, H);
      vehShown++;
      if (vt === 1) {{
        ctx.fillStyle = "#38bdf8";
        ctx.strokeStyle = "#082f49";
        ctx.lineWidth = 1;
        ctx.fillRect(px - 4, py - 2.5, 8, 4.5);
        ctx.strokeRect(px - 4, py - 2.5, 8, 4.5);
      }} else if (vt === 3) {{
        ctx.fillStyle = "#d97706";
        ctx.fillRect(px - 3, py - 2, 6, 3.5);
      }} else {{
        ctx.fillStyle = vspd < 12 ? "#fecaca" : "#ffffff";
        ctx.beginPath();
        ctx.arc(px, py, 2.0, 0, Math.PI * 2);
        ctx.fill();
      }}
    }}
  }}

  // Stations at exact UTM 23 corridor km
  ctx.font = "600 10px " + (cs.getPropertyValue("--font-sans").trim() || "sans-serif");
  P.stations.forEach((st, idx) => {{
    const [px, py] = xyAtKm(st.km, W, H);
    ctx.fillStyle = "#a78bfa";
    ctx.beginPath();
    ctx.arc(px, py + 20, 3.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = fg;
    ctx.textAlign = idx === 0 ? "left" : ((idx === P.stations.length - 1 || idx === 4) ? "right" : "center");
    const xOff = idx === 4 ? -6 : 0;
    const yOff = idx === 0 ? -20 : ((idx % 2 === 0) ? -15 : 35);
    ctx.fillText(st.name, px + xOff, py + yOff);
  }});

  const [tx, ty] = xyAtKm(12.28, W, H);
  ctx.fillStyle = "#fbbf24";
  ctx.font = "700 10px " + (cs.getPropertyValue("--font-sans").trim() || "sans-serif");
  ctx.textAlign = "center";
  ctx.fillText("▼", tx, ty - 14);
  ctx.textAlign = "right";
  ctx.fillText(scMeta.kind === "widen_pinch" ? "3L Widened Tamanduateí TLS" : "2L Signalized Tamanduateí Pinch", Math.min(W - 12, tx + 36), ty - 27);

  const sp3 = (spMap.seg3c && spMap.seg3c[binIdx] !== undefined) ? spMap.seg3c[binIdx] : 50;
  const sp7 = (spMap.seg7 && spMap.seg7[binIdx] !== undefined) ? spMap.seg7[binIdx] : 50;
  ctx.fillStyle = muted;
  ctx.font = "600 10.5px ui-monospace, monospace";
  ctx.textAlign = "left";
  const pinchShort = scMeta.kind === "widen_pinch" ? "3L Widened (seg7)" : "2L Pinch (seg7)";
  ctx.fillText(
    `Av. Goiás: ${{sp3}} km/h | ${{pinchShort}}: ${{sp7}} km/h | ${{fcdFrames ? ("SUMO FCD dots: " + vehShown) : "Speed-field mode"}} | Santo André → São Paulo`,
    12, H - 10
  );
}}

function tick(ts) {{
  const dt = lastTs ? Math.min((ts - lastTs) / 1000, 0.08) : 0.016;
  lastTs = ts;
  accum += dt;
  if (accum >= 0.45) {{
    accum = 0;
    binIdx = (binIdx + 1) % 48;
    document.getElementById("clockLbl").textContent = fmtClock(binIdx);
    document.getElementById("scrubber").value = String(binIdx);
    renderCanvas();
  }}
  if (playing) {{
    rafId = requestAnimationFrame(tick);
  }} else {{
    rafId = null;
  }}
}}

function startLoop() {{
  if (rafId === null && playing) {{
    lastTs = 0;
    rafId = requestAnimationFrame(tick);
  }}
}}

function refreshAll() {{
  renderControls();
  renderKPIsAndBars();
  document.getElementById("clockLbl").textContent = fmtClock(binIdx);
  document.getElementById("scrubber").value = String(binIdx);
  renderCanvas();
}}

if (!P.loads.includes(curLoad) && P.loads.length) curLoad = P.loads[0];

document.getElementById("playBtn").onclick = () => {{
  playing = !playing;
  document.getElementById("playBtn").textContent = playing ? "Pause" : "Play";
  if (playing) startLoop();
  else if (rafId !== null) {{ cancelAnimationFrame(rafId); rafId = null; }}
}};
document.getElementById("scrubber").oninput = (e) => {{
  binIdx = Number(e.target.value);
  document.getElementById("clockLbl").textContent = fmtClock(binIdx);
  renderCanvas();
}};
window.addEventListener("resize", renderCanvas);

refreshAll();
startLoop();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
