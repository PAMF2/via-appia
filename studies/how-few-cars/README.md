# How many drivers must move before the jam is gone?

Via Appia asks whether traffic jams can end without new roads. This study asks how much would have to change. It measures queues with road detectors in eleven metropolitan areas, and compares seven years of real changes in traffic in nine English regions.

**In 2020 to 2022 it took few: half of the time lost in English motorway jams was gone when rush-hour traffic was 4.6% lower (range 3.7% to 8.3%). That is one driver in 22. By 2023 the jams were back, although traffic was still about 5% lower. We do not know why.**

All years together give one driver in 14 (7%, range 4% to 11%). That average hides two periods that behave differently, and from 2023 on there is no clear link. **No city can count on 5% or 7% being enough today.** Two of the three street networks we looked at suggest 13% to 29%, if the curve has the same shape there. Berlin showed no pattern.

[![The page: a city, a day, a slider and the queue shrinking](figures/page.png)](web/index.html)

Open [`web/index.html`](web/index.html) in a browser. Pick a city and drag the share of trips that move. It works offline and on a phone.

## Who can use this

- **A city or road agency, as a rough first screen.** How many rush-hour trips would this measure move? One that moves 1% is unlikely to show against ordinary weather and crashes. One that moves 7% may or may not end half of a jam. We have no result for single roads. Try it, and count cars and delay at the same detectors before and after.
- **An employer or school that sets the hour people arrive.** Our arithmetic suggests that fifteen minutes does little, because jams last hours, and that an hour does more. One employer alone will not shorten a queue.

## What we measured

<!-- cities -->
| City region (motorways and main roads) | Hours lost in a day | Minutes lost per driver | The queue itself, % of drivers [95% range] |
| --- | --- | --- | --- |
| London, west | 13,000 | 5.0 | 3.8 [3.2 to 4.7] |
| Birmingham | 11,000 | 3.5 | 3.7 [3.0 to 4.6] |
| Manchester | 7,000 | 3.3 | 3.2 [2.2 to 5.4] |
| Leeds | 5,200 | 2.7 | 3.4 [2.7 to 4.2] |
| Sheffield | 1,000 | 2.1 | 3.8 [2.9 to 4.8] |
| Bristol | 1,300 | 2.0 | 3.0 [2.6 to 3.8] |
| Southampton-Portsmouth | 1,400 | 2.7 | 4.3 [2.4 to 6.0] |
| Nottingham-Derby | 1,300 | 3.3 | 3.9 [2.6 to 5.7] |
| Luton-Milton Keynes | 4,400 | 5.0 | 5.4 [4.4 to 6.4] |
| Minneapolis-Saint Paul | 18,000 | 3.4 | 3.4 [2.8 to 4.1] |
| Hong Kong | 7,000 | 1.7 | 1.9 [1.5 to 2.5] |
<!-- end -->

"The queue itself" is the largest number of cars stuck at once, divided by all drivers who pass while the jam lasts. It is small: 2% to 5%. In simple queue arithmetic, the jam would not form if exactly those drivers chose another hour. Nobody can pick them, and that arithmetic failed the first test below, so read this as the size of the queue and not as a plan.

London here means 12 km around Heathrow (M25, M4). The base is Tuesdays to Thursdays, 5 to 21 March 2019. Hong Kong is 12 to 14 March 2024. Reading had only four usable detectors and is left out.

## What happened when cars really left

![Change in traffic against jam delay left](figures/life.png)

<!-- life -->
| Period, against March 2019 | Rush traffic, English regions | Jam delay left [95% range] |
| --- | --- | --- |
| May 2019, school break | −1% | 108% [62% to 148%] |
| June 2019 | −2% | 137% [115% to 157%] |
| August 2019 | −1% | 104% [81% to 116%] |
| October 2019 | +1% | 99% [82% to 115%] |
| July 2020 | −21% | 10% [5% to 15%] |
| September 2020 | −10% | 16% [9% to 22%] |
| October 2020 | −14% | 20% [10% to 33%] |
| March 2021 | −22% | 15% [8% to 26%] |
| May 2021 | −7% | 49% [32% to 66%] |
| October 2021 | −5% | 47% [28% to 68%] |
| March 2022 | −5% | 68% [51% to 79%] |
| March 2023 | −5% | 127% [108% to 143%] |
| March 2024 | −5% | 92% [68% to 124%] |
| March 2025 | −1% | 86% [75% to 96%] |
| March 2026 | −2% | 97% [80% to 124%] |
<!-- end -->

The two groups of years do not agree:

| Periods, nine English regions | Cut that goes with half the delay | Error of "nothing changes" that the rule removes | Median delay left after cuts of 3% to 6% |
| --- | --- | --- | --- |
| July 2020 to March 2022, seven periods | 4.6% (3.7 to 8.3) | 80% | 0.36 (7 cases) |
| March 2023 to March 2026, four periods | none can be fitted | 0% | 0.84 (11 cases) |
| All eleven | 7.0% (3.9 to 11.4) | 59% | 0.81 (18 cases) |

