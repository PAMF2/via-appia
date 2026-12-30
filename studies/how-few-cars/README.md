# How many drivers must move before the jam is gone?

Via Appia asks whether traffic jams can end without new roads. This study asks how much would have to change. It uses road detectors in eleven metropolitan areas, two sets of city streets and seven years of real changes in traffic.

**On motorways, about one rush-hour driver in 14 to lose half of the jam (range: one in 26 to one in 9). To lose nine tenths of it, about one in 5 (one in 8 to one in 3). City streets need more. Jams came back when the drivers did.**

[![The page: a city, a day, a slider and the queue shrinking](figures/page.png)](web/index.html)

Open [`web/index.html`](web/index.html) in a browser. Pick a city and drag the share of trips that move. It works offline and on a phone.

## Who can use this

- **A city or road agency choosing between a lane and a measure that moves trips.** The question becomes: does this measure move 7% of rush-hour traffic on this road, and keep it moved? Count cars and delay at the same detectors before and after.
- **An employer or school that sets the hour people arrive.** Fifteen minutes does little, because jams last hours. An hour does more. One employer alone will not shorten a queue.
- **Anyone checking a promise.** A plan that moves 1% of cars will not end a jam. On this evidence it cannot be told apart from ordinary weather and crashes.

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
| Minneapolis-Saint Paul | 19,000 | 3.5 | 3.3 [2.8 to 3.9] |
| Hong Kong | 7,000 | 1.7 | 1.9 [1.5 to 2.5] |
<!-- end -->

"The queue itself" is the largest number of cars stuck at once, divided by all drivers who pass while the jam lasts. It is small: 2% to 5%. If exactly those drivers chose another hour, the jam would not form. Nobody can pick them, so this is a floor and not a plan.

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

- **Best fit over all eleven periods from July 2020 to March 2026:** half of the delay goes with 7.0% less traffic (3.9 to 10.9). Using only 2020 to 2022 it is 4.6% (3.7 to 8.3). We use the first, because we saw the bad years before choosing.
- **Leaving out any one city or period** moves the first number between 5.8% and 7.8%. Calling a road jammed at 60% or 80% of free speed instead of 70% gives 6.7% and 7.2%.
- **The gain lasted as long as the drivers stayed away.** In 2023 and 2024 it was worse than that: traffic was still about 5% lower and the jams were back. Roadworks explain part of it in some places. We could not show how much.

### City streets

| Place | Traffic | Delay left | Cut for half the delay, if the curve has the same shape |
| --- | --- | --- | --- |
| Stockholm charge, morning, 2006 ([paper](https://f.hubspotusercontent30.net/hubfs/4056033/The%20Stockholm%20congestion%20charging%20trial%202006%20Overview%20of%20effects.pdf)) | −18% across the cordon | two thirds on main roads | 29% |
| Stockholm charge, evening | −23% | half | 23% |
| Montevideo, first two days of Tourism Week 2026 (ours) | −25% | 25% (23 to 27) | 13% |
| Berlin, 13 months from 2019 to 2024 (ours) | −2% to −26% | 86% to 196% | no pattern |

In Montevideo the week before served as a placebo: traffic +0.1%, delay left 94%. In Berlin delay per kilometer rose by about half in May and September 2019, with 2% less traffic, so that test says little beyond "do not use motorway numbers for streets".

## Would shifting hours do it?

If one rush-hour driver in ten moves away from the middle of the jam, this much delay is left. It is arithmetic on measured queues with the same correction as the slider. Nobody has tested it here.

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
| Start work later | [Honolulu 1988](https://its.uci.edu/research_products/working-paper-using-longitudinal-methods-for-analysis-of-a-short-term-transportation-demonstration-project): about 3,500 public workers started 45 minutes later for four weeks. Trips less than 10% shorter | Gained: mostly people who did not change. Some who did had longer trips | Good: 2,000 workers asked four times and trips timed on the road (abstract) |
| Coordinate traffic lights | [Santo André](../../simulations/santo-andre-pereira-barreto/README.md), this project's own study by [@patrickpassosb](https://github.com/patrickpassosb): time lost −27%, and −7% to −39% against 40 random plans. [Boston](https://www.boston.gov/node/16381291): delay −13.5% at retimed junctions. [São Paulo 2013](https://www.cetsp.com.br/media/255312/nt%20230.pdf): bus times −2% over the day, −23% outbound in the evening, +8% outbound in the morning | Gained: the main road. Side streets and people on foot can pay | Mixed. Santo André is a simulation with assumed counts. Boston names no comparison group. São Paulo alternated old and new plans |
| Lower the speed limit | [Paris ring road, 70 to 50 km/h, 2024](https://www.paris.fr/pages/boulevard-peripherique-une-etude-met-en-evidence-les-effets-positifs-de-ses-transformations-29772): jams −16%, crashes −17%, slightly fewer cars | Gained: neighbors, 2.6 dB less noise at one gate. Paid: drivers at night | Weak for jams. The city's own summary, one winter against the one before, no other roads compared |
| Close a road | [Five model networks](../closing-roads/README.md): 0 to 6% of single closures helped, the best by 0.21% | Usually some trips get longer | A model, not a measurement: no queues, no lights, same number of trips. Do not expect it to help |

Only the charge has both moved more than 7% of cars and kept them moved, in what we read. This was a brief search and not a systematic review.

## Tests, including the ones that failed

The [plan](PLAN.md) was committed before any jam was measured, and each prediction file was committed before the delays it predicts.

1. **Plain arithmetic failed.** A queue is a leftover, so arithmetic says a cut of 2% to 4% halves it. Real jams shrank much less. Over 79 city-periods the median error was 0.54 of the delay. Saying "nothing changes" had 0.33.
2. **One correction, then new data.** Roads behaved as if about a third of the cut counted (0.35). TESTTWO
3. **Berlin streets failed**, as above.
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
