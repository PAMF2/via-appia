# Timing the crossings for slower walkers

The published plans (`EXP-00..08`) work out the flashing red of every crossing for someone who walks at `1.1 m/s`.
Many older people walk more slowly.
This test asks what a slower pace means at each signal, and what it costs the avenue to give more time.

Open [`web/crossing.html`](../web/crossing.html) in a browser to pick a pace and a signal.
The numbers are in [`results/walking_speed_summary.json`](../results/walking_speed_summary.json) and the runs are in [`results/walking_speed_runs.csv`](../results/walking_speed_runs.csv).

## What we found

**1. The pedestrian signal runs out first. Cross traffic comes later.**
After the flashing red, the plan keeps everyone waiting for the yellow and the all-red.
On foot, this is a steady red, and it is 6 to 13 s long wherever cross traffic follows directly.
Because of it, someone who steps off at the very end of the walk signal is across before cross traffic gets green at `0.68 m/s` or faster, at all 34 crossings.
Below that pace, the tightest place is `S07`.
At `0.75 m/s` there, that person still has `3.9 m` to go when the flashing red ends, and reaches the other side `1.9 s` before cross traffic gets green.
Someone who steps off when the walk signal starts is across before the flashing red ends.

**2. Giving more time costs drivers and bus passengers more than it costs people on foot.**
We timed every crossing for `0.9 m/s` instead of `1.1 m/s` and ran the same hour with the same 20 seeds.

| Extra time with crossings timed for `0.9 m/s` | `EXP-00`, all signals start together | `EXP-02`, green wave |
|---|---:|---:|
| Each car, time lost per trip | `+38.5 ± 5.2 s` | `+19.8 ± 3.5 s` |
| Each bus passenger, time lost per trip | `+53.8 ± 10.1 s` | `+37.6 ± 3.5 s` |
| Each person on foot, mean wait | `+0.4 ± 0.4 s` | `+1.2 ± 0.4 s` |

These are means of the seed-by-seed difference with 95% Student-t intervals.
The wait on foot in `EXP-00` is too small to tell from zero.

The bus figure depends on one crossing at `S09`.
The network draws it at a slant, `32.4 m` long, but it is `14.2 m` long on [OpenStreetMap](https://www.openstreetmap.org/way/754423611).
We repeated the runs with that crossing timed for its length on the map:

| Extra time, with the `S09` crossing timed for the map | `EXP-00` | `EXP-02` |
|---|---:|---:|
| Each car, time lost per trip | `+37.6 ± 4.5 s` | `+17.3 ± 2.5 s` |
| Each bus passenger, time lost per trip | `+31.9 ± 6.8 s` | `+21.5 ± 6.3 s` |
| Each person on foot, mean wait | `+0.8 ± 0.4 s` | `+1.4 ± 0.5 s` |

The car cost barely moves, but the bus cost falls by about two fifths.
Read the bus cost as a range until the network is fixed.
In all 160 runs every trip finished and there were no collisions.
Five runs had a teleport: one with the network as drawn and four with the `S09` crossing timed for the map.

**3. The 150 s cycle has room for `0.9 m/s`, but not for `0.8 m/s`.**
The table shows the shortest cycle, in seconds, that keeps every minimum green, clearance, yellow and all-red.
Bold cycles do not fit in 150 s.

| Signal | `1.2 m/s` | `1.1 m/s` | `1.0 m/s` | `0.9 m/s` | `0.8 m/s` | `0.7 m/s` |
|---|---:|---:|---:|---:|---:|---:|
| `S01` | `100` | `103` | `107` | `111` | `114` | `122` |
| `S02` | `65` | `65` | `65` | `65` | `65` | `65` |
| `S03` | `74` | `74` | `76` | `78` | `78` | `83` |
| `S04` | `34` | `34` | `35` | `36` | `36` | `38` |
| `S05` | `138` | `141` | `144` | `148` | **`151`** | **`159`** |
| `S06` | `53` | `53` | `55` | `57` | `57` | `61` |
| `S07` | `75` | `76` | `77` | `79` | `80` | `83` |
| `S08` | `63` | `64` | `66` | `69` | `70` | `75` |
| `S09` | `118` | `121` | `128` | `135` | `140` | **`154`** |

`S05` is the limit.
At `0.9 m/s` it has 2 s to spare.
`S02` has no crossing on the map.
The slanted crossing inflates `S09`.
Timed for the map, it needs `104 s` at `1.1 m/s`, `115 s` at `0.9 m/s` and `128 s` at `0.7 m/s`.

## Where the walking speeds come from

- **Older people in São Paulo.**
  In a probability sample of 1,191 people aged 60 or over, measured in 2010, `95.7%` walked more slowly than `1.1 m/s` and `69.7%` more slowly than `0.9 m/s`.
  Source: Duim, Lebrão, Duarte and Antunes, [*Innovation in Aging*, 2017](https://doi.org/10.1093/geroni/igx004.3170) (abstract, free to read at [Europe PMC](https://europepmc.org/article/PMC/PMC6184423)).
  The full paper, in the [*Journal of Transport & Health*](https://doi.org/10.1016/j.jth.2017.02.001), is not open access and we have not read it.
  The average of `0.75 m/s` (`2.7 km/h`) comes from a [report by the research agency FAPESP](https://agencia.fapesp.br/in-sao-paulo-978-of-the-elderly-cant-cross-streets-in-time-for-traffic-lights/25343).
- **The national manual.**
  [CONTRAN's signal manual, Volume V, 2022](https://www.gov.br/transportes/pt-br/assuntos/transito/arquivos-senatran/docs/copy_of___05___MBST_Vol._V___Sinalizacao_Semaforica.pdf), page 78, sets the flashing red as a reaction time plus the crossing length divided by the walking speed.
  It says the usual values are `1.0 s` and `1.2 m/s`.
  Where people with reduced mobility cross often, or people are seen to walk more slowly, it asks for values measured on site.
- **The traffic code.**
  [Article 70](https://www.planalto.gov.br/ccivil_03/leis/l9503compilado.htm) gives people who have not finished crossing the right of way, even after the signal changes.

## Limits

- Car and pedestrian volumes, signal timings and bus occupancy are assumptions, as in the rest of this study.
  Bus passengers are weighted at 70 per northbound trunk bus, 40 southbound and 35 on other buses.
  The summary also has the low and high tiers.
- Only the signal times change.
  The people simulated on foot keep SUMO's usual pace, so the simulation measures the cost of the plan and says nothing about crashes.
- Crossing lengths come from the simulated network, which counts lanes of 3.2 m.
  Nobody has measured them on the street.
- The slanted crossing at `S09` is still walked at its full 32.4 m in the simulation.
  The second table changes only its signal time.
- The study adds no reaction time to the flashing red.
  A person who hesitates for 1 s has 1 s less than shown.
- The 150 s cycle is the study's own choice.
  Page 79 of the manual says a cycle should usually stay within 120 s, and at `S05` even `1.2 m/s` does not fit in that.
- Every number belongs to this version of the road network.
  If the network or the signal plans change, run the script again.

## Reproduce

```bash
uv run python scripts/walking_speed.py             # 160 runs, then the summary and the page data
uv run python scripts/walking_speed.py --summary   # Only the summary and the page data
uv run pytest -q tests/test_walking_speed.py
```

On the network as drawn, the 40 runs at `1.1 m/s` repeat the published runs of `EXP-00` and `EXP-02`.
The test checks that they are equal, so a change to the network or the plans shows up there.
