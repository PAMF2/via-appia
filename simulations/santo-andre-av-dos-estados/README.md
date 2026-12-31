# Santo Andre to Sao Paulo (Av. dos Estados) Traffic Simulation

An open Eclipse SUMO microsimulation and interactive browser replay testing **10 scenarios (baseline + 9 urban mobility interventions)** along the **13.52 km** northbound commuter corridor from Santo Andre to Sao Paulo (`Av. dos Estados -> Av. Dr. Francisco Mesquita -> Viaduto Grande Sao Paulo -> Av. do Estado`, ending at Ipiranga).

> **Disclosure & Calibration Status:** AI coding agents helped write the SUMO network scripts, calibration parser, and interactive HTML replay, and five rounds of independent adversarial AI review audited the physics, transport economics, and data parity. **No municipal traffic engineer (DET Santo Andre, CET-SP, SPTrans, or Metro-SP) has field-calibrated this model yet.** Peak corridor car volumes and cross-street volumes are uncalibrated assumptions pending measured street counts (Santo Andre e-SIC `#12001820269` and UFABC CIRUE data).

## Key Findings (150 Runs, 0 Collisions, 0 Teleports)

Across **3 demand loads** (`0.72x`, `0.80x`, `0.88x`) and **5 paired Common Random Numbers seeds** (`42, 101, 202, 303, 404`), almost the entire morning queue (`2.3-3.4 km`) is governed by a single downstream bottleneck: the **2-lane signalized Tamanduatei approach** (`seg7`, OpenStreetMap `way 272901969`, 64s mainline green / 100s cycle).

### Typical Rush (`0.80x`) & Heavy Rush (`0.88x`) Summary

| # | Scenario | Jam (`0.80x`) | Car 13.5 km in-veh (`0.80x` / `0.88x`) | Net Door-to-Door Welfare Saved (`0.80x` / `0.88x`) | Notes / Sensitivity |
|---|---|---:|---:|---:|---|
| `S0` | **Baseline (Today)** | `2.3 km` | `23.4m` / `29.7m` | `0` / `0 ph` | Reference (`7.5%` road bus share vs `7.03%` OD 2023) |
| `S1a` | **Widen ABC 4L -> 5L (Pinch Fixed)** | `2.3 km` | `23.3m` / `29.6m` | `+14 +- 21` / `+19 +- 22 ph` | **Failed:** widening upstream of a 2L funnel yields ~zero gain |
| `S1b` | **Widen 2L Pinch -> 3L (Elastic eps=-0.5)** | `0.2 km` | `16.9m` / `17.6m` | `+878 +- 54` / `+1,827 +- 59 ph` | Highest gross time gain, excludes civil CAPEX; `+11.6% / +17.7%` induced cars |
| `S1c` | **Retime Tamanduatei Signal (+8s)** | `1.4 km` | `18.3m` / `22.2m` | `+651 +- 33` / `+1,045 +- 44 ph` | Near-zero CAPEX (~74% of `S1b` at `0.80x`); cross-street delay (`+4-6 ph`) netted out |
| `S2a` | **Median Bus Lane to Tam. (0% shift)** | `3.4 km` | `23.9m` / `30.4m` | `-14 +- 30` / `+0 +- 23 ph` | **Failed without shift** (`+76 / +160 ph` if bus occupancy triples) |
| `S2b` | **Median Bus Lane + 10% Express** | `2.2 km` | `20.0m` / `24.7m` | `+372 +- 37` / `+690 +- 25 ph` | Full `06-10h` express service (`<=10m` peak headway, `+7.5m` transfer/rail + `+3.5m` egress) |
| `S2c` | **Curbside Bus Lane (4L ABC only)** | `2.3 km` | `23.6m` / `29.9m` | `-14 +- 21` / `+18 +- 22 ph` | Preserves all 3 mixed car lanes at `n19`; `+15 / +92 ph` at `3x` bus occupancy |
| `S3` | **Parking Cash-Out -> CPTM L10 (15%)** | `1.2 km` | `18.1m` / `21.7m` | `+627 +- 38` / `+1,119 +- 38 ph` | Symmetric door-to-door rail times (`18.0-29.5m`) aligned to entry km |
| `S4` | **Voluntary Flex Peak (20% -> 08-09:30)** | `0.7 km` | `17.3m` / `19.5m` | `+795 +- 52` / `+1,420 +- 48 ph` | Drops to `-55 / +488 ph` under `Coord0.5` coordination friction |
| `S5` | **Combined (4L Bus + 15% Flex + 10% L10 + 5% Exp)** | `0.4 km` | `16.9m` / `17.8m` | `+740 +- 49` / `+1,576 +- 48 ph` | Stays `+195 / +983 ph` under `Coord0.5`; `+839 / +1,758 ph` at `3x` bus occupancy |

