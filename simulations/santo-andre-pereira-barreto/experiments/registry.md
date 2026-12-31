# Experiment Registry (`v0.6` - Two-Way Corredor ABD Busway, Standard ITE Red Clearance & 20-Seed Paired CIs)

All experiments run headless **Eclipse SUMO `1.29.0.1`** via Python **TraCI** with **`--collision.check-junctions true`** on `net/pereira_barreto.net.xml` (`2,638` edges, `9` active corridor signals `S01..S09` + uncontrolled 2-link end node `S10`, `22` NB and `21` SB continuous pure Corredor ABD busway edges, `4` GPS-snapped real `Parada Metropolitana` stations, `21` cross-street routes across `7` junctions, `6` direct corridor turn routes across `5` junctions, and `15` **TraCI-verified pure-signalized** pedestrian crossing routes across all `8` pedestrian-signalized intersections `S01, S03..S09` - traversing `0` unsignalized crossings).

Every run executes a **15-minute warm-up `[0, 900s)`**, a **1-hour measured morning rush `[900, 4500s)`**, and a **clean drain horizon up to `7200s`** (exiting early as soon as the network empties) across **20 committed seeds (`42..61` = 180 simulations total)** using Common Random Numbers on all demand inputs (bus dwells, pedestrian departures, AND individual vehicle route/turn assignments stay bit-identical per seed across scenarios; SUMO's internal driver-imperfection streams still diverge). Delays include full `departDelay`. Per-seed rows live in [`results/runs.csv`](../results/runs.csv); 20-seed means, 95% Student-t CIs, and paired contrasts live in [`results/summary.json`](../results/summary.json).

---

## Summary Ledger (`Demonstrated (Uncalibrated Simulation)` · 180 Committed Runs · 0 Unfinished · 140/140 Committed Normal Runs 0 Tele / 0 Coll)

Measured trips fixed identically across `EXP-00..06`: `2,273` (`1,940` cars incl. `1/6 ≈ 16.7%` of corridor cars taking direct side-street exits, `86` Corredor ABD trunk buses on routes `285/286/287/287PIR/287UBUS`, `7` mixed avenue route-196 buses, `240` pedestrians = `30/h` on pure-signalized crossings at each of all 8 pedestrian-signalized intersections). `EXP-07` & `EXP-08` scale cars `1.25×` (`2,758` trips) as a **paired matched-demand control/intervention**.

*(Note on baseline shift & capacity sensitivity: `EXP-00` moved from `92.7` veh-h in `v0.3` to `109.3` in `v0.4` and `131.5` in `v0.5` because `v0.5` moved to a `150s` cycle accommodating standard ITE `(W + 4.5) / 11.0` red clearance without subtracting yellow, uniform `10.0s` assumed minimum vehicle green on all stages, `S08` leading internal-pocket clearance, and 100% pure-signalized pedestrian routing across all 8 pedestrian signals. It moved to `99.8` in `v0.6`, when the busway import was corrected; see [below](#network-correction-v05--v06). Because `S05`'s 6-stage `150s` plan devotes ~69s per cycle to yellow and ITE all-red clearance, the hypothetical all-start-together baseline sits near capacity - amplifying percentage delay reductions relative to less-congested baselines.)*

| ID | Role | Trips | Unweighted Veh-Hr (`mean ± 95% CI`) | Paired Δ Veh-Hr (`vs ref`) | Person-Hr `Low / Mid / High` (`40-25 / 70-40 / 110-60`) | ABD Speed `NB / SB busway` (`km/h`) | Car Trip `NB / SB` (`s`) | Cross Max Q (`veh`) | Ped Wait (`s`, 8 pure sigs) | TSP (`OK / Blk`) | Telep / Coll (`mean`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **EXP-00** | All Signals Start Together, Hypothetical Control (`150s`, `offset=0s`) | 2,273 | `99.8 ± 2.6` | `0.0` | `335 / 467 / 642` | `18.2 / 17.9` | `504 / 309` | `36.1` | `65.1` | `0 / 0` | **`0.00 / 0.00`** |
| **EXP-01** | Realistic Spillover Control (`+15s` main / `−15s` cross, ABD concurrent) | 2,273 | `79.4 ± 1.8` | `-20.4 ± 1.6` (`-20.5%`) | **`261 / 361 / 494` (`-22.7%` mid)** | **`20.4 / 18.8`** | `398 / 304` | **`38.6` (`+7.1%`)** | **`70.4` (`+8.2%`)** | `0 / 0` | **`0.00 / 0.00`** |
| **EXP-02** | One-Way NB Green Wave (`40 km/h`, verified `+travel_t % 150`) | 2,273 | `63.6 ± 2.8` | `-36.2 ± 1.4` (`-36.3%`) | `264 / 383 / 542` (`-17.9%` mid) | `19.5 / 17.4` | `310 / 300` | **`34.4` (`-4.8%`)** | `65.1` (`+0.1%`, null) | `0 / 0` | **`0.00 / 0.00`** |
| **EXP-03** | Bidirectional Balanced Wave (`38 km/h`, MAXBAND-style) | 2,273 | `77.5 ± 2.9` | `-22.3 ± 1.9` (`-22.3%`) | `308 / 445 / 626` (`-4.8%` mid) | `18.0 / 17.5` | `418 / 256` | `34.9` (`-3.5%`) | `65.1` (`+0.1%`) | `0 / 0` | **`0.00 / 0.00`** |
| **EXP-04** | NB Wave + CONTRAN-Safe Queue-Guarded `ABD-TSP` | 2,273 | `62.2 ± 2.6` | `-37.6 ± 1.8` (`-37.7%`) | `263 / 382 / 542` (`-18.1%` mid) | `19.3 / 17.6` | `307 / 292` | `34.9` (`-3.3%`) | `67.2` (`+3.4%`) | `110.4 / 0.10` | **`0.00 / 0.00`** |
| **EXP-05** | **Partial Stagger Alone** (`15%` core-peak corridor ≈ `9.8%` corridor; all signals start together) | 2,273 | `90.8 ± 0.6` | `-9.0 ± 2.5` (`-9.0%`) | `320 / 452 / 626` (`-3.3%` mid) | `18.2 / 17.9` | `457 / 305` | `36.2` (`+0.3%`) | `64.8` (`-0.3%`) | `0 / 0` | **`0.00 / 0.00`** |
| **EXP-06** | **Combined Partial Stagger + NB Wave + `ABD-TSP`** | 2,273 | **`56.0 ± 0.6`** | **`-43.8 ± 2.5` (`-43.9%`)** | `252 / 371 / 530` (`-20.4%` mid) | `19.4 / 17.6` | **`273 / 291`** | `35.1` (`-2.8%`) | `67.4` (`+3.5%`) | `111.0 / 0.00` | **`0.00 / 0.00`** |
| **EXP-07** | Saturation Stress Control (`1.25×` Car Demand, All Start Together) | 2,758 | `187.4 ± 5.1` | `0.0` (`EXP-07`) | `461 / 594 / 770` | `18.1 / 17.8` | `741 / 323` | `44.3` | `65.2` | `0 / 0` | `0.00 / 0.00` |
| **EXP-08** | Saturation Stress Intervention (`1.25×` Car Demand, NB Wave + TSP) | 2,758 | `139.9 ± 4.8` | `-47.5 ± 2.9` (`-25.3%` vs `EXP-07`) | `373 / 493 / 652` (`-17.0%`) | `19.4 / 17.5` | `549 / 297` | `44.2` (`-0.1%`) | `66.8` (`+2.5%`) | `109.8 / 0.15` | `0.05 / 0.00` |

*Out-of-sample & stress safety disclosure: all `140/140` committed normal runs (`seeds 42..61`) finished with `0` teleports & `0` collisions; across `140` fresh holdout normal runs (`seeds 62..81`, `EXP-00..06`), `139/140` were clean (`EXP-01 s74`: `1` car-pedestrian hit at `S05`, by a car that entered on green and was still behind a queue inside the junction when the walk signal began, not a signal conflict). Under `1.25×` oversaturation (`EXP-07/08`, `40` runs) there were `0` collisions and `1` teleport (`EXP-08 s47`).*

---

## Paired Per-Seed Contrasts (`20` Committed Seeds `42..61` · CRN on Demand Inputs)

| Paired Contrast | Unweighted Veh-Hr (`Δ ± 95% CI`) | Person-Hr Mid (`Δ ± 95% CI`) | ABD NB Speed (`km/h`) | ABD SB Speed (`km/h`) | Cross Max Q (`veh`) | Ped Wait (`s`) |
|---|---:|---:|---:|---:|---:|---:|
| **EXP-02 vs EXP-00** (NB Wave Alone vs Ref) | `-36.2 ± 1.4` (`-36.3%`, sig) | `-83.6 ± 4.0` (`-17.9%`, sig) | `+1.33 ± 0.13` (`+7.3%`, sig) | `-0.47 ± 0.08` (`-2.6%`, sig) | `-1.8 ± 1.4` (`-4.8%`, sig) | `+0.1 ± 2.1` (null) |
| **EXP-01 vs EXP-02** (Stealing Green vs NB Wave Alone) | `+15.8 ± 1.5` (`+24.8%`, sig) | `-22.4 ± 4.9` (`-5.8%`, sig) | `+0.97 ± 0.14` (`+5.0%`, sig) | `+1.38 ± 0.12` (`+7.9%`, sig) | `+4.3 ± 1.3` (`+12.5%`, sig) | `+5.3 ± 2.2` (`+8.1%`, sig) |
| **EXP-05 vs EXP-00** (Partial Stagger Alone vs Ref) | `-9.0 ± 2.5` (`-9.0%`, sig) | `-15.2 ± 4.8` (`-3.3%`, sig) | `+0.01 ± 0.03` (null) | `+0.05 ± 0.11` (null) | `+0.1 ± 0.3` (null) | `-0.2 ± 0.6` (null) |
| **EXP-02 vs EXP-05** (NB Wave Alone vs Partial Stagger Alone) | `-27.2 ± 2.5` (`-30.0%`, sig) | `-68.4 ± 4.7` (`-15.1%`, sig) | `+1.32 ± 0.13` (`+7.3%`, sig) | `-0.52 ± 0.12` (`-2.9%`, sig) | `-1.9 ± 1.3` (`-5.1%`, sig) | `+0.3 ± 2.0` (null) |
| **EXP-04 vs EXP-02** (Incremental TSP on top of Wave) | `-1.4 ± 1.5` (null) | `-0.8 ± 3.7` (null) | `-0.17 ± 0.13` (`-0.8%`, sig) | `+0.14 ± 0.08` (`+0.8%`, sig) | `+0.6 ± 0.4` (`+1.6%`, sig) | `+2.1 ± 0.4` (`+3.3%`, sig) |
| **EXP-06 vs EXP-04** (Incremental Stagger on top of Wave+TSP) | `-6.2 ± 2.2` (`-10.0%`, sig) | `-10.9 ± 6.5` (`-2.8%`, sig) | `+0.04 ± 0.14` (null) | `-0.01 ± 0.08` (null) | `+0.2 ± 0.2` (null) | `+0.1 ± 0.7` (null) |
| **EXP-08 vs EXP-07** (`1.25×` Stress Wave+TSP vs All Start Together) | `-47.5 ± 2.9` (`-25.3%`, sig) | `-100.7 ± 5.9` (`-17.0%`, sig) | `+1.27 ± 0.10` (`+7.0%`, sig) | `-0.36 ± 0.13` (`-2.0%`, sig) | `-0.1 ± 1.0` (null) | `+1.6 ± 1.2` (`+2.5%`, sig) |

`EXP-02` was also compared with 40 random offset plans (`results/offset_sensitivity_summary.json`). It loses fewer vehicle-hours than all 40 and fewer person-hours than 38. The `-4.8%` queue reduction is specific to `EXP-00`. All these contrasts use the published import; [their size depends on it](#import-sensitivity-and-attribution). See the [README](../README.md#does-the-result-depend-on-the-starting-offsets).

---

## Network correction (`v0.5 → v0.6`)

Up to `v0.5`, SUMO imported the Corredor ABD median north of `S08` as one-way northbound, and southbound trunk buses ran in the car lanes. OpenStreetMap leaves out the `oneway` tag there, and SUMO's default for `highway.busway` is one-way. `net/import/` changes that default. The map data and the correction are described in [SOURCES.md](../docs/SOURCES.md).

- **Same as before:** the number of trips and their departures, seeds, cycle, the `21` cross-street routes, the `6` turn routes, the car spines, and the signal plans at `S03`, `S04`, `S08` and `S10`. Offsets are the same except in `EXP-03`, which computes them from the signal plans.
- **Stage rule:** it changed in two ways. Southbound busway links now count as main road, as the northbound ones already did, and the two busway lanes may share a green at `S05`.
- **New signal plans:** `S01`, `S02`, `S05`, `S06` and `S07` have different lanes or links. `S09` has the same ones, and its plan changed because the southbound busway now counts as main road. Seconds of green per `150s` cycle, `v0.5 → v0.6`:

| Signal | Stages | Northbound cars | Northbound trunk buses | Southbound trunk buses |
|---|---:|---:|---:|---:|
| `S01` | `5 → 4` | `65.7 → 54.7` | `65.7 → 54.7` | not on this route |
| `S02` | `4 → 3` | `37.6 → 75.8` | `37.6 → 75.8` | `112.1 → 75.8` |
| `S05` | `6 → 6` | `52.6 → 57.4` | `28.6 → 37.4` | `34.8 → 37.4` |
| `S06` | `3 → 3` | `73.2 → 73.8` | `73.2 → 73.8` | `73.2 → 73.8` |
| `S07` | `4 → 4` | `58.2 → 58.9` | `82.8 → 83.6` | `82.8 → 83.6` |
| `S09` | `5 → 5` | `76.5 → 76.5` | `55.0 → 55.0` | `98.0 → 55.0` |

- **`S02`:** the two false northbound bus lanes crossed each other inside the junction, so each needed its own stage. With one lane the extra stage is gone.
- **`S05`:** northbound cars now get `8s` of all-red clearance instead of `3s`. Their path through the junction is `81 m`. `netconvert` cuts it in two and the topology script measures only the first piece, which was `20.4 m` in `v0.5` and is `77.0 m` now.
- **Southbound trunk route:** `3,205 m` instead of `2,773 m`. The extra 433 m come after `S09`, so whole-trip speeds do not compare with `v0.5`. Up to `S09`, `v0.5 → v0.6` with seeds `42..51`: `EXP-00` `12.4 → 15.2 km/h`, `EXP-01` `14.5 → 16.1 km/h`, `EXP-02` `15.5 → 14.7 km/h`. Time lost is counted against 40 km/h on the busway and 50 km/h in the car lanes, which alone takes about 17 person-hours (mid) off every `v0.6` scenario.
- **Northbound Gilda stop:** it moved about 59 m towards `S05` and is now 10.7 m from its GTFS point instead of 27.7 m. `netconvert` no longer splits that block, so the stop fits on a different edge.
- **`v0.5` results:** `results/v0.5/`, produced with the network at commit `68260f9`.

---

## Import sensitivity and attribution

`scripts/import_sensitivity.py` undoes the choices made by hand in the `v0.6` import, one row per run in [`results/import_sensitivity.csv`](../results/import_sensitivity.csv). It repeats five scenarios with 10 seeds (`42..51`), 250 runs in all. The [README](../README.md#what-holds-and-what-depends-on-the-import) gives the reason for each choice.

| Case | What is different from the published import |
|---|---|
| `no_s05_exception` | The two busway lanes may not share a green at `S05` |
| `s05_turns_only` | Only the 7 guessed turns at `S05` are removed; the other 23 stay |
| `neither` | Both of the above |
| `busway_not_main` | Southbound busway links do not count as main road |
| `buses_with_cars` | Attribution: published network and signals, but southbound trunk buses drive in the car lanes |

**Vehicle-hours lost**, seeds `42..51`: mean of `EXP-00`, then paired differences ± 95% CI

| Variant | `EXP-00` | `01` vs `00` | `02` vs `00` | `06` vs `00` | `01` vs `02` | `06` vs `01` | `04` vs `02` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `published` | `102.2` | `-21.7 ± 2.4` | `-36.7 ± 3.0` | `-46.0 ± 4.5` | `+15.0 ± 2.6` | `-24.3 ± 3.4` | `-1.8 ± 1.4` |
| `no_s05_exception` | `244.9` | `-9.3 ± 4.8` | `-1.7 ± 5.5` | `-26.5 ± 10.6` | `-7.6 ± 3.8` | `-17.2 ± 9.1` | `+3.8 ± 4.0` |
| `s05_turns_only` | `92.4` | `-11.1 ± 4.0` | `-23.9 ± 1.9` | `-30.5 ± 3.9` | `+12.8 ± 4.1` | `-19.4 ± 2.1` | `+1.9 ± 2.0` |
| `neither` | `251.8` | `-6.4 ± 5.5` | `-7.5 ± 6.9` | `-37.1 ± 6.2` | `+1.1 ± 10.2` | `-30.7 ± 8.6` | `+0.4 ± 5.3` |
| `busway_not_main` | `154.7` | `-27.7 ± 4.3` | `-34.9 ± 4.6` | `-69.9 ± 6.8` | `+7.1 ± 3.5` | `-42.2 ± 5.0` | `-3.5 ± 3.1` |
| `buses_with_cars` | `109.0` | `-23.8 ± 1.3` | `-43.1 ± 1.3` | `-52.4 ± 3.4` | `+19.3 ± 1.7` | `-28.6 ± 3.2` | `-1.1 ± 1.7` |

**Person-hours lost (mid)**, seeds `42..51`: mean of `EXP-00`, then paired differences ± 95% CI

| Variant | `EXP-00` | `01` vs `00` | `02` vs `00` | `06` vs `00` | `01` vs `02` | `06` vs `01` | `04` vs `02` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `published` | `469.5` | `-105.4 ± 7.3` | `-83.5 ± 7.5` | `-97.1 ± 12.1` | `-21.9 ± 9.1` | `+8.3 ± 12.2` | `+0.2 ± 4.6` |
| `no_s05_exception` | `669.0` | `-69.8 ± 10.4` | `-24.5 ± 13.4` | `-74.4 ± 20.8` | `-45.4 ± 11.6` | `-4.5 ± 18.7` | `-3.0 ± 13.5` |
| `s05_turns_only` | `483.0` | `-50.1 ± 8.1` | `+0.8 ± 8.4` | `-15.4 ± 7.5` | `-50.9 ± 10.2` | `+34.7 ± 5.3` | `-4.9 ± 12.4` |
| `neither` | `720.6` | `-36.4 ± 9.1` | `-50.7 ± 10.4` | `-113.2 ± 12.8` | `+14.3 ± 11.0` | `-76.8 ± 12.0` | `-11.5 ± 6.8` |
| `busway_not_main` | `543.0` | `-103.3 ± 16.3` | `-38.2 ± 16.1` | `-130.4 ± 13.5` | `-65.1 ± 10.1` | `-27.1 ± 11.1` | `-45.8 ± 10.3` |
| `buses_with_cars` | `535.4` | `-142.2 ± 19.9` | `-167.8 ± 16.5` | `-182.6 ± 17.0` | `+25.5 ± 12.1` | `-40.4 ± 12.7` | `-1.3 ± 9.0` |

None of the 250 runs had a collision or an unfinished trip. 23 had a teleport: 8 in `no_s05_exception`, 11 in `neither` and 4 in `busway_not_main`.

- **In every import case:** `EXP-01` and `EXP-06` lose less time than `EXP-00`, `EXP-06` loses fewer vehicle-hours than `EXP-01`, and pedestrians wait about 5 s longer with `EXP-01`.
- **Not in every case:** the savings of `EXP-02`, the order of the plans in person-hours, and the null result of bus priority (`EXP-04` vs `EXP-02`).
- **Attribution:** compare `published` with `buses_with_cars`. The order of `EXP-01` and `EXP-02` in person-hours changes with the bus lane. Against `v0.5`, the `EXP-00` baseline falls by `25.9 ± 4.0` vehicle-hours with the new network and signals alone, and by another `6.8 ± 1.9` with the lane. Up to `S09`, the lane makes southbound buses `77 ± 27 s` faster in `EXP-00` and `79 ± 11 s` slower in `EXP-02`. The likely reason is green time: at `S02` and `S09` the bus lane gets less of it than the southbound car lanes.
- **Not repeated here:** `EXP-03`, `EXP-05`, `EXP-07`, `EXP-08` and the random-offset test.

---

## Audit History (Three Rounds of Independent Read-Only Claude Opus 5.5 Reviews)

### Round 3 (`v0.4 → v0.5`, resolving Opus 5.5's `S1`, `M1–M3`, and `Minor 1–7`)
1. **Standard ITE red clearance + `S08` internal-pocket clearance (`S1`, `Minor 1`):** Replaced the `v0.4` yellow-subtracting all-red heuristic and unsourced `7.0s` overlap green with **standard ITE `(W + 4.5) / 11.0` red clearance** (without subtracting yellow: `5s` at `S01`/`S03`, `6–10s` at `S05`, `4–6s` at `S09` [6s max]), uniform `10.0s` assumed minimum vehicle green across all stages in a `150.0s` peak cycle, Stage-0 seeding of compatible arterial right-turn exits (`S08` link `22`), and a `3s` leading `internal_flush` clearance on joined cluster `S08`. Result: **`140/140` committed normal runs (`seeds 42..61`) finished with `0` teleports & `0` collisions**; across `140` fresh out-of-sample holdout runs (`seeds 62..81`), `138/140` were clean (`EXP-02 s67` `5 cm` mid-block nudge; `EXP-00 s81` same-lane diverge overlap inside `S03` during green — residual rate `~1–1.5%`).
2. **Realistic partial peak-out stagger + CRN on all demand inputs (`M1`, `Minor 7`):** Changed staggering to shift **`15%` of core-peak corridor departures** (20-seed mean `115.5` cars ≈ `9.8%` of corridor cars; `117` cars on seed 42, 15-min NB bins `[112, 203, 214, 111] → [144, 172, 182, 142]`, preserving a realistic residual peak) and assigned individual vehicle `(vid, route_id)` turn routes *before* staggering so demand inputs stay bit-identical per seed (unit-tested).
3. **100% TraCI-verified pure-signalized pedestrian routes (`M2`):** `scripts/build_network.py` now runs a live SUMO TraCI traversal filter keeping ONLY pedestrian routes that traverse `>= 1` signalized crossing of their claimed TLS and `0` unsignalized or foreign crossings (`15` verified routes across all `8` pedestrian-signalized intersections `S01, S03..S09`), guarded by a live TraCI unit test in `tests/test_simulation.py`.
4. **20-seed committed suite (`M3`, `Minor 3`):** Upgraded default committed runs from `10` to **`20` seeds (`42..61` = 180 runs)**, resolving the borderline TSP person-hour CI definitively (`EXP-04 vs EXP-02`: `0` speed gain for segregated NB ABD `[−0.09 ± 0.13 km/h, null]`; `−7.4 ± 2.0 h` veh-h and `−22.3 ± 9.2 h` mid pax-h driven by cars & mixed-lane SB buses, with `+2.5 ± 0.5s` pedestrian wait). Tightened `tests/test_simulation.py` to enforce standard ITE all-red durations, mandatory `ped_clear`, live TraCI pure-signalized ped traversal, and full route-preserving CRN.

### Round 2 (`v0.3 → v0.4`, Opus 5.5 items `N1–N7`)
Separated `EXP-05` (Stagger Alone) from `EXP-06` (Combined), eliminated the `154416243` jug-handle turn loop (`6` direct off-avenue exits across `5` junctions), added isolated-RNG CRN and true paired 95% Student-t CIs, refined TSP phase targeting, removed SB ABD headline hype, and synchronized stale docs.

### Round 1 (`v0.2 → v0.3`, Opus 5.5 items `C1–C7, S1–S8`)
Fixed reversed SUMO offset sign (`+travel_t % C`, verified live in TraCI), built DSATUR zero-foe 100%-coverage stages + CONTRAN Vol. V pedestrian walk/FDW clearance + `62 m` bus-bay setbacks, enabled `--collision.check-junctions true`, filtered off-avenue GTFS routes (`366/151/027EX1`), snapped stops to real `Parada Metropolitana` stations, added 15-min warm-up + `departDelay` + unweighted veh-h + 3-tier occupancy sensitivity + paired `1.25×` controls, and removed outcome-fitted test assertions.