- **The rule** is that delay left = (traffic ratio) to a power, fitted by the smallest error in hours. Other ways to fit give 4.1% to 6.6% for the first group and 4.7% to 9.4% for all.
- **We chose the all-years fit for the slider after seeing the results,** because it is the more cautious one. The ranges come from drawing periods and regions again. They do not cover the difference between the two groups.
- **Leaving out any one region or period** moves the all-years number between 5.8% and 7.8%. Calling a road jammed at 60% or 80% of free speed instead of 70% gives 6.7% and 7.2%.
- **The medians rest on few cases.** Adding up all the hours instead, 62% of the delay was left after cuts of 3% to 6% up to 2022, and 96% from 2023. The gap is smaller but still there.
- **We do not know why the later years differ.** Roadworks, other habits and other traffic mixes are guesses we did not test.

The shaded range on the page is what really happened: 8 of 10 real cases with a similar cut. For a cut of 7% it runs from 24% to 123% of the delay. It is smoothed over nearby cuts, and it includes 13 results from 2019. When each period was left out while drawing it, 66 of 90 results fell inside.

### City streets

| Place | Traffic | Delay left | Cut for half the delay, if the curve has the same shape |
| --- | --- | --- | --- |
| Stockholm charge, morning, 2006 ([paper](https://f.hubspotusercontent30.net/hubfs/4056033/The%20Stockholm%20congestion%20charging%20trial%202006%20Overview%20of%20effects.pdf)) | −18% across the cordon | two thirds on main roads | 29% |
| Stockholm charge, evening | −23% | half | 23% |
| Montevideo, first two days of Tourism Week 2026 (ours) | −25% | 25% (23 to 27) | 13% |
| Berlin, 13 months from 2019 to 2024 (ours) | −2% to −26% | 86% to 196% | no pattern |

In Montevideo the week before served as a placebo: traffic +0.1%, delay left 94%. In Berlin delay per kilometer rose by about half in May and September 2019, with 2% less traffic, so that test says little beyond "do not use motorway numbers for streets". The last column assumes a power law, as on motorways.

## Would shifting hours do it?

If one rush-hour driver in ten moves away from the middle of the jam, this much delay is left. It is arithmetic on measured queues with the same rule as the slider, so the warning about later years applies. Nobody has tested it here.

<!-- shifts -->
| Moved by | 15 min | 30 min | 60 min | 90 min | Not by car |
| --- | --- | --- | --- | --- | --- |
| Middle city | 81% | 67% | 50% | 44% | 35% |
| Lowest to highest | 66% to 88% | 48% to 78% | 30% to 68% | 29% to 61% | 22% to 51% |
<!-- end -->

## Which measures reach that share?

| Measure | What was measured | Who gained, who paid | Evidence |
| --- | --- | --- | --- |
| Charge to enter the center | Stockholm 2006: cars across the cordon −22%, delay on main roads −1/3 in the morning and −1/2 in the evening. [New York 2025](https://www.nber.org/digest/202506/impact-new-york-citys-congestion-pricing-program): average speed in the zone +15% | Gained: drivers who still go, bus passengers. Paid: drivers who cross | Strongest here. Stockholm: same months a year apart, traffic came back when the trial stopped, and the later permanent charge [kept its effect for five years](https://ideas.repec.org/p/hhs/ctswps/2012_003.html) (abstract). New York: compared with five other cities, working paper |
| Give a street to buses | [New York, 14th Street, 2019](https://nyc.streetsblog.org/2019/12/18/mayor-finally-takes-his-busway-victory-lap-highlighting-need-for-more-car-free-transit-routes): bus trips 22% to 47% shorter, weekday passengers +24% | Gained: bus passengers. Paid: drivers on side streets, 0 to 3.4 minutes | Fair. Before and after, paid for by the city, read in a news report |
| Pay drivers to avoid the rush | [Spitsmijden](https://swov.nl/en/publicatie/spitsmijden-effects-rewards-summary), A12 to The Hague: 340 drivers cut their rush-hour driving by half over 50 working days | Gained: the drivers paid. Paid: the public | Fair for behavior, none for jams. Read only as a search summary |
| Start work later | [Honolulu 1988](https://its.uci.edu/research_products/working-paper-using-longitudinal-methods-for-analysis-of-a-short-term-transportation-demonstration-project): about 3,500 public workers started 45 minutes later for four weeks. Trips less than 10% shorter | Gained: mostly people who did not change. Some who did had longer trips | Good: 2,000 workers asked four times and trips timed on the road. Abstract, with the first two numbers from a search summary |
| Coordinate traffic lights | [Santo André](../../simulations/santo-andre-pereira-barreto/README.md), this project's own study by [@patrickpassosb](https://github.com/patrickpassosb): time lost −27%, and −7% to −39% against 40 random plans. [Boston](https://www.boston.gov/node/16381291): delay −13.5% at retimed junctions. [São Paulo 2013](https://www.cetsp.com.br/media/255312/nt%20230.pdf): bus times −2% over the day, −23% outbound in the evening, +8% outbound in the morning | Gained: the main road. Side streets and people on foot can pay | Mixed. Santo André is a simulation with assumed counts. Boston names no comparison group. São Paulo alternated old and new plans |
| Lower the speed limit | [Paris ring road, 70 to 50 km/h, 2024](https://www.paris.fr/pages/boulevard-peripherique-une-etude-met-en-evidence-les-effets-positifs-de-ses-transformations-29772): jams −16%, crashes −17%, slightly fewer cars | Gained: neighbors, 2.6 dB less noise at one gate. Paid: drivers at night | Weak for jams. The city's own summary, one winter against the one before, no other roads compared |
| Close a road | [Five model networks](../closing-roads/README.md): 0 to 6% of single closures helped, the best by 0.21% | Usually some trips get longer | A model, not a measurement: no queues, no lights, same number of trips. Do not expect it to help |

In what we read, only the charge moved more than 7% of cars, kept them moved and shortened measured delays. This was a brief search and not a systematic review.

## Tests, including the ones that failed

The [plan](PLAN.md) was committed before any jam was measured, and each prediction file was committed before the delays it predicts, except Berlin. `PLAN.md` records two more slips.

1. **Plain arithmetic failed.** A queue is a leftover, so arithmetic says a cut of 2% to 4% halves it. Real jams shrank much less. Over 79 city-periods the median error was 0.54 of the delay. Saying "nothing changes" had 0.33.
2. **One correction, then new data.** Roads behaved as if about a third of the cut counted (0.35). The unseen English periods passed, narrowly: 36 city-periods from 2020 and 2021. The median error was 0.17, against 0.67 for "same percentage" and 0.81 for "nothing changes". Pooled, 30% of the delay was left and the rule said 39%. It was too high in 26 of 36 cases (72%; the limit was 75%). Two things weaken this. A plain power law had the same median error (0.17), though it was too high in 78% of cases, so the curves of single cities add little. The uncorrected arithmetic, which had failed before, had a lower median error here (0.11), though its pooled answer was worse (12%). In the two placebo periods of 2019 "nothing changes" was the better guess. None of these periods is later than 2021, so this pass says nothing about today. Minnesota agreed in direction: with 18% less traffic in October 2020 and 19% less in March 2021, 10% and 6% of the delay was left. The rule said 16% both times. We are still collecting its later years.
3. **Berlin streets failed**, as above. The prediction and the result were first committed in one file, one commit after the plan. The rule was frozen before.
4. **Montevideo streets responded less than the motorway rule says**, as expected: 25% of the delay left where the rule says about 7%.

The slider uses the same correction fitted again on all English periods, 0.38 (0.18 to 0.58). That fit has seen the data on the chart.

## What this cannot tell you

- Detectors count cars, not trips, people or reasons.
- Three days are a small sample. Two weeks in the same March of 2019 differ in delay by up to 20%, and June 2019 had 37% more delay with 2% less traffic.
- The pandemic changed more than the number of cars: when people drove, how many trucks were on the road, how fast people drove.
- Removing one queue can send cars sooner to the next one.
- Eleven regions with open data are not all cities. None is in Brazil.

## Run it

```bash
pip install numpy
cd studies/how-few-cars
python -m unittest                 # offline, seconds
python england.py sites && python england.py days    # downloads; also minnesota.py, hongkong.py, berlin.py, montevideo.py
python halve.py && python report.py && python export_web.py
```

`life.py predict`, `check`, `predict2` and `check2` repeat the first two tests. Downloads come to about 1 GB and Minnesota takes about two hours. Files are kept in `cache/`, which is not in the repository.

| Data | Terms |
| --- | --- |
| [National Highways WebTRIS](https://webtris.nationalhighways.co.uk/) | Contains public sector information licensed under the Open Government Licence v3.0 |
| [Minnesota Department of Transportation](https://data.dot.state.mn.us/) | Open download, no license stated. Only derived numbers are copied here |
| [Hong Kong Transport Department](https://data.gov.hk/) | data.gov.hk terms, free reuse with credit |
| [Intendencia de Montevideo](https://catalogodatos.gub.uy/) | Open data license of Uruguay |
| [Digitale Plattform Stadtverkehr Berlin / Verkehrsdetektion Berlin](https://daten.berlin.de/) | Data licence Germany, attribution, version 2.0 |

UTD19, a set of 40 cities, needs a signed agreement, so it is not used. Madrid and Taiwan could not be reached.

Fonts come from the Santo André page. Code is [Apache 2.0](../../LICENSE).
