# Rule for the check of pull request #19, written before the new runs

Pull request: Tokens4Humanity/via-appia #19, head `ff1a60a73caf6914144f7c3cdd56cfec793d4caa`.
Simulator here: Eclipse SUMO 1.29.0 on Windows (the lock file pins 1.29.0.1, which has no Windows wheel).

## What I knew when I wrote this

I had read the pull request, its committed result files and its summary JSON.
I had run its 8 tests once (one live SUMO run, seed from the test).
The 160-run rerun of the pull request was in progress. It uses only the pull request's own settings.
I had made no run with a changed dwell time and no run with seeds 62 to 71.

## The one assumption I change

How long an ABD trunk bus stays at each station (dwell).
The pull request draws each dwell from uniform(16, 28) s, and lists "boarding queues extending bus dwell" as not modelled.
Dwell matters in two ways: it is the window in which a walker can still board, and three earlier dwells decide when a northbound bus reaches Paraíso inside the 150 s signal cycle.

I add a fixed number of seconds to every trunk-bus stop duration, at all four stations, both directions, warm-up buses included:

| Level | Added | Dwell range | Why |
| --- | ---: | ---: | --- |
| short | −8 s | 8 to 20 s | few riders, level boarding |
| control | 0 s | 16 to 28 s | the pull request's assumption, with new seeds |
| long | +15 s | 31 to 43 s | crowded rush-hour platform |

Nothing else changes. The demand, signal plans, SUMO options, stop logger and boarding evaluator are the pull request's code, imported unchanged.
The boarding evaluation uses the pull request's defaults: 4 walking speeds, 15 lead times, 5 lateness values, corridor lateness, self anchoring.

## Runs

- Seeds 62 to 71 (10 seeds). The pull request used 42 to 61.
- 3 dwell levels × 2 plans (EXP-00, EXP-02) × 4 S04 shifts (0, −30, −45, −75 s) × 10 seeds = 240 runs.
- 2 runs at a time, TraCI picks the port (the pull request's fixed ports are not used).
- Script: `dwell_check.py`. Before the 240 runs I make one plumbing run with seed 1 (`--smoke`), which is not part of the check.

## Pass rule

All differences are paired by seed, with a 95% Student-t range over the 10 seeds (the pull request's `_ci95`).
"Missed" is the pull request's overall missed percentage.

- **C1, the shorter walk is worse.** With the current S04 timing, in both plans, the West curb (45.7 m) misses more buses than the East sidewalk opposite the shelter (74.2 m), and the range of the difference excludes zero.
- **C2, no free lunch.** In neither plan is there an S04 shift (−30, −45 or −75 s) that does all three: lowers northbound East-curb misses with a range that excludes zero; does not raise southbound East-curb misses (mean not above zero, or range includes zero); does not raise total vehicle-hours (mean not above zero, or range includes zero).
- **C3, same best shift.** The shift with the largest mean cut in northbound East-curb misses is −45 s in EXP-00 and −75 s in EXP-02, as in the pull request.

A dwell level **holds** if C1, C2 and C3 are all met.
The control level is expected to hold. If it does not, that is a finding about seeds, not about dwell.
The pull request's headline **survives the dwell test** only if both the short and the long level hold.

## Fixed in advance

- No run is dropped. Runs with a teleport, a collision or an unfinished trip are kept and counted in the report.
- I also report, without a rule: missed percentage per route, the West route with the median signal synced (S03 only), and where northbound buses arrive inside the S04 cycle.
- If anything has to change after this file is hashed (a port, a crash fix), I will say exactly what.