### What Failed (Important Negative Findings)

1. **Widening Av. dos Estados in ABC (`S1a`) does nothing (`+14 +- 21 ph`, 95% CI spans zero):** Adding a 5th lane along 9.85 km upstream of the 2-lane Tamanduatei signal leaves queue length (`2.3 km`) and travel time (`23.3m` vs `23.4m`) essentially unchanged.
2. **Dedicated bus lanes without mode shift (`S2a`, `S2c`) do not beat baseline today:** Because parallel CPTM Linha 10 already carries ~33,700 morning rail riders, corridor road bus share in Metro-SP OD 2023 is only `7.03%` (modeled at `6.9-8.3%`). Removing a mixed lane for 10 trunk buses/hour only turns solidly positive when paired with express mode shift (`S2b`) or higher bus occupancy (`3xOcc`).
3. **Flex work hours (`S4`) flip negative when start times are rigid:** Under a `0.5x` VOT coordination friction (`Coord0.5`), `S4` drops from `+795` to `-55 ph` at `0.80x` (and `-518 ph` at `0.72x`), whereas `S5` remains solidly positive (`+195 ph` at `0.80x`, `+983 ph` at `0.88x`).

## Interactive Browser Replay

Open [web/index.html](web/index.html) locally in any modern browser to inspect all 10 scenarios across all 3 loads with real uniformly subsampled SUMO vehicle positions (100% of buses + 1:10 cars, motorcycles, and trucks across all 13.52 km).

### Desktop View (`0.80x` Baseline vs Combined Package)

![Av. dos Estados Desktop Baseline](docs/figures/web-desktop.png)

![Av. dos Estados Desktop Combined Package](docs/figures/web-s5.png)

### Mobile View (`390x844`)

![Av. dos Estados Mobile View](docs/figures/web-mobile.png)

## Observed vs. Estimated Inputs

| Input | Status | Source / Value |
|---|---|---|
| Corridor centerline & lane geometry | **Observed** | Pre-extracted OpenStreetMap fixture ([corridor_geometry.json](corridor_geometry.json)), verified unscaled UTM Zone 23 via [prepare_geometry.py](prepare_geometry.py): `13.522 km` center-to-center; 2-lane signalized pinch aligned to OSM `way 272901969` (`km 12.24-12.33`). |
| Station positions | **Observed** | Exact WGS84 -> UTM 23 projection: Estacao Santo Andre (`1.19 km`), Prefeito Saladino (`2.78 km`), Utinga (`4.29 km`), Sao Caetano (`8.98 km`), Tamanduatei L2 (`11.85 km`), Ipiranga (`13.52 km`). |
| Mode occupancy, moto/bus shares, hourly curve, equity VOT | **Observed** | Pre-extracted Metro-SP Pesquisa Origem e Destino 2023 fixture ([od2023_calibration.json](od2023_calibration.json)): car occupancy `1.223`, moto share `9.0%`, corridor road bus share `7.03%`, hourly AM shape (`05h:0.37, 06h:1.00, 07h:0.79, 08h:0.28, 09h:0.19`), equity all-commuter VOT `R$ 10.67/hr` (mean `R$ 3,755 / 176 h * 50%`) and `R$ 6.82/hr` (CLT median `R$ 3,000 / 220 h * 50%`). |
| Trunk bus cadence | **Observed / Stylized** | Deterministic fixed GTFS-based schedule: `10 bph` peak (`06-09h`, 6-min headway, `24 pax/bus`) and `6 bph` off-peak (`09-10h`, 10-min headway, `16 pax/bus`), producing `6.9-8.3%` road bus share. |
| Peak car volumes & cross-street volumes | **Estimated (Uncalibrated)** | Capacity-scaled (`0.72x`, `0.80x`, `0.88x`) around the 2-lane Tamanduatei pinch; cross-street traffic (`220-520 vph`) is fixed across loads pending measured loop counts from DET Santo Andre / CET-SP / UFABC CIRUE. |
| Freight share & mode-shift percentages | **Estimated** | Heavy trucks `8%`; behavioral shifts (`10% / 15% / 20%`) are stylized policy scenarios (only `S1b` runs an explicit converged elastic-demand loop with `eps = -0.5` and Rule-of-a-Half CBA). |

