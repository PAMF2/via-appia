# One roundabout in Belo Horizonte: Paulo Piedade Campos and Nilo Antônio Gazire

A small roundabout in the Estoril neighborhood jams at rush hour, according to a local contributor. Is the roundabout the bottleneck, or is it the traffic signal on Avenida Barão Homem de Melo, about 100 m away?

**This is a first model, not a finding about the real street.** The road layout is mapped. Every traffic volume, turning share and signal timing is assumed. The next step is a count.

## What is observed

- **Layout:** OpenStreetMap, read on 2026-12-29 at 09:56 UTC. The roundabout has one lane and four arms, and a radius of about 7 m. The four ring segments are ways `221985789`, `701320263`, `701320264` and `701320265`.
- **Signal nearby:** the east arm runs about 60 m before it widens, and ends at the avenue's signal. Cars leaving the roundabout for the avenue northbound or for Rua Engenheiro Ocelo Cirino must pass it. Cars turning onto the avenue southbound use a slip road.
- **Way in from the avenue:** in the mapped turn rules, only southbound avenue traffic can enter Nilo Antônio Gazire here.
- **Jam at rush hour:** reported by a local contributor. No time, direction or count is recorded yet.

## What is assumed

`UNCALIBRATED ASSUMPTION` applies to all of these:

- 400 to 1,400 cars entering the roundabout per hour, half of them in the middle 20 minutes, plus 1,000 cars per hour in each direction of the avenue
- Two flow patterns. In `toward_avenue`, 65% of cars from the other three arms leave by the east arm. In `from_avenue`, half of all cars arrive by the east arm.
- Of the cars leaving east, 40% use the slip road and 60% need the signal
- A 100 s signal cycle with 30 s of green for Nilo Antônio Gazire
- Speeds of 40, 30 and 20 km/h on collector streets, local streets and the roundabout, where the map has no limit

## What the simulation shows

Each cell is the mean of 10 seeds with a 95% confidence interval. Changes are paired by seed. "Blocked" is the share of the hour in which stopped cars on the east arm reach back to the roundabout.

### Traffic heading to the avenue

| Cars per hour | Delay per car | Blocked | Change in total hours lost: +10 s side green | Change in total hours lost: no 20-minute peak |
|---:|---:|---:|---:|---:|
| 400 | 24 ± 1 s | 1% | +3.4 ± 0.3 | −0.3 ± 0.2 |
| 600 | 43 ± 8 s | 11% | +0.9 ± 1.3 | −2.8 ± 1.4 |
| 800 | 170 ± 28 s | 28% | **−18.7 ± 3.7** | **−27.2 ± 5.1** |
| 1,000 | 384 ± 38 s | 34% | **−42.9 ± 5.6** | **−28.1 ± 14.4** |
| 1,200 | 691 ± 68 s | 41% | **−96.8 ± 18.9** | −24.9 ± 25.7 |

### Traffic arriving from the avenue

| Cars per hour | Delay per car | Blocked | Change in total hours lost: +10 s side green | Change in total hours lost: no 20-minute peak |
|---:|---:|---:|---:|---:|
| 400 | 18 ± 1 s | 0% | +4.4 ± 0.3 | 0.0 ± 0.2 |
| 600 | 21 ± 1 s | 0% | +7.1 ± 1.2 | −0.2 ± 0.3 |
| 800 | 26 ± 2 s | 1% | **+17.8 ± 4.8** | −1.1 ± 0.8 |
| 1,000 | 42 ± 5 s | 2% | **+38.5 ± 6.1** | **−7.1 ± 2.1** |
| 1,200 | 104 ± 44 s | 6% | **+39.8 ± 21.8** | **−39.3 ± 23.2** |

- **With traffic heading to the avenue, the signal queue reaches the roundabout.** The south arm suffers most, because its cars yield to those already going around. More side-street green helps from about 800 cars per hour.
- **With traffic arriving from the avenue, the same change makes things worse.** The avenue has less green, and the cars turning into Nilo Antônio Gazire wait in that queue.
- **Direction matters more than the exact volume.** A count that records direction would show which case applies.
- **Spreading arrivals over the hour never clearly hurts.** This is an upper bound: it removes the 20-minute peak completely. A partial version, such as staggered school times, was not tested.

Avenue drivers pay for the extra side green. In the first pattern they lose about 7 s each. Rows for 1,400 cars per hour are in [`results/summary.json`](results/summary.json).

## Limits

- **No pedestrians, buses, motorcycles or parked cars.** Pedestrian delay is a core Via Appia measure, so no signal change should be recommended from this model.
- Cars that would come from the side street `Rua José Cláudio Resende`, the pharmacy, the fuel station or the school are not modeled separately. The side street `Rua Mário Coutinho` is left out.
- Cars do not change lanes to overtake. This avoids false side collisions in the slip-road junction, and may overstate the queue on the avenue.
- All 360 runs finished every trip with no collision. SUMO moved 22 stuck cars ("teleports"), all in the reference scenario: 8 at 1,200 cars per hour toward the avenue, and 7 each at 1,200 and 1,400 from it.
- The demand range was chosen after trial runs. A first full sweep was discarded because it put all southbound avenue cars in one lane. A test now guards against that.

## What to count

On a normal school-term weekday, count for one hour in 5-minute steps, during the jam:

1. cars entering from each of the four arms, and how many leave by the east arm
2. cars on Avenida Barão Homem de Melo in each direction
3. how long the signal's full cycle lasts, and how many seconds of green the side street gets
4. how often the queue from the signal reaches the roundabout
5. people crossing on foot

Do not record faces, license plates or individual trips. This model would be wrong about the signal if the roundabout jams while the east arm is moving freely.

## Reproduce

```bash
uv sync
uv run python src/build_network.py   # rebuild the network from the map extract
uv run python -m src.run             # 360 runs, about 10 minutes on 2 cores
uv run pytest -q
```

Map data © OpenStreetMap contributors, ODbL 1.0 (see [NOTICE](NOTICE)). Claude Opus 5.6 wrote the model, ran it and drafted this page.
