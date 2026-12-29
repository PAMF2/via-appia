# Road deaths and the traffic a road carries

Which stretches of Brazil's federal highways have the most deaths for the traffic they carry? This study compares 631,306 federal highway crash records from 2017 to 2025 with traffic estimates from DNIT. Another 1,407 records lacked a usable highway number or kilometer mark.

It answers a question from the [road deaths discussion](https://github.com/orgs/Tokens4Humanity/discussions/15): the stretches with the most crashes pointed to next year's deaths better than the stretches with the most deaths. Does that still hold once the number of vehicles is counted?

![Two maps of BR-116. On the left, the stretches with most deaths lie mostly between São Paulo and Rio de Janeiro. On the right, the stretches with most deaths for the traffic carried lie mostly in Minas Gerais, Bahia and Ceará.](br-116.svg)

## What the maps show

BR-116 runs from Ceará to the border with Uruguay. From 2021 to 2025 it had 2,872 deaths on the 384 stretches of 10 km that have a traffic figure.

- **By deaths, the worst tenth is mostly the road between São Paulo and Rio de Janeiro.** Those 38 stretches hold 34% of the deaths and 33% of the traffic.
- **By deaths for the traffic carried, the worst tenth moves north.** Those 38 stretches are mostly in Minas Gerais, Bahia and Ceará. They hold 21% of the deaths with 5% of the traffic.
- **Only 7 of the 38 stretches are on both lists.**
- **The stretch with the most deaths ranks 210th by rate.** São Paulo km 220 to 230 had 65 deaths and about 94,000 vehicles a day, or 3.8 deaths per 100 million vehicle-kilometers. Minas Gerais km 280 to 290 had 42 deaths and about 6,300 vehicles a day, or 36.7.

The lists of ten stretches are in [road-map.out](road-map.out).

## Does the crash list still win?

It depends on the question.

**Which lists captured the most deaths the following year?** For each year from 2019 through 2025, we ranked the same 5,160 stretches and selected the top 516. The table shows the average share of that year's deaths on those 516 stretches, among deaths on all 5,160.

This is a retrospective comparison. We used traffic coverage through 2025 to decide which stretches qualified, even for the 2019 test. A planner making a list in 2019 would not yet have known which roads would qualify.

| List made from | Share of next year's deaths |
| --- | --- |
| Deaths, last year | 26.2% |
| Traffic alone | 26.6% |
| Deaths, last 3 years | 30.1% |
| Crashes, last year | 30.5% |
| Crashes, last 3 years | 30.6% |
| Deaths and traffic, all earlier years | 31.3% |
| Regression on traffic, crashes, deaths, serious injuries and lanes | 31.7% |
| Actual deaths that year (upper bound) | 51.4% |

- **The crash list still beats the death list of one year**, 30.5% against 26.2%, in each of the seven years.
- **Traffic alone does as well as last year's deaths**, 26.6% against 26.2%. A list of one year of deaths shows little more than where the vehicles are.
- **The regression improves on last year's crash list by 1.2 percentage points on average.** It captures a larger share of deaths in all seven years. The model using deaths and traffic from all earlier years does so in six.
- **The upper bound is 51.4%.** Even choosing the 516 stretches after seeing that year's deaths would miss nearly half of them on average.

**Which lists picked out stretches with the highest death rates?** For each year we divided the death rate on the selected stretches by the rate on all 5,160. Both rates use deaths and vehicle-kilometers for the year being scored. The table shows the average of those seven ratios.

| List made from | Next year's death rate, all stretches = 1 |
| --- | --- |
| Crashes per vehicle-km, last 3 years | 1.88 |
| Deaths per vehicle-km, last year | 2.25 |
| Deaths and traffic, all earlier years | 2.44 |
| Deaths per vehicle-km, last 3 years | 2.64 |
| Regression, divided by traffic | 2.75 |

- **Once traffic is counted, the crash list loses.** Stretches chosen by three years of deaths per vehicle-kilometer have 2.6 times the death rate of the network in the next year. Stretches chosen by crashes per vehicle-kilometer have 1.9 times.
- **Three years are better than one**, 2.64 against 2.25.

The choice depends on what the list is for. Past crashes picked out stretches with more deaths in total. Past deaths adjusted for traffic picked out stretches with more deaths per vehicle-kilometer.

## Does the length of the stretch matter?

[@Eduardo-Ferraz](https://github.com/Eduardo-Ferraz) ran the same lists with stretches of 5 and 20 km, a test this page named as able to change the result. His numbers and ours are the same.

| List made from | 5 km | 10 km | 20 km |
| --- | --- | --- | --- |
| Deaths, last year | 25.6% | 26.2% | 27.0% |
| Crashes, last year | 31.0% | 30.5% | 29.2% |
| Deaths, last 3 years | 28.9% | 30.1% | 29.7% |
| Crashes, last 3 years | 31.4% | 30.6% | 29.2% |
| Regression | 32.2% | 31.7% | 30.7% |
| Next year's death rate, by crashes per vehicle-km, last 3 years | 1.97 | 1.88 | 1.78 |
| Next year's death rate, by deaths per vehicle-km, last 3 years | 2.55 | 2.64 | 2.59 |
| Next year's death rate, by the regression divided by traffic | 2.73 | 2.75 | 2.54 |

- **The two main answers hold at the three lengths.** Last year's crashes beat last year's deaths in each of the seven years. By rate, three years of deaths beat three years of crashes in each of the seven years.
- **With three years of data, the crash list loses its lead as the stretch grows.** It beats the death list in seven of seven years at 5 km, in five at 10 km and in none at 20 km. A longer stretch has more deaths, so its count may depend less on chance. That reason was not tested.
- **At 20 km the regression is no longer the best list by rate.** Plain deaths per vehicle-kilometer win in six of the seven years, by little.

## Other results

- **The 5,160 stretches had 3.8 to 4.8 deaths per 100 million vehicle-kilometers** in each year from 2017 to 2025.
- **The busiest fifth by 2024 traffic had the lowest death rate in 2022–2025**, 3.00 against 4.93 to 5.63 in the other four fifths. It also holds 41% of the deaths.
- **Dual carriageways have 2.43 deaths per 100 million vehicle-kilometers and single carriageways 5.01**, from 2022 to 2025.

## How it was tested

- **A stretch** is 10 km of one highway in one state, by the kilometer mark of the crash.
- **Traffic** is DNIT's estimate of vehicles a day in both directions (VMDa) for each road segment. The traffic of a stretch in a year is vehicles a day × kilometers × 365, summed over the segments inside it.
- **A stretch counts** when DNIT segments cover 8 to 12 of its 10 km in every year with a file. Less is a gap. More means two segments describe the same kilometers.
- **Planned segments are left out.** DNIT gives a traffic figure to roads it marks as planned, 1,794 rows in the 2024 file. They are not federal road yet and the police record almost no crash there. The reviewer found that my first run counted them, which made every list look better than it is.
- **Crash history ends before the year being scored.** For example, the 2019 lists can draw on 2017 and 2018. From 2020 onward the three-year lists have three full years. We refit the regression on earlier years each time. Only the upper bound uses that year's deaths to rank stretches.
- **Traffic estimates can stand in for another year.** We use the previous year's traffic for the traffic-only list and to break ties. The 2017 and 2021 files had different layouts, so we used 2018 for 2017 and 2020 for 2021. The first regression training row for each stretch therefore pairs 2017 crash history with 2018 traffic to explain 2018 deaths.
- **The three-year rate rankings** divide the average annual count of deaths or crashes by the previous year's vehicle-kilometers. Traffic in the year being scored enters the evaluation, with the same substitutions above.
- **“Deaths and traffic, all earlier years”** adjusts each stretch’s death rate toward the overall rate. This adjustment is stronger where traffic is low. The BR-116 rate map uses the same method with the average for that highway.

## Limits

- **The traffic is a model.** DNIT's note for 2024 says it rests on 750 reference points, 389 of them from its own counters. It marks segments near large cities as less reliable, and this study uses them anyway.
- **About a quarter of the deaths are left out**, 22% to 25% in each year. They happened on stretches without a traffic figure for every year. On BR-116 that is 728 deaths next to the 2,872 counted. Where two highways share the same road, the police may record the crash under the other number.
- **One crash can lead a list.** Minas Gerais km 280 to 290 of BR-116 is first by rate, and one crash in 2024 had 37 of its 42 deaths. The pull reduces this and does not remove it.
- **Deaths are those the police recorded.** A death in hospital days later may be missing.
- **The kilometer of a crash is the one the police wrote.** Kilometer marks change when a road is rebuilt.
- **No fix was tested.** This ranks stretches and does not say why a stretch is dangerous.
- **The original comparison used 10 km stretches and the highest tenth.** We kept those choices and the same regression inputs throughout the main analysis.

## What would change this

- Real counts from the counters, in place of the model, giving another ranking on the stretches that have a counter.
- A stretch length outside 5 to 20 km giving another order for the two main answers. Inside that range they hold, as the section above shows.

## Repeat it

Python 3.10 or newer. `road_traffic.py` needs `openpyxl` to read the DNIT files. `road_map.py` needs nothing else.

```sh
mkdir -p data
python road_traffic.py > data/road-traffic.out
python road_traffic.py 5 > data/road-traffic-5.out
python road_traffic.py 20 > data/road-traffic-20.out
python road_map.py data/br-116.svg > data/road-map.out
```

The first command downloads 9 crash files and 7 traffic files, about 50 MB, into `data/`. The map command downloads DNIT's 2024 traffic layer (180 MB) and the IBGE state boundaries. The files were read on 29 December 2026 and the sources revise them, so a later run can differ.

Compare the files in `data/` with the committed outputs in this folder. If a download times out, rerun the command to reuse completed downloads. You can also place the original [DNIT files](https://servicos.dnit.gov.br/dadospnct#downloads) in `data/` as `vmda-YYYY.xlsx` for 2018, 2019, 2020 and 2022–2025, and `vmda-vgeo-2024.zip` for the map. If you replace an input after a successful run, remove the generated `data/road-traffic.json` before rebuilding.

## Sources

- **Crashes:** Federal Highway Police, [open data](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf), crashes grouped by occurrence, 2017 to 2025.
- **Traffic:** DNIT, [National Traffic Count Plan](https://servicos.dnit.gov.br/dadospnct), estimated annual average daily traffic (VMDa), 2018 to 2025, and the 2024 map layer.
- **State boundaries:** IBGE, [boundaries service](https://servicodados.ibge.gov.br/api/docs/malhas).

No file from these sources is copied here. The scripts download them. The map is drawn from the DNIT and IBGE outlines.

An AI coding agent (Claude) wrote the scripts and this text. A second one reviewed them. No person has checked the numbers yet.
