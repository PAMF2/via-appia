# Plan, written before any jam was measured

30 December 2026. When this was committed we had checked that the servers answer, looked at the file formats and
counted the detectors around each city. We had not computed a queue, a delay or a share for any place.

## Question

On a normal working day, what share of rush-hour drivers would have to travel at another time, or not by car, for the jam not to form?

## The idea being tested

A jam is a leftover. While a bottleneck is full it lets cars through at a steady rate, and the queue holds only the cars that came too early.
So the number of drivers to move is the size of the queue, not the size of the traffic. If the queue is small next to the traffic, few drivers matter.
It could also be false: a queue can be large, or so many bottlenecks can be close to full that a small change removes little.

## Data

Counts and speeds (or occupancy) from detectors in the road, only from sources open without an account.

- **Motorways, detectors close enough to see a whole queue:** ten English city regions (National Highways WebTRIS, 15 minutes, marker posts give the position):
  London, Birmingham, Manchester, Leeds, Sheffield, Bristol, Southampton and Portsmouth, Nottingham and Derby, Reading, Luton and Milton Keynes.
  Minneapolis–Saint Paul (Minnesota DOT, 30 seconds). Hong Kong main roads (one-minute snapshots). Two Californian districts, if the shared copies prove usable.
- **City streets, single points:** Montevideo, Recife, Paris and others if time allows. A point cannot show a queue, so these give hours above critical and only a rough share.
- UTD19 (40 cities) needs a signed agreement. It is left out.

Base days: Tuesdays to Thursdays of 5 to 21 March 2019 where the source reaches back that far. No day is dropped for having a big jam.

## Definitions, fixed now

- **Free speed:** the 85th percentile of the station's daytime speed on base days, at most 70 mph (113 km/h).
- **Jammed:** speed below 70% of free speed. Also run at 60% and 80%.
- **Queue in vehicles:** at each jammed station, density minus the density the same flow would have at free speed, times the road length the station stands for
  (half way to each neighbour, at most 1 km each way). Gaps are not filled.
- **One queue:** jammed stations and quarter-hours that touch each other on one carriageway on one day. Those under 30 minutes, or never above 20 vehicles, are counted in the delay but not studied one by one.
- **Served flow:** the flow at the front of the queue. **Arrivals** = served flow + growth of the queue.

## The two answers

1. **The right drivers move.** The fewest who must change: the largest size of the queue, divided by all drivers served while it lasts. Upper version: every growth of the queue added up.
2. **Anybody moves.** Arrivals are cut by the same share everywhere, the road keeps the measured served flow, and the queue is recomputed.
   We report the cut that removes half and 90% of the jam delay, for the typical day and for the worst day in ten.

We also report hours above critical, delay, and how far in time the moved trips go. Ranges come from resampling days and carriageways.

## The test against life

The curve of answer 2 is computed on March 2019 only. It must then predict the change in delay at the same stations when traffic really changed:
the May 2019 school break, August 2019, October 2020, March 2021 (lockdown), and March of 2022 to 2026.
The change in traffic is measured over 05:00 to 21:00, so cars held in a queue are still counted. Predictions are written to a file before the delays of those periods are computed.

- **It passes** if its typical (median) error in the remaining delay is less than half the error of both simple rules: "delay falls by the same percentage as traffic" and "delay does not change".
- **It fails** if it does no better than either rule, or if it is wrong in the same direction in more than three quarters of cases. Both are reported.

The years after 2021 also show whether the gain lasted.

## What would change our mind

A share above 20% in most cities would mean the "few cars" idea is wrong. A failed test would mean the curves cannot be used for planning.

## Known limits, before starting

Motorways are not streets. Detectors do not see trips, only cars passing. Removing one queue can send cars faster to the next; with a uniform cut the next one never receives more than it does today, as long as capacity stays the same.
Crashes and roadworks cause queues that have nothing to do with too many cars; they are included, because drivers sit in them.
Sister studies in this project look at school holidays on English motorways and Paris streets, at the Paris ring road limit and at closed roads. This one uses their results and does not repeat them.

## Added after seeing the traffic of later periods, before seeing any of their delays

