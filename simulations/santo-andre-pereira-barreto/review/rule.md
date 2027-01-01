# Rule for the check of pull request #20, written before the new runs

Pull request: Tokens4Humanity/via-appia #20, head commit `1199537d0b241132a0887568d81fe531603999e4`.
Script used: the pull request's own `scripts/bus_priority_threshold.py`, unchanged, called from `review/check.py`.

## What I had already seen when I wrote this

- The committed result files and the report of the pull request.
- Two timing runs of committed rows (`1.0x_EXP04` seed 42 and `1.25x_PTSP_L3` seed 49). Each took about 90 seconds. I looked at five numbers of them, and they matched the committed rows.
- My analysis code applied to the **committed** rows. It gives the pull request's numbers: break-even 16.6 and no clear load at normal rush, 4.7 and 12 passengers at heavy rush.
- No run with a new seed and no run with changed volumes.

## Part 1: rerun of committed rows (a subset)

The full sweep has 420 runs. At about 90 seconds per run and two at a time it needs about five hours here, so I rerun 54 rows:

- the four baseline scenarios (`1.0x_EXP02`, `1.0x_EXP04`, `1.25x_EXP02`, `1.25x_EXP04`) with seeds 42, 47, 49, 54 and 61 (first, the two seeds where the pull request reports a teleport, middle, last): 20 rows;
- all 17 person-weighted scenarios with seeds 42 and 49: 34 rows.

A row matches when all 57 columns are equal as text to the committed `results/bus_priority_threshold_runs.csv`. I also compare the number of recorded triggers per `EXP04` run with the committed triggers file. I run the pull request's tests once.

Known difference before starting: the lock file pins `eclipse-sumo 1.29.0.1`, which has no Windows build. I use `eclipse-sumo 1.29.0` on Windows with Python 3.12, `traci 1.29.0`, `sumolib 1.29.0`. Each run gets a free port instead of the fixed `18500 + i`.

## Part 2: the assumption I test

**The pull request makes avenue cars and side-street cars grow together.** Its "heavy rush" is every car volume times 1.25. Its headline depends on that step: the break-even falls from 16.6 passengers per bus (not reliable) to 4.7 (clear from 12 passengers). The report does not say which of the two volumes causes this. On a real street they do not have to grow together.

New runs, all with **seeds 62 to 81** (20 seeds the pull request did not use), for no priority (`EXP-02`) and always-on priority (`EXP-04`):

| Name | Avenue cars (NB 640, SB 540) | Side-street cars (760) |
| --- | ---: | ---: |
| `both_1.0` | × 1.0 | × 1.0 |
| `both_1.25` | × 1.25 | × 1.25 |
| `avenue_1.25` | × 1.25 | × 1.0 |
| `side_1.25` | × 1.0 | × 1.25 |

4 volumes × 2 policies × 20 seeds = 160 runs. Buses, pedestrians (240 per hour), signals and the network stay as in the pull request. The volumes are changed by setting the three base constants in `src/demand.py` at run time, with the scale left at 1.0. For `both_1.25` this gives the same car counts as the pull request's 1.25 (800, 675, 950).

Measures, same as the pull request, paired by seed, `EXP-04` minus `EXP-02`, 1.3 people per car, 95% range from Student's t with 19 degrees of freedom:

- bus-minutes saved (ABD northbound + ABD southbound + route 196);
- cost to the others: side-street car delay × 1.3 + pedestrian delay, in person-minutes;
- break-even load = cost ÷ bus-minutes saved (none if the saving is zero or negative);
- lowest whole load from 1 to 200 where the 95% range of (cost − load × saving) is below zero and stays below zero up to 200.

### The rule

- **R1, normal rush repeats:** in `both_1.0`, the 95% range of bus-minutes saved includes zero. (The pull request says there is no reliable break-even at normal rush.)
- **R2, heavy rush repeats:** in `both_1.25`, the 95% range of bus-minutes saved is above zero, **and** the lowest load with a clear gain exists and is 24 passengers or fewer. (The pull request says 12. I allow twice that for new seeds. The number 24 is my choice.)
- **R3, which volume matters** (a reading, fixed now, not a pass or fail): I look at whether the 95% range of bus-minutes saved is above zero in `avenue_1.25` and in `side_1.25`.
  - only in `avenue_1.25`: the heavy-rush saving comes from avenue cars;
  - only in `side_1.25`: it comes from side-street cars;
  - in both: either volume alone is enough;
  - in neither: the heavy-rush result needs both volumes to grow together, or it does not repeat (see R2).

The pull request's headline **holds on new seeds** only if R1 and R2 both hold. If R2 fails I say so first. I report all four lines whatever they show.

I will not change the seeds, the volumes, the measures or the number 24 after seeing results. If a run fails for a technical reason (a port, a crash) I rerun the same run and say so. Teleports, collisions and unfinished trips are counted and reported, not removed.

## What this will not check

The network against the real street, the signal plans, the pedestrian volume, the bus headways, the person-weighted rule (`P-TSP`) on new seeds or new volumes, the figures and the web page.