## Explicit Limitations & Uncertainties

1. **Uncalibrated car & cross-street counts:** Measured radar/loop counts are needed before using these numbers for municipal signal design; if real Av. Pres. Wilson cross-street demand at Tamanduatei exceeds `~600 vph`, `S1c`'s cross-street delay penalty grows nonlinearly.
2. **Gross travel-time welfare only:** Ranked person-hours exclude physical viaduct widening CAPEX (`S1b`) and transit operating costs (`S2b`, `S5`).
3. **Free-flowing downstream exit (`seg8b`):** Does not model downstream spillback from Marginal Tiete or inner Sao Paulo arterials.
4. **Single-corridor static assignment:** Does not route traffic onto parallel corridors (Via Anchieta, Av. Pres. Wilson, Av. Guido Aliberti); scenarios exceeding `5 min` virtual departure delay trigger an automatic warning (none triggered across all 150 runs; max departure delay `<= 0.14 min`).
5. **1D motorcycles:** Modeled with Krauss car-following without Sao Paulo lane-splitting (*corredor de motos*).

## Reproducing Locally

**Verified environment:** Python `3.14.10` (standard library only) and Eclipse SUMO `1.29.0` (`eclipse-sumo` via PyPI or system package).

```bash
# 1. Verify data integrity, geometry, and result parity (no SUMO required)
python3 -m unittest discover -s tests -v

# 2. Reconcile unscaled UTM Zone 23 geometry and station coordinates
python3 prepare_geometry.py

# 3. Re-run all 150 SUMO simulations (requires sumo & netconvert on PATH, SUMO_HOME, SUMO_BIN, or eclipse-sumo)
python3 run_experiment.py --loads 0.72,0.80,0.88 --seeds 42,101,202,303,404 --workers 8

# 4. Rebuild the self-contained interactive HTML replay (requires runs_v3/replay_*.json from step 3, or pass --allow-no-fcd)
python3 build_replay_html.py
```

## Files in This Simulation

- [prepare_geometry.py](prepare_geometry.py) — Computes exact unscaled UTM Zone 23 distances and station projections into [corridor_geometry.json](corridor_geometry.json).
- [run_experiment.py](run_experiment.py) — Builds all 6 SUMO network variants, runs the 150 paired-CRN simulations with hard physics safety gates (`0` collisions, `0` teleports, `0` unsafe-green warnings), and writes [experiment_results.json](experiment_results.json).
- [build_replay_html.py](build_replay_html.py) — Compiles [web/index.html](web/index.html) with embedded 5-min segment speeds and uniformly subsampled SUMO FCD vehicle trajectories.
- [od2023_calibration.json](od2023_calibration.json) — Pre-extracted Metro-SP OD 2023 corridor baseline metrics.
- [tests/test_results.py](tests/test_results.py) — Standalone verification tests checking safety invariants, cohort conservation, geometry, and HTML data parity.
- [NOTICE](NOTICE) — Apache 2.0 code license and third-party dataset attribution (OpenStreetMap ODbL 1.0, Metro-SP OD 2023, ARTESP, Eclipse SUMO).