On school breaks traffic from 05:00 to 21:00 went up, not down, because the middle of the day fills while the rush empties. One number for the whole day cannot describe that.
We keep the test as planned and add a second version: each carriageway gets its own change in traffic for each rush (05:00 to 11:00 and 14:00 to 20:00), applied to its own queues.
Both versions are written to `predictions.csv` and judged by the same rule. The planned version stays the main one.

Correction, same day: the definition of the second version was committed before the check, but the script that writes its numbers stopped on a missing key, so `life.py check` printed the measured delays first.
The key was then added and nothing else changed. The planned version was not affected.

## Result of the planned test: it failed

Neither version beats the simple rules. Median error in the remaining delay: planned curve 0.54, by carriageway and rush 0.36, "same percentage" 0.35, "no change" 0.33.
The direction is clear. When traffic really fell, jams shrank much less than the arithmetic says: in October 2020 rush traffic was down 14% and 20% of the delay was left, not 3%.

## Second test, written before opening any of its data

We now fit one number and test it on data nobody here has looked at.

- **Damping.** A road behaves as if only a part of the cut counted: remaining delay = curve(damping x cut). On October 2020, March 2021 and March 2022 in England the best damping is **0.35** (0.30 to 0.40 are about as good). It is fixed at 0.35.
- **Rival.** A plain power law, remaining delay = (traffic ratio)^8.5, fitted on the same data. If it does as well, the curves of single cities add nothing.
- Traffic is now rush traffic: vehicle-kilometers from 06:00 to 10:00 and 15:00 to 19:00 at the matched detectors.
- **New data:** Minneapolis-Saint Paul in every period (another country, another agency, another kind of measurement); England in June 2019, October 2019, July 2020, September 2020, May 2021 and October 2021.
  June and October 2019 are placebos: traffic should be nearly the same, so they show how much delay moves for other reasons.
- **It passes** if, over all new city-periods outside the placebos, the median error is smaller than for both simple rules, the pooled remaining delay is within 0.15, and errors are not on one side in more than three quarters of cases.

## Third test: city streets in Berlin, written before computing anything from its files

Berlin publishes hourly counts and speeds for about 250 points on streets and city motorways, 2015 to 2024. We had read the first four lines of one file.
The power law fitted on English motorways, (traffic ratio)^8.5, is applied unchanged to rush hours (07:00 to 10:00, 15:00 to 19:00), Tuesdays to Thursdays, in 13 later months against March 2019.
Single points cannot show a queue, so delay is per kilometer at the point. Hourly averages hide short jams. If streets follow another curve, motorway numbers must not be used for streets.

## Fourth test: streets of Montevideo, written before computing anything from its files

Tourism Week closes schools and many offices. In 2026 it began on Monday 30 March, inside the March file. We had read the first two lines of each file.
Monday and Tuesday of that week are compared with the same weekdays in the three weeks before, at every camera lane with complete rush hours (07:00 to 10:00, 16:00 to 20:00).
The placebo treats the week before as if it were the holiday. We expect streets to respond less than motorways, as in Stockholm, where 22% fewer cars took away a third to a half of the delay.
We would be wrong if delay fell as the motorway law says. Two days are few, and the result will be read as one case.

## Slip in the second test, 30 December 2026, 15:57 UTC

`halve.py` was meant for England. Run while Minnesota was still downloading, it also read October 2020 and the first day or two of March 2021 there, before their predictions were committed.
We saw only the pooled fit move (half the delay at 6.1% instead of 7.0%), not the Minnesota values. The files were restored and the script now leaves Minnesota out.
The predictions for Minnesota use the constants frozen above (0.35 and 8.5), so the slip cannot change them.

## Change after an independent review

The first headline pooled all years into one driver in 14. That hid that the link disappears from 2023 on. Both groups are now reported apart, and the page shows the spread of real cases instead of the uncertainty of the fit.

## What the later years in Minnesota will tell, written before downloading them

March of 2022 to 2026 in Minneapolis-Saint Paul is not downloaded yet. Its predictions will be committed before its delays are measured, with the same constants.
If traffic there is lower and the delay stays near the 2019 level, the break after 2022 is not only English. If the delay follows the rule, the cause is likely to be in England or in our English detectors.
If traffic is within 2% of 2019, Minnesota cannot tell.
